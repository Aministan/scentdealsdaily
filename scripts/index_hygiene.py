#!/usr/bin/env python3
"""Keep the indexable set to strong pages. Duplicate and thin URLs stay live.

Called from build.py after every page is written and before sitemap.xml,
llms.txt, and feed.xml are finalized. Does not request any URL.
"""
from __future__ import annotations

import datetime
import html
import json
import os
import re

SIZE_SLUG = re.compile(r"-\d+(?:-\d+)?-oz$")

# Bottle-line landings that repeat a /fragrance/ page.
HUB_BOTTLE = {
    "jean-paul-gaultier-le-male-deals": "jean-paul-gaultier-le-male-le-parfum-cologne",
    "carolina-herrera-good-girl-deals": "carolina-herrera-good-girl-perfume",
    "lancome-la-vie-est-belle-deals": "lanc-me-la-vie-est-belle-perfume",
    "maison-margiela-replica-jazz-club-deals": "maison-margiela-replica-jazz-club",
    "maison-margiela-replica-afternoon-delight-deals": "maison-margiela-replica-afternoon-delight",
    "azzaro-the-most-wanted-deals": "azzaro-the-most-wanted-parfum-cologne",
    "paco-rabanne-1-million-lucky-deals": "paco-rabanne-1-million-lucky-cologne",
    "versace-dylan-blue-pour-femme-deals": "versace-dylan-blue-pour-femme-perfume",
    "montblanc-legend-deals": "montblanc-legend-cologne",
    "paco-rabanne-invictus-deals": "paco-rabanne-invictus-cologne",
    "valentino-born-in-roma-deals": "valentino-donna-born-in-roma-perfume",
    "yves-saint-laurent-black-opium-deals": "yves-saint-laurent-black-opium-perfume",
    "giorgio-armani-acqua-di-gio-deals": "giorgio-armani-acqua-di-gio-cologne",
    "hugo-boss-bottled-deals": "hugo-boss-bottled-no-6-cologne",
    "giorgio-armani-stronger-with-you-deals": "giorgio-armani-stronger-with-you-intensely-cologne",
    "versace-eros-deals": "versace-eros-cologne",
}

# /best/<bottle>-deal/ pages that repeat a bottle page.
BEST_BOTTLE = {
    "gucci-bloom-deal": "gucci-bloom-perfume",
    "uomo-born-in-roma-deal": "valentino-uomo-born-in-roma-cologne",
    "le-male-elixir-deal": "jean-paul-gaultier-le-male-elixir-cologne",
    "montblanc-legend-deal": "montblanc-legend-cologne",
    "good-girl-blush-deal": "carolina-herrera-good-girl-blush-perfume",
    "ultra-male-deal": "jean-paul-gaultier-ultra-male-cologne",
    "black-opium-deal": "yves-saint-laurent-black-opium-perfume",
    "black-opium-3-oz-deal": "yves-saint-laurent-black-opium-perfume",
    "le-male-le-parfum-deal": "jean-paul-gaultier-le-male-le-parfum-cologne",
    "la-vie-est-belle-deal": "lanc-me-la-vie-est-belle-perfume",
    "good-girl-deal": "carolina-herrera-good-girl-perfume",
    "acqua-di-gio-deal": "giorgio-armani-acqua-di-gio-cologne",
    "donna-born-in-roma-deal": "valentino-donna-born-in-roma-perfume",
    "invictus-deal": "paco-rabanne-invictus-cologne",
    "1-million-lucky-deal": "paco-rabanne-1-million-lucky-cologne",
    "jazz-club-deal": "maison-margiela-replica-jazz-club",
    "afternoon-delight-deal": "maison-margiela-replica-afternoon-delight",
    "bad-boy-deal": "carolina-herrera-bad-boy-cologne",
    "ck-free-deal": "calvin-klein-free-cologne",
    "most-wanted-parfum-deal": "azzaro-the-most-wanted-parfum-cologne",
    "most-wanted-3-4-deal": "azzaro-the-most-wanted-parfum-cologne",
    "stronger-with-you-intensely-deal": "giorgio-armani-stronger-with-you-intensely-cologne",
}

