#!/usr/bin/env python3
"""Answer-style /cheapest/ pages for top bottles that have a current price.

Reads deals already loaded by the build, plus data/price-history.json. Does not
fetch a store or an affiliate tracking URL. A bottle with no current verified
price is skipped so a stale number is never published.
"""
from __future__ import annotations

import os
import re

# Requested top bottles. A name we do not carry, or a bottle with no current
# price, is left off. Flankers stay on their own pages.
BOTTLES = (
    {
        "slug": "le-male-elixir",
        "label": "Jean Paul Gaultier Le Male Elixir",
        "short": "Le Male Elixir",
        "frag": "jean-paul-gaultier-le-male-elixir-cologne",
        "brand": "jean paul gaultier",
        "name": "le male elixir",
        "exclude": (),
    },
    {
        "slug": "ultra-male",
        "label": "Jean Paul Gaultier Ultra Male",
        "short": "Ultra Male",
        "frag": "jean-paul-gaultier-ultra-male-cologne",
        "brand": "jean paul gaultier",
        "name": "ultra male",
        "exclude": (),
    },
    {
        "slug": "le-male",
        "label": "Jean Paul Gaultier Le Male",
        "short": "Le Male",
        "frag": "jean-paul-gaultier-le-male-cologne",
        "brand": "jean paul gaultier",
        "name": "le male",
        "exclude": ("elixir", "ultra male", "le parfum", "le beau"),
    },
    {
        "slug": "montblanc-legend",
        "label": "Montblanc Legend",
        "short": "Montblanc Legend",
        "frag": "montblanc-legend-cologne",
        "brand": "montblanc",
        "name": "legend",
        "exclude": ("legend blue", "legend red", "legend spirit", "chrome legend"),
    },
    {
        "slug": "acqua-di-gio",
        "label": "Giorgio Armani Acqua di Gio",
        "short": "Acqua di Gio",
        "frag": "giorgio-armani-acqua-di-gio-cologne",
        "brand": "giorgio armani",
        "name": "acqua di gio",
        "exclude": ("profondo", "profumo", "aqua di gio"),
    },
    {
        "slug": "versace-eros",
        "label": "Versace Eros",
        "short": "Versace Eros",
        "frag": "versace-eros-cologne",
        "brand": "versace",
        "name": "eros",
        "exclude": ("eros flame", "pour femme"),
    },
    {
        "slug": "versace-eros-flame",
        "label": "Versace Eros Flame",
        "short": "Versace Eros Flame",
        "frag": "versace-eros-flame-cologne",
        "brand": "versace",
        "name": "eros flame",
        "exclude": (),
    },
    {
        "slug": "armani-code",
        "label": "Giorgio Armani Code",
        "short": "Armani Code",
        "frag": "giorgio-armani-code-cologne",
        "brand": "giorgio armani",
        "name": "code",
        "exclude": ("absolu", "profumo"),
    },
    {
        "slug": "dior-sauvage",
        "label": "Dior Sauvage",
        "short": "Dior Sauvage",
        "frag": "dior-sauvage-eau-de-parfum",
        "brand": "dior",
        "name": "sauvage",
        "exclude": ("elixir", "eau sauvage"),
    },
    {
        "slug": "bleu-de-chanel",
        "label": "Bleu de Chanel",
        "short": "Bleu de Chanel",
        "frag": "chanel-bleu-de-chanel",
        "brand": "chanel",
        "name": "bleu de chanel",
        "exclude": (),
    },
    {
        "slug": "good-girl",
        "label": "Carolina Herrera Good Girl",
        "short": "Good Girl",
        "frag": "carolina-herrera-good-girl-perfume",
        "brand": "carolina herrera",
        "name": "good girl",
        "exclude": ("blush", "very good girl"),
    },
    {
        "slug": "light-blue",
        "label": "Dolce & Gabbana Light Blue",
        "short": "Light Blue",
        "frag": "dolce-gabbana-light-blue-perfume",
        "brand": "dolce gabbana",
        "name": "light blue",
        "exclude": (),
    },
    {
        "slug": "black-opium",
        "label": "Yves Saint Laurent Black Opium",
        "short": "Black Opium",
        "frag": "yves-saint-laurent-black-opium-perfume",
        "brand": "yves saint laurent",
        "name": "black opium",
        "exclude": (),
    },
    {
        "slug": "invictus",
        "label": "Paco Rabanne Invictus",
        "short": "Invictus",
        "frag": "paco-rabanne-invictus-cologne",
        "brand": "paco rabanne",
        "name": "invictus",
        "exclude": (),
    },
    {
        "slug": "cool-water",
        "label": "Davidoff Cool Water",
        "short": "Cool Water",
        "frag": "davidoff-cool-water-cologne",
        "brand": "davidoff",
        "name": "cool water",
        "exclude": ("cool water woman", "woman", "perfume"),
    },
)

