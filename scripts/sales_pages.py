#!/usr/bin/env python3
"""Best sellers, the Le Male family, gift sets, and today's largest price gaps.

Prices come from data/sales.json (read off public store pages) or from the
deal and gift rows the daily refresh already stored. Nothing here invents a
price, a rating, or a bottle the stores did not return.
"""
from __future__ import annotations

import json
import os
import re
import urllib.parse

import links
import social_links

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SALES_PATH = os.path.join(ROOT, "data", "sales.json")
PINS_PATH = os.path.join(ROOT, "data", "pin_posts.json")
MARK = "<!--sales-push-->"
FAMILY_HREF = "/jean-paul-gaultier-le-male-deals/"
BEST_HREF = "/best-sellers/"
SETS_HREF = "/fragrance-gift-sets/"
BANNED = re.compile(r"bright\s+crystal", re.I)


def _banned(row):
    blob = f"{row.get('brand') or ''} {row.get('name') or ''} {row.get('url') or ''}"
    if BANNED.search(blob):
        return True
    host = links.host_of(row.get("url") or "") or ""
    return any(bad in host for bad in ("amazon.", "ebay.", "walmart.", "perfumesamerica.", "nordstromrack.", "sephora."))


def _money(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return round(float(value), 2)


def _oz(size):
    match = re.search(r"([0-9]*\.?[0-9]+)", size or "")
    return float(match.group(1)) if match else None


def _path(url):
    return urllib.parse.urlparse((url or "").split("#")[0]).path.rstrip("/")


def _slug(text):
    return re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")


def _label(row):
    brand = (row.get("brand") or "").strip()
    name = (row.get("name") or "").strip()
    if brand == "Gianni Versace":
        brand = "Versace"
    if brand and name.lower().startswith(brand.lower()):
        return name
    last = brand.split()[-1] if brand else ""
    if last and name.lower().startswith(last.lower() + " "):
        return name if last.lower() == "versace" else f"{brand} {name[len(last):].lstrip()}"
    if brand and name:
        return f"{brand} {name}"
    return name or brand or "Fragrance"


def load_sales():
    if not os.path.isfile(SALES_PATH):
        return {}
    data = json.load(open(SALES_PATH, encoding="utf-8"))
    return data if isinstance(data, dict) else {}


def _deal_slug(ns, deal):
    return ns["frag_slug"](deal)


def _listed_hott(deals):
    """True when this chooser lists a HottPerfume price that meets the code minimum."""
    for deal in deals or []:
        if not isinstance(deal, dict) or (deal.get("retailer") or deal.get("store")) != "HottPerfume":
            continue
        try:
            price = float(deal.get("price"))
        except (TypeError, ValueError):
            continue
        if price + 1e-9 >= 50:
            return True
    return False


def _hott_deal_callout(ns, deals):
    """Centralized HottPerfume reader-code callout. Empty when the switch is off or no row is HottPerfume.

    Winner hubs print the store in the table and keep the Buy button on the
    lead bottle. When that lead is another store, the page still needs the
    reader code beside the table. The note comes from build._hott_note_html,
    which reads stores.HottPerfume.coupon.active through hott_coupon.load.
    """
    if not _listed_hott(deals):
        return ""
    render = ns.get("_hott_note_html")
    if not callable(render):
        return ""
    return render() or ""


def _deal_urls(deal):
    """Plain product URLs already stored on the deal, including a store that is not the buy button."""
    urls = []
    def add(node):
        if isinstance(node, dict) and node.get("url"):
            urls.append(node["url"])
        elif isinstance(node, list):
            for item in node:
                add(item)
    add({"url": deal.get("url")})
    add(deal.get("also"))
    add(deal.get("comps"))
    add(deal.get("fs"))
    add(deal.get("fn"))
    return urls


def match_deal(row, deals):
    """An existing deal for this exact store URL and size. A different size stays unmatched.

    The buy button may be another store. The original store URL still counts when it
    is on a comp, an also row, or the stored FragranceShop block.
    """
    url = (row.get("url") or "").split("#")[0]
    path = _path(url)
    query = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
    size_attr = (query.get("attribute_pa_size") or [""])[0]
    hits = []
    for deal in deals:
        for deal_url in _deal_urls(deal):
            deal_url = (deal_url or "").split("#")[0]
            if size_attr:
                if size_attr in deal_url and _path(deal_url) == path:
                    hits.append(deal)
                    break
                continue
            if deal_url.rstrip("/") == url.rstrip("/") or _path(deal_url) == path:
                hits.append(deal)
                break
    if size_attr:
        return hits[0] if hits else None
    want = _oz(row.get("size"))
    if want is not None and len(hits) > 1:
        sized = [d for d in hits if _oz(d.get("size")) is not None and abs(_oz(d.get("size")) - want) < 0.05]
        if len(sized) == 1:
            return sized[0]
        return None
    if len(hits) == 1:
        return hits[0]
    return None


def _published_fragrance(ns, slug):
    """A /fragrance/ page this build already wrote. Sales must not replace it."""
    if not slug:
        return False
    return os.path.isfile(os.path.join(ns["OUT"], "fragrance", slug, "index.html"))


def _page_for(ns, row, deals, taken):
    """Internal path for a bestseller. Existing deal pages win. A new size gets its own path.

    A URL kept after its price row left the check is already on disk. Link it.
    Do not open a second page and do not put a price back on it.
    """
    deal = match_deal(row, deals)
    if deal is not None:
        return f"/fragrance/{_deal_slug(ns, deal)}/", deal, False
    label = _label(row)
    base = _slug(label)
    if _published_fragrance(ns, base):
        return f"/fragrance/{base}/", None, False
    if base in taken:
        base = _slug(f"{label} {row.get('size') or ''}")
    if _published_fragrance(ns, base):
        return f"/fragrance/{base}/", None, False
    if not base or base in taken:
        return "", None, False
    return f"/fragrance/{base}/", None, True


def _price_bits(row):
    price = _money(row.get("price"))
    was = _money(row.get("was"))
    if price is None:
        return "Price not listed for a sealed spray on the store page.", None, None
    text = f"${price:.2f}"
    if was is not None and was > price:
        text += f" <span class='was'>${was:.2f}</span>"
    return text, price, was


def _buy(ns, row):
    url = row.get("url") or ""
    if not url or _banned(row):
        return ""
    store = row.get("store") or row.get("retailer") or "the store"
    product = ns["product_slug_for_url"](url) or _slug(_label(row))
    return ns["ext_a"](url, f"Buy at {ns['e'](store)}", cls="btn", placement="grid", product=product)


def _photo_src(ns, row):
    """Site path for this row's bottle.

    FragranceNet bestseller rows are stored without an image URL. When the row
    matches a deal we already photographed, use that file instead of the placeholder.
    """
    slug = _slug(f"{row.get('brand') or ''} {row.get('name') or ''}")
    src = ns["hosted_photo_slug"](slug, row.get("image") or "")
    if src:
        return src
    photo = row.get("_photo") if isinstance(row, dict) else ""
    if isinstance(photo, str) and photo.startswith("/media/products/") and photo.endswith(".jpg") and ".." not in photo:
        return photo
    return ""


def _img(ns, row):
    src = _photo_src(ns, row)
    if not src:
        src = ns["PLACEHOLDER_SRC"]
    alt = _label(row)
    # Same enrichment as build.py product_alt: size, type, and the word
    # bottle, from fields the row already stores. Nothing invented.
    size = (row.get("size") or "").strip() if isinstance(row, dict) else ""
    if size and size.lower() not in alt.lower():
        alt = f"{alt} {size}"
    typ = (row.get("type") or "").strip() if isinstance(row, dict) else ""
    if typ and typ.lower() not in alt.lower():
        alt = f"{alt} {typ}"
    if "bottle" not in alt.lower():
        alt = f"{alt} bottle"
    return f'<img loading="lazy" decoding="async" src="{ns["e"](src)}" alt="{ns["e"](alt)}" width="400" height="400">'


def _stock_bit(ns, row):
    """Real checked time, plus the unconfirmed label for a blocked/stale row."""
    bit = f"<p class='meta'>checked {ns['e'](ns['checked_h'](row.get('checked')))}"
    if row.get("in_stock") is not False and not ns["row_is_fresh"](row):
        bit += " · stock not confirmed in the latest check"
    return bit + "</p>"


def _offer_ld(row, ns=None):
    if ns is not None and ns["row_freshness"](row.get("checked")) == "hide":
        return None
    if ns is not None and row.get("in_stock") is not False and not ns["row_is_fresh"](row):
        return None
    price = _money(row.get("price"))
    if price is None or not row.get("url") or not row.get("store"):
        return None
    return {
        "@type": "Offer",
        "price": f"{price:.2f}",
        "priceCurrency": "USD",
        "availability": "https://schema.org/InStock" if row.get("in_stock") is not False else "https://schema.org/OutOfStock",
        "url": links.retailer_url(row["url"]) or row["url"],
        "seller": {"@type": "Organization", "name": row["store"]},
        "priceValidUntil": None,
    }


def _list_ld(name, rows, ns=None):
    items = []
    for i, row in enumerate(rows, 1):
        offer = _offer_ld(row, ns)
        if not offer:
            continue
        offer["priceValidUntil"] = row.get("_until") or ""
        product = {"@type": "Product", "name": f"{_label(row)} {row.get('size') or ''}".strip()}
        if row.get("brand"):
            product["brand"] = {"@type": "Brand", "name": row["brand"]}
        if ns:
            local = _photo_src(ns, row)
            if local:
                product["image"] = ns["BASE"] + ns["PREFIX"] + local
        product["offers"] = {
            "@type": "AggregateOffer",
            "lowPrice": offer["price"],
            "highPrice": offer["price"],
            "offerCount": 1,
            "priceCurrency": "USD",
            "offers": [offer],
        }
        items.append({"@type": "ListItem", "position": len(items) + 1, "item": product})
    if not items:
        return None
    return {"@context": "https://schema.org", "@type": "ItemList", "name": name, "itemListElement": items}


def _savings(row):
    price, was = _money(row.get("price")), _money(row.get("was"))
    if price is None or was is None or was <= price:
        return None
    return round(was - price, 2)


def gift_rows(ns, sales):
    rows = []
    seen = set()
    def add(row):
        if not isinstance(row, dict) or _banned(row):
            return
        store = row.get("store") or row.get("retailer") or ""
        if store not in ("FragranceShop", "FragranceNet"):
            return
        name_blob = f"{row.get('name') or ''} {row.get('type') or ''} {row.get('kind') or ''}"
        blob = f"{name_blob} {row.get('url') or ''}"
        if row.get("kind") != "set" and not re.search(r"gift\s*set|piece set|coffret|\bset\b", name_blob, re.I):
            return
        if re.search(r"tester|unboxed|\bmini\b|0\.17", blob, re.I):
            return
        key = _path(row.get("url"))
        if not key or key in seen:
            return
        seen.add(key)
        item = dict(row)
        item["store"] = store
        save = _savings(item)
        if save is not None:
            item["savings"] = save
        rows.append(item)
    for row in sales.get("gift_sets") or []:
        add(row)
    for row in ns["D"].get("gifts") or []:
        add(row)
    rows.sort(key=lambda r: (-(r.get("savings") if r.get("savings") is not None else -1), _money(r.get("price")) if _money(r.get("price")) is not None else 10**9, _label(r)))
    return rows


# Official Jean Paul Gaultier product pages. The note line is that page's ingredient
# heading, and the concentration is the one printed on the same page. A variant with
# no priced SKU is left out of the table.
_LE_MALE_LINES = (
    {
        "label": "Le Male",
        "test": lambda n: "le male" in n and "le parfum" not in n and "elixir" not in n and "ultra" not in n and "le beau" not in n,
        "concentration": "Eau de Toilette",
        "notes": "Mint, lavender, and vanilla.",
        "source": "https://www.jeanpaulgaultier.com/us/en_US/p/range-le-male/le-male-eau-de-toilette-000000000065241565",
    },
    {
        "label": "Le Male Le Parfum",
        "test": lambda n: "le male le parfum" in n,
        "concentration": "Eau de Parfum Intense",
        "notes": "Cardamom, lavender and iris, and vanilla.",
        "source": "https://www.jeanpaulgaultier.com/us/en_US/p/range-le-male/le-male-le-parfum-eau-de-parfum-intense-000000000065156533",
    },
    {
        "label": "Le Male Elixir",
        "test": lambda n: "le male" in n and "elixir" in n,
        "concentration": "Parfum",
        "notes": "Lavender, tonka bean, and benzoin.",
        "source": "https://www.jeanpaulgaultier.com/us/en_US/p/range-le-male-elixir/le-male-elixir-parfum-000000000065241566",
    },
    {
        "label": "Ultra Male",
        "test": lambda n: "ultra male" in n,
        "concentration": "Eau de Toilette Intense",
        "notes": "Black lavender, pear, and woody vanilla.",
        "source": "https://www.jeanpaulgaultier.com/us/en_US/p/range-le-male/ultra-male-eau-de-toilette-intense-000000000065119981",
    },
    {
        "label": "Le Beau",
        "test": lambda n: "le beau" in n and "paradise" not in n and "parfum" not in n,
        "concentration": "Eau de Toilette",
        "notes": "Bergamot, coconut wood, and tonka bean.",
        "source": "https://www.jeanpaulgaultier.com/us/en_US/p/range-le-beau/le-beau-eau-de-toilette-000000000065241559",
    },
)
_FAMILY_SPEC = {}


def _family_deals(ns):
    """Priced Le Male, Le Parfum, Elixir, Ultra Male, and Le Beau rows. A missing SKU is skipped."""
    deals = ns["deals"]
    picked = []
    used = set()
    _FAMILY_SPEC.clear()
    for spec in _LE_MALE_LINES:
        hits = []
        for deal in deals:
            if deal.get("id") in used:
                continue
            price = deal.get("price")
            if isinstance(price, bool) or not isinstance(price, (int, float)):
                continue
            if deal.get("in_stock") is False or not deal.get("url"):
                continue
            name = f"{deal.get('brand') or ''} {deal.get('name') or ''}".lower()
            if "jean paul" not in name and "gaultier" not in name and "le male" not in name and "le beau" not in name and "ultra male" not in name:
                continue
            if spec["test"](name):
                hits.append(deal)
        if not hits:
            continue
        hits.sort(key=lambda d: (d.get("retailer") != "FragranceShop", d.get("price") or 0))
        chosen = hits[0]
        used.add(chosen.get("id"))
        _FAMILY_SPEC[chosen.get("id")] = spec
        picked.append(chosen)
    return picked


def _row_html(ns, row, href):
    if ns["row_freshness"](row.get("checked")) == "hide":
        return ""
    price_html, _price, _was = _price_bits(row)
    size = row.get("size") or ""
    size_bit = f" · {ns['e'](size)}" if size else ""
    link = f"<a href='{ns['PREFIX']}{href}'>{ns['e'](_label(row))}</a>" if href else ns["e"](_label(row))
    save = _savings(row)
    save_bit = f" <span class='meta'>save ${save:.2f}</span>" if save is not None else ""
    key = ns["sort_key"](row) if callable(ns.get("sort_key")) else ""
    unit = ns["unit_price_html"](row) if callable(ns.get("unit_price_html")) else ""
    pills = ""
    byid = ns.get("BYID") if isinstance(ns.get("BYID"), dict) else {}
    deal = byid.get(row.get("_deal_id")) if row.get("_deal_id") else None
    if isinstance(deal, dict) and callable(ns.get("mix_deal")) and ns["mix_deal"](deal):
        pills = ns["mix_pills"](deal)
    price = _money(row.get("price"))
    store = row.get("store") or row.get("retailer") or ""
    if "data-retailer=" not in key:
        price_bit = f' data-price="{price:.2f}"' if price is not None else ""
        store_bit = f' data-retailer="{ns["e"](store)}"' if store else ""
        key = f"<span class='sort-key' hidden{price_bit}{store_bit}></span>" + key
    elif store and "data-retailer=" not in key:
        key = key.replace("hidden ", f'hidden data-retailer="{ns["e"](store)}" ', 1)
    ship = ns["ship_note"](dict(row, retailer=store)) if callable(ns.get("ship_note")) else ""
    return (
        "<article class='card'>"
        + key
        + pills
        + _img(ns, row)
        + f"<div class='nm'>{link}{size_bit}</div>"
        + f"<div class='price'>{price_html}</div>{save_bit}"
        + unit
        + f"<div class='meta'>at {ns['e'](store)} · checked {ns['e'](ns['checked_h'](row.get('checked')))}</div>"
        + (ns["unknown_note_html"](row) or ns["freshness_note_html"](row.get("checked")))
        + ship
        + _buy(ns, row)
        + "</article>"
    )


def _new_deal_page(ns, row, href, taken):
    """A deal page for a bestseller that is not already in deals.json."""
    label = _label(row)
    price = _money(row.get("price"))
    was = _money(row.get("was"))
    size = row.get("size") or ""
    store = row.get("store") or ""
    when = ns["checked_h"](row.get("checked"))
    slug = href.strip("/").split("/")[-1]
    ns["use_sid"]("deal", slug)
    share = {"image_alt": label}
    photo = ns["existing_product_jpg"](slug)
    if photo:
        share["image"] = photo
    if price is not None and ns["row_is_fresh"](row):
        share["price"] = price
    if price is not None and not ns["price_is_current"](row.get("checked")):
        day = ns["checked_date"](row.get("checked"))
        title = ns["fit"]([f"Check Today's Price: {label}", f"{label}: Check Today's Price", label])
        desc = ns["fit"]([
            f"{label} was last checked {day}. That price is not listed. Open the store page for today's price.",
            f"{label} last checked {day}. Check the store page for today's price.",
        ], 160)
        faqs = [(
            f"Why is there no price for {label}?",
            f"The last check was {day}, more than 72 hours ago. This page does not keep that price. The store page has today's price.",
        )]
        body = (
            f"<h1>{ns['e'](label)} {ns['e'](size)}</h1>"
            f"<p class='meta fresh-note'>last checked {ns['e'](day)}</p>"
            "<p>This checked price is more than 72 hours old, so it is not listed here.</p>"
            + ns["check_today_link"](row.get("url"))
            + ns["faqhtml"](faqs)
            + f"<p><a href='{ns['PREFIX']}{BEST_HREF}'>All best sellers</a></p>"
        )
        rel = href.strip("/") + "/index.html"
        ns["page"](rel, title, desc, body, [ns["faqld"](faqs)], feed=False, **share)
        _attach_gift_guides(ns, rel, row)
        taken.add(slug)
        return
    if price is None:
        title = ns["fit"]([f"{label}: Price Not Listed", f"{label} Best Seller", label])
        desc = ns["fit"]([
            f"{label} is on the {store} bestseller list. The store page did not list a price for a sealed spray. Checked {when}.",
            f"{label} is a {store} bestseller. The store page did not list a price for a sealed spray. Checked {when}.",
        ], 160)
        body = (
            f"<h1>{ns['e'](label)}</h1>"
            f"<p class='sub'>The store page did not list a price for a sealed spray. Checked {ns['e'](when)}.</p>"
            f"<p>{ns['e'](label)} is on the public {ns['e'](store)} bestseller list. "
            "We did not find a sealed-spray price on that product page, so this page does not show one.</p>"
            + _buy(ns, row)
            + f"<p><a href='{ns['PREFIX']}{BEST_HREF}'>All best sellers</a></p>"
        )
        ns["page"](href.strip("/") + "/index.html", title, desc, body, index=True, feed=False, **share)
        taken.add(slug)
        return
    was_bit = f" The page also listed ${was:.2f}." if was is not None and was > price else ""
    title = ns["fit"]([
        f"{label} {size}: ${price:.2f}".strip(),
        f"{label}: ${price:.2f}",
        label,
    ])
    desc = ns["fit"]([
        f"{label} {size} is ${price:.2f} at {store}.{was_bit} Price read from the store page. Checked {when}.",
        f"{label} is ${price:.2f} at {store}. Price read from the public store page. Checked {when}.",
    ], 160)
    faqs = [(
        f"Where did the {label} price come from?",
        f"We read ${price:.2f}" + (f" for {size}" if size else "") + f" on the {store} product page. Checked {when}. This page does not add a rating.",
    )]
    row = dict(row)
    row["_until"] = ns["PRICE_UNTIL"]
    ld = _list_ld(label, [row], ns)
    body = (
        f"<h1>{ns['e'](label)} {ns['e'](size)}</h1>"
        f"<p class='sub'>Price read from {ns['e'](store)} · checked {ns['e'](when)}.</p>"
        + ns["unknown_note_html"](row)
        + f"<p><b class='price'>${price:.2f}</b>"
        + (f" <span class='was'>${was:.2f}</span>" if was is not None and was > price else "")
        + f" at {ns['e'](store)}</p>"
        + (ns["price_unit_note"](row) if callable(ns.get("price_unit_note")) else "")
        + _buy(ns, row)
        + f"<div class='box'>{_img(ns, row)}<p>This bottle is on the public {ns['e'](store)} bestseller list. "
        "The price above is the sealed size we read on that product page. We did not invent a rating.</p></div>"
        + ns["faqhtml"](faqs)
        + f"<p><a href='{ns['PREFIX']}{BEST_HREF}'>All best sellers</a></p>"
    )
    rel = href.strip("/") + "/index.html"
    ns["page"](rel, title, desc, body, [ld, ns["faqld"](faqs)] if ld else [ns["faqld"](faqs)], feed=True, **share)
    _attach_gift_guides(ns, rel, row)
    taken.add(slug)


def _attach_gift_guides(ns, rel, row):
    """The fragrance sitemap audit requires two or three gift-guide links on every /fragrance/ page."""
    by_slug = dict(ns["GIFT_SUBPAGES"])
    picks_by = {slug: picks for slug, _title, picks in ns["GIFT_PAGE_PICKS"]}
    dealish = {
        "id": rel,
        "brand": row.get("brand") or _label(row),
        "name": row.get("name") or _label(row),
        "gender": row.get("gender") or "unisex",
        "price": row.get("price"),
        "size": row.get("size") or "",
    }
    pairs = ns["fragrance_fallback_pairs"](dealish, by_slug, picks_by)
    if len(pairs) < 2:
        pairs = [(slug, by_slug[slug]) for slug in ("for-him", "for-her", "under-50") if slug in by_slug and picks_by.get(slug)]
    if len(pairs) > 3:
        pairs = pairs[:3]
    if len(pairs) < 2:
        raise SystemExit(f"{rel}: could not find two gift guides")
    section = ns["fragrance_gift_section"](ns["FRAGRANCE_GIFT_HEADING"], pairs)
    path = os.path.join(ns["OUT"], rel)
    text = open(path, encoding="utf-8").read()
    if text.count("</main>") != 1:
        raise SystemExit(f"{rel}: expected one main for the gift guides")
    open(path, "w", encoding="utf-8").write(text.replace("</main>", section + "</main>", 1))
    ns["FRAGRANCE_GIFT_LINKS"].append((rel, list(pairs), "fallback"))


def _section(ns, heading, rows, href, more):
    if not rows:
        return ""
    cards = []
    for row, path in rows:
        cards.append(_row_html(ns, row, path))
    more_html = f"<p><a href='{ns['PREFIX']}{href}'>{ns['e'](more)}</a></p>" if href else ""
    return f"<section class='box'><h2 style='margin-top:0'>{ns['e'](heading)}</h2><div class='grid'>{''.join(cards)}</div>{more_html}</section>"


def _price_drops(ns):
    rows = []
    for deal in ns["deals"]:
        price, was = _money(deal.get("price")), _money(deal.get("was"))
        if price is None or was is None or was <= price:
            continue
        rows.append(deal)
    rows.sort(key=lambda d: (-(d["was"] - d["price"]), d["price"], d.get("id") or ""))
    shown = rows[:6]
    if not shown:
        return ""
    bits = []
    for deal in shown:
        gap = deal["was"] - deal["price"]
        href = f"/fragrance/{_deal_slug(ns, deal)}/"
        thumb = ns["bottle_thumb"](deal, False)
        bits.append(
            f"{ns['_price_card_open']('fold-deal', thumb)}"
            f"<p class='lead-name'><a href='{ns['PREFIX']}{href}'><b>{ns['e'](ns['fullname'](deal))}</b></a>"
            f" · {ns['e'](ns['sz'](deal.get('size') or ''))}</p>"
            f"<p class='lead-price'><span class='price'>${deal['price']:.2f}</span> "
            f"<span class='was'>${deal['was']:.2f}</span> "
            f"<span class='meta'>${gap:.2f} below the compare-at price at {ns['e'](deal['retailer'])}</span></p>"
            "</div>"
        )
    return (
        "<section class='box' id='price-drops'><h2 style='margin-top:0'>Biggest price drops today</h2>"
        "<p>The largest gap between today's checked price and the compare-at price stored by the daily refresh.</p>"
        + "".join(bits) + "</section>"
    )


def _splice(ns, rel, href, label):
    path = os.path.join(ns["OUT"], rel)
    if not os.path.isfile(path):
        return
    text = open(path, encoding="utf-8").read()
    needle = f"href='{ns['PREFIX']}{href}'"
    if needle in text or f'href="{ns["PREFIX"]}{href}"' in text:
        return
    anchor = f"<a href='{ns['PREFIX']}{href}'>{ns['e'](label)}</a>"
    match = re.search(r"<p class='sub'>.*?</p>", text, re.S)
    if match:
        text = text[:match.end()] + f"<p class='chips'>{anchor}</p>" + text[match.end():]
    else:
        chips = re.search(r"<p class='chips'>", text)
        lead = text.find("lead-offer")
        if chips and (lead < 0 or chips.start() < lead):
            end = text.find("</p>", chips.end())
            if end < 0:
                return
            text = text[:end] + anchor + text[end:]
        else:
            h1 = re.search(r"</h1>", text)
            if not h1:
                return
            text = text[:h1.end()] + f"<p class='chips'>{anchor}</p>" + text[h1.end():]
    open(path, "w", encoding="utf-8").write(text)


def _write_best(ns, groups, linked):
    ns["use_sid"]("best", "sellers")
    when = ns["upd_h"]
    priced = [row for row, _href, _new in linked if _money(row.get("price")) is not None]
    lo = min(priced, key=lambda r: r["price"]) if priced else None
    shoppers = ns["shopper_picks"]()
    floor = min(shoppers, key=lambda r: (r["price"], r.get("id") or "")) if shoppers else None
    lo_bit = f"${floor['price']:.2f}" if floor else (f"${lo['price']:.2f}" if lo else "")
    when_short = f"{ns['upd']:%b %-d, %Y}"
    names = ", ".join(ns["_pick_label"](d) for d in shoppers)
    holiday = bool(ns.get("holiday_gift_on") and ns["holiday_gift_on"]())
    post_xmas = bool(ns.get("post_christmas_on") and ns["post_christmas_on"]())
    cm = " 2026 and Cyber Monday" if ns["cm_hook_on"]() else " 2026"
    title_cands = []
    if lo_bit and ns["cm_title_on"]():
        title_cands.append(f"Buy Best Sellers Cyber Monday 2026: From {lo_bit}")
    if lo_bit and ns["bf_week_on"]():
        title_cands.append(f"Buy Best Sellers Black Friday 2026: From {lo_bit}")
    elif lo_bit and post_xmas:
        title_cands.append(f"Best-Selling Fragrance Deals: From {lo_bit}")
    elif lo_bit and holiday:
        title_cands.append(f"Buy Christmas Best Sellers December 2026: From {lo_bit}")
        title_cands.append(f"Buy Best Sellers December 2026: From {lo_bit}")
    if lo_bit:
        title_cands.append(f"Buy Best Sellers: From {lo_bit}")
    title_cands.append("Best Sellers")
    title = ns["fit"](title_cands)
    if holiday:
        desc_cands = [
            f"Buy Christmas best sellers for December 2026 from {lo_bit}. Prices checked {when_short}.",
            f"Buy December 2026 best sellers from {lo_bit}. Proven picks: {names}. Prices checked {when_short}.",
            f"Buy best sellers for December 2026 from {lo_bit}. Prices checked {when_short}.",
            f"Shop the FragranceShop and FragranceNet lists from {lo_bit}. Prices checked {when_short}.",
        ]
    else:
        desc_cands = [
            f"Buy best sellers for Black Friday{cm} from {lo_bit}. Prices checked {when_short}.",
            f"Buy best sellers for Black Friday{cm} from {lo_bit}. Proven picks: {names}. Prices checked {when_short}.",
            f"Buy best sellers for Black Friday 2026 from {lo_bit}. Prices checked {when_short}.",
            f"Shop the FragranceShop and FragranceNet lists from {lo_bit}. Prices checked {when_short}.",
        ]
    desc = ns["fit"](desc_cands, 160)
    if holiday:
        sale_links = (
            f"<a href='{ns['PREFIX']}/gifts/'>Christmas fragrance gifts</a> · "
            f"<a href='{ns['PREFIX']}/black-friday-fragrance-deals/'>Black Friday fragrance deals</a> · "
            f"<a href='{ns['PREFIX']}/cyber-monday-fragrance-deals/'>Cyber Monday fragrance deals</a>"
        )
        h1 = "Best-selling fragrance deals" if post_xmas else "Christmas best sellers for December 2026"
    elif ns["cm_title_on"]():
        sale_links = (
            f"<a href='{ns['PREFIX']}/cyber-monday-fragrance-deals/'>Cyber Monday fragrance deals</a> · "
            f"<a href='{ns['PREFIX']}/black-friday-fragrance-deals/'>Black Friday fragrance deals</a>"
        )
        h1 = "Best sellers"
    else:
        sale_links = f"<a href='{ns['PREFIX']}/black-friday-fragrance-deals/'>Black Friday fragrance deals</a>"
        h1 = "Best sellers"
    lead_skip = []
    if shoppers:
        lead_row = max(shoppers, key=lambda row: (ns["_deal_orders"](row), -(row.get("price") or 0), row.get("id") or ""))
        if lead_row.get("id"):
            lead_skip = [lead_row.get("id")]
    parts = [
        f"<h1>{h1}</h1>",
        f"<p class='sub'>Prices checked {ns['e'](when_short)}. {sale_links}.</p>",
        ns["commission_fold_html"](ns["deals"], lead_skip),
        ns["shopper_lead"](),
        ns["proven_picks_html"](),
        "<p>Ranked the way FragranceShop and FragranceNet list them. A bottle with no sealed-spray price is listed without one. This page does not add ratings.</p>",
    ]
    parts.append(ns["fs_fold_html"](ns["deals"], (
        {"brand":"margiela","name_is":"replica jazz club","size":"3.4"},
        "le male elixir",
        "le male le parfum",
        {"sku":"FS1191490"},
        {"sku":"FS42082"},
    )))
    parts.append(ns["reader_favorites_html"]())
    if callable(ns.get("sort_bar")):
        parts.append(ns["sort_bar"]())
    filter_rows = []
    for _store, rows in groups:
        for row, _href, _new in rows:
            filter_rows.append({"retailer": row.get("store") or row.get("retailer"), "price": row.get("price")})
    if callable(ns.get("hub_filters_html")):
        parts.append(ns["hub_filters_html"](filter_rows))
    ld_rows = []
    for store, rows in groups:
        cards = []
        for row, href, _new in rows:
            html_card = _row_html(ns, row, href)
            if not html_card:
                continue
            cards.append(html_card)
            if _money(row.get("price")) is not None and ns["price_is_current"](row.get("checked")):
                item = dict(row)
                item["_until"] = ns["PRICE_UNTIL"]
                ld_rows.append(item)
        if not cards:
            continue
        parts.append(f"<h2>{ns['e'](store)}</h2><div class='grid' data-sort-grid data-filter-grid>{''.join(cards)}</div>")
    parts.append(f"<p><a href='{ns['PREFIX']}{FAMILY_HREF}'>Jean Paul Gaultier Le Male deals</a> · <a href='{ns['PREFIX']}{SETS_HREF}'>Fragrance gift sets</a></p>")
    ns["use_sid"]("best", "sellers")
    ld = _list_ld("Best sellers", ld_rows, ns)
    picks = ns["shopper_picks"]()
    lead = max(picks, key=lambda row: (ns["_deal_orders"](row), -(row.get("price") or 0), row.get("id") or "")) if picks else None
    extra = ns["share_kwargs"](lead) if lead else {}
    ns["page"]("best-sellers/index.html", title, desc, "".join(parts), [ld] if ld else None, feed=False,
               image=extra.get("image"), image_alt=extra.get("image_alt"), price=extra.get("price"))
    print(f"best sellers: {sum(len(rows) for _s, rows in groups)} bottles, title {len(title)} chars")


def _live_href(ns, href):
    rel = href.strip("/") + "/index.html"
    if os.path.isfile(os.path.join(ns["OUT"], rel)):
        return href
    return ""


def _write_family(ns, family, sets):
    """Chooser for the Le Male line. Only SKUs in this price check get a row."""
    ns["use_sid"]("best", "le-male")
    when = ns["upd_h"]
    if not family:
        title = "Le Male Deals"
        desc = "Le Male, Le Parfum, Elixir, Ultra Male, and Le Beau are not in today's price check, so this page does not list a price."
        body = (
            "<h1>Jean Paul Gaultier Le Male deals</h1>"
            f"<p class='sub'>Prices checked {ns['e'](when)}.</p>"
            "<p>None of Le Male, Le Male Le Parfum, Le Male Elixir, Ultra Male, or Le Beau has a checked price today. "
            "This page does not keep an old price. The row comes back on the next refresh that prices the bottle.</p>"
            f"<p><a href='{ns['PREFIX']}/men/'>Men's cologne deals</a> · "
            f"<a href='{ns['PREFIX']}/brands/jean-paul-gaultier/'>Jean Paul Gaultier deals</a></p>"
        )
        ns["page"]("jean-paul-gaultier-le-male-deals/index.html", title, desc, body, index=False, feed=False, image=ns["DEFAULT_SHARE"])
        print("le male family: no priced SKU, page is noindex")
        return
    orders = ns.get("_deal_orders")
    def _rank(deal):
        count = orders(deal) if callable(orders) else 0
        return (count, -deal["price"])
    lead = max([d for d in family if ns["row_is_fresh"](d)] or family, key=_rank)
    lo = min(ns["confirmed_rows"](family), key=lambda d: (d["price"], d.get("id") or ""))
    floor = f"${lo['price']:.2f}"
    # Evergreen page: its Christmas titles follow the shorter Le Male
    # window (ends Dec 21, 2026) when the build provides it, not the
    # site-wide gift window. See le_male_christmas_titles_on in build.py.
    _lm_gate = ns.get("le_male_christmas_titles_on") or ns.get("holiday_gift_on")
    holiday = bool(_lm_gate and _lm_gate())
    title_cands = []
    if ns["cm_title_on"]():
        title_cands.append(f"Buy Le Male Deals Cyber Monday: From {floor}")
    if holiday:
        title_cands.append(f"Buy Le Male Christmas Gifts December 2026: From {floor}")
        title_cands.append(f"Buy Le Male Deals December 2026: From {floor}")
    title_cands += [
        f"Buy Le Male Deals: From {floor}",
        f"Le Male Deals: From {floor}",
        "Le Male Deals",
    ]
    title = ns["fit"](title_cands)
    labels = ", ".join(_FAMILY_SPEC[d.get("id")]["label"] for d in family if d.get("id") in _FAMILY_SPEC)
    if holiday:
        desc = ns["fit"]([
            f"Buy Le Male Christmas gifts for December 2026 from {floor}. {labels}. Notes are quoted from Jean Paul Gaultier. Checked {when}.",
            f"Compare Le Male Christmas gifts from {floor}. Checked {when}.",
            f"Le Male deals from {floor} for the bottles in this price check. Checked {when}.",
        ], 160)
    else:
        desc = ns["fit"]([
            f"Compare priced Jean Paul Gaultier Le Male bottles from {floor}. {labels}. Notes are quoted from Jean Paul Gaultier. Checked {when}.",
            f"Le Male deals from {floor} for the bottles in this price check. Checked {when}.",
        ], 160)
    thumb = ns["bottle_thumb"](lead, True)
    lead_price = f"${lead['price']:.2f}"
    rows_html = []
    for deal in family:
        spec = _FAMILY_SPEC.get(deal.get("id"))
        if not spec:
            continue
        href = f"/fragrance/{_deal_slug(ns, deal)}/"
        cite = f"<a href='{ns['e'](spec['source'])}' rel='noopener'>Jean Paul Gaultier</a>"
        rows_html.append(
            f"<tr data-price='{deal['price']:.2f}' data-retailer='{ns['e'](deal.get('retailer') or '')}'>"
            f"<td><a href='{ns['PREFIX']}{href}'>{ns['e'](spec['label'])}</a></td>"
            f"<td>{ns['e'](spec['concentration'])}</td>"
            f"<td>{ns['e'](ns['sz'](deal.get('size') or ''))}</td>"
            f"<td><b class='price'>${deal['price']:.2f}</b> <span class='meta'>at {ns['e'](deal['retailer'])}</span>{_stock_bit(ns, deal)}</td>"
            f"<td>{ns['e'](spec['notes'])} {cite}</td>"
            "</tr>"
        )
    present = {_FAMILY_SPEC[d.get("id")]["label"] for d in family if d.get("id") in _FAMILY_SPEC}
    missing = [spec["label"] for spec in _LE_MALE_LINES if spec["label"] not in present]
    missing_bit = ""
    if missing:
        verb = "is" if len(missing) == 1 else "are"
        pron = "it" if len(missing) == 1 else "them"
        missing_bit = f"<p>{ns['e'](', '.join(missing))} {verb} not in this price check, so the table does not price {pron}.</p>"
    compare = []
    for href, label in (
        ("/vs/le-male-le-parfum-vs-elixir/", "Le Male Le Parfum vs Elixir"),
        ("/vs/le-beau-vs-versace-eros/", "Le Beau vs Versace Eros"),
        ("/vs/le-beau-vs-le-male-elixir/", "Le Beau vs Le Male Elixir"),
        ("/vs/le-beau-vs-le-male-le-parfum/", "Le Beau vs Le Male Le Parfum"),
        ("/best/le-male-le-parfum-deal/", "Le Male Le Parfum deal"),
        ("/best/le-male-elixir-deal/", "Le Male Elixir deal"),
        ("/best/ultra-male-deal/", "Ultra Male deal"),
        ("/men/", "Men's cologne deals"),
        ("/brands/jean-paul-gaultier/", "Jean Paul Gaultier deals"),
        ("/cyber-monday-fragrance-deals/", "Cyber Monday fragrance deals"),
    ):
        if _live_href(ns, href):
            compare.append(f"<a href='{ns['PREFIX']}{href}'>{ns['e'](label)}</a>")
    bits = [
        ("<h1>Jean Paul Gaultier Le Male Christmas gifts</h1>" if holiday else "<h1>Jean Paul Gaultier Le Male deals</h1>"),
        f"<p class='sub'>Only bottles in this price check. Prices checked {ns['e'](when)}.</p>",
        f"{ns['_price_card_open']('lead-offer', thumb)}"
        f"<p class='lead-name'><b>{ns['e'](ns['fullname'](lead))}</b> · {ns['e'](ns['sz'](lead.get('size') or ''))}</p>"
        f"<p class='lead-price'><span class='price'>{lead_price}</span> <span class='meta'>at {ns['e'](lead['retailer'])}</span></p>"
        + _stock_bit(ns, lead)
        + ns["ext_a"](lead["url"], f"Buy at {ns['e'](lead['retailer'])}", cls="btn", style="max-width:340px", placement="cta", product=_deal_slug(ns, lead))
        + (ns["christmas_delivery_line"](lead.get("retailer")) if callable(ns.get("christmas_delivery_line")) else "")
        + "</div>",
        _hott_deal_callout(ns, family),
        (ns["hub_filters_html"](family) if callable(ns.get("hub_filters_html")) else "")
        + "<h2>Choose a bottle</h2>"
        "<table data-filter-grid><thead><tr><th>Bottle</th><th>Concentration</th><th>Size</th><th>Our price</th><th>Official notes</th></tr></thead><tbody>"
        + "".join(rows_html)
        + "</tbody></table>",
        missing_bit,
        "<p>Concentration and the note line are the ones on the linked Jean Paul Gaultier product page. The price and size are this price check.</p>",
    ]
    if compare:
        bits.append("<p class='chips'>" + "".join(compare) + "</p>")
    gaultier_sets = [r for r in sets if "gaultier" in _label(r).lower() or "gaultier" in (r.get("url") or "")]
    # _row_html returns "" for a row the freshness rules hide, so build the
    # cards first: the section heading is emitted only when at least one
    # card actually renders, never above an empty grid.
    set_cards = [card for card in (_row_html(ns, row, "") for row in gaultier_sets) if card]
    if set_cards:
        bits.append("<h2>Gift sets in stock</h2><div class='grid' data-filter-grid>" + "".join(set_cards) + "</div>")
    priced_bits = ", ".join(
        f"{_FAMILY_SPEC[d.get('id')]['label']} ${d['price']:.2f}" for d in family if d.get("id") in _FAMILY_SPEC
    )
    faqs = [
        (
            "Which Le Male bottles are priced here?",
            f"This check prices {priced_bits}. A bottle that leaves the price check is dropped from the table.",
        ),
        (
            "Where do the concentration and the notes come from?",
            "Each row links the Jean Paul Gaultier product page for that bottle. The concentration and the note line are the ones on that page. This site does not add a note the brand page did not list.",
        ),
        (
            "What is the lowest Le Male price in this check?",
            f"The lowest price in the table is {floor} for {ns['fullname'](lo)} ({ns['sz'](lo.get('size') or '')}) at {lo['retailer']}. Checked {ns['checked_h'](lo.get('checked'))}.",
        ),
    ]
    ns["use_sid"]("deal", "le-male")
    shown = [dict(d, store=d.get("retailer"), brand=d.get("brand"), name=d.get("name")) for d in family]
    for row in shown:
        row["_until"] = ns["PRICE_UNTIL"]
    offers = []
    for deal in family:
        if ns["row_freshness"](deal.get("checked")) == "hide":
            continue
        node = _offer_ld(dict(deal, store=deal.get("retailer")), ns)
        if not node:
            continue
        node["priceValidUntil"] = ns["PRICE_UNTIL"]
        offers.append(node)
    prices = [float(o["price"]) for o in offers]
    line_ld = {
        "@context": "https://schema.org",
        "@type": "Product",
        "name": "Jean Paul Gaultier Le Male",
        "brand": {"@type": "Brand", "name": "Jean Paul Gaultier"},
        "offers": {
            "@type": "AggregateOffer",
            "lowPrice": f"{min(prices):.2f}",
            "highPrice": f"{max(prices):.2f}",
            "offerCount": len(offers),
            "priceCurrency": "USD",
            "offers": offers,
        },
    } if offers else None
    ld = _list_ld("Jean Paul Gaultier Le Male deals", shown, ns)
    blocks = [b for b in (line_ld, ld, ns["faqld"](faqs)) if b]
    extra = ns["share_kwargs"](lead)
    ns["page"]("jean-paul-gaultier-le-male-deals/index.html", title, desc, "".join(bits) + ns["faqhtml"](faqs), blocks, feed=True,
               image=extra.get("image"), image_alt=extra.get("image_alt"), price=extra.get("price"))
    print(f"le male family: {len(family)} bottles, {len(gaultier_sets)} gift sets, title {len(title)} chars, meta {len(desc)} chars")


def _write_sets(ns, sets):
    ns["use_sid"]("gifts", "sets")
    if len(sets) < 3:
        raise SystemExit(f"fragrance gift sets: only {len(sets)} FragranceShop or FragranceNet sets")
    current = [r for r in sets if _money(r.get("price")) is not None and ns["price_is_current"](r.get("checked"))]
    current_paths = {_path(r.get("url")) for r in current}
    stale = [r for r in sets if r not in current and r.get("url") and _path(r.get("url")) not in current_paths]
    for row in stale:
        ns["record_row"]("gift-set", _label(row), row.get("checked"))
    when = ns["upd_h"]
    if current:
        lo = min(current, key=lambda r: r["price"])
        title = ns["fit"]([
            f"Fragrance Gift Sets From ${lo['price']:.2f}",
            f"Gift Sets From ${lo['price']:.2f}",
            "Fragrance Gift Sets",
        ])
        desc = ns["fit"]([
            f"Fragrance gift sets from FragranceShop and FragranceNet, from ${lo['price']:.2f}. Sorted by savings when the store listed a compare-at price. Checked {when}.",
            f"Shop fragrance gift sets from ${lo['price']:.2f}. Prices were read from FragranceShop and FragranceNet. Checked {when}.",
        ], 160)
        from_bit = f"from ${lo['price']:.2f}"
    else:
        title = "Fragrance Gift Sets"
        desc = ns["fit"]([
            f"Fragrance gift sets from FragranceShop and FragranceNet. Prices older than 72 hours are not listed. Checked {when}.",
            f"Shop fragrance gift sets. Open the store page for today's price. Checked {when}.",
        ], 160)
        from_bit = "no current price"
    cards = "".join(_row_html(ns, row, "") for row in current)
    old_links = "".join(
        f"<li>{ns['e'](_label(row))}{ns['check_today_link'](row.get('url'))}</li>" for row in stale
    )
    old_html = ""
    if old_links:
        old_html = ("<section class='box'><h2 style='margin-top:0'>Older than 72 hours</h2>"
                    "<p>These sets were last checked more than 72 hours ago, so the old price is not listed.</p>"
                    f"<ul>{old_links}</ul></section>")
    faqs = [(
        "How are these gift sets ordered?",
        "Sets with a current price and a compare-at price are sorted by the dollar gap. A set last checked more than 72 hours ago is listed without that price.",
    )]
    ld_rows = []
    for row in current:
        item = dict(row)
        item["_until"] = ns["PRICE_UNTIL"]
        ld_rows.append(item)
    ld = _list_ld("Fragrance gift sets", ld_rows, ns)
    body = (
        "<h1>Fragrance gift sets</h1>"
        f"<p class='sub'>FragranceShop and FragranceNet sets. Checked {ns['e'](when)}.</p>"
        + (ns["hub_filters_html"](current) if callable(ns.get("hub_filters_html")) else "")
        + f"<div class='grid' data-filter-grid>{cards}</div>"
        + old_html
        + ns["faqhtml"](faqs)
        + f"<p><a href='{ns['PREFIX']}{BEST_HREF}'>Best sellers</a> · <a href='{ns['PREFIX']}{FAMILY_HREF}'>Le Male deals</a></p>"
    )
    ns["use_sid"]("gifts", "sets")
    ns["page"]("fragrance-gift-sets/index.html", title, desc, body, [ld, ns["faqld"](faqs)] if ld else [ns["faqld"](faqs)], feed=False, image=ns["DEFAULT_SHARE"])
    print(f"gift sets: {len(current)} current, {len(stale)} older than 72h, {from_bit}, title {len(title)} chars")


def _sync_pins(ns, linked):
    """Point bestseller pins at the page this build actually wrote."""
    if not os.path.isfile(PINS_PATH):
        return
    data = json.load(open(PINS_PATH, encoding="utf-8"))
    by_label = {}
    for row, href, _new in linked:
        by_label[_slug(_label(row))] = href
    changed = False
    for post in data.get("posts") or []:
        if post.get("kind") != "bestseller":
            continue
        slug = (post.get("page") or "").strip("/").split("/")[-1]
        href = by_label.get(slug) or by_label.get(_slug(post.get("title") or ""))
        if not href:
            href = BEST_HREF
        if post.get("page") != href:
            post["page"] = href
            changed = True
        image = post.get("image") or ""
        if image and not image.startswith("/media/products/"):
            post["image"] = f"/media/products/{slug}.jpg"
            changed = True
    for post in data.get("posts") or []:
        url = social_links.publish_url(post.get("page") or "/", "pinterest")
        if post.get("url") != url:
            post["url"] = url
            changed = True
    if changed:
        json.dump(data, open(PINS_PATH, "w"), indent=1)
        print("pin posts: bestseller page paths updated")


# Winner hubs. A line is included only when this price check has the bottle.
# Notes are the brand's own words on the linked page. A line with no source has no note.
_GOOD_GIRL_LINES = (
    {
        "label": "Good Girl",
        "test": lambda n: "good girl" in n and "blush" not in n and "very good" not in n,
        "notes": "Almond, jasmine sambac, tuberose, tonka bean, and cocoa.",
        "source": "https://www.carolinaherrera.com/us/en/p-fragrance/good-girl-eau-de-parfum",
        "cite": "Carolina Herrera",
    },
    {
        "label": "Good Girl Blush",
        "test": lambda n: "good girl blush" in n,
        "notes": "Bergamot, bitter almond, ylang-ylang, peony, vanilla, and tonka bean.",
        "source": "https://www.carolinaherrera.com/us/en/p-fragrance/good-girl-blush",
        "cite": "Carolina Herrera",
    },
    {
        "label": "Very Good Girl",
        "test": lambda n: "very good girl" in n,
        "notes": "Red currant, lychee, rose, lily, vanilla bourbon, and vetiver.",
        "source": "https://www.carolinaherrera.com/us/en/p-fragrance/very-good-girl",
        "cite": "Carolina Herrera",
    },
)
_LVEB_LINES = (
    {
        "label": "La Vie Est Belle",
        "test": lambda n: "vie est belle" in n and not any(x in n for x in ("elixir", "l'eau", "leau", "intens", "soleil", "iris absolu", "en rose")),
        "notes": "Iris, patchouli, vanilla, and spun sugar.",
        "source": "https://www.lancome-usa.com/fragrance/fragrance-by-collection/la-vie-est-belle/la-vie-est-belle-eau-de-parfum/100606.html",
        "cite": "Lancôme",
    },
)
# Notes are the words on the Maison Margiela product page. A flanker is another
# size or named version of the same bottle. A different Replica scent is not one.
_JAZZ_LINES = (
    {
        "label": "Replica Jazz Club",
        "test": lambda n: "jazz club" in n,
        "notes": "Top notes: pink pepper essence, primofiore lemon oil, neroli oil. Middle notes: rum absolute, clary sage oil, java vetiver oil. Base notes: styrax resin, tobacco leaf absolute, vanilla bean CO2.",
        "source": "https://www.maisonmargiela.com/en-us/replica-jazz-club-eau-de-toilette-%7C-maison-margiela-S33YX0016S10930001.html",
        "cite": "Maison Margiela",
    },
)
_AFTERNOON_LINES = (
    {
        "label": "Replica Afternoon Delight",
        "test": lambda n: "afternoon delight" in n,
        "notes": "The uplifting aroma of warm madeleines fills the air. This blends with the creamy and woody notes of Sandalwood, while the deliciousness of Madagascan Vanilla Pod lingers in the fragrance.",
        "source": "https://www.maisonmargiela.com/en-us/replica-afternoon-delight-eau-de-toilette-S33YX0190M10105961.html",
        "cite": "Maison Margiela",
    },
)
def _good_girl_metas(family, floor, when):
    """Rising query is 'Good Girl perfume sale'. Blush is named only when that bottle is priced."""
    names = " ".join(_deal_name(d) for d in family)
    blush = " Good Girl Blush sale is in this check." if "blush" in names else ""
    return [
        f"Good Girl perfume sale from {floor}.{blush} Carolina Herrera Good Girl bottles in this price check. Checked {when}.",
        f"Buy the Good Girl perfume sale from {floor}. Checked {when}.",
        f"Good Girl perfume sale from {floor} for the bottles in this price check. Checked {when}.",
    ]


def _legend_metas(family, floor, when):
    names = " ".join(_deal_name(d) for d in family)
    bits = []
    if "legend blue" in names:
        bits.append("Legend Blue sale")
    if "legend spirit" in names:
        bits.append("Legend Spirit sale")
    extra = (" " + " and ".join(bits) + (" are" if len(bits) > 1 else " is") + " in this check.") if bits else ""
    return [
        f"Montblanc Legend sale from {floor}.{extra} Priced Legend bottles in this check. Checked {when}.",
        f"Buy Montblanc Legend deals from {floor}. Checked {when}.",
        f"Montblanc Legend sale from {floor} for the bottles in this price check. Checked {when}.",
    ]


def _invictus_metas(family, floor, when):
    names = " ".join(_deal_name(d) for d in family)
    extra = " Invictus Victory is in this check." if "victory" in names else ""
    return [
        f"Paco Rabanne Invictus sale from {floor}.{extra} Shop deals on Invictus cologne. Checked {when}.",
        f"Buy Paco Rabanne Invictus deals from {floor}. Checked {when}.",
        f"Paco Rabanne Invictus sale from {floor} for the bottles in this price check. Checked {when}.",
    ]


def _lveb_metas(family, floor, when):
    """Rising query is the La Vie Est Belle sale. 3.4 oz is named only when that size is priced."""
    sized = " The 3.4 oz bottle is in this check." if any("3.4" in (d.get("size") or "") for d in family) else ""
    return [
        f"La Vie Est Belle sale from {floor}.{sized} Lancôme La Vie Est Belle for the bottles in this price check. Checked {when}.",
        f"Buy the La Vie Est Belle sale from {floor}. Checked {when}.",
        f"La Vie Est Belle sale from {floor} for the bottles in this price check. Checked {when}.",
    ]


# The Most Wanted, 1 Million Lucky, and Dylan Blue Pour Femme. A line is a row
# only when this price check has the bottle. Notes are quoted from the brand
# page named on that line. A line with no source has no note.
_MOST_WANTED_LINES = (
    {
        "label": "The Most Wanted Parfum",
        "test": lambda n: "most wanted" in n and "parfum" in n and "intense" not in n,
    },
    {
        "label": "The Most Wanted Intense",
        "test": lambda n: "most wanted" in n and "intense" in n,
        "notes": "Cardamom, distilled from dried bark and seeds. Caramel, evoking burnt sugar, vanilla, or milky notes. A bourbon vanilla and vetiver accord.",
        "source": "https://www.azzaro.com/en/fragrances/azzaro-the-most-wanted",
        "cite": "Azzaro",
    },
    {
        "label": "The Most Wanted Eau de Toilette",
        "test": lambda n: "most wanted" in n and "parfum" not in n and "intense" not in n,
    },
)
_LUCKY_LINES = (
    {
        "label": "1 Million Lucky",
        "test": lambda n: "million lucky" in n,
    },
)
_LEGEND_LINES = (
    {
        "label": "Montblanc Legend",
        "test": lambda n: "legend" in n and "blue" not in n and "spirit" not in n,
    },
    {
        "label": "Montblanc Legend Blue",
        "test": lambda n: "legend blue" in n,
    },
    {
        "label": "Montblanc Legend Spirit",
        "test": lambda n: "legend spirit" in n,
    },
)
_INVICTUS_LINES = (
    {
        "label": "Invictus",
        "test": lambda n: "invictus" in n and "victory" not in n and "platinum" not in n and "aqua" not in n,
    },
    {
        "label": "Invictus Victory Elixir",
        "test": lambda n: "invictus" in n and "victory" in n and "elixir" in n,
    },
    {
        "label": "Invictus Victory",
        "test": lambda n: "invictus" in n and "victory" in n and "elixir" not in n,
    },
)
_BLACK_OPIUM_LINES = (
    {
        "label": "Black Opium Intense",
        "test": lambda n: "black opium" in n and "intense" in n,
    },
    {
        "label": "Black Opium",
        "test": lambda n: "black opium" in n and "intense" not in n,
    },
)
_ACQUA_DI_GIO_LINES = (
    {
        "label": "Acqua di Gio Profondo",
        "test": lambda n: "acqua di gio" in n and "profondo" in n,
    },
    {
        "label": "Acqua di Gio Absolu",
        "test": lambda n: "acqua di gio" in n and "absolu" in n,
    },
    {
        "label": "Acqua di Gioia",
        "test": lambda n: "acqua di gioia" in n,
    },
    {
        "label": "Acqua di Gio",
        "test": lambda n: "acqua di gio" in n and "gioia" not in n and "profondo" not in n and "absolu" not in n,
    },
)
_EROS_LINES = (
    {
        "label": "Eros Flame",
        "test": lambda n: "eros" in n and "flame" in n,
    },
    {
        "label": "Eros Pour Femme",
        "test": lambda n: "eros" in n and "femme" in n,
    },
    {
        "label": "Eros",
        "test": lambda n: "eros" in n and "flame" not in n and "femme" not in n,
    },
)
_STRONGER_WITH_YOU_LINES = (
    {
        "label": "Stronger With You Intensely",
        "test": lambda n: "stronger with you" in n and "intensely" in n,
    },
    {
        "label": "Stronger With You Absolutely",
        "test": lambda n: "stronger with you" in n and "absolutely" in n,
    },
    {
        "label": "Stronger With You",
        "test": lambda n: "stronger with you" in n and "intensely" not in n and "absolutely" not in n,
    },
)
_BOSS_BOTTLED_LINES = (
    {
        "label": "Boss Bottled Elixir",
        "test": lambda n: "bottled" in n and "elixir" in n,
    },
    {
        "label": "Boss Bottled Unlimited",
        "test": lambda n: "bottled" in n and "unlimited" in n,
    },
    {
        "label": "Boss Bottled Tonic",
        "test": lambda n: "bottled" in n and "tonic" in n,
    },
    {
        "label": "Boss Bottled",
        "test": lambda n: "bottled" in n,
    },
)
_BORN_IN_ROMA_LINES = (
    {
        "label": "Uomo Born In Roma Intense",
        "test": lambda n: "uomo" in n and "born in roma" in n and "intense" in n,
    },
    {
        "label": "Uomo Born In Roma",
        "test": lambda n: "uomo" in n and "born in roma" in n and "intense" not in n,
    },
    {
        "label": "Donna Born In Roma",
        "test": lambda n: "donna" in n and "born in roma" in n,
    },
)
_DYLAN_FEMME_LINES = (
    {
        "label": "Dylan Blue Pour Femme",
        "test": lambda n: "dylan blue" in n and "pour femme" in n,
        "notes": "Top: blackcurrant, granny smith, clover accord, forget-me-not accord, shisolia. Heart: eglantine rose, pétalia, rosyfolia, jasmine, icy infusion of peach. Base: styrax, white smooth woods, musk, patchouli coeur.",
        "source": "https://www.versace.com/us/en/women/accessories/fragrances-body-care/dylan-blue-pour-femme/dylan-blue-pour-femme-edp-100-ml-blue/R702032-R100MLS_RNUL.html",
        "cite": "Versace",
    },
)
_WINNER_HUBS = (
    {
        "slug": "carolina-herrera-good-girl-deals",
        "sid": "good-girl",
        "product": "Carolina Herrera Good Girl",
        "brand": "Carolina Herrera",
        "short": "Good Girl",
        "h1": "Carolina Herrera Good Girl deals",
        "h1_holiday": "Good Girl perfume sale",
        "empty": "Good Girl, Good Girl Blush, and Very Good Girl",
        "brand_href": "/brands/carolina-herrera/",
        "brand_label": "Carolina Herrera deals",
        "lines": _GOOD_GIRL_LINES,
        "match": lambda n: "carolina" in n and "good girl" in n and "bad boy" not in n,
        "title_holiday": "Carolina Herrera Good Girl Sale: From {floor}",
        "title_month": "Good Girl Perfume Sale December 2026: From {floor}",
        "table_h2": lambda family: "Good Girl perfume sale",
        "metas": lambda family, floor, when, holiday: _good_girl_metas(family, floor, when),
        "title_plain": "Buy Good Girl Deals: From {floor}",
        "alt": (
            ("/best/good-girl-alternatives/", "Good Girl alternatives"),
            ("/best/good-girl-deal/", "Good Girl deal"),
            ("/best/good-girl-blush-deal/", "Good Girl Blush deal"),
            ("/gifts/good-girl-vs-la-vie-est-belle/", "Good Girl vs La Vie Est Belle"),
            ("/gifts/good-girl-perfume-gift-deals/", "Good Girl perfume gift deals"),
            ("/gifts/christmas-fragrance-gifts-for-her/", "Christmas fragrance gifts for her"),
            ("/women/", "Women's perfume deals"),
            ("/brands/carolina-herrera/", "Carolina Herrera deals"),
            ("/lancome-la-vie-est-belle-deals/", "La Vie Est Belle deals"),
        ),
    },
    {
        "slug": "lancome-la-vie-est-belle-deals",
        "sid": "la-vie-est-belle",
        "product": "Lancôme La Vie Est Belle",
        "brand": "Lancôme",
        "short": "La Vie Est Belle",
        "h1": "Lancôme La Vie Est Belle deals",
        "h1_holiday": "La Vie Est Belle sale",
        "empty": "La Vie Est Belle",
        "brand_href": "/brands/lancome/",
        "brand_label": "Lancôme deals",
        "lines": _LVEB_LINES,
        "match": lambda n: ("lancome" in n or "lancôme" in n) and "vie est belle" in n,
        "title_holiday": "Buy La Vie Est Belle Sale: From {floor}",
        "title_month": "La Vie Est Belle Sale December 2026: From {floor}",
        "table_h2": lambda family: "La Vie Est Belle sale, 3.4 oz" if any("3.4" in (d.get("size") or "") for d in family) else "La Vie Est Belle sale",
        "metas": lambda family, floor, when, holiday: _lveb_metas(family, floor, when),
        "title_plain": "Buy La Vie Est Belle Deals: From {floor}",
        "alt": (
            ("/best/la-vie-est-belle-alternatives/", "La Vie Est Belle alternatives"),
            ("/best/la-vie-est-belle-deal/", "La Vie Est Belle deal"),
            ("/vs/la-vie-est-belle-vs-donna-born-in-roma/", "La Vie Est Belle vs Donna Born in Roma"),
            ("/vs/eilish-vs-la-vie-est-belle/", "Eilish vs La Vie Est Belle"),
            ("/vs/prada-paradoxe-vs-la-vie-est-belle/", "Prada Paradoxe vs La Vie Est Belle"),
            ("/gifts/good-girl-vs-la-vie-est-belle/", "Good Girl vs La Vie Est Belle"),
            ("/gifts/la-vie-est-belle-christmas-gifts/", "La Vie Est Belle Christmas gifts"),
            ("/gifts/christmas-fragrance-gifts-for-her/", "Christmas fragrance gifts for her"),
            ("/women/", "Women's perfume deals"),
            ("/brands/lancome/", "Lancôme deals"),
            ("/carolina-herrera-good-girl-deals/", "Good Girl deals"),
        ),
    },
    {
        "slug": "maison-margiela-replica-jazz-club-deals",
        "sid": "jazz-club",
        "product": "Maison Margiela Replica Jazz Club",
        "brand": "Maison Margiela",
        "short": "Jazz Club",
        "h1": "Maison Margiela Replica Jazz Club deals",
        "h1_holiday": "Replica Jazz Club Christmas gifts",
        "empty": "Replica Jazz Club",
        "brand_href": "/brands/maison-margiela/",
        "brand_label": "Maison Margiela deals",
        "lines": _JAZZ_LINES,
        "match": lambda n: "jazz club" in n and "margiela" in n or ("replica" in n and "jazz club" in n),
        "title_holiday": "Buy Jazz Club Christmas Gifts December 2026: From {floor}",
        "title_month": "Buy Jazz Club Deals December 2026: From {floor}",
        "title_plain": "Buy Jazz Club Deals: From {floor}",
        "empty_href": "/unisex/",
        "empty_label": "Unisex fragrance deals",
        "extra_rels": ("unisex/index.html", "men/index.html"),
        "gift_slugs": ("replica-gifts-december-2026", "best-selling-fragrance-gifts-december-2026"),
        "alt": (
            ("/best/jazz-club-deal/", "Jazz Club deal"),
            ("/best/afternoon-delight-deal/", "Afternoon Delight deal"),
            ("/vs/jazz-club-vs-bubble-bath/", "Jazz Club vs Bubble Bath"),
            ("/best/maison-margiela-replica-scents/", "Best Replica scents"),
            ("/maison-margiela-replica-afternoon-delight-deals/", "Afternoon Delight deals"),
            ("/gifts/replica-gifts-december-2026/", "Replica gifts December 2026"),
            ("/unisex/", "Unisex fragrance deals"),
            ("/brands/maison-margiela/", "Maison Margiela deals"),
        ),
    },
    {
        "slug": "maison-margiela-replica-afternoon-delight-deals",
        "sid": "afternoon-delight",
        "product": "Maison Margiela Replica Afternoon Delight",
        "brand": "Maison Margiela",
        "short": "Afternoon Delight",
        "h1": "Replica Afternoon Delight deals",
        "h1_holiday": "Afternoon Delight Christmas gifts",
        "empty": "Replica Afternoon Delight",
        "brand_href": "/brands/maison-margiela/",
        "brand_label": "Maison Margiela deals",
        "lines": _AFTERNOON_LINES,
        "match": lambda n: "afternoon delight" in n,
        "title_holiday": "Buy Afternoon Delight Gifts December 2026: From {floor}",
        "title_month": "Buy Afternoon Delight December 2026: From {floor}",
        "title_plain": "Buy Afternoon Delight Deals: From {floor}",
        "empty_href": "/unisex/",
        "empty_label": "Unisex fragrance deals",
        "extra_rels": ("unisex/index.html", "women/index.html"),
        "gift_slugs": ("replica-gifts-december-2026", "afternoon-delight-good-girl-gift", "best-selling-fragrance-gifts-december-2026"),
        "alt": (
            ("/best/afternoon-delight-deal/", "Afternoon Delight deal"),
            ("/best/jazz-club-deal/", "Jazz Club deal"),
            ("/gifts/afternoon-delight-good-girl-gift/", "Afternoon Delight, Good Girl, and La Vie Est Belle"),
            ("/best/maison-margiela-replica-scents/", "Best Replica scents"),
            ("/maison-margiela-replica-jazz-club-deals/", "Jazz Club deals"),
            ("/gifts/replica-gifts-december-2026/", "Replica gifts December 2026"),
            ("/unisex/", "Unisex fragrance deals"),
            ("/brands/maison-margiela/", "Maison Margiela deals"),
        ),
    },
    {
        "slug": "azzaro-the-most-wanted-deals",
        "sid": "most-wanted",
        "product": "Azzaro The Most Wanted",
        "brand": "Azzaro",
        "short": "The Most Wanted",
        "h1": "Azzaro The Most Wanted deals",
        "h1_holiday": "Azzaro The Most Wanted Christmas gifts",
        "empty": "The Most Wanted Parfum, Intense, and Eau de Toilette",
        "brand_href": "/brands/azzaro/",
        "brand_label": "Azzaro deals",
        "lines": _MOST_WANTED_LINES,
        "match": lambda n: "most wanted" in n and "wanted by night" not in n,
        "title_holiday": "Buy Most Wanted Christmas Gifts: From {floor}",
        "title_month": "Buy Most Wanted Deals December 2026: From {floor}",
        "title_plain": "Buy The Most Wanted Deals: From {floor}",
        "empty_href": "/men/",
        "empty_label": "Men's cologne deals",
        "extra_rels": ("men/index.html",),
        "gift_slugs": ("best-selling-colognes-2026", "christmas-fragrance-gifts-for-him", "christmas-cologne-gifts-for-him-under-100"),
        "alt": (
            ("/best/most-wanted-parfum-deal/", "The Most Wanted Parfum deal"),
            ("/vs/most-wanted-vs-stronger-with-you/", "Most Wanted vs Stronger With You Intensely"),
            ("/vs/eros-flame-vs-the-most-wanted-parfum/", "Eros Flame vs The Most Wanted Parfum"),
            ("/men/", "Men's cologne deals"),
            ("/brands/azzaro/", "Azzaro deals"),
            ("/gifts/best-selling-colognes-2026/", "Best-selling colognes 2026"),
        ),
    },
    {
        "slug": "paco-rabanne-1-million-lucky-deals",
        "sid": "1-million-lucky",
        "product": "Paco Rabanne 1 Million Lucky",
        "brand": "Paco Rabanne",
        "short": "1 Million Lucky",
        "h1": "Paco Rabanne 1 Million Lucky deals",
        "h1_holiday": "1 Million Lucky Christmas gifts",
        "empty": "1 Million Lucky",
        "brand_href": "/brands/paco-rabanne/",
        "brand_label": "Paco Rabanne deals",
        "lines": _LUCKY_LINES,
        "match": lambda n: "million lucky" in n,
        "title_holiday": "Buy 1 Million Lucky Gifts December 2026: From {floor}",
        "title_month": "Buy 1 Million Lucky December 2026: From {floor}",
        "title_plain": "Buy 1 Million Lucky Deals: From {floor}",
        "empty_href": "/men/",
        "empty_label": "Men's cologne deals",
        "extra_rels": ("men/index.html",),
        "gift_slugs": ("best-selling-colognes-2026", "1-million-christmas-cologne-deals", "paco-rabanne-christmas-gifts"),
        "alt": (
            ("/best/1-million-lucky-deal/", "1 Million Lucky deal"),
            ("/gifts/1-million-christmas-cologne-deals/", "1 Million Christmas cologne deals"),
            ("/gifts/paco-rabanne-christmas-gifts/", "Paco Rabanne Christmas gifts"),
            ("/gifts/best-selling-colognes-2026/", "Best-selling colognes 2026"),
            ("/men/", "Men's cologne deals"),
            ("/brands/paco-rabanne/", "Paco Rabanne deals"),
        ),
    },
    {
        "slug": "versace-dylan-blue-pour-femme-deals",
        "sid": "dylan-blue-pour-femme",
        "product": "Versace Dylan Blue Pour Femme",
        "brand": "Versace",
        "short": "Dylan Blue Pour Femme",
        "h1": "Versace Dylan Blue Pour Femme deals",
        "h1_holiday": "Dylan Blue Pour Femme Christmas gifts",
        "empty": "Dylan Blue Pour Femme",
        "brand_href": "/brands/versace/",
        "brand_label": "Versace deals",
        "lines": _DYLAN_FEMME_LINES,
        "match": lambda n: "dylan blue" in n and "pour femme" in n,
        "title_holiday": "Buy Dylan Blue Pour Femme Gifts: From {floor}",
        "title_month": "Buy Dylan Blue Pour Femme December 2026: From {floor}",
        "title_plain": "Buy Dylan Blue Pour Femme: From {floor}",
        "empty_href": "/women/",
        "empty_label": "Women's perfume deals",
        "extra_rels": ("women/index.html",),
        "gift_slugs": ("best-selling-perfumes-2026",),
        "alt": (
            ("/women/", "Women's perfume deals"),
            ("/brands/versace/", "Versace deals"),
        ),
    },
    {
        "slug": "montblanc-legend-deals",
        "sid": "montblanc-legend",
        "product": "Montblanc Legend",
        "brand": "Montblanc",
        "short": "Montblanc Legend",
        "h1": "Montblanc Legend deals",
        "h1_holiday": "Montblanc Legend sale",
        "empty": "Montblanc Legend, Legend Blue, and Legend Spirit",
        "brand_href": "/brands/montblanc/",
        "brand_label": "Montblanc deals",
        "lines": _LEGEND_LINES,
        "match": lambda n: (("montblanc" in n) or ("mont blanc" in n)) and "legend" in n,
        "title_holiday": "Buy Montblanc Legend Sale: From {floor}",
        "title_month": "Montblanc Legend Sale December 2026: From {floor}",
        "title_plain": "Buy Montblanc Legend Deals: From {floor}",
        "table_h2": lambda family: "Montblanc Legend sale",
        "metas": lambda family, floor, when, holiday: _legend_metas(family, floor, when),
        "empty_href": "/men/",
        "empty_label": "Men's cologne deals",
        "extra_rels": ("men/index.html",),
        "gift_slugs": ("best-selling-colognes-2026", "christmas-cologne-gifts-for-him"),
        "alt": (
            ("/best/montblanc-legend-deal/", "Montblanc Legend deal"),
            ("/fragrance/montblanc-legend-cologne/", "Montblanc Legend 6.7 oz"),
            ("/men/", "Men's cologne deals"),
            ("/brands/montblanc/", "Montblanc deals"),
            ("/best/after-christmas-cologne-deals/", "After-Christmas cologne deals"),
        ),
    },
    {
        "slug": "paco-rabanne-invictus-deals",
        "sid": "invictus",
        "product": "Paco Rabanne Invictus",
        "brand": "Paco Rabanne",
        "short": "Invictus",
        "h1": "Paco Rabanne Invictus deals",
        "h1_holiday": "Paco Rabanne Invictus sale",
        "empty": "Paco Rabanne Invictus",
        "brand_href": "/brands/paco-rabanne/",
        "brand_label": "Paco Rabanne deals",
        "lines": _INVICTUS_LINES,
        "match": lambda n: "invictus" in n,
        "title_holiday": "Buy Paco Rabanne Invictus Sale: From {floor}",
        "title_month": "Invictus Sale December 2026: From {floor}",
        "title_plain": "Buy Invictus Deals: From {floor}",
        "table_h2": lambda family: "Paco Rabanne Invictus sale",
        "metas": lambda family, floor, when, holiday: _invictus_metas(family, floor, when),
        "empty_href": "/men/",
        "empty_label": "Men's cologne deals",
        "extra_rels": ("men/index.html",),
        "gift_slugs": ("best-selling-colognes-2026", "paco-rabanne-christmas-gifts"),
        "alt": (
            ("/best/invictus-deal/", "Invictus deal"),
            ("/fragrance/paco-rabanne-invictus-cologne/", "Invictus price"),
            ("/paco-rabanne-1-million-lucky-deals/", "1 Million Lucky deals"),
            ("/men/", "Men's cologne deals"),
            ("/brands/paco-rabanne/", "Paco Rabanne deals"),
            ("/best/after-christmas-cologne-deals/", "After-Christmas cologne deals"),
        ),
    },
    {
        "slug": "valentino-born-in-roma-deals",
        "sid": "born-in-roma",
        "product": "Valentino Born In Roma",
        "brand": "Valentino",
        "short": "Born In Roma",
        "h1": "Valentino Born In Roma deals",
        "h1_holiday": "Born In Roma sale",
        "empty": "Donna Born In Roma, Uomo Born In Roma, and Uomo Born In Roma Intense",
        "brand_href": "/brands/valentino/",
        "brand_label": "Valentino deals",
        "lines": _BORN_IN_ROMA_LINES,
        "match": lambda n: "born in roma" in n,
        "title_holiday": "Buy Born In Roma Sale: From {floor}",
        "title_month": "Born In Roma Sale December 2026: From {floor}",
        "title_plain": "Buy Born In Roma Deals: From {floor}",
        "table_h2": lambda family: "Born In Roma sale",
        "empty_href": "/women/",
        "empty_label": "Women's perfume deals",
        "extra_rels": ("women/index.html", "men/index.html"),
        "gift_slugs": ("best-selling-perfume-gifts-under-100-december-2026", "his-and-hers-fragrance-gifts", "best-selling-womens-perfume-gifts-under-100"),
        "alt": (
            ("/best/donna-born-in-roma-deal/", "Donna Born In Roma deal"),
            ("/best/uomo-born-in-roma-deal/", "Uomo Born In Roma deal"),
            ("/vs/la-vie-est-belle-vs-donna-born-in-roma/", "La Vie Est Belle vs Donna Born In Roma"),
            ("/vs/valentino-uomo-born-in-roma-vs-intense/", "Uomo Born In Roma vs Intense"),
            ("/vs/stronger-with-you-intensely-vs-born-in-roma-intense/", "Stronger With You Intensely vs Born In Roma Intense"),
            ("/women/", "Women's perfume deals"),
            ("/men/", "Men's cologne deals"),
            ("/brands/valentino/", "Valentino deals"),
            ("/lancome-la-vie-est-belle-deals/", "La Vie Est Belle deals"),
        ),
    },
    {
        "slug": "yves-saint-laurent-black-opium-deals",
        "sid": "black-opium",
        "product": "Yves Saint Laurent Black Opium",
        "brand": "Yves Saint Laurent",
        "short": "Black Opium",
        "h1": "Yves Saint Laurent Black Opium deals",
        "h1_holiday": "Black Opium sale",
        "empty": "Black Opium and Black Opium Intense",
        "brand_href": "/brands/yves-saint-laurent/",
        "brand_label": "Yves Saint Laurent deals",
        "lines": _BLACK_OPIUM_LINES,
        "match": lambda n: "black opium" in n,
        "title_holiday": "Buy Black Opium Sale: From {floor}",
        "title_month": "Black Opium Sale December 2026: From {floor}",
        "title_plain": "Buy Black Opium Deals: From {floor}",
        "table_h2": lambda family: "Black Opium sale",
        "empty_href": "/women/",
        "empty_label": "Women's perfume deals",
        "extra_rels": ("women/index.html",),
        "gift_slugs": ("best-selling-perfume-gifts-under-100-december-2026", "christmas-fragrance-gifts-for-her", "best-selling-womens-perfume-gifts-under-100"),
        "alt": (
            ("/best/black-opium-deal/", "Black Opium deal"),
            ("/best/black-opium-3-oz-deal/", "Black Opium 3 oz deal"),
            ("/vs/black-opium-vs-libre/", "Black Opium vs Libre"),
            ("/women/", "Women's perfume deals"),
            ("/brands/yves-saint-laurent/", "Yves Saint Laurent deals"),
            ("/carolina-herrera-good-girl-deals/", "Good Girl deals"),
            ("/lancome-la-vie-est-belle-deals/", "La Vie Est Belle deals"),
        ),
    },
    {
        "slug": "giorgio-armani-acqua-di-gio-deals",
        "sid": "acqua-di-gio",
        "product": "Giorgio Armani Acqua di Gio",
        "brand": "Giorgio Armani",
        "short": "Acqua di Gio",
        "h1": "Giorgio Armani Acqua di Gio deals",
        "h1_holiday": "Acqua di Gio sale",
        "empty": "Acqua di Gio, Acqua di Gio Profondo, and Acqua di Gio Absolu",
        "brand_href": "/brands/giorgio-armani/",
        "brand_label": "Giorgio Armani deals",
        "lines": _ACQUA_DI_GIO_LINES,
        "match": lambda n: "acqua di gio" in n,
        "title_holiday": "Buy Acqua di Gio Christmas Deals: From {floor}",
        "title_month": "Acqua di Gio Sale December 2026: From {floor}",
        "title_plain": "Buy Acqua di Gio Deals: From {floor}",
        "table_h2": lambda family: "Acqua di Gio sale",
        "empty_href": "/men/",
        "empty_label": "Men's cologne deals",
        "extra_rels": ("men/index.html",),
        "gift_slugs": ("best-selling-cologne-gifts-under-100-december-2026", "christmas-cologne-gifts-for-him-under-100", "best-selling-fragrance-gifts-december-2026"),
        "alt": (
            ("/vs/acqua-di-gio-vs-versace-pour-homme/", "Acqua di Gio vs Versace Pour Homme"),
            ("/vs/eros-vs-acqua-di-gio/", "Eros vs Acqua di Gio"),
            ("/men/", "Men's cologne deals"),
            ("/brands/giorgio-armani/", "Giorgio Armani deals"),
            ("/versace-eros-deals/", "Versace Eros deals"),
            ("/jean-paul-gaultier-le-male-deals/", "Le Male deals"),
        ),
    },
    {
        "slug": "hugo-boss-bottled-deals",
        "sid": "boss-bottled",
        "product": "Hugo Boss Boss Bottled",
        "brand": "Hugo Boss",
        "short": "Boss Bottled",
        "h1": "Hugo Boss Bottled deals",
        "h1_holiday": "Boss Bottled sale",
        "empty": "Boss Bottled, Boss Bottled Unlimited, and Boss Bottled Elixir",
        "brand_href": "/brands/hugo-boss/",
        "brand_label": "Hugo Boss deals",
        "lines": _BOSS_BOTTLED_LINES,
        "match": lambda n: "bottled" in n,
        "title_holiday": "Buy Boss Bottled Christmas Deals: From {floor}",
        "title_month": "Boss Bottled Sale December 2026: From {floor}",
        "title_plain": "Buy Boss Bottled Deals: From {floor}",
        "table_h2": lambda family: "Boss Bottled sale",
        "empty_href": "/men/",
        "empty_label": "Men's cologne deals",
        "extra_rels": ("men/index.html",),
        "gift_slugs": ("best-selling-cologne-gifts-under-100-december-2026", "christmas-cologne-gifts-for-him-under-100", "best-selling-fragrance-gifts-december-2026"),
        "alt": (
            ("/men/", "Men's cologne deals"),
            ("/brands/hugo-boss/", "Hugo Boss deals"),
            ("/giorgio-armani-acqua-di-gio-deals/", "Acqua di Gio deals"),
            ("/versace-eros-deals/", "Versace Eros deals"),
            ("/montblanc-legend-deals/", "Montblanc Legend deals"),
        ),
    },
    {
        "slug": "giorgio-armani-stronger-with-you-deals",
        "sid": "stronger-with-you",
        "product": "Giorgio Armani Stronger With You",
        "brand": "Giorgio Armani",
        "short": "Stronger With You",
        "h1": "Giorgio Armani Stronger With You deals",
        "h1_holiday": "Stronger With You sale",
        "empty": "Stronger With You, Stronger With You Intensely, and Stronger With You Absolutely",
        "brand_href": "/brands/giorgio-armani/",
        "brand_label": "Giorgio Armani deals",
        "lines": _STRONGER_WITH_YOU_LINES,
        "match": lambda n: "stronger with you" in n,
        "title_holiday": "Buy Stronger With You Christmas Deals: From {floor}",
        "title_month": "Stronger With You Sale December 2026: From {floor}",
        "title_plain": "Buy Stronger With You Deals: From {floor}",
        "table_h2": lambda family: "Stronger With You sale",
        "empty_href": "/men/",
        "empty_label": "Men's cologne deals",
        "extra_rels": ("men/index.html",),
        "gift_slugs": ("best-selling-cologne-gifts-under-100-december-2026", "christmas-cologne-gifts-for-him-under-100", "best-selling-fragrance-gifts-december-2026"),
        "alt": (
            ("/giorgio-armani-acqua-di-gio-deals/", "Acqua di Gio deals"),
            ("/vs/most-wanted-vs-stronger-with-you/", "Most Wanted vs Stronger With You"),
            ("/men/", "Men's cologne deals"),
            ("/brands/giorgio-armani/", "Giorgio Armani deals"),
            ("/versace-eros-deals/", "Versace Eros deals"),
            ("/jean-paul-gaultier-le-male-deals/", "Le Male deals"),
        ),
    },
    {
        "slug": "versace-eros-deals",
        "sid": "eros",
        "product": "Versace Eros",
        "brand": "Versace",
        "short": "Eros",
        "h1": "Versace Eros deals",
        "h1_holiday": "Versace Eros sale",
        "empty": "Versace Eros, Eros Flame, and Eros Pour Femme",
        "brand_href": "/brands/versace/",
        "brand_label": "Versace deals",
        "lines": _EROS_LINES,
        "match": lambda n: "eros" in n,
        "title_holiday": "Buy Versace Eros Christmas Deals: From {floor}",
        "title_month": "Versace Eros Sale December 2026: From {floor}",
        "title_plain": "Buy Versace Eros Deals: From {floor}",
        "table_h2": lambda family: "Versace Eros sale",
        "empty_href": "/men/",
        "empty_label": "Men's cologne deals",
        "extra_rels": ("men/index.html",),
        "gift_slugs": ("best-selling-cologne-gifts-under-100-december-2026", "christmas-cologne-gifts-for-him-under-100", "best-selling-fragrance-gifts-december-2026"),
        "alt": (
            ("/vs/versace-eros-vs-eros-flame/", "Eros vs Eros Flame"),
            ("/vs/eros-vs-acqua-di-gio/", "Eros vs Acqua di Gio"),
            ("/men/", "Men's cologne deals"),
            ("/brands/versace/", "Versace deals"),
            ("/giorgio-armani-acqua-di-gio-deals/", "Acqua di Gio deals"),
            ("/versace-dylan-blue-pour-femme-deals/", "Dylan Blue Pour Femme deals"),
        ),
    },
)
_PRICED_HUBS = set()


def _deal_name(deal):
    return f"{deal.get('brand') or ''} {deal.get('name') or ''} {deal.get('type') or ''}".lower()


def _bottle_ok(deal):
    price = deal.get("price")
    if isinstance(price, bool) or not isinstance(price, (int, float)) or price <= 0:
        return False
    if deal.get("in_stock") is False or not deal.get("url"):
        return False
    blob = _deal_name(deal)
    if any(x in blob for x in ("gift set", "mini set", "coffret", "tester", "unboxed", "decant")):
        return False
    return True


def _line_for(name, lines):
    for spec in lines:
        if spec["test"](name):
            return spec
    return None


def _hub_deals(ns, hub):
    """Priced sizes and flankers in this check. A missing bottle is skipped."""
    orders = ns.get("_deal_orders")
    rows = []
    for deal in ns["deals"]:
        if not _bottle_ok(deal):
            continue
        if not ns["price_is_current"](deal.get("checked")):
            continue
        name = _deal_name(deal)
        if not hub["match"](name):
            continue
        rows.append(deal)
    def rank(deal):
        count = orders(deal) if callable(orders) else 0
        return (-count, deal["price"], deal.get("id") or "")
    rows.sort(key=rank)
    return rows


def _fit_meta(ns, cands):
    for cand in cands:
        if cand and 70 <= len(cand) <= 160:
            return cand
    text = ns["clip"](next(c for c in cands if c), 160)
    if len(text) < 70:
        text = (text + " Prices are the ones in this check.").strip()
    return text[:160]


def _write_winner_hub(ns, hub, sets):
    """One chooser. The URL is always written, including when every SKU has left the check."""
    slug = hub["slug"]
    ns["use_sid"]("best", hub["sid"])
    when = ns["upd_h"]
    family = _hub_deals(ns, hub)
    holiday = bool(ns.get("holiday_gift_on") and ns["holiday_gift_on"]())
    rel = f"{slug}/index.html"
    if not family:
        _PRICED_HUBS.discard(slug)
        title = ns["fit"]([f"{hub['short']} Deals", hub["h1"]])
        desc = _fit_meta(ns, [
            f"{hub['empty']} are not in today's price check, so this page does not list a price. The row comes back on the next refresh that prices a bottle.",
            f"{hub['short']} is not in today's price check, so this page does not list a price. Checked {when}.",
        ])
        links = []
        section_href = hub.get("empty_href") or "/women/"
        section_rel = section_href.strip("/") + "/index.html"
        if os.path.isfile(os.path.join(ns["OUT"], section_rel)):
            links.append(f"<a href='{ns['PREFIX']}{section_href}'>{ns['e'](hub.get('empty_label') or 'Womens perfume deals')}</a>")
        brand_rel = hub["brand_href"].strip("/") + "/index.html"
        if os.path.isfile(os.path.join(ns["OUT"], brand_rel)):
            links.append(f"<a href='{ns['PREFIX']}{hub['brand_href']}'>{ns['e'](hub['brand_label'])}</a>")
        if not links:
            links.append(f"<a href='{ns['PREFIX']}/'>Today's deals</a>")
        body = (
            f"<h1>{hub['h1']}</h1>"
            f"<p class='sub'>Prices checked {ns['e'](when)}.</p>"
            f"<p>None of {ns['e'](hub['empty'])} has a checked price today. "
            "This page does not keep an old price. The row comes back on the next refresh that prices the bottle.</p>"
            f"<p>{' · '.join(links)}</p>"
        )
        ns["page"](rel, title, desc, body, index=False, feed=False, image=ns["DEFAULT_SHARE"])
        print(f"{slug}: no priced SKU, page is noindex")
        return
    _PRICED_HUBS.add(slug)
    orders = ns.get("_deal_orders")
    def _rank(deal):
        count = orders(deal) if callable(orders) else 0
        return (count, -deal["price"])
    lead = max([d for d in family if ns["row_is_fresh"](d)] or family, key=_rank)
    lo = min(ns["confirmed_rows"](family), key=lambda d: (d["price"], d.get("id") or ""))
    floor = f"${lo['price']:.2f}"
    title = ns["fit"]([
        hub["title_holiday"].format(floor=floor) if holiday else "",
        hub["title_month"].format(floor=floor) if holiday else "",
        hub["title_plain"].format(floor=floor),
        f"{hub['short']} Deals: From {floor}",
        f"{hub['short']} Deals",
    ])
    labels = []
    for deal in family:
        spec = _line_for(_deal_name(deal), hub["lines"])
        bit = spec["label"] if spec else (deal.get("name") or hub["short"])
        size = ns["sz"](deal.get("size") or "")
        if size and size not in bit:
            bit = f"{bit} {size}"
        if bit not in labels:
            labels.append(bit)
    label_bit = ", ".join(labels)
    cited = [spec for spec in hub["lines"] if spec.get("notes") and spec.get("source") and spec.get("cite")]
    cite = cited[0]["cite"] if cited else ""
    if callable(hub.get("metas")):
        desc = _fit_meta(ns, hub["metas"](family, floor, when, holiday))
    elif holiday:
        note_bit = f" Notes are quoted from {cite}." if cite else ""
        desc = _fit_meta(ns, [
            f"Buy {hub['short']} Christmas gifts for December 2026 from {floor}.{note_bit} Checked {when}.",
            f"Compare {hub['short']} Christmas gifts from {floor}. {label_bit}. Checked {when}.",
            f"{hub['short']} deals from {floor} for the bottles in this price check. Checked {when}.",
        ])
    else:
        note_bit = f" Notes are quoted from {cite}." if cite else ""
        desc = _fit_meta(ns, [
            f"Compare priced {hub['product']} bottles from {floor}.{note_bit} Checked {when}.",
            f"{hub['short']} deals from {floor}. {label_bit}. Checked {when}.",
            f"{hub['short']} deals from {floor} for the bottles in this price check. Checked {when}.",
        ])
    if len(title) > 60:
        raise SystemExit(f"{slug}: title is {len(title)} chars ({title})")
    if not (70 <= len(desc) <= 160):
        raise SystemExit(f"{slug}: meta is {len(desc)} chars ({desc})")
    thumb = ns["bottle_thumb"](lead, True)
    rows_html = []
    present = set()
    priced_bits = []
    for deal in family:
        name = _deal_name(deal)
        spec = _line_for(name, hub["lines"])
        label = spec["label"] if spec else (deal.get("name") or hub["short"])
        if spec:
            present.add(spec["label"])
        href = f"/fragrance/{_deal_slug(ns, deal)}/"
        conc = (deal.get("type") or "").strip() or "—"
        po = ns["per_oz"](deal) if callable(ns.get("per_oz")) else None
        po_cell = f"{ns['unit_money'](po)}/oz" if po is not None else "—"
        if spec and spec.get("notes") and spec.get("source"):
            note = f"{ns['e'](spec['notes'])} <a href='{ns['e'](spec['source'])}' rel='noopener'>{ns['e'](spec['cite'])}</a>"
        else:
            note = "No scent note is listed here."
        rows_html.append(
            f"<tr data-price='{deal['price']:.2f}' data-retailer='{ns['e'](deal.get('retailer') or '')}'>"
            f"<td><a href='{ns['PREFIX']}{href}'>{ns['e'](label)}</a></td>"
            f"<td>{ns['e'](conc)}</td>"
            f"<td>{ns['e'](ns['sz'](deal.get('size') or ''))}</td>"
            f"<td><b class='price'>${deal['price']:.2f}</b> <span class='meta'>at {ns['e'](deal['retailer'])}</span>{_stock_bit(ns, deal)}</td>"
            f"<td>{ns['e'](po_cell)}</td>"
            f"<td>{note}</td>"
            "</tr>"
        )
        priced_bits.append(f"{label} {ns['sz'](deal.get('size') or '')} ${deal['price']:.2f}".strip())
    missing = [spec["label"] for spec in hub["lines"] if spec["label"] not in present]
    missing_bit = ""
    if missing:
        verb = "is" if len(missing) == 1 else "are"
        pron = "it" if len(missing) == 1 else "them"
        missing_bit = f"<p>{ns['e'](', '.join(missing))} {verb} not in this price check, so the table does not price {pron}.</p>"
    compare = []
    for href, label in hub["alt"]:
        if href.strip("/") == slug:
            continue
        sibling = href.strip("/").split("/")[0]
        if sibling in {h["slug"] for h in _WINNER_HUBS} or _live_href(ns, href):
            compare.append(f"<a href='{ns['PREFIX']}{href}'>{ns['e'](label)}</a>")
    if cited:
        note_line = f"A note is quoted only from the linked {ns['e'](cite)} page."
        note_faq = f"Each note is the one on the linked {cite} product page. A bottle with no linked brand page has no scent note on this table. This site does not add a rating."
    else:
        note_line = "This table does not add a scent note."
        note_faq = "No brand page was quoted for this line, so the table does not add a scent note. This site does not add a rating."
    table_h = hub["table_h2"](family) if callable(hub.get("table_h2")) else (hub.get("table_h2") or "Choose a bottle")
    bits = [
        f"<h1>{hub['h1_holiday'] if holiday else hub['h1']}</h1>",
        (f"<p class='sub'>Only bottles in this price check. Christmas gifts for December 2026. Prices checked {ns['e'](when)}.</p>"
         if holiday else
         f"<p class='sub'>Only bottles in this price check. Prices checked {ns['e'](when)}.</p>"),
        f"{ns['_price_card_open']('lead-offer', thumb)}"
        f"<p class='lead-name'><b>{ns['e'](ns['fullname'](lead))}</b> · {ns['e'](ns['sz'](lead.get('size') or ''))}</p>"
        f"<p class='lead-price'><span class='price'>${lead['price']:.2f}</span> <span class='meta'>at {ns['e'](lead['retailer'])}</span>"
        + (ns["unit_bits"](lead) if callable(ns.get("unit_bits")) else "")
        + "</p>"
        + _stock_bit(ns, lead)
        + ns["ext_a"](lead["url"], f"Buy at {ns['e'](lead['retailer'])}", cls="btn", style="max-width:340px", placement="cta", product=_deal_slug(ns, lead))
        + (ns["christmas_delivery_line"](lead.get("retailer")) if callable(ns.get("christmas_delivery_line")) else "")
        + "</div>",
        _hott_deal_callout(ns, family),
        (ns["hub_filters_html"](family) if callable(ns.get("hub_filters_html")) else "")
        + f"<h2>{ns['e'](table_h)}</h2>"
        "<table data-filter-grid><thead><tr><th>Bottle</th><th>Concentration</th><th>Size</th><th>Our price</th><th>$/oz</th><th>Official notes</th></tr></thead><tbody>"
        + "".join(rows_html)
        + "</tbody></table>",
        missing_bit,
        f"<p>The price, size, and concentration are this price check. {note_line} Per ounce is the checked price divided by one parsed size. The retailer's checkout price governs.</p>",
    ]
    if compare:
        bits.append("<p class='chips'>" + "".join(compare) + "</p>")
    needle = hub["short"].lower()
    set_cards = []
    for row in sets:
        if needle not in _label(row).lower() and needle not in (row.get("url") or "").lower():
            continue
        card = _row_html(ns, row, "")
        if card:
            set_cards.append(card)
    if set_cards:
        bits.append("<h2>Gift sets in stock</h2><div class='grid' data-filter-grid>" + "".join(set_cards) + "</div>")
    faqs = [
        (
            f"Which {hub['short']} bottles are priced here?",
            f"This check prices {', '.join(priced_bits)}. A bottle that leaves the price check is dropped from the table. This page does not keep that old price.",
        ),
        (
            "Where do the notes come from?",
            note_faq,
        ),
        (
            f"What is the lowest {hub['short']} price in this check?",
            f"The lowest price in the table is {floor} for {ns['fullname'](lo)} ({ns['sz'](lo.get('size') or '')}) at {lo['retailer']}. Checked {ns['checked_h'](lo.get('checked'))}.",
        ),
    ]
    ns["use_sid"]("deal", hub["sid"])
    shown = []
    offers = []
    for deal in family:
        if ns["row_freshness"](deal.get("checked")) == "hide":
            continue
        item = dict(deal, store=deal.get("retailer"))
        item["_until"] = ns["PRICE_UNTIL"]
        shown.append(item)
        node = _offer_ld(item, ns)
        if not node:
            continue
        node["priceValidUntil"] = ns["PRICE_UNTIL"]
        offers.append(node)
    blocks = []
    if offers:
        prices = [float(o["price"]) for o in offers]
        blocks.append({
            "@context": "https://schema.org",
            "@type": "Product",
            "name": hub["product"],
            "brand": {"@type": "Brand", "name": hub["brand"]},
            "offers": {
                "@type": "AggregateOffer",
                "lowPrice": f"{min(prices):.2f}",
                "highPrice": f"{max(prices):.2f}",
                "offerCount": len(offers),
                "priceCurrency": "USD",
                "offers": offers,
            },
        })
    ld = _list_ld(f"{hub['product']} deals", shown, ns)
    if ld:
        blocks.append(ld)
    blocks.append(ns["faqld"](faqs))
    body = "".join(bits) + ns["faqhtml"](faqs)
    if "aggregateRating" in body or "reviewCount" in body or "aggregateRating" in json.dumps(blocks):
        raise SystemExit(f"{slug}: a rating was added")
    extra = ns["share_kwargs"](lead)
    ns["page"](rel, title, desc, body, blocks, feed=True,
               image=extra.get("image"), image_alt=extra.get("image_alt"), price=extra.get("price"))
    print(f"{slug}: {len(family)} bottles, title {len(title)} chars, meta {len(desc)} chars")


def _write_winner_hubs(ns, sets):
    for hub in _WINNER_HUBS:
        try:
            _write_winner_hub(ns, hub, sets)
        except SystemExit:
            raise
        except Exception as exc:
            slug = hub["slug"]
            _PRICED_HUBS.discard(slug)
            print(f"{slug}: skipped after an error ({exc})")
            ns["page"](
                f"{slug}/index.html",
                f"{hub['short']} Deals",
                _fit_meta(ns, [f"{hub['short']} deals could not be priced from this check. This page does not keep an old price."]),
                f"<h1>{hub['h1']}</h1><p>This page could not read a current price, so it does not list one.</p>",
                index=False, feed=False, image=ns["DEFAULT_SHARE"],
            )


def build_pages(ns):
    sales = load_sales()
    deals = ns["deals"]
    taken = {_deal_slug(ns, d) for d in deals}
    linked = []
    groups = []
    best = sales.get("bestsellers") or {}
    added = 0
    for store_key, title in (("fragranceshop", "FragranceShop"), ("fragrancenet", "FragranceNet")):
        rows = []
        for row in best.get(store_key) or []:
            if _banned(row):
                raise SystemExit(f"bestseller list includes a banned product: {_label(row)}")
            if _money(row.get("price")) is None:
                continue
            original_checked = row.get("checked")
            href, deal, is_new = _page_for(ns, row, deals, taken)
            shown = row
            if deal is not None and ns["price_is_current"](deal.get("checked")) and _money(deal.get("price")) is not None:
                shown = dict(row)
                shown["price"] = deal.get("price")
                if deal.get("was") is not None:
                    shown["was"] = deal.get("was")
                if deal.get("pct_off") is not None:
                    shown["pct_off"] = deal.get("pct_off")
                shown["checked"] = deal.get("checked")
                if deal.get("url"):
                    shown["url"] = deal.get("url")
                if deal.get("retailer"):
                    shown["store"] = deal.get("retailer")
                if deal.get("in_stock") is not None:
                    shown["in_stock"] = deal.get("in_stock")
                if deal.get("id"):
                    shown["_deal_id"] = deal.get("id")
                shown["_adopted"] = True
            # The sales row's own image is often blank. The matched deal already has the bottle.
            if isinstance(deal, dict) and not (shown.get("image") or "").strip():
                photo = ns["hosted_photo"](deal) or ""
                if photo:
                    if shown is row:
                        shown = dict(row)
                    shown["_photo"] = photo
            if ns["is_nov15_stamp"](original_checked):
                bucket = "replaced" if shown.get("_adopted") else "hidden"
                ns["NOV15"][bucket].append(_label(row))
            if not shown.get("_adopted"):
                ns["record_row"]("bestseller", _label(row), shown.get("checked"))
            if is_new and href:
                _new_deal_page(ns, shown, href, taken)
                added += 1
            rows.append((shown, href, is_new))
            linked.append((shown, href, is_new))
        groups.append((title, rows))
    if sum(len(rows) for _t, rows in groups) < 10:
        raise SystemExit("best sellers: fewer than 10 store rows in data/sales.json")
    _write_best(ns, groups, linked)
    family = _family_deals(ns)
    sets = gift_rows(ns, sales)
    _write_family(ns, family, sets)
    _write_winner_hubs(ns, sets)
    _write_sets(ns, sets)
    home = os.path.join(ns["OUT"], "index.html")
    text = open(home, encoding="utf-8").read()
    if text.count(MARK) != 1:
        raise SystemExit("homepage is missing the sales section mark")
    # Keep this off article.card. The homepage audit requires every card to use the deal-grid price markup.
    best_bits = []
    for row, href, _new in linked:
        if not href or _money(row.get("price")) is None:
            continue
        if not ns["price_is_current"](row.get("checked")):
            continue
        best_bits.append(
            f"<li><a href='{ns['PREFIX']}{href}'>{ns['e'](_label(row))}</a> "
            f"· ${row['price']:.2f} at {ns['e'](row.get('store') or '')}</li>"
        )
        if len(best_bits) >= 6:
            break
    block = (
        "<section class='box'><h2 style='margin-top:0'>Best sellers</h2>"
        + f"<ol>{''.join(best_bits)}</ol>"
        + f"<p><a href='{ns['PREFIX']}{BEST_HREF}'>All best sellers</a></p></section>"
        + (("<details class='home-more'><summary>Biggest price drops today</summary>" + _price_drops(ns) + "</details>") if _price_drops(ns) else "")
    )
    line_bits = []
    if family:
        orders = ns.get("_deal_orders")
        lead = max(family, key=lambda d: ((orders(d) if callable(orders) else 0), -d["price"]))
        line_bits.append(
            "<section class='box'><h2 style='margin-top:0'>Jean Paul Gaultier Le Male</h2>"
            f"<p><a href='{ns['PREFIX']}{FAMILY_HREF}'>{ns['e'](ns['fullname'](lead))}</a> is "
            f"${lead['price']:.2f} for {ns['e'](ns['sz'](lead.get('size') or ''))} at {ns['e'](lead['retailer'])}. "
            f"<a href='{ns['PREFIX']}{FAMILY_HREF}'>Compare the Le Male line</a>.</p></section>"
        )
    for hub in _WINNER_HUBS:
        if hub["slug"] not in _PRICED_HUBS:
            continue
        priced = _hub_deals(ns, hub)
        if not priced:
            continue
        orders = ns.get("_deal_orders")
        lead = max(priced, key=lambda d: ((orders(d) if callable(orders) else 0), -d["price"]))
        href = f"/{hub['slug']}/"
        line_bits.append(
            f"<section class='box'><h2 style='margin-top:0'>{ns['e'](hub['product'])}</h2>"
            f"<p><a href='{ns['PREFIX']}{href}'>{ns['e'](ns['fullname'](lead))}</a> is "
            f"${lead['price']:.2f} for {ns['e'](ns['sz'](lead.get('size') or ''))} at {ns['e'](lead['retailer'])}. "
            f"<a href='{ns['PREFIX']}{href}'>Compare the {ns['e'](hub['short'])} line</a>.</p></section>"
        )
    if line_bits:
        block += "<details class='home-more'><summary>Brand lines</summary>" + "".join(line_bits) + "</details>"
    fresh_sets = [r for r in sets if ns["price_is_current"](r.get("checked")) and _money(r.get("price")) is not None]
    if sets:
        price = _money(fresh_sets[0].get("price")) if fresh_sets else None
        price_bit = f" from ${price:.2f}" if price is not None else ""
        block += (
            "<section class='box'><h2 style='margin-top:0'>Fragrance gift sets</h2>"
            f"<p><a href='{ns['PREFIX']}{SETS_HREF}'>Holiday gift sets</a>{price_bit} "
            "from FragranceShop and FragranceNet, largest savings first when the store listed a compare-at price.</p></section>"
        )
    open(home, "w", encoding="utf-8").write(text.replace(MARK, block, 1))
    _sync_pins(ns, linked)
    print(f"sales pages: {added} new deal pages")
    return added


def apply_links(ns):
    """Homepage, cologne, brand, and Le Male deal pages point at the family hub."""
    rels = [
        "index.html",
        "men/index.html",
        "black-friday/index.html",
        "black-friday-cologne-deals/index.html",
        "cyber-monday-fragrance-deals/index.html",
        "cyber-monday-cologne-deals/index.html",
        "brands/jean-paul-gaultier/index.html",
        "black-friday/jean-paul-gaultier/index.html",
        "best/le-male-le-parfum-deal/index.html",
        "best/le-male-elixir-deal/index.html",
        "best/ultra-male-deal/index.html",
    ]
    for deal in ns["deals"]:
        name = f"{deal.get('brand') or ''} {deal.get('name') or ''}".lower()
        if "le male" in name or "ultra male" in name or "le beau" in name:
            rels.append(f"fragrance/{_deal_slug(ns, deal)}/index.html")
    seen = set()
    for rel in rels:
        if rel in seen:
            continue
        seen.add(rel)
        _splice(ns, rel, FAMILY_HREF, "Jean Paul Gaultier Le Male deals")
    _link_winner_hubs(ns)


def _link_winner_hubs(ns):
    """Homepage, women's, brand, deal, and Christmas gift-for-her pages. A missing file is skipped."""
    for hub in _WINNER_HUBS:
        if hub["slug"] not in _PRICED_HUBS:
            continue
        href = f"/{hub['slug']}/"
        label = f"All {hub['short']} deals"
        rels = [
            "index.html",
            "best-sellers/index.html",
            f"brands/{hub['brand_href'].strip('/').split('/')[-1]}/index.html",
            f"black-friday/{hub['brand_href'].strip('/').split('/')[-1]}/index.html",
        ]
        rels.extend(hub.get("extra_rels") or ["women/index.html"])
        for deal in ns["deals"]:
            if _bottle_ok(deal) and hub["match"](_deal_name(deal)):
                rels.append(f"fragrance/{_deal_slug(ns, deal)}/index.html")
        gifts = os.path.join(ns["OUT"], "gifts")
        if os.path.isdir(gifts):
            for name in os.listdir(gifts):
                low = name.lower()
                named = low in (
                    "la-vie-est-belle-christmas-gifts",
                    "good-girl-perfume-gift-deals",
                    "christmas-fragrance-gifts-for-her",
                    "christmas-perfume-gifts-for-her-under-100",
                )
                wanted = hub.get("gift_slugs")
                if wanted:
                    if low in wanted:
                        rels.append(f"gifts/{name}/index.html")
                elif named or ("christmas" in low and "for-her" in low):
                    rels.append(f"gifts/{name}/index.html")
        seen = set()
        for rel in rels:
            if rel in seen:
                continue
            seen.add(rel)
            _splice(ns, rel, href, label)
    _write_notes_hubs(ns)
    _link_notes_hubs(ns)


# RM-17 notes hubs. A bottle is listed only when its official note line names
# that note and the line has an https brand or retailer source. A missing SKU
# is skipped. Prices come from data/deals.json. Nothing here invents a note.
_NOTE_BOTTLES = (
    {
        "label": "Le Male",
        "test": lambda n: "le male" in n and "le parfum" not in n and "elixir" not in n and "ultra" not in n and "le beau" not in n,
        "notes": "Mint, lavender, and vanilla.",
        "source": "https://www.jeanpaulgaultier.com/us/en_US/p/range-le-male/le-male-eau-de-toilette-000000000065241565",
        "cite": "Jean Paul Gaultier",
        "keys": ("mint", "lavender", "vanilla"),
    },
    {
        "label": "Le Male Le Parfum",
        "test": lambda n: "le male le parfum" in n,
        "notes": "Cardamom, lavender and iris, and vanilla.",
        "source": "https://www.jeanpaulgaultier.com/us/en_US/p/range-le-male/le-male-le-parfum-eau-de-parfum-intense-000000000065156533",
        "cite": "Jean Paul Gaultier",
        "keys": ("cardamom", "lavender", "vanilla"),
    },
    {
        "label": "Le Male Elixir",
        "test": lambda n: "le male" in n and "elixir" in n,
        "notes": "Lavender, tonka bean, and benzoin.",
        "source": "https://www.jeanpaulgaultier.com/us/en_US/p/range-le-male-elixir/le-male-elixir-parfum-000000000065241566",
        "cite": "Jean Paul Gaultier",
        "keys": ("lavender",),
    },
    {
        "label": "Ultra Male",
        "test": lambda n: "ultra male" in n,
        "notes": "Black lavender, pear, and woody vanilla.",
        "source": "https://www.jeanpaulgaultier.com/us/en_US/p/range-le-male/ultra-male-eau-de-toilette-intense-000000000065119981",
        "cite": "Jean Paul Gaultier",
        "keys": ("lavender", "vanilla"),
    },
    {
        "label": "Good Girl Blush",
        "test": lambda n: "good girl blush" in n,
        "notes": "Bergamot, bitter almond, ylang-ylang, peony, vanilla, and tonka bean.",
        "source": "https://www.carolinaherrera.com/us/en/p-fragrance/good-girl-blush",
        "cite": "Carolina Herrera",
        "keys": ("vanilla",),
    },
    {
        "label": "Very Good Girl",
        "test": lambda n: "very good girl" in n,
        "notes": "Red currant, lychee, rose, lily, vanilla bourbon, and vetiver.",
        "source": "https://www.carolinaherrera.com/us/en/p-fragrance/very-good-girl",
        "cite": "Carolina Herrera",
        "keys": ("vanilla",),
    },
    {
        "label": "La Vie Est Belle",
        "test": lambda n: "vie est belle" in n and not any(x in n for x in ("elixir", "l'eau", "leau", "intens", "soleil", "iris absolu", "en rose")),
        "notes": "Iris, patchouli, vanilla, and spun sugar.",
        "source": "https://www.lancome-usa.com/fragrance/fragrance-by-collection/la-vie-est-belle/la-vie-est-belle-eau-de-parfum/100606.html",
        "cite": "Lancôme",
        "keys": ("vanilla",),
    },
    {
        "label": "Replica Jazz Club",
        "test": lambda n: "jazz club" in n,
        "notes": "Top notes: pink pepper essence, primofiore lemon oil, neroli oil. Middle notes: rum absolute, clary sage oil, java vetiver oil. Base notes: styrax resin, tobacco leaf absolute, vanilla bean CO2.",
        "source": "https://www.maisonmargiela.com/en-us/replica-jazz-club-eau-de-toilette-%7C-maison-margiela-S33YX0016S10930001.html",
        "cite": "Maison Margiela",
        "keys": ("vanilla",),
    },
    {
        "label": "Replica Afternoon Delight",
        "test": lambda n: "afternoon delight" in n,
        "notes": "The uplifting aroma of warm madeleines fills the air. This blends with the creamy and woody notes of Sandalwood, while the deliciousness of Madagascan Vanilla Pod lingers in the fragrance.",
        "source": "https://www.maisonmargiela.com/en-us/replica-afternoon-delight-eau-de-toilette-S33YX0190M10105961.html",
        "cite": "Maison Margiela",
        "keys": ("vanilla",),
    },
    {
        "label": "The Most Wanted Intense",
        "test": lambda n: "most wanted" in n and "intense" in n,
        "notes": "Cardamom, distilled from dried bark and seeds. Caramel, evoking burnt sugar, vanilla, or milky notes. A bourbon vanilla and vetiver accord.",
        "source": "https://www.azzaro.com/en/fragrances/azzaro-the-most-wanted",
        "cite": "Azzaro",
        "keys": ("cardamom", "vanilla"),
    },
    {
        "label": "The Most Wanted Parfum",
        "test": lambda n: "most wanted" in n and "parfum" in n and "intense" not in n,
        "notes": "Red ginger, a warm woods accord, and bourbon vanilla.",
        "source": "https://www.fragranceshop.com/product/azzaro-the-most-wanted-cologne-for-men/",
        "cite": "FragranceShop",
        "keys": ("vanilla",),
    },
    {
        "label": "Versace Eros",
        "test": lambda n: "eros" in n and "flame" not in n,
        "notes": "Top: Italian lemon and mandarin, mint oil, candied apple. Heart: geranium flower, clary sage essence, AmberMax. Base: cedarwood, vetiver, patchouli, sandalwood, vanilla.",
        "source": "https://www.versace.com/us/en/men/accessories/fragrances-body-care/eros/eros-edt-50-ml-blue/R740008-R050MLS_RNUL.html",
        "cite": "Versace",
        "keys": ("mint", "vanilla"),
    },
    {
        "label": "Versace Eros Flame",
        "test": lambda n: "eros flame" in n,
        "notes": "Lemon, tangerine, and bitter orange, warmed by black pepper and rosemary, with a base of woods, tonka bean, and vanilla.",
        "source": "https://www.versace.com/us/en/men/accessories/fragrances-body-care/eros-flame/SET_Fragrances_ErosFlame.html",
        "cite": "Versace",
        "keys": ("vanilla",),
    },
    {
        "label": "Black Opium",
        "test": lambda n: "black opium" in n,
        "notes": "Coffee, white flowers, and vanilla.",
        "source": "https://www.yslbeautyus.com/fragrance/womens-fragrances/black-opium/black-opium-eau-de-parfum/252YSL.html",
        "cite": "YSL Beauty",
        "keys": ("vanilla",),
    },
    {
        "label": "Uomo Born In Roma Intense",
        "test": lambda n: "uomo" in n and "born in roma" in n and "intense" in n,
        "notes": "Vanilla bourbon, lavender, and smoked vetiver.",
        "source": "https://www.valentino.com/en-us/product-born-in-roma-intense-eau-de-parfum-spray-100ml-8LD890000_000",
        "cite": "Valentino",
        "keys": ("vanilla", "lavender"),
    },
    {
        "label": "Donna Born In Roma",
        "test": lambda n: "donna" in n and "born in roma" in n,
        "notes": "Italian bergamot, a trilogy of jasmine, vanilla bourbon, and modern woods.",
        "source": "https://www.valentino.com/en-us/product-born-in-roma-for-her-eau-de-parfum-spray-50-ml-8LB040200_000",
        "cite": "Valentino",
        "keys": ("vanilla",),
    },
    {
        "label": "Eilish",
        "test": lambda n: "eilish" in n and "no.2" not in n and "no. 2" not in n and "your turn" not in n,
        "notes": "Top: red berries, mandarin, sugared petals. Middle: vanilla bourbon, soft spices, cocoa. Base: warm musk, creamy woods, tonka.",
        "source": "https://store.billieeilish.com/products/eilish-eau-de-parfum",
        "cite": "Billie Eilish",
        "keys": ("vanilla",),
    },
    {
        "label": "Olympéa",
        "test": lambda n: "olympea" in n or "olympéa" in n,
        "notes": "Jasmine, ginger flower, and vanilla. The page calls the dry-down a salty vanilla.",
        "source": "https://www.rabanne.com/us/en_US/fragrance/p/olympea--000000000065187140",
        "cite": "Rabanne",
        "keys": ("vanilla",),
    },
    {
        "label": "Poême",
        "test": lambda n: "poeme" in n or "poême" in n,
        "notes": "Top: blue Himalayan poppy, lychee blossom. Heart: orange blossom, mimosa, jasmine. Base: vanilla, desert datura flower.",
        "source": "https://www.lancome-usa.com/fragrance/poeme-eau-de-parfum-spray/092025.html",
        "cite": "Lancôme",
        "keys": ("vanilla",),
    },
    {
        "label": "CK One",
        "test": lambda n: "ck one" in n and "everyone" not in n,
        "notes": "Top notes: bergamot, cardamom, pineapple, papaya. Mid notes: jasmine, violet, rose, nutmeg. End notes: musk, amber.",
        "source": "https://www.calvinklein.us/en/ck-one/10740.html",
        "cite": "Calvin Klein",
        "keys": ("cardamom",),
    },
)
_NOTES_HUBS = (
    {
        "slug": "vanilla",
        "key": "vanilla",
        "short": "Vanilla",
        "h1": "Vanilla fragrance deals",
        "lead": "Vanilla is the warm, sweet note shoppers look for on winter nights and date nights. This page lists only bottles that are priced and in stock today, and only when the brand or retailer page names vanilla.",
        "title": "Buy Vanilla Fragrance Deals: From {floor}",
        "meta": "Buy vanilla perfume and cologne from {floor}. Only in-stock bottles whose official notes name vanilla. Checked {when}.",
    },
    {
        "slug": "lavender",
        "key": "lavender",
        "short": "Lavender",
        "h1": "Lavender fragrance deals",
        "lead": "Lavender reads aromatic and clean, and on these bottles it sits with vanilla or woods for cooler weather. This page lists only bottles that are priced and in stock today, and only when the brand page names lavender.",
        "title": "Buy Lavender Fragrance Deals: From {floor}",
        "meta": "Buy lavender cologne and perfume from {floor}. Only in-stock bottles whose official notes name lavender. Checked {when}.",
    },
    {
        "slug": "cardamom",
        "key": "cardamom",
        "short": "Cardamom",
        "h1": "Cardamom fragrance deals",
        "lead": "Cardamom is the fresh-spicy note on these bottles, often next to vanilla or citrus. This page lists only bottles that are priced and in stock today, and only when the brand or retailer page names cardamom.",
        "title": "Buy Cardamom Fragrance Deals: From {floor}",
        "meta": "Buy cardamom cologne from {floor}. Only in-stock bottles whose official notes name cardamom. Checked {when}.",
    },
    {
        "slug": "mint",
        "key": "mint",
        "short": "Mint",
        "h1": "Mint fragrance deals",
        "lead": "Mint is the cool opening on these bottles, often over vanilla or apple. This page lists only bottles that are priced and in stock today, and only when the brand page names mint.",
        "title": "Buy Mint Fragrance Deals: From {floor}",
        "meta": "Buy mint cologne from {floor}. Only in-stock bottles whose official notes name mint. Checked {when}.",
    },
)
_PRICED_NOTES = set()


def _note_spec(deal):
    name = _deal_name(deal)
    for spec in _NOTE_BOTTLES:
        if spec["test"](name) and spec.get("notes") and spec.get("source") and spec.get("cite"):
            return spec
    return None


def _notes_deals(ns, hub):
    orders = ns.get("_deal_orders")
    rows = []
    for deal in ns["deals"]:
        if not _bottle_ok(deal) or _banned(deal):
            continue
        if not ns["price_is_current"](deal.get("checked")):
            continue
        spec = _note_spec(deal)
        if not spec or hub["key"] not in spec["keys"]:
            continue
        rows.append(deal)
    def rank(deal):
        count = orders(deal) if callable(orders) else 0
        return (-count, deal["price"], deal.get("id") or "")
    rows.sort(key=rank)
    return rows


def _write_notes_hub(ns, hub):
    slug = hub["slug"]
    rel = f"notes/{slug}/index.html"
    ns["use_sid"]("best", f"notes-{slug}")
    when = ns["upd_h"]
    family = _notes_deals(ns, hub)
    if not family:
        _PRICED_NOTES.discard(slug)
        title = ns["fit"]([f"{hub['short']} Fragrance Deals", hub["h1"]])
        desc = _fit_meta(ns, [
            f"No in-stock bottle with a cited {hub['key']} note is in today's price check, so this page does not list a price. Checked {when}.",
            f"{hub['short']} deals are not priced in this check. The row comes back when a cited bottle is priced again.",
        ])
        body = (
            f"<h1>{hub['h1']}</h1>"
            f"<p class='sub'>Prices checked {ns['e'](when)}.</p>"
            f"<p>No bottle with a cited {ns['e'](hub['key'])} note has a checked price today. "
            "This page does not keep an old price. The row comes back on the next refresh that prices the bottle.</p>"
            f"<p><a href='{ns['PREFIX']}/men/'>Men's cologne deals</a> · "
            f"<a href='{ns['PREFIX']}/women/'>Women's perfume deals</a></p>"
        )
        ns["page"](rel, title, desc, body, index=False, feed=False, robots="noindex,follow", image=ns["DEFAULT_SHARE"])
        print(f"notes/{slug}: no priced cited bottle, page is noindex")
        return
    _PRICED_NOTES.add(slug)
    lo = min(ns["confirmed_rows"](family) or family, key=lambda d: (d["price"], d.get("id") or ""))
    lead = lo
    floor = f"${lo['price']:.2f}"
    title = ns["fit"]([
        hub["title"].format(floor=floor),
        f"{hub['short']} Deals: From {floor}",
        f"{hub['short']} Deals",
    ])
    desc = _fit_meta(ns, [
        hub["meta"].format(floor=floor, when=when),
        f"Buy {hub['key']} fragrance deals from {floor}. Checked {when}.",
    ])
    if len(title) > 60:
        raise SystemExit(f"notes/{slug}: title is {len(title)} chars ({title})")
    thumb = ns["bottle_thumb"](lead, True)
    rows_html = []
    priced_bits = []
    for deal in family:
        spec = _note_spec(deal)
        href = f"/fragrance/{_deal_slug(ns, deal)}/"
        conc = (deal.get("type") or "").strip() or "—"
        po = ns["per_oz"](deal) if callable(ns.get("per_oz")) else None
        pm = ns["per_ml"](deal) if callable(ns.get("per_ml")) else None
        unit = []
        if po is not None:
            unit.append(f"{ns['unit_money'](po)}/oz")
        if pm is not None:
            unit.append(f"{ns['unit_money'](pm)}/ml")
        po_cell = " · ".join(unit) if unit else "—"
        cite = f"<a href='{ns['e'](spec['source'])}' rel='noopener'>{ns['e'](spec['cite'])}</a>"
        buy = ns["ext_a"](deal["url"], f"Buy at {ns['e'](deal['retailer'])}", cls="btn", placement="table", product=_deal_slug(ns, deal))
        rows_html.append(
            "<tr>"
            f"<td><a href='{ns['PREFIX']}{href}'>{ns['e'](spec['label'])}</a> · {ns['e'](ns['sz'](deal.get('size') or ''))}</td>"
            f"<td>{ns['e'](conc)}</td>"
            f"<td><b class='price'>${deal['price']:.2f}</b> <span class='meta'>at {ns['e'](deal['retailer'])}</span>{_stock_bit(ns, deal)}</td>"
            f"<td>{ns['e'](po_cell)}</td>"
            f"<td>{ns['e'](spec['notes'])} {cite}</td>"
            f"<td>{buy}</td>"
            "</tr>"
        )
        priced_bits.append(f"{spec['label']} {ns['sz'](deal.get('size') or '')} ${deal['price']:.2f}".strip())
    others = []
    for other in _NOTES_HUBS:
        if other["slug"] == slug:
            continue
        if other["slug"] in _PRICED_NOTES or True:
            others.append(f"<a href='{ns['PREFIX']}/notes/{other['slug']}/'>{ns['e'](other['short'])} notes</a>")
    faqs = [
        (
            f"Which {hub['key']} bottles are priced here?",
            f"This check prices {', '.join(priced_bits)}. A bottle that leaves the price check is dropped from the table. This page does not keep that old price.",
        ),
        (
            "Where do the notes come from?",
            f"Each row links the brand or retailer page for that bottle. A bottle is listed only when that page names {hub['key']}. This site does not add a note the source did not list, and it does not add a rating.",
        ),
        (
            f"What is the lowest {hub['key']} price in this check?",
            f"The lowest price in the table is {floor} for {ns['fullname'](lo)} ({ns['sz'](lo.get('size') or '')}) at {lo['retailer']}. Checked {ns['checked_h'](lo.get('checked'))}.",
        ),
    ]
    shown = []
    offers = []
    for deal in family:
        if ns["row_freshness"](deal.get("checked")) == "hide":
            continue
        item = dict(deal, store=deal.get("retailer"))
        item["_until"] = ns["PRICE_UNTIL"]
        shown.append(item)
        node = _offer_ld(item, ns)
        if not node:
            continue
        node["priceValidUntil"] = ns["PRICE_UNTIL"]
        offers.append(node)
    blocks = []
    if offers:
        prices = [float(o["price"]) for o in offers]
        blocks.append({
            "@context": "https://schema.org",
            "@type": "Product",
            "name": f"{hub['short']} fragrance deals",
            "offers": {
                "@type": "AggregateOffer",
                "lowPrice": f"{min(prices):.2f}",
                "highPrice": f"{max(prices):.2f}",
                "offerCount": len(offers),
                "priceCurrency": "USD",
                "offers": offers,
            },
        })
    ld = _list_ld(f"{hub['short']} fragrance deals", shown, ns)
    if ld:
        blocks.append(ld)
    blocks.append(ns["faqld"](faqs))
    bits = [
        f"<h1>{hub['h1']}</h1>",
        f"<p class='sub'>Only in-stock bottles with a cited {ns['e'](hub['key'])} note. Prices checked {ns['e'](when)}.</p>",
        f"{ns['_price_card_open']('lead-offer', thumb)}"
        f"<p class='lead-name'><b>{ns['e'](ns['fullname'](lead))}</b> · {ns['e'](ns['sz'](lead.get('size') or ''))}</p>"
        f"<p class='lead-price'><span class='price'>${lead['price']:.2f}</span> <span class='meta'>at {ns['e'](lead['retailer'])}</span>"
        + (ns["unit_bits"](lead) if callable(ns.get("unit_bits")) else "")
        + "</p>"
        + _stock_bit(ns, lead)
        + ns["ext_a"](lead["url"], f"Buy at {ns['e'](lead['retailer'])}", cls="btn", style="max-width:340px", placement="cta", product=_deal_slug(ns, lead))
        + "</div>",
        _hott_deal_callout(ns, family),
        f"<p>{ns['e'](hub['lead'])} The list is built from today's price check. A bottle with no cited source is left off.</p>",
        "<h2>Compare cited bottles</h2>"
        "<table><thead><tr><th>Bottle</th><th>Concentration</th><th>Our price</th><th>$/oz · $/ml</th><th>Official notes</th><th>Buy</th></tr></thead><tbody>"
        + "".join(rows_html)
        + "</tbody></table>",
        "<p>The price and size are this price check. Each note line is quoted from the linked page. Per ounce and per millilitre divide that checked price by the parsed size. The retailer's checkout price governs.</p>",
        "<p class='chips'>" + "".join(others) + f"<a href='{ns['PREFIX']}/best-sellers/'>Best sellers</a></p>",
    ]
    body = "".join(bits) + ns["faqhtml"](faqs)
    if "aggregateRating" in body or "reviewCount" in body or "aggregateRating" in json.dumps(blocks):
        raise SystemExit(f"notes/{slug}: a rating was added")
    extra = ns["share_kwargs"](lead)
    ns["page"](rel, title, desc, body, blocks, feed=True,
               image=extra.get("image"), image_alt=extra.get("image_alt"), price=extra.get("price"))
    print(f"notes/{slug}: {len(family)} bottles, title {len(title)} chars, meta {len(desc)} chars")


def _write_notes_hubs(ns):
    _PRICED_NOTES.clear()
    for hub in _NOTES_HUBS:
        try:
            _write_notes_hub(ns, hub)
        except SystemExit:
            raise
        except Exception as exc:
            slug = hub["slug"]
            _PRICED_NOTES.discard(slug)
            print(f"notes/{slug}: skipped after an error ({exc})")
            ns["page"](
                f"notes/{slug}/index.html",
                f"{hub['short']} Fragrance Deals",
                _fit_meta(ns, [f"{hub['short']} deals could not be priced from this check. This page does not keep an old price."]),
                f"<h1>{hub['h1']}</h1><p>This page could not read a current price, so it does not list one.</p>",
                index=False, feed=False, robots="noindex,follow", image=ns["DEFAULT_SHARE"],
            )


def _notes_rail(ns, rel, hubs):
    path = os.path.join(ns["OUT"], rel)
    if not os.path.isfile(path) or not hubs:
        return
    text = open(path, encoding="utf-8").read()
    if "/notes/" in text:
        return
    anchors = "".join(
        f"<a href='{ns['PREFIX']}/notes/{hub['slug']}/'>{ns['e'](hub['short'])} notes</a>"
        for hub in hubs
    )
    block = f"<p class='chips'>{anchors}</p>"
    if rel == "index.html":
        chips = re.search(r"<p class='chips home-chips' id='home-chips'>.*?</p>", text, re.S)
        lead = re.search(r"<div class='lead-offer'>.*?</div>", text, flags=re.S)
        anchor = chips or lead
        if not anchor:
            return
        text = text[:anchor.end()] + block + text[anchor.end():]
    else:
        match = re.search(r"<p class='sub'>.*?</p>", text, re.S)
        if match:
            text = text[:match.end()] + block + text[match.end():]
        else:
            h1 = re.search(r"</h1>", text)
            if not h1:
                return
            text = text[:h1.end()] + block + text[h1.end():]
    open(path, "w", encoding="utf-8").write(text)


def _link_notes_hubs(ns):
    priced = [hub for hub in _NOTES_HUBS if hub["slug"] in _PRICED_NOTES]
    if not priced:
        return
    for rel in ("index.html", "men/index.html", "women/index.html", "best-sellers/index.html"):
        _notes_rail(ns, rel, priced)
    for deal in ns["deals"]:
        spec = _note_spec(deal)
        if not spec:
            continue
        hubs = [hub for hub in priced if hub["key"] in spec["keys"]]
        if not hubs:
            continue
        _notes_rail(ns, f"fragrance/{_deal_slug(ns, deal)}/index.html", hubs)