KEY_BOTTLES = (
    ("/fragrance/jean-paul-gaultier-le-male-elixir-cologne/", "Le Male Elixir"),
    ("/fragrance/jean-paul-gaultier-ultra-male-cologne/", "Ultra Male"),
    ("/fragrance/montblanc-legend-cologne/", "Montblanc Legend"),
    ("/fragrance/carolina-herrera-good-girl-perfume/", "Good Girl"),
    ("/fragrance/giorgio-armani-acqua-di-gio-cologne/", "Acqua di Gio"),
    ("/fragrance/versace-eros-flame-cologne/", "Eros Flame"),
    ("/fragrance/giorgio-armani-code-cologne/", "Armani Code"),
)

ALIAS_RELS = set()
REPORT = {
    "before": 0,
    "after": 0,
    "unpriced": [],
    "unpriced_canonical": [],
    "size": [],
    "hubs": [],
    "best": [],
    "vs": [],
}


def _norm_name(brand, name):
    """Brand plus product name, including cologne or perfume when the store printed it."""
    blob = f"{brand or ''} {name or ''}".lower()
    blob = re.sub(r"[^a-z0-9]+", " ", blob)
    return re.sub(r"\s+", " ", blob).strip()


def _brand_key(brand):
    blob = re.sub(r"[^a-z0-9]+", " ", (brand or "").lower()).strip()
    if blob == "gianni versace":
        return "versace"
    if blob == "mont blanc":
        return "montblanc"
    return blob


def _core_name(brand, name):
    brand_key = _brand_key(brand)
    blob = _norm_name("", name)
    for token in brand_key.split():
        blob = re.sub(rf"\b{re.escape(token)}\b", " ", blob)
    blob = re.sub(r"\b(cologne|perfume|unisex fragrance|fragrance|spray)\b", " ", blob)
    blob = re.sub(r"\s+", " ", blob).strip()
    return f"{brand_key} {blob}".strip()


def _kind(brand, name, slug):
    blob = f"{brand or ''} {name or ''} {slug or ''}".lower()
    if "perfume" in blob:
        return "perfume"
    if "cologne" in blob:
        return "cologne"
    return ""


def _read(path):
    return open(path, encoding="utf-8").read()


def _write(path, text):
    open(path, "w", encoding="utf-8").write(text)


def _head(text):
    return text.split("</head>", 1)[0]


def _title(text):
    match = re.search(r"<title>(.*?)</title>", text, re.S)
    return html.unescape(match.group(1)) if match else ""


def _is_unpriced(text):
    title = _title(text)
    return "Check Today's Price" in title or "Price Not Listed" in title


def _page_url(base, prefix, rel):
    if rel == "index.html":
        return f"{base}{prefix}/"
    if rel.endswith("/index.html"):
        return f"{base}{prefix}/{rel[:-len('index.html')]}"
    return f"{base}{prefix}/{rel}"


def _frag_rel(slug):
    return f"fragrance/{slug}/index.html"


def _set_robots(text, robots):
    tag = f'<meta name="robots" content="{robots}">'
    if re.search(r'<meta name="robots" content="[^"]*">', text):
        return re.sub(r'<meta name="robots" content="[^"]*">', tag, text, count=1)
    if "<title>" in text:
        return text.replace("<title>", tag + "<title>", 1)
    return text


def _set_canonical(text, canon):
    text = re.sub(
        r'<link rel="canonical" href="[^"]*">',
        f'<link rel="canonical" href="{canon}">',
        text,
        count=1,
    )
    text = re.sub(
        r'<meta property="og:url" content="[^"]*">',
        f'<meta property="og:url" content="{canon}">',
        text,
        count=1,
    )
    return text


def _drop_listing(pages, feed, url):
    if url in pages:
        pages.remove(url)
    feed[:] = [row for row in feed if row[2] != url]


def _fragrance_pages(out):
    root = os.path.join(out, "fragrance")
    found = []
    if not os.path.isdir(root):
        return found
    for slug in sorted(os.listdir(root)):
        rel = _frag_rel(slug)
        path = os.path.join(out, rel)
        if os.path.isfile(path):
            found.append((slug, rel, path, _read(path)))
    return found


def _row_index(ns):
    rows = {}
    for deal in ns.get("deals") or []:
        if isinstance(deal, dict) and deal.get("brand") and deal.get("name"):
            rows[ns["frag_slug"](deal)] = deal
    published = os.path.join(ns["ROOT"], "data", "published_fragrances.json")
    if os.path.isfile(published):
        doc = json.load(open(published, encoding="utf-8"))
        for spec in doc.get("pages") or []:
            slug = spec.get("slug")
            if slug and slug not in rows:
                rows[slug] = spec
    return rows