BUILT = []  # filled by write(); used by audits and the hub


def _norm(text):
    blob = re.sub(r"[^a-z0-9]+", " ", (text or "").lower())
    blob = blob.replace("mont blanc", "montblanc")
    blob = blob.replace("gianni versace", "versace")
    return re.sub(r"\s+", " ", blob).strip()


def _matches(spec, row):
    if not isinstance(row, dict):
        return False
    brand = _norm(row.get("brand"))
    name = _norm(row.get("name"))
    blob = f"{brand} {name}".strip()
    want_brand = _norm(spec["brand"])
    if want_brand == "montblanc":
        if "montblanc" not in brand and "mont blanc" not in _norm(row.get("brand")):
            return False
    elif want_brand not in brand and brand not in want_brand:
        return False
    if spec["name"] not in name and spec["name"] not in blob:
        return False
    for bad in spec.get("exclude") or ():
        if bad in name or bad in blob:
            return False
    # "le male" must not catch Elixir, Ultra Male, or Le Parfum.
    if spec["slug"] == "le-male":
        if any(bit in name for bit in ("elixir", "ultra", "parfum", "beau")):
            return False
        if name not in ("le male", "le male cologne", "le male eau de toilette"):
            if not re.fullmatch(r"le male( cologne)?", name):
                return False
    if spec["slug"] == "dior-sauvage":
        if "elixir" in name or name.startswith("eau sauvage"):
            return False
        if "sauvage" not in name:
            return False
        # Eau de Parfum is the carried Sauvage. Skip a bare parfum flanker.
        if "eau de parfum" not in name and "edp" not in name and name not in ("sauvage", "sauvage cologne"):
            if "eau de toilette" not in name:
                return False
    if spec["slug"] == "acqua-di-gio" and ("profondo" in name or "aqua di gio" in name):
        return False
    if spec["slug"] == "versace-eros" and "flame" in name:
        return False
    if spec["slug"] == "montblanc-legend":
        if any(bit in name for bit in ("blue", "red", "spirit")):
            return False
        if "legend" not in name:
            return False
    if spec["slug"] == "cool-water" and ("woman" in name or "perfume" in name):
        return False
    if spec["slug"] == "good-girl" and ("blush" in name or "very good girl" in name):
        return False
    return True


def _page_priced(ns, rel):
    path = os.path.join(ns["OUT"], rel)
    if not os.path.isfile(path):
        return False
    text = open(path, encoding="utf-8").read()
    head = text.split("</head>", 1)[0]
    if 'content="noindex' in head:
        return False
    title = re.search(r"<title>(.*?)</title>", text, re.S)
    title_text = title.group(1) if title else ""
    if "Check Today's Price" in title_text or "Price Not Listed" in title_text:
        return False
    return bool(re.search(r"\$\d+\.\d{2}", title_text))


