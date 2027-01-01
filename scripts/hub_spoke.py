#!/usr/bin/env python3
"""Hub-and-spoke internal links from the pages this build actually wrote.

The index is built after brand hubs, custom deal hubs, fragrance pages, and
/vs/ pages exist. A link is emitted only when the target HTML file is on disk.
Nothing here requests a URL.
"""
from __future__ import annotations

import html
import os
import re

MARK = "<!--hub-spoke-->"
BLOCK_ID = "hub-spoke"
BRAND_VS_CAP = 12
HUB_VS_CAP = 12
RELATED_VS_CAP = 6
FRAG_VS_CAP = 8

# Seasonal sale landings also end in -deals. They are not brand or line hubs.
_SALE_HUBS = frozenset({
    "black-friday-cologne-deals",
    "black-friday-fragrance-deals",
    "black-friday-perfume-deals",
    "cyber-monday-cologne-deals",
    "cyber-monday-fragrance-deals",
    "cyber-monday-perfume-deals",
    "after-christmas-fragrance-deals",
    "boxing-day-fragrance-deals",
    "new-years-eve-fragrance-deals",
})
_SIZE_TAIL = re.compile(r"-\d+(?:-\d+)?-oz$")
_HREF = re.compile(r"""href\s*=\s*(?:"([^"]*)"|'([^']*)')""", re.I)
_FRAG_HREF = re.compile(r"""(?:href\s*=\s*['"])(?:https?://[^/'"]+)?(?:/[^/'"]+)?/fragrance/([a-z0-9-]+)/""", re.I)
_BRAND_HREF = re.compile(r"""(?:href\s*=\s*['"])(?:https?://[^/'"]+)?(?:/[^/'"]+)?/brands/([a-z0-9-]+)/""", re.I)
_EXCLUDED = re.compile(
    r"bright\s+crystal|heavenscent|gucci|ray-?ban|oakley|amazon|ebay|walmart|perfumesamerica|nordstrom\s*rack|sephora",
    re.I,
)


def _e(ns, text):
    escape = ns.get("e")
    if callable(escape):
        return escape(text)
    return html.escape(text or "", quote=True)


def _prefix(ns):
    return ns.get("PREFIX") or ""


def _out(ns):
    return ns["OUT"]


def _read(path):
    return open(path, encoding="utf-8").read()


def _write(path, text):
    open(path, "w", encoding="utf-8").write(text)


def _built(ns, rel):
    return os.path.isfile(os.path.join(_out(ns), rel))


def _href(ns, path):
    if not path.startswith("/"):
        path = "/" + path
    if not path.endswith("/"):
        path += "/"
    return f"{_prefix(ns)}{path}"


def _rel_for(path):
    path = (path or "").strip("/")
    return f"{path}/index.html" if path else "index.html"


def _stem(slug):
    return _SIZE_TAIL.sub("", slug or "")


def _h1(text):
    match = re.search(r"<h1>(.*?)</h1>", text, re.S)
    if not match:
        return ""
    return html.unescape(re.sub(r"<[^>]+>", "", match.group(1))).strip()


def _main(text):
    if "<main>" in text:
        return text.split("<main>", 1)[1].split("</main>", 1)[0]
    return text


def _frag_slugs(text):
    found = []
    seen = set()
    for slug in _FRAG_HREF.findall(text or ""):
        if slug not in seen:
            seen.add(slug)
            found.append(slug)
    return found


def _page_hrefs(text):
    found = []
    for left, right in _HREF.findall(text or ""):
        found.append(html.unescape(left or right or ""))
    return found


def _excluded_blob(*parts):
    return bool(_EXCLUDED.search(" ".join(str(p or "") for p in parts)))


def _deal_rows(ns):
    rows = []
    for row in list(ns.get("deals") or []):
        if isinstance(row, dict):
            rows.append(row)
    for _rel, row in list(ns.get("FRAGRANCE_PAGES") or []):
        if isinstance(row, dict):
            rows.append(row)
    return rows


def _slug_of(ns, row):
    frag_slug = ns.get("frag_slug")
    if callable(frag_slug) and row.get("brand") and row.get("name"):
        return frag_slug(row)
    return ""


def _price_of(ns, row):
    fn = ns.get("_price_of")
    if callable(fn):
        return fn(row)
    price = row.get("price") if isinstance(row, dict) else None
    if isinstance(price, bool) or not isinstance(price, (int, float)):
        return None
    return float(price)


def _brand_slug(ns, brand):
    bslug = ns.get("bslug")
    if callable(bslug) and brand:
        return bslug(brand)
    return re.sub(r"[^a-z0-9]+", "-", (brand or "").lower()).strip("-")