def _group_key(slug, row):
    if row:
        key = _core_name(row.get("brand"), row.get("name"))
        if key:
            return key
    stem = SIZE_SLUG.sub("", slug)
    stem = re.sub(r"-(cologne|perfume)$", "", stem)
    return stem.replace("-", " ")


def _priced_slugs(pages, ns):
    priced = set()
    live = {}
    for deal in ns.get("deals") or []:
        if not isinstance(deal, dict):
            continue
        slug = ns["frag_slug"](deal)
        live[slug] = deal
        price = deal.get("price")
        current = ns["price_is_current"](deal.get("checked")) or deal.get("price_kept") == "transient"
        if current and isinstance(price, (int, float)) and not isinstance(price, bool) and price > 0:
            priced.add(slug)
    for slug, _rel, _path, text in pages:
        if slug in live:
            continue
        if not _is_unpriced(text) and 'content="noindex' not in _head(text):
            # A kept page with a current HottPerfume fill is priced even without a deals.json row.
            if re.search(r"\$\d+\.\d{2}", _title(text)):
                priced.add(slug)
    return priced


def _primary_slug(members, priced, rows, ns):
    """The bottle URL other copies should point at."""
    priced_members = [slug for slug in members if slug in priced]
    pool = priced_members or list(members)

    def rank(slug):
        row = rows.get(slug) or {}
        base = ""
        if row.get("brand") and row.get("name"):
            base = ns["slug"](f"{row['brand']} {row['name']}")
        size_page = bool(SIZE_SLUG.search(slug) or row.get("url_size"))
        return (
            0 if slug in priced else 1,
            0 if base and slug == base else 1,
            0 if not size_page else 1,
            slug,
        )

    return sorted(pool, key=rank)[0]


def _resolve_bottle(slug, primary_of, out):
    seen = set()
    current = slug
    while current and current not in seen:
        seen.add(current)
        nxt = primary_of.get(current)
        if not nxt or nxt == current:
            break
        current = nxt
    if current and os.path.isfile(os.path.join(out, _frag_rel(current))):
        return current
    if slug and os.path.isfile(os.path.join(out, _frag_rel(slug))):
        return slug
    return None


def _mark(ns, rel, canon_path, bucket, label):
    path = os.path.join(ns["OUT"], rel)
    if not os.path.isfile(path):
        return False
    text = _read(path)
    self_url = _page_url(ns["BASE"], ns["PREFIX"], rel)
    canon = f"{ns['BASE']}{ns['PREFIX']}{canon_path}" if canon_path else self_url
    text = _set_robots(text, "noindex,follow")
    if canon_path:
        text = _set_canonical(text, canon)
        ALIAS_RELS.add(rel)
    _write(path, text)
    _drop_listing(ns["PAGES"], ns["FEED"], self_url)
    REPORT[bucket].append(label)
    return True