def _current_price(ns, value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
        return None
    return round(float(value), 2)


APPROVED_STORES = ("FragranceShop", "Perfumania", "FragranceNet", "eCosmetics", "HottPerfume")


def _stamp_current(ns, checked):
    """A current price needs a parseable check time that is still inside the 72-hour window."""
    if not checked or not callable(ns.get("checked_dt")) or ns["checked_dt"](checked) is None:
        return False
    return ns["price_is_current"](checked)


def current_offers(ns, row):
    """Current store prices for one size. Stale or unpriced rows stay off."""
    if not isinstance(row, dict) or row.get("in_stock") is False:
        return []
    found = []
    seen = set()

    def add(retailer, price, url, checked, size):
        amount = _current_price(ns, price)
        store = (retailer or "").strip()
        href = (url or "").strip()
        if amount is None or not store or not href:
            return
        if store not in APPROVED_STORES:
            return
        if store in seen:
            return
        if not _stamp_current(ns, checked):
            return
        seen.add(store)
        found.append({
            "retailer": store,
            "price": amount,
            "url": href,
            "checked": checked or "",
            "size": size or row.get("size") or "",
        })

    size = row.get("size") or ""
    if _stamp_current(ns, row.get("checked")):
        add(row.get("retailer"), row.get("price"), row.get("url"), row.get("checked"), size)
    comps = row.get("comps")
    if isinstance(comps, dict):
        comps = [comps]
    if not isinstance(comps, list):
        comps = []
    for comp in comps:
        if not isinstance(comp, dict):
            continue
        checked = comp.get("checked") or row.get("checked")
        add(comp.get("retailer"), comp.get("price"), comp.get("url"), checked, comp.get("size") or size)
    also = row.get("also") if isinstance(row.get("also"), dict) else None
    if also:
        checked = also.get("checked") or row.get("checked")
        add(also.get("retailer"), also.get("price"), also.get("url"), checked, also.get("size") or size)
    found.sort(key=lambda item: (item["price"], item["retailer"]))
    return found


def _rows_for(ns, spec):
    rows = []
    seen = set()
    pages = ns.get("FRAGRANCE_PAGES") or []
    by_slug = {}
    for rel, row in pages:
        slug = rel.split("/")[1] if rel.startswith("fragrance/") else ""
        if slug:
            by_slug[slug] = (rel, row)
    primary = by_slug.get(spec["frag"])
    if primary:
        rows.append(primary)
        seen.add(spec["frag"])
    for rel, row in pages:
        slug = rel.split("/")[1] if rel.startswith("fragrance/") else ""
        if not slug or slug in seen:
            continue
        if _matches(spec, row):
            rows.append((rel, row))
            seen.add(slug)
    # Keep the primary first so the answer prefers that bottle page's size on a tie.
    rows.sort(key=lambda item: (0 if item[0] == f"fragrance/{spec['frag']}/index.html" else 1, item[0]))
    return rows


def _history_low(ns, row):
    try:
        import price_history
    except Exception:
        return None, []
    pts = ns["bottle_history_points"](row) if callable(ns.get("bottle_history_points")) else []
    if len(pts) < getattr(price_history, "HISTORY_MIN_POINTS", 3):
        return None, pts
    return price_history.lowest_checked(pts), pts


def _verdict(current, low, pts):
    if current is None:
        return "Today's check does not have a current price to judge."
    if not low or not pts:
        return "We do not have enough 60-day history yet to say whether this is a good price."
    low_price = float(low["price"])
    if current <= low_price + 0.009:
        return (
            f"Yes. ${current:.2f} is at or below the 60-day low of ${low_price:.2f} "
            f"recorded on this site."
        )
    if current <= low_price * 1.05 + 0.009:
        return (
            f"Close. ${current:.2f} is within 5% of the 60-day low of ${low_price:.2f}."
        )
    gap = current - low_price
    return (
        f"Not the low. Today's ${current:.2f} is ${gap:.2f} above the 60-day low of "
        f"${low_price:.2f} at {low['merchant']}."
    )


def _sale_answer(label, pts, current):
    if not pts or len(pts) < 3:
        return (
            f"We re-check {label} daily. There are not enough recorded days yet to say how often it drops."
        )
    prices = [price for _day, price, _merchant in pts]
    low, high = min(prices), max(prices)
    if current is not None and current + 0.009 < low:
        return (
            f"Yes. Today's ${current:.2f} is under the ${low:.2f} low recorded in the last 60 days."
        )
    if high - low < 1:
        return (
            f"{label} has stayed near ${low:.2f} in the last 60 days of checks. "
            f"Today's price is ${current:.2f}."
        )
    return (
        f"Yes. In the last 60 days the checked price moved between ${low:.2f} and ${high:.2f}. "
        f"Today's lowest checked price is ${current:.2f}."
    )


def _auth_answer(offers):
    stores = []
    for offer in offers:
        name = offer["retailer"]
        if name not in stores:
            stores.append(name)
    bits = []
    if "FragranceShop" in stores:
        bits.append(
            "FragranceShop is a long-established US fragrance chain selling genuine designer brands. "
            "We exclude marketplace sellers and tester listings."
        )
    if "FragranceNet" in stores:
        bits.append(
            "FragranceNet is a long-established US fragrance retailer. "
            "The checked listing is the sealed retail bottle, not a tester or a marketplace seller."
        )
    if not bits:
        store = stores[0] if stores else "the listed store"
        bits.append(
            f"{store} is the retailer on this price check for the sealed bottle. "
            "Marketplace sellers, open-box bottles, and tester listings are left out."
        )
    return " ".join(bits)


def _auth_question(label, offers):
    stores = {offer["retailer"] for offer in offers}
    if "FragranceShop" in stores and "FragranceNet" in stores:
        return f"Is the FragranceNet or FragranceShop version of {label} real?"
    if "FragranceNet" in stores:
        return f"Is the FragranceNet version of {label} real?"
    if "FragranceShop" in stores:
        return f"Is the FragranceShop version of {label} real?"
    return f"Is the {label} on this page authentic?"


def _desc(ns, text):
    clip = ns.get("clip")
    if callable(clip):
        text = clip(text, 160)
    if len(text) < 70:
        text = (text + " Prices are the ones in this check.").strip()
    return text[:160]


def _byline(ns):
    return (
        f"<p class='byline'>Prices checked by <a href='{ns['PREFIX']}/about/'>"
        "Amin Peracha, former Macy's and Dillard's fragrance vendor</a></p>"
    )


def _collect(ns, spec):
    rows = _rows_for(ns, spec)
    primary_rel = f"fragrance/{spec['frag']}/index.html"
    if not _page_priced(ns, primary_rel):
        return None
    sizes = []
    all_offers = []
    primary_row = None
    for rel, row in rows:
        slug = rel.split("/")[1]
        if slug == spec["frag"]:
            primary_row = row
        offers = current_offers(ns, row)
        if not offers:
            continue
        # Size copies can be noindex; still list a current size price.
        sizes.append({"rel": rel, "slug": slug, "row": row, "offers": offers})
        all_offers.extend(offers)
    if not sizes or not all_offers or primary_row is None:
        return None
    if not current_offers(ns, primary_row) and not any(item["slug"] == spec["frag"] for item in sizes):
        return None
    winner = min(all_offers, key=lambda item: (item["price"], item["retailer"] != "HottPerfume", item["retailer"]))
    # Prefer the primary size when prices tie, so the answer matches the bottle page size.
    primary_offers = current_offers(ns, primary_row)
    if primary_offers:
        primary_low = min(primary_offers, key=lambda item: (item["price"], item["retailer"]))
        if abs(primary_low["price"] - winner["price"]) < 0.009:
            winner = primary_low
    low, pts = _history_low(ns, primary_row)
    return {
        "spec": spec,
        "primary_row": primary_row,
        "primary_rel": primary_rel,
        "sizes": sizes,
        "offers": all_offers,
        "winner": winner,
        "low": low,
        "pts": pts,
    }


def _answer_text(ns, info):
    spec = info["spec"]
    win = info["winner"]
    when = ns["checked_date"](win.get("checked")) if win.get("checked") else ns["checked_date"](info["primary_row"].get("checked"))
    size = ns["sz"](win.get("size") or info["primary_row"].get("size") or "")
    size_bit = f" for {size}" if size else ""
    return (
        f"{spec['label']} is cheapest at {win['retailer']} for ${win['price']:.2f}{size_bit}, "
        f"checked {when}."
    )


def _table_html(ns, info):
    rows = []
    e = ns["e"]
    ext_a = ns["ext_a"]
    sz = ns["sz"]
    checked_h = ns["checked_h"]
    for item in info["sizes"]:
        low = min(offer["price"] for offer in item["offers"])
        for offer in item["offers"]:
            badge = " <span class=badge>lowest</span>" if abs(offer["price"] - low) < 0.009 else ""
            rows.append(
                "<tr>"
                f"<td>{ext_a(offer['url'], e(offer['retailer']), placement='table', product=item['slug'])}{badge}</td>"
                f"<td>{e(sz(offer.get('size') or item['row'].get('size') or ''))}</td>"
                f"<td><b>${offer['price']:.2f}</b></td>"
                f"<td class=meta>{e(checked_h(offer.get('checked')))}</td>"
                "</tr>"
            )
    if not rows:
        return ""
    return (
        "<h2>Current prices by store and size</h2>"
        "<table><thead><tr><th>Store</th><th>Size</th><th>Price</th><th>Checked</th></tr></thead>"
        f"<tbody>{''.join(rows)}</tbody></table>"
        "<p class=meta>Only current checked prices are listed. A store we could not verify today is left off.</p>"
    )


def _history_html(ns, info):
    low = info["low"]
    if not low:
        return "<p>We do not have a 60-day low for this bottle yet.</p>"
    day = ns["_history_day"](low["date"]) if callable(ns.get("_history_day")) else low["date"]
    return (
        f"<p>60-day low: <b>${float(low['price']):.2f}</b> at {ns['e'](low['merchant'])} "
        f"on {ns['e'](day)}.</p>"
    )


def _faqs(ns, info):
    spec = info["spec"]
    win = info["winner"]
    label = spec["label"]
    answer = _answer_text(ns, info)
    current = win["price"]
    faqs = [
        (f"Where is {label} cheapest?", answer),
        (f"Does {label} go on sale?", _sale_answer(label, info["pts"], current)),
        (_auth_question(label, info["offers"]), _auth_answer(info["offers"])),
        ("Is this a good price?", _verdict(current, info["low"], info["pts"])),
    ]
    return faqs


def _offer_node(ns, offer, row):
    builder = ns.get("offer_node")
    if callable(builder):
        return builder(offer, row)
    return {
        "@type": "Offer",
        "price": f"{offer['price']:.2f}",
        "priceCurrency": "USD",
        "availability": "https://schema.org/InStock",
        "url": offer["url"],
        "seller": {"@type": "Organization", "name": offer["retailer"]},
    }


def _product_ld(ns, info):
    """Product JSON-LD for one cheapest page.

    The AggregateOffer is built from the same current store/size offers the
    visible table prints, so lowPrice, highPrice, and offerCount always match
    the prices on the page. No current verified price means no schema:
    _collect already skips those bottles, and an empty offer list returns
    None here as a second guard.
    """
    nodes = []
    for item in info["sizes"]:
        for offer in item["offers"]:
            nodes.append(_offer_node(ns, offer, item["row"]))
    if not nodes:
        return None
    prices = [float(node["price"]) for node in nodes]
    spec = info["spec"]
    product = {
        "@context": "https://schema.org",
        "@type": "Product",
        "name": spec["label"],
        "offers": {
            "@type": "AggregateOffer",
            "lowPrice": f"{min(prices):.2f}",
            "highPrice": f"{max(prices):.2f}",
            "offerCount": len(nodes),
            "priceCurrency": "USD",
            "offers": nodes,
        },
    }
    brand = (info["primary_row"].get("brand") or spec["brand"] or "").strip()
    canon = ns.get("canon")
    if callable(canon) and brand:
        try:
            brand = canon(brand)
        except Exception:
            pass
    if brand:
        product["brand"] = {"@type": "Brand", "name": brand}
    return product


def _write_bottle(ns, info):
    spec = info["spec"]
    e = ns["e"]
    PREFIX = ns["PREFIX"]
    win = info["winner"]
    answer = _answer_text(ns, info)
    fit = ns.get("fit")
    title_cands = [
        f"Cheapest Place to Buy {spec['label']} Right Now (Updated Daily)",
        f"Cheapest Place to Buy {spec['short']} Right Now (Updated Daily)",
        f"Cheapest {spec['short']} Right Now (Updated Daily)",
        f"Cheapest {spec['short']} (Updated Daily)",
    ]
    title = fit(title_cands) if callable(fit) else next((c for c in title_cands if len(c) <= 60), title_cands[-1])
    desc = _desc(
        ns,
        f"{answer} Compare current store prices and the 60-day low.",
    )
    faqs = _faqs(ns, info)
    frag_href = f"{PREFIX}/fragrance/{spec['frag']}/"
    winner_item = info["sizes"][0]
    for item in info["sizes"]:
        if any(
            offer["retailer"] == win["retailer"]
            and offer["price"] == win["price"]
            and (offer.get("size") or "") == (win.get("size") or "")
            for offer in item["offers"]
        ):
            winner_item = item
            break
    buy_row = dict(winner_item["row"])
    same_offer = (
        buy_row.get("retailer") == win["retailer"]
        and _current_price(ns, buy_row.get("price")) == win["price"]
    )
    buy_row["price"] = win["price"]
    buy_row["retailer"] = win["retailer"]
    buy_row["url"] = win["url"]
    buy_row["checked"] = win.get("checked") or buy_row.get("checked")
    buy_row["size"] = win.get("size") or buy_row.get("size")
    if not same_offer:
        buy_row.pop("was", None)
        buy_row.pop("pct_off", None)
        buy_row.pop("was_label", None)
    ns["use_sid"]("deal", winner_item["slug"])
    body = (
        f"<h1>{e(title)}</h1>"
        + _byline(ns)
        + f"<p class='cheapest-answer'><b>{e(answer)}</b></p>"
        + ns["deal_top_cta"](buy_row)
        + ns["price_alert_form"](buy_row, priced=True)
        + f"<p><a href='{frag_href}'>See the full {e(spec['short'])} price page</a></p>"
        + _table_html(ns, info)
        + "<h2>60-day low</h2>"
        + _history_html(ns, info)
        + "<h2>Is this a good price?</h2>"
        + f"<p>{e(_verdict(win['price'], info['low'], info['pts']))}</p>"
        + ns["faqhtml"](faqs)
        + f"<p><a href='{PREFIX}/cheapest/'>More cheapest-place pages</a></p>"
    )
    rel = f"cheapest/{spec['slug']}/index.html"
    lds = [ns["faqld"](faqs)]
    product = _product_ld(ns, info)
    if product:
        lds.insert(0, product)
    ns["page"](rel, title, desc, body, lds, price=win["price"])
    info["answer"] = answer
    info["title"] = title
    info["rel"] = rel
    print(f"cheapest: /cheapest/{spec['slug']}/ {win['retailer']} ${win['price']:.2f}")
    return info


def _write_hub(ns, built):
    e = ns["e"]
    PREFIX = ns["PREFIX"]
    items = []
    for info in built:
        spec = info["spec"]
        win = info["winner"]
        items.append(
            f"<li><a href='{PREFIX}/cheapest/{spec['slug']}/'>{e(spec['label'])}</a>"
            f" · ${win['price']:.2f} at {e(win['retailer'])}</li>"
        )
    title = "Cheapest Place to Buy Popular Fragrances"
    desc = _desc(
        ns,
        "Current cheapest store and price for top bottles, updated from the daily price check.",
    )
    body = (
        f"<h1>{e(title)}</h1>"
        + _byline(ns)
        + "<p>Each page answers where that bottle is cheapest right now, with the current store prices, "
        "the 60-day low, and a short price verdict.</p>"
        f"<ul>{''.join(items)}</ul>"
    )
    ns["page"]("cheapest/index.html", title, desc, body, feed=False)
    print(f"cheapest hub: {len(built)} bottles")


def _link_bottle_pages(ns, built):
    PREFIX = ns["PREFIX"]
    e = ns["e"]
    for info in built:
        spec = info["spec"]
        href = f"{PREFIX}/cheapest/{spec['slug']}/"
        label = f"Cheapest place to buy {spec['short']}"
        rels = {info["primary_rel"]}
        for item in info["sizes"]:
            rels.add(item["rel"])
        for rel in sorted(rels):
            path = os.path.join(ns["OUT"], rel)
            if not os.path.isfile(path):
                continue
            text = open(path, encoding="utf-8").read()
            if href in text:
                continue
            chip = f"<p class='chips'><a href='{href}'>{e(label)}</a></p>"
            marker = "<!--deal-top-cta-end-->"
            if marker in text:
                insert_at = text.find(marker) + len(marker)
                rest = text[insert_at:]
                if rest.startswith('<section class="box price-alert"'):
                    end = rest.find("</section>")
                    if end >= 0:
                        insert_at += end + len("</section>")
                text = text[:insert_at] + chip + text[insert_at:]
            elif "</h1>" in text:
                text = text.replace("</h1>", "</h1>" + chip, 1)
            else:
                continue
            open(path, "w", encoding="utf-8").write(text)


def write(ns):
    """Write /cheapest/ pages for requested bottles that have a current price."""
    import answer_pages

    saved = None
    ctx = ns.get("CTX")
    if isinstance(ctx, dict):
        saved = (ctx.get("type"), ctx.get("slug"))
    BUILT.clear()
    built = []
    skipped = []
    collected = []
    for spec in BOTTLES:
        info = _collect(ns, spec)
        if not info:
            skipped.append(spec["slug"])
            print(f"cheapest: skip {spec['slug']} (no current verified price)")
            continue
        collected.append(info)
    answer_pages.plan(ns, collected)
    # Requested upgrade order: Sauvage, Black Opium, then the other bottles, then Eros.
    order = []
    by_slug = {info["spec"]["slug"]: info for info in collected}
    for slug in ("dior-sauvage", "black-opium"):
        if slug in by_slug:
            order.append(by_slug.pop(slug))
    eros = by_slug.pop("versace-eros", None)
    order.extend(by_slug.values())
    if eros:
        order.append(eros)
    for info in order:
        slug = info["spec"]["slug"]
        written = answer_pages.write_upgraded(ns, info) if slug in answer_pages.UPGRADED else _write_bottle(ns, info)
        if not written:
            skipped.append(slug)
            continue
        built.append(written)
    if built:
        _write_hub(ns, built)
        _link_bottle_pages(ns, built)
    BUILT.extend(built)
    ns["CHEAPEST_PAGES"] = list(built)
    if saved is not None and callable(ns.get("use_sid")):
        ns["use_sid"](saved[0] or "site", saved[1] or "")
    print(f"cheapest pages: {len(built)} written, {len(skipped)} skipped")
    return built


def append_llms(ns):
    """Put the "Cheapest store answers" section in llms.txt, right under Top pages.

    build.py calls this after its Top pages splice, and Top pages sits
    immediately before Late December hubs, so the section is inserted before
    that marker. The list is the same built list the hub page uses: the
    /cheapest/ hub plus each answer page.
    """
    built = ns.get("CHEAPEST_PAGES") or BUILT
    path = os.path.join(ns["OUT"], "llms.txt")
    if not os.path.isfile(path) or not built:
        return
    BASE = ns["BASE"]
    PREFIX = ns["PREFIX"]
    lines = [
        "## Cheapest store answers",
        f"- Cheapest place hub: {BASE}{PREFIX}/cheapest/",
    ]
    for info in built:
        spec = info["spec"]
        label = info.get("llms") or info["title"]
        lines.append(f"- {label}: {BASE}{PREFIX}/cheapest/{spec['slug']}/")
    block = "\n".join(lines) + "\n\n"
    text = open(path, encoding="utf-8").read()
    if "## Cheapest store answers" in text:
        print("llms.txt cheapest store answers: already listed")
        return
    marker = "## Late December hubs\n"
    if marker in text:
        text = text.replace(marker, block + marker, 1)
    else:
        text = text.rstrip("\n") + "\n\n" + block
    open(path, "w", encoding="utf-8").write(text)
    print(f"llms.txt cheapest store answers: {len(built) + 1} urls")