def _canon_brand(ns, brand):
    canon = ns.get("canon")
    if callable(canon) and brand:
        return canon(brand)
    return brand or ""


def _compare_hubs(ns):
    hubs = []
    for slug in ns.get("_COMPARE_HUBS") or ():
        if not slug or "/" in slug or slug in _SALE_HUBS:
            continue
        if slug.endswith("-deals") and _built(ns, f"{slug}/index.html"):
            hubs.append(slug)
    # Le Male chooser and winner hubs are the custom deal hubs even if the
    # compare-hub tuple drifts.
    extra = ["jean-paul-gaultier-le-male-deals"]
    try:
        import sales_pages
        extra.extend(hub["slug"] for hub in sales_pages._WINNER_HUBS)
    except Exception:
        pass
    for slug in extra:
        if slug and slug not in hubs and slug not in _SALE_HUBS and _built(ns, f"{slug}/index.html"):
            hubs.append(slug)
    return sorted(set(hubs))


def _hub_brand_slug(ns, hub_slug, hub_text, bottles):
    try:
        import sales_pages
        if hub_slug == "jean-paul-gaultier-le-male-deals":
            return "jean-paul-gaultier"
        for hub in sales_pages._WINNER_HUBS:
            if hub.get("slug") == hub_slug:
                href = hub.get("brand_href") or ""
                bit = href.strip("/").split("/")[-1]
                if bit:
                    return bit
    except Exception:
        pass
    counts = {}
    for slug in bottles:
        brand = bottles[slug].get("brand_slug")
        if brand:
            counts[brand] = counts.get(brand, 0) + 1
    if counts:
        return sorted(counts, key=lambda key: (-counts[key], key))[0]
    brands = _BRAND_HREF.findall(hub_text or "")
    brands = [b for b in brands if b and b != "index"]
    return brands[0] if brands else ""


def _hub_catalog_slugs(ns, hub_slug, bottles):
    """Built fragrance slugs that belong on this custom deal hub."""
    found = []
    rows = _deal_rows(ns)
    try:
        import sales_pages
    except Exception:
        sales_pages = None
    matcher = None
    if hub_slug == "jean-paul-gaultier-le-male-deals":
        matcher = lambda name: "le male" in name or "ultra male" in name or "le beau" in name
    elif sales_pages is not None:
        for hub in sales_pages._WINNER_HUBS:
            if hub.get("slug") == hub_slug:
                matcher = hub.get("match")
                break
    if not callable(matcher):
        return found
    deal_name = getattr(sales_pages, "_deal_name", None) if sales_pages is not None else None
    for row in rows:
        name = deal_name(row) if callable(deal_name) else f"{row.get('brand') or ''} {row.get('name') or ''} {row.get('type') or ''}".lower()
        if not matcher(name):
            continue
        slug = _slug_of(ns, row)
        if slug and slug in bottles and slug not in found:
            found.append(slug)
    return found


def _bottle_index(ns):
    """slug -> {brand, brand_slug, name, price, label} for built fragrance pages."""
    bottles = {}
    frag_root = os.path.join(_out(ns), "fragrance")
    if not os.path.isdir(frag_root):
        return bottles
    alias = set(ns.get("FRAG_ALIAS_RELS") or [])
    by_slug = {}
    for row in _deal_rows(ns):
        slug = _slug_of(ns, row)
        if slug:
            by_slug.setdefault(slug, row)
    published = {}
    try:
        doc = ns.get("KEPT_FRAG", {}).get("doc") if isinstance(ns.get("KEPT_FRAG"), dict) else None
        if not doc:
            import json
            path = os.path.join(ns["ROOT"], "data", "published_fragrances.json")
            if os.path.isfile(path):
                doc = json.load(open(path, encoding="utf-8"))
        for spec in (doc or {}).get("pages") or []:
            if isinstance(spec, dict) and spec.get("slug"):
                published[spec["slug"]] = spec
    except Exception:
        published = {}
    for name in sorted(os.listdir(frag_root)):
        rel = f"fragrance/{name}/index.html"
        if rel in alias or not _built(ns, rel):
            continue
        text = _read(os.path.join(_out(ns), rel))
        row = by_slug.get(name) or published.get(name) or {}
        brand = row.get("brand") or ""
        brand_slug = _brand_slug(ns, brand) if brand else ""
        if not brand_slug:
            linked = [b for b in _BRAND_HREF.findall(_main(text)) if b]
            brand_slug = linked[0] if linked else ""
        label = _h1(text) or row.get("name") or name
        price = _price_of(ns, row) if row else None
        bottles[name] = {
            "slug": name,
            "brand": brand,
            "brand_slug": brand_slug,
            "name": row.get("name") or label,
            "price": price,
            "label": label,
            "rel": rel,
        }
    return bottles