def apply(ns):
    """Noindex thin copies, point duplicates at the bottle page, and shrink PAGES."""
    ALIAS_RELS.clear()
    for key in ("unpriced", "unpriced_canonical", "size", "hubs", "best", "vs"):
        REPORT[key] = []
    REPORT["before"] = len(ns["sitemap_urls"]())

    pages = _fragrance_pages(ns["OUT"])
    rows = _row_index(ns)
    priced = _priced_slugs(pages, ns)
    raw_groups = {}
    for slug, _rel, _path, _text in pages:
        raw_groups.setdefault(_group_key(slug, rows.get(slug)), []).append(slug)
    groups = {}
    for key, members in raw_groups.items():
        kinds = {}
        for slug in members:
            row = rows.get(slug) or {}
            kinds.setdefault(_kind(row.get("brand"), row.get("name"), slug), []).append(slug)
        typed = [kind for kind in kinds if kind]
        if len(typed) <= 1:
            groups[key] = members
            continue
        # Cologne and perfume of the same name are different bottles.
        for kind, slugs in kinds.items():
            if kind:
                groups[f"{key}|{kind}"] = list(slugs)
        loose = kinds.get("") or []
        if loose and len(typed) == 1:
            groups[f"{key}|{typed[0]}"].extend(loose)
        elif loose:
            groups[f"{key}|"] = loose

    primary_of = {}
    for members in groups.values():
        primary = _primary_slug(members, priced, rows, ns)
        for slug in members:
            primary_of[slug] = primary

    # Unpriced bottle pages leave the index. A priced sibling owns the canonical.
    for slug, rel, _path, text in pages:
        if slug in priced and not _is_unpriced(text):
            continue
        if 'content="noindex' in _head(text) and slug not in priced:
            # Already an alias or archive. Still drop it from the listing if it slipped in.
            _drop_listing(ns["PAGES"], ns["FEED"], _page_url(ns["BASE"], ns["PREFIX"], rel))
        target = primary_of.get(slug)
        canon_path = None
        if target and target != slug and target in priced:
            canon_path = f"/fragrance/{target}/"
            REPORT["unpriced_canonical"].append(f"/fragrance/{slug}/ -> /fragrance/{target}/")
        _mark(ns, rel, canon_path, "unpriced", f"/fragrance/{slug}/")

    # Size-specific copies of a priced main bottle.
    for slug, rel, _path, text in pages:
        if slug not in priced:
            continue
        row = rows.get(slug) or {}
        if not (SIZE_SLUG.search(slug) or row.get("url_size")):
            continue
        target = primary_of.get(slug)
        if not target or target == slug or target not in priced:
            continue
        _mark(ns, rel, f"/fragrance/{target}/", "size", f"/fragrance/{slug}/ -> /fragrance/{target}/")

    # Bottle-line landings and single-bottle /best/ pages.
    for hub, bottle in HUB_BOTTLE.items():
        rel = f"{hub}/index.html"
        target = _resolve_bottle(bottle, primary_of, ns["OUT"])
        if not target:
            print(f"index hygiene: {hub} has no bottle page, left indexed")
            continue
        _mark(ns, rel, f"/fragrance/{target}/", "hubs", f"/{hub}/ -> /fragrance/{target}/")

    best_root = os.path.join(ns["OUT"], "best")
    if os.path.isdir(best_root):
        for slug in sorted(os.listdir(best_root)):
            if not slug.endswith("-deal"):
                continue
            bottle = BEST_BOTTLE.get(slug)
            if not bottle:
                continue
            rel = f"best/{slug}/index.html"
            path = os.path.join(ns["OUT"], rel)
            if not os.path.isfile(path):
                continue
            text = _read(path)
            if "This page has moved" in _title(text):
                continue
            target = _resolve_bottle(bottle, primary_of, ns["OUT"])
            if not target:
                print(f"index hygiene: /best/{slug}/ has no bottle page, left indexed")
                continue
            _mark(ns, rel, f"/fragrance/{target}/", "best", f"/best/{slug}/ -> /fragrance/{target}/")

    vs_root = os.path.join(ns["OUT"], "vs")
    if os.path.isdir(vs_root):
        for dirpath, _dirs, files in os.walk(vs_root):
            if "index.html" not in files:
                continue
            rel = os.path.relpath(os.path.join(dirpath, "index.html"), ns["OUT"]).replace(os.sep, "/")
            _mark(ns, rel, None, "vs", "/" + rel[: -len("index.html")])

    ensure_key_links(ns)
    REPORT["after"] = len(ns["sitemap_urls"]())
    print(
        "index hygiene: "
        f"{REPORT['before']} -> {REPORT['after']} sitemap urls; "
        f"{len(REPORT['unpriced'])} unpriced bottles, "
        f"{len(REPORT['size'])} size copies, "
        f"{len(REPORT['hubs'])} bottle hubs, "
        f"{len(REPORT['best'])} best-deal copies, "
        f"{len(REPORT['vs'])} vs pages"
    )
    return REPORT


def ensure_key_links(ns):
    """Homepage, best sellers, and brand pages link the named bottle pages."""
    chips = []
    for href, label in KEY_BOTTLES:
        rel = href.strip("/") + "/index.html"
        if os.path.isfile(os.path.join(ns["OUT"], rel)):
            chips.append(f"<a href='{ns['PREFIX']}{href}'>{ns['e'](label)}</a>")
    if not chips:
        return
    block = (
        "<section class='box' id='popular-bottles'><h2 style='margin-top:0'>Popular bottles</h2>"
        "<p class='chips'>" + "".join(chips) + "</p></section>"
    )
    for rel in ("index.html", "best-sellers/index.html"):
        path = os.path.join(ns["OUT"], rel)
        if not os.path.isfile(path):
            continue
        text = _read(path)
        if "id='popular-bottles'" in text:
            continue
        deals = re.search(r"<section class='home-deals' id='today-deals'>.*?</section>", text, re.S)
        if rel == "index.html" and deals:
            text = text[:deals.end()] + block + text[deals.end():]
        elif "id='home-intro'" in text:
            text = text.replace("</section>", "</section>" + block, 1)
        elif "</h1>" in text:
            text = text.replace("</h1>", "</h1>" + block, 1)
        else:
            text = text.replace("<main>", "<main>" + block, 1)
        _write(path, text)
    brand_for = {
        "/fragrance/jean-paul-gaultier-le-male-elixir-cologne/": "brands/jean-paul-gaultier/index.html",
        "/fragrance/jean-paul-gaultier-ultra-male-cologne/": "brands/jean-paul-gaultier/index.html",
        "/fragrance/montblanc-legend-cologne/": "brands/montblanc/index.html",
        "/fragrance/carolina-herrera-good-girl-perfume/": "brands/carolina-herrera/index.html",
        "/fragrance/giorgio-armani-acqua-di-gio-cologne/": "brands/giorgio-armani/index.html",
        "/fragrance/versace-eros-flame-cologne/": "brands/versace/index.html",
        "/fragrance/giorgio-armani-code-cologne/": "brands/giorgio-armani/index.html",
    }
    for href, label in KEY_BOTTLES:
        rel = brand_for.get(href)
        if not rel:
            continue
        path = os.path.join(ns["OUT"], rel)
        if not os.path.isfile(path):
            continue
        text = _read(path)
        if href in text:
            continue
        link = f"<p><a href='{ns['PREFIX']}{href}'>{ns['e'](label)}</a></p>"
        text = text.replace("</h1>", "</h1>" + link, 1)
        _write(path, text)


def _history_rows(root):
    path = os.path.join(root, "data", "price-history.json")
    if not os.path.isfile(path):
        return []
    try:
        rows = json.load(open(path, encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    return rows if isinstance(rows, list) else []


def _last_change(rows, sku, merchant):
    points = {}
    for row in rows:
        if not isinstance(row, dict):
            continue
        if row.get("sku") != sku:
            continue
        if merchant and row.get("merchant") != merchant:
            continue
        day = str(row.get("date") or "")[:10]
        try:
            datetime.date.fromisoformat(day)
            price = round(float(row.get("price")), 2)
        except (TypeError, ValueError):
            continue
        points[day] = price
    if not points:
        return None
    ordered = sorted(points.items())
    last = ordered[0][0]
    prev = ordered[0][1]
    for day, price in ordered[1:]:
        if abs(price - prev) > 0.001:
            last = day
            prev = price
    return last


def _slug_dates(ns, rows):
    dates = {}
    for deal in ns.get("deals") or []:
        if not isinstance(deal, dict):
            continue
        slug = ns["frag_slug"](deal)
        sku = deal.get("sku") or deal.get("id")
        changed = _last_change(rows, sku, deal.get("retailer")) if sku else None
        if not changed:
            checked = str(deal.get("checked") or "")[:10]
            changed = checked if re.fullmatch(r"\d{4}-\d{2}-\d{2}", checked) else None
        if changed:
            dates[slug] = max(dates.get(slug, changed), changed)
    published = os.path.join(ns["ROOT"], "data", "published_fragrances.json")
    if os.path.isfile(published):
        doc = json.load(open(published, encoding="utf-8"))
        for spec in doc.get("pages") or []:
            slug = spec.get("slug")
            if not slug or slug in dates:
                continue
            checked = str(spec.get("checked") or "")[:10]
            if re.fullmatch(r"\d{4}-\d{2}-\d{2}", checked):
                dates[slug] = checked
    return dates


def lastmod_for(ns, url, slug_dates, fallback):
    """Last price or content date for one sitemap URL. Never the build clock."""
    path = url.split(ns["BASE"] + ns["PREFIX"], 1)[-1] or "/"
    if path.startswith("/fragrance/"):
        slug = path.strip("/").split("/")[-1]
        return slug_dates.get(slug) or fallback
    rel = "index.html" if path == "/" else path.strip("/") + "/index.html"
    built = os.path.join(ns["OUT"], rel)
    found = []
    if os.path.isfile(built):
        text = _read(built)
        for slug in re.findall(r"/fragrance/([a-z0-9-]+)/", text):
            if slug in slug_dates:
                found.append(slug_dates[slug])
    if path == "/":
        found.append("2026-12-30")
    if found:
        return max(found)
    return fallback


def sitemap_lastmods(ns):
    rows = _history_rows(ns["ROOT"])
    dates = _slug_dates(ns, rows)
    fallback = max(dates.values()) if dates else str(ns["D"].get("updated") or "")[:10]
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", fallback or ""):
        fallback = "2026-12-30"
    return dates, fallback