def _slug_for_deal_id(ns, bottles, deal_id):
    if not deal_id:
        return ""
    for row in _deal_rows(ns):
        if row.get("id") == deal_id:
            slug = _slug_of(ns, row)
            if slug in bottles:
                return slug
    return ""


def _vs_index(ns, bottles):
    pages = []
    vs_root = os.path.join(_out(ns), "vs")
    if not os.path.isdir(vs_root):
        return pages
    titles = {}
    for row in list(ns.get("VS_ALL") or ns.get("VS") or []):
        if isinstance(row, dict) and row.get("slug"):
            titles[row["slug"]] = row
    for name in sorted(os.listdir(vs_root)):
        rel = f"vs/{name}/index.html"
        if name == "index.html" or not _built(ns, rel):
            continue
        text = _read(os.path.join(_out(ns), rel))
        raw = titles.get(name) or {}
        slugs = []
        for side in ("A", "B"):
            deal = raw.get(side)
            slug = ""
            if isinstance(deal, dict):
                slug = _slug_of(ns, deal)
            if not slug:
                slug = _slug_for_deal_id(ns, bottles, raw.get(side.lower()))
            if slug and slug in bottles and slug not in slugs:
                slugs.append(slug)
        if len(slugs) < 2:
            # Fall back to the two deal-page links in the comparison table.
            table = ""
            main = _main(text)
            if "Side by side" in main:
                table = main.split("Side by side", 1)[1].split("Choose A if", 1)[0]
            for slug in _frag_slugs(table or main):
                if slug in bottles and slug not in slugs:
                    slugs.append(slug)
                if len(slugs) == 2:
                    break
        title = raw.get("title") or _h1(text) or name.replace("-", " ")
        pages.append({
            "slug": name,
            "title": title,
            "href": f"/vs/{name}/",
            "rel": rel,
            "bottles": slugs[:2],
            "stems": sorted({_stem(slug) for slug in slugs[:2]}),
        })
    return pages


def _vs_label(ns, vs_page, bottles):
    title = vs_page["title"]
    prices = []
    for slug in vs_page["bottles"]:
        price = (bottles.get(slug) or {}).get("price")
        if isinstance(price, (int, float)) and not isinstance(price, bool):
            prices.append(f"${price:.2f}")
    if len(prices) == 2:
        return f"{title} · {prices[0]} vs {prices[1]}"
    return title


def _related_vs(vs_pages, stems, exclude=None, cap=None):
    want = set(stems or [])
    found = []
    for page in vs_pages:
        if exclude and page["slug"] == exclude:
            continue
        if want & set(page["stems"]):
            found.append(page)
    found.sort(key=lambda page: page["slug"])
    if cap is not None:
        found = found[:cap]
    return found


def _hubs_for_stems(hubs, stems):
    want = set(stems or [])
    found = [hub for hub in hubs if want & set(hub["stems"])]
    found.sort(key=lambda hub: hub["slug"])
    return found


def build_index(ns):
    """Pages and relationships from the current build output."""
    bottles = _bottle_index(ns)
    brands = {}
    brand_root = os.path.join(_out(ns), "brands")
    if os.path.isdir(brand_root):
        for name in sorted(os.listdir(brand_root)):
            rel = f"brands/{name}/index.html"
            if name == "index.html" or not os.path.isdir(os.path.join(brand_root, name)):
                continue
            if not _built(ns, rel):
                continue
            text = _read(os.path.join(_out(ns), rel))
            brands[name] = {
                "slug": name,
                "href": f"/brands/{name}/",
                "rel": rel,
                "label": _h1(text) or name.replace("-", " ").title(),
                "bottles": [
                slug for slug, bottle in bottles.items()
                if bottle.get("brand_slug") == name
            ],
            }
    hubs = []
    for slug in _compare_hubs(ns):
        rel = f"{slug}/index.html"
        text = _read(os.path.join(_out(ns), rel))
        catalog = _hub_catalog_slugs(ns, slug, bottles)
        catalog_stems = {_stem(item) for item in catalog}
        # Only catalog bottles count. Also-popular chips on the hub are other lines.
        listed = [
            item for item in _frag_slugs(_main(text))
            if item in bottles and (not catalog_stems or _stem(item) in catalog_stems)
        ]
        covered = list(catalog)
        for item in listed:
            if item not in covered:
                covered.append(item)
        stems = {_stem(item) for item in covered}
        # Sibling sizes of a catalog bottle belong to the same line hub.
        for bottle_slug in bottles:
            if _stem(bottle_slug) in stems and bottle_slug not in covered:
                covered.append(bottle_slug)
        hubs.append({
            "slug": slug,
            "href": f"/{slug}/",
            "rel": rel,
            # Phase 2.2 fix round: winner-line pages carry a holiday H1
            # ("... Christmas gifts") during the season; the spoke chip uses
            # the evergreen label ("... deals") so product pages do not keep
            # promoting Christmas after the season ends.
            "label": _evergreen_label(_h1(text)) or slug.replace("-", " "),
            "listed": listed,
            "bottles": covered,
            "stems": sorted(stems | {_stem(item) for item in covered}),
            "brand_slug": _hub_brand_slug(ns, slug, text, bottles),
            "text": text,
        })
    vs_pages = _vs_index(ns, bottles)
    return {
        "bottles": bottles,
        "brands": brands,
        "hubs": hubs,
        "vs": vs_pages,
    }


def _evergreen_label(label):
    """Map a winner line's holiday H1 to its evergreen form for chip labels."""
    if label and label.endswith(" Christmas gifts"):
        return label[: -len(" Christmas gifts")] + " deals"
    return label


def _chip(ns, href, label):
    return f"<a href='{_e(ns, _href(ns, href))}'>{_e(ns, label)}</a>"


def _chips(ns, items):
    if not items:
        return ""
    return "<div class='chips'>" + "".join(_chip(ns, href, label) for href, label in items) + "</div>"


def _section(ns, heading, parts):
    body = "".join(part for part in parts if part)
    if not body:
        return ""
    return (
        f"{MARK}<section class='box' id='{BLOCK_ID}'>"
        f"<h2 style='margin-top:0'>{_e(ns, heading)}</h2>"
        f"{body}</section>"
    )


def _brand_item(index, brand_slug):
    brand = index["brands"].get(brand_slug)
    if not brand:
        return None
    return (brand["href"], brand["label"])


def _fragrance_block(ns, index, slug):
    bottle = index["bottles"].get(slug)
    if not bottle:
        return ""
    if _excluded_blob(bottle.get("brand"), bottle.get("name"), slug):
        return ""
    parts = []
    hubs_bits = []
    brand = _brand_item(index, bottle.get("brand_slug"))
    if brand:
        hubs_bits.append(brand)
    for hub in _hubs_for_stems(index["hubs"], [_stem(slug)]):
        hubs_bits.append((hub["href"], hub["label"]))
    if hubs_bits:
        parts.append("<p>Brand and deal hubs for this bottle.</p>")
        parts.append(_chips(ns, hubs_bits))
    vs_pages = _related_vs(index["vs"], [_stem(slug)], cap=FRAG_VS_CAP)
    if vs_pages:
        parts.append("<p>Compare this fragrance with the checked price on each pair.</p>")
        parts.append(_chips(ns, [(page["href"], _vs_label(ns, page, index["bottles"])) for page in vs_pages]))
    return _section(ns, "Compare this fragrance", parts)


def _brand_block(ns, index, brand_slug):
    brand = index["brands"].get(brand_slug)
    if not brand:
        return ""
    stems = set()
    for slug, bottle in index["bottles"].items():
        if bottle.get("brand_slug") == brand_slug:
            stems.add(_stem(slug))
    parts = []
    hubs = [hub for hub in index["hubs"] if hub.get("brand_slug") == brand_slug]
    hubs.sort(key=lambda hub: hub["slug"])
    if hubs:
        parts.append("<p>Line hubs for bottles from this brand.</p>")
        parts.append(_chips(ns, [(hub["href"], hub["label"]) for hub in hubs]))
    vs_pages = _related_vs(index["vs"], stems, cap=BRAND_VS_CAP)
    if vs_pages:
        parts.append("<p>Comparisons that include a bottle from this brand.</p>")
        parts.append(_chips(ns, [(page["href"], _vs_label(ns, page, index["bottles"])) for page in vs_pages]))
    return _section(ns, "Popular comparisons", parts)


def _hub_block(ns, index, hub):
    parts = []
    brand = _brand_item(index, hub.get("brand_slug"))
    if brand:
        parts.append(_chips(ns, [brand]))
    missing = []
    already = set(_frag_slugs(_main(hub.get("text") or "")))
    for slug in hub.get("bottles") or []:
        if slug in already:
            continue
        bottle = index["bottles"].get(slug)
        if not bottle:
            continue
        missing.append((f"/fragrance/{slug}/", bottle.get("label") or slug))
    if missing:
        parts.append("<p>Bottle pages for the fragrances on this hub.</p>")
        parts.append(_chips(ns, missing))
    vs_pages = _related_vs(index["vs"], hub.get("stems") or [], cap=HUB_VS_CAP)
    if vs_pages:
        parts.append("<p>Comparisons that include a bottle from this hub.</p>")
        parts.append(_chips(ns, [(page["href"], _vs_label(ns, page, index["bottles"])) for page in vs_pages]))
    return _section(ns, "Brand hub and comparisons", parts)


def _vs_block(ns, index, vs_page):
    stems = vs_page.get("stems") or []
    brand_slugs = []
    seen = set()
    for slug in vs_page.get("bottles") or []:
        brand_slug = (index["bottles"].get(slug) or {}).get("brand_slug")
        if brand_slug and brand_slug not in seen and brand_slug in index["brands"]:
            seen.add(brand_slug)
            brand_slugs.append(brand_slug)
    parts = []
    brand_items = [_brand_item(index, slug) for slug in brand_slugs]
    brand_items = [item for item in brand_items if item]
    if brand_items:
        parts.append("<p>Brand hubs for the compared bottles.</p>")
        parts.append(_chips(ns, brand_items))
    hubs = _hubs_for_stems(index["hubs"], stems)
    if hubs:
        parts.append("<p>Deal hubs that include either bottle.</p>")
        parts.append(_chips(ns, [(hub["href"], hub["label"]) for hub in hubs]))
    related = _related_vs(index["vs"], stems, exclude=vs_page["slug"], cap=RELATED_VS_CAP)
    if related:
        parts.append("<p>Other comparisons that share one of these bottles.</p>")
        parts.append(_chips(ns, [(page["href"], _vs_label(ns, page, index["bottles"])) for page in related]))
    return _section(ns, "Explore more", parts)


def _insert(text, block):
    if not block or MARK in text or f"id='{BLOCK_ID}'" in text:
        return text
    if "</main>" not in text:
        return text
    return text.replace("</main>", block + "</main>", 1)


def _assert_block_links(ns, rel, text):
    if MARK not in text:
        return
    block = text.split(MARK, 1)[1]
    block = block.split("</section>", 1)[0]
    for href in _page_hrefs(block):
        path = href
        prefix = _prefix(ns)
        if prefix and path.startswith(prefix):
            path = path[len(prefix):] or "/"
        if path.startswith("http://") or path.startswith("https://"):
            raise SystemExit(f"{rel}: hub-spoke link is not an internal path ({href})")
        local = path.split("?")[0].split("#")[0]
        if not local.startswith("/"):
            raise SystemExit(f"{rel}: hub-spoke href is not a site path ({href})")
        target = _rel_for(local)
        if not _built(ns, target):
            raise SystemExit(f"{rel}: hub-spoke link {local} has no built page")


def apply(ns):
    """Write hub-and-spoke blocks onto the pages this build produced."""
    index = build_index(ns)
    written = 0
    for slug, bottle in index["bottles"].items():
        block = _fragrance_block(ns, index, slug)
        if not block:
            continue
        path = os.path.join(_out(ns), bottle["rel"])
        text = _read(path)
        new = _insert(text, block)
        if new != text:
            _write(path, new)
            written += 1
        _assert_block_links(ns, bottle["rel"], new)
    for slug, brand in index["brands"].items():
        block = _brand_block(ns, index, slug)
        if not block:
            continue
        path = os.path.join(_out(ns), brand["rel"])
        text = _read(path)
        new = _insert(text, block)
        if new != text:
            _write(path, new)
            written += 1
        _assert_block_links(ns, brand["rel"], new)
    for hub in index["hubs"]:
        # Refresh hub HTML after earlier splices.
        hub["text"] = _read(os.path.join(_out(ns), hub["rel"]))
        block = _hub_block(ns, index, hub)
        if not block:
            continue
        path = os.path.join(_out(ns), hub["rel"])
        text = hub["text"]
        new = _insert(text, block)
        if new != text:
            _write(path, new)
            written += 1
        _assert_block_links(ns, hub["rel"], new)
    for vs_page in index["vs"]:
        block = _vs_block(ns, index, vs_page)
        if not block:
            continue
        path = os.path.join(_out(ns), vs_page["rel"])
        text = _read(path)
        new = _insert(text, block)
        if new != text:
            _write(path, new)
            written += 1
        _assert_block_links(ns, vs_page["rel"], new)
    print(
        f"hub-spoke: {written} pages linked from "
        f"{len(index['bottles'])} bottles, {len(index['brands'])} brands, "
        f"{len(index['hubs'])} deal hubs, {len(index['vs'])} comparisons"
    )
    return index
