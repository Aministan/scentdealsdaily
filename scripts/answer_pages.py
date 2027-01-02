#!/usr/bin/env python3
"""Answer-page upgrades and /answers/ pages built from the tracked catalog.

Prices come from the fragrance and gift rows already loaded by the build
(data/deals.json, plus current attached store prices on those rows) and from
data/price-history.json for 60-day lows. This module does not fetch a store
or an affiliate tracking URL. A page with no current offers is not written.
"""
from __future__ import annotations

import os
import re

import cheapest_pages

FL_OZ_ML = 29.5735295625
UPGRADED = ("dior-sauvage", "black-opium", "versace-eros")
VALUE_SLUG = "100ml-vs-50ml-perfume-value"
GIFTS_SLUG = "best-mens-fragrance-gift-sets-under-100"
VALUE_PATH = f"/answers/{VALUE_SLUG}/"
GIFTS_PATH = f"/answers/{GIFTS_SLUG}/"
SET_MARKERS = (
    "gift set",
    "giftset",
    "tester",
    "coffret",
    "miniature set",
    "piece set",
    "pc gift",
)
GIFT_HUBS = (
    "gifts/index.html",
    "gifts/for-him/index.html",
    "gifts/holiday-gift-sets/index.html",
    "gifts/christmas-gift-sets-for-men-under-100/index.html",
    "gifts/christmas-cologne-gift-sets/index.html",
    "fragrance-gift-sets/index.html",
)

BUILT = []
PLAN = {}


def _norm(text):
    return cheapest_pages._norm(text)


def _oz(size):
    match = re.search(r"(\d+(?:\.\d+)?)\s*(?:fl\.?\s*)?oz\b", str(size or ""), re.I)
    if match:
        return float(match.group(1))
    match = re.search(r"(\d+(?:\.\d+)?)\s*ml\b", str(size or ""), re.I)
    if match:
        return float(match.group(1)) / FL_OZ_ML
    return None


def _ml(size):
    oz = _oz(size)
    if oz is None:
        match = re.search(r"(\d+(?:\.\d+)?)\s*ml\b", str(size or ""), re.I)
        return float(match.group(1)) if match else None
    match = re.search(r"(\d+(?:\.\d+)?)\s*ml\b", str(size or ""), re.I)
    if match:
        return float(match.group(1))
    return oz * FL_OZ_ML


def _is_set(row):
    if not isinstance(row, dict):
        return False
    blob = _norm(" ".join(str(row.get(key) or "") for key in ("name", "type", "size", "kind")))
    return any(marker in blob for marker in SET_MARKERS)


def _is_small(size):
    oz = _oz(size)
    ml = _ml(size)
    if oz is not None and 1.55 <= oz <= 1.75:
        return True
    return ml is not None and 48.0 <= ml <= 52.0


def _is_large(size):
    oz = _oz(size)
    ml = _ml(size)
    if oz is not None and 3.25 <= oz <= 3.45:
        return True
    return ml is not None and 95.0 <= ml <= 105.0


def _is_90(size):
    oz = _oz(size)
    ml = _ml(size)
    if oz is not None and 2.95 <= oz <= 3.05:
        return True
    return ml is not None and 88.0 <= ml <= 92.0


def _build_date(ns):
    raw = ""
    data = ns.get("D")
    if isinstance(data, dict):
        raw = data.get("updated") or ""
    if callable(ns.get("checked_date")):
        return ns["checked_date"](raw)
    return str(raw)[:10]


def _money(price):
    return f"${float(price):.2f}"


def _pct(value):
    rounded = round(float(value), 1)
    if abs(rounded - round(rounded)) < 0.05:
        return str(int(round(rounded)))
    return f"{rounded:.1f}"


def _unit(value):
    return f"${float(value):.2f}"


def _has_shipping(row):
    if not isinstance(row, dict):
        return False
    for key in ("shipping", "ship", "shipping_cost", "ship_cost"):
        value = row.get(key)
        if isinstance(value, (int, float)) and not isinstance(value, bool) and value >= 0:
            return True
    return False


def _shipping_amount(row):
    if not isinstance(row, dict):
        return None
    for key in ("shipping", "ship", "shipping_cost", "ship_cost"):
        value = row.get(key)
        if isinstance(value, (int, float)) and not isinstance(value, bool) and value >= 0:
            return round(float(value), 2)
    return None


def _faq_html(ns, faqs):
    e = ns["e"]
    bits = ["<section class='box'><h2 style='margin-top:0'>FAQ</h2>"]
    for question, answer, extra in faqs:
        bits.append(f"<h3>{e(question)}</h3><p>{e(answer)}</p>")
        if extra:
            bits.append(extra)
    bits.append("</section>")
    return "".join(bits)


def _faq_pairs(faqs):
    return [(question, answer) for question, answer, _extra in faqs]


def _how_we_check(ns):
    prefix = ns["PREFIX"]
    return (
        f"<p>How we check: prices on this page are the current tracked store checks. "
        f"<a href='{prefix}/how-we-check-prices/'>How we check prices</a>.</p>"
    )


def _history_block(ns, info):
    low = info.get("low") if isinstance(info, dict) else None
    if not low:
        return ""
    day = ns["_history_day"](low["date"]) if callable(ns.get("_history_day")) else low["date"]
    return (
        "<h2>60-day low</h2>"
        f"<p>60-day low: <b>${float(low['price']):.2f}</b> at {ns['e'](low['merchant'])} "
        f"on {ns['e'](day)}.</p>"
    )


def _related(ns, links):
    prefix = ns["PREFIX"]
    items = []
    for href, label in links:
        if not href or not label:
            continue
        path = href if href.startswith("/") else f"/{href}"
        items.append(f"<li><a href='{prefix}{path}'>{ns['e'](label)}</a></li>")
    if not items:
        return ""
    return "<h2>Related</h2><ul>" + "".join(items) + "</ul>"


def _offer_rows(info, gift_rows=None):
    rows = []
    for item in info.get("sizes") or []:
        for offer in item.get("offers") or []:
            rows.append({
                "offer": offer,
                "row": item["row"],
                "slug": item["slug"],
                "gift": False,
                "size": offer.get("size") or item["row"].get("size") or "",
            })
    for gift in gift_rows or []:
        rows.append(gift)
    return rows


def _table_html(ns, rows, caption="Tracked offers"):
    if not rows:
        return ""
    e = ns["e"]
    ext_a = ns["ext_a"]
    sz = ns["sz"]
    checked_h = ns["checked_h"]
    show_ship = any(_has_shipping(item["row"]) or _has_shipping(item["offer"]) for item in rows)
    head = "<th>Store</th><th>Size</th><th>Price</th><th>Checked date</th>"
    if show_ship:
        head += "<th>Shipping</th><th>Total</th>"
    body = []
    solo_prices = [item["offer"]["price"] for item in rows if not item.get("gift")]
    low = min(solo_prices) if solo_prices else None
    for item in rows:
        offer = item["offer"]
        badge = ""
        if low is not None and not item.get("gift") and abs(offer["price"] - low) < 0.009:
            badge = " <span class=badge>lowest</span>"
        size = sz(item.get("size") or "")
        if item.get("gift"):
            size = f"Gift set · {size}" if size else "Gift set"
        cells = (
            f"<td>{ext_a(offer['url'], e(offer['retailer']), placement='table', product=item.get('slug') or '')}{badge}</td>"
            f"<td>{e(size)}</td>"
            f"<td><b>${offer['price']:.2f}</b></td>"
            f"<td class=meta>{e(checked_h(offer.get('checked')))}</td>"
        )
        if show_ship:
            ship = _shipping_amount(item["offer"])
            if ship is None:
                ship = _shipping_amount(item["row"])
            if ship is None:
                cells += "<td></td><td></td>"
            else:
                cells += f"<td>${ship:.2f}</td><td>${offer['price'] + ship:.2f}</td>"
        body.append(f"<tr>{cells}</tr>")
    return (
        f"<h2>{e(caption)}</h2>"
        f"<table><thead><tr>{head}</tr></thead><tbody>{''.join(body)}</tbody></table>"
        "<p class=meta>Only current checked prices are listed. A store or size that left the catalog is left off.</p>"
    )


def _product_ld(ns, info, rows):
    nodes = []
    for item in rows:
        if item.get("gift"):
            continue
        nodes.append(cheapest_pages._offer_node(ns, item["offer"], item["row"]))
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
    brand = (info["primary_row"].get("brand") or spec.get("brand") or "").strip()
    canon = ns.get("canon")
    if callable(canon) and brand:
        try:
            brand = canon(brand)
        except Exception:
            pass
    if brand:
        product["brand"] = {"@type": "Brand", "name": brand}
    return product


def _conc_label(row):
    blob = _norm(f"{row.get('type') or ''} {row.get('name') or ''}")
    if "eau de parfum" in blob or re.search(r"\bedp\b", blob):
        return "Eau de Parfum", "EDP"
    if "eau de toilette" in blob or re.search(r"\bedt\b", blob):
        return "Eau de Toilette", "EDT"
    if "parfum" in blob:
        return "Parfum", "Parfum"
    kind = (row.get("type") or "").strip()
    return kind or "fragrance", kind or "fragrance"


def _size_label(size):
    text = re.sub(r"\s+", " ", str(size or "")).strip().rstrip(".")
    oz = _oz(size)
    ml = _ml(size)
    if oz is not None and 3.25 <= oz <= 3.45:
        return f"100ml ({text})"
    if oz is not None and 2.95 <= oz <= 3.05:
        return f"90ml ({text})"
    if oz is not None and 1.55 <= oz <= 1.75:
        return f"50ml ({text})"
    if ml is not None:
        return f"{int(round(ml))}ml ({text})" if text else f"{int(round(ml))}ml"
    return text


def _sizes_tracked(rows):
    seen = []
    for item in rows:
        label = cheapest_pages_sz(item.get("size"))
        if label and label not in seen:
            seen.append(label)
    return seen


def cheapest_pages_sz(size):
    return re.sub(r"\s+", " ", str(size or "")).strip().rstrip(".")


def _gift_offers(ns, row):
    offers = cheapest_pages.current_offers(ns, row)
    if offers:
        return offers
    # Gift rows sometimes carry one store price without a comps list.
    price = cheapest_pages._current_price(ns, row.get("price"))
    store = (row.get("retailer") or "").strip()
    href = (row.get("url") or "").strip()
    if price is None or not store or not href:
        return []
    if store not in cheapest_pages.APPROVED_STORES:
        return []
    if row.get("in_stock") is False:
        return []
    if not cheapest_pages._stamp_current(ns, row.get("checked")):
        return []
    return [{
        "retailer": store,
        "price": price,
        "url": href,
        "checked": row.get("checked") or "",
        "size": row.get("size") or "",
    }]


def _gift_rows(ns):
    data = ns.get("D") if isinstance(ns.get("D"), dict) else {}
    rows = []
    for row in data.get("gifts") or []:
        if isinstance(row, dict):
            rows.append(row)
    return rows


def _eros_gifts(ns):
    found = []
    for row in _gift_rows(ns):
        blob = _norm(f"{row.get('brand') or ''} {row.get('name') or ''}")
        if "versace" not in blob or "eros" not in blob:
            continue
        if "flame" in blob or "pour femme" in blob:
            continue
        if not _is_set(row):
            continue
        offers = _gift_offers(ns, row)
        if not offers:
            continue
        found.append({"row": row, "offers": offers})
    return found


def _gift_slug(ns, row):
    maker = ns.get("frag_slug") if isinstance(ns, dict) else None
    if callable(maker):
        return maker(row) or ""
    blob = f"{row.get('brand') or ''} {row.get('name') or ''}"
    return re.sub(r"[^a-z0-9]+", "-", blob.lower()).strip("-")


def _gift_table_rows(ns, gifts):
    rows = []
    for item in gifts:
        slug = _gift_slug(ns, item["row"])
        for offer in item["offers"]:
            rows.append({
                "offer": offer,
                "row": item["row"],
                "slug": slug,
                "gift": True,
                "size": offer.get("size") or item["row"].get("size") or "",
            })
    return rows


def _solo_100(rows):
    for item in rows:
        if item.get("gift"):
            continue
        if _is_large(item.get("size")):
            return True
    return False


def plan(ns, collected):
    """Decide which answer pages the current catalog can support."""
    PLAN.clear()
    value = _value_rows(ns)
    gifts = _mens_gift_sets(ns)
    PLAN["value"] = value
    PLAN["gifts"] = gifts
    PLAN["value_ok"] = len(value) >= 5
    PLAN["gifts_ok"] = len(gifts) >= 3
    ns["ANSWER_PLAN"] = dict(PLAN)
    print(
        f"answer plan: {len(value)} size pairs, {len(gifts)} men's gift sets under $100"
    )
    return PLAN


def _value_rows(ns):
    groups = {}
    for rel, row in ns.get("FRAGRANCE_PAGES") or []:
        if not isinstance(row, dict) or _is_set(row):
            continue
        offers = cheapest_pages.current_offers(ns, row)
        if not offers:
            continue
        size = row.get("size") or offers[0].get("size") or ""
        bucket = "small" if _is_small(size) else "large" if _is_large(size) else ""
        if not bucket:
            continue
        conc = _conc_label(row)[1]
        key = (_norm(row.get("brand")), _norm(row.get("name")), conc)
        slot = groups.setdefault(key, {"small": [], "large": [], "row": row, "rel": rel})
        winner = min(offers, key=lambda item: (item["price"], item["retailer"]))
        ml = _ml(winner.get("size") or size)
        if not ml:
            continue
        slot[bucket].append({
            "rel": rel,
            "row": row,
            "offer": winner,
            "size": winner.get("size") or size,
            "ml": ml,
            "per_ml": winner["price"] / ml,
        })
        if rel.startswith("fragrance/") and not slot.get("rel"):
            slot["rel"] = rel
    rows = []
    cheapest_slugs = {
        spec["frag"]: spec["slug"]
        for spec in cheapest_pages.BOTTLES
    }
    for key, slot in groups.items():
        if not slot["small"] or not slot["large"]:
            continue
        small = min(slot["small"], key=lambda item: (item["per_ml"], item["offer"]["price"]))
        large = min(slot["large"], key=lambda item: (item["per_ml"], item["offer"]["price"]))
        if small["per_ml"] <= 0:
            continue
        saving = (small["per_ml"] - large["per_ml"]) / small["per_ml"] * 100.0
        # Recompute from the same rounded $/ml figures the table prints.
        small_u = round(small["per_ml"], 2)
        large_u = round(large["per_ml"], 2)
        if small_u <= 0:
            continue
        saving = (small_u - large_u) / small_u * 100.0
        row = small["row"]
        label = f"{row.get('brand') or ''} {row.get('name') or ''}".strip()
        frag = ""
        rel = small.get("rel") or large.get("rel") or ""
        if rel.startswith("fragrance/"):
            frag = rel.split("/")[1]
        href = f"/fragrance/{frag}/" if frag else ""
        cheap = cheapest_slugs.get(frag)
        if cheap and os.path.isfile(os.path.join(ns["OUT"], f"cheapest/{cheap}/index.html")):
            href = f"/cheapest/{cheap}/"
        rows.append({
            "label": label,
            "href": href,
            "small": small,
            "large": large,
            "small_u": small_u,
            "large_u": large_u,
            "saving": saving,
        })
    rows.sort(key=lambda item: item["label"].lower())
    return rows


def _mens_gift_sets(ns):
    found = []
    for row in _gift_rows(ns):
        if not _is_set(row):
            continue
        gender = _norm(row.get("gender"))
        if gender not in ("men", "unisex", "male"):
            continue
        offers = _gift_offers(ns, row)
        if not offers:
            continue
        winner = min(offers, key=lambda item: (item["price"], item["retailer"]))
        if winner["price"] >= 100:
            continue
        found.append({"row": row, "offer": winner, "offers": offers})
    found.sort(key=lambda item: (item["offer"]["price"], item["row"].get("name") or ""))
    return found


def _sauvage_h1(info):
    row = info["primary_row"]
    conc_long, conc_short = _conc_label(row)
    size = info["winner"].get("size") or row.get("size") or ""
    size_bit = _size_label(size)
    return f"Cheapest Place to Buy Dior Sauvage {conc_long} {size_bit} Right Now"


def _sauvage_answer(ns, info, rows):
    solo = [item for item in rows if not item.get("gift")]
    winner = min(solo, key=lambda item: (item["offer"]["price"], item["offer"]["retailer"]))
    row = info["primary_row"]
    _long, conc_short = _conc_label(row)
    size = winner.get("size") or row.get("size") or ""
    if _is_large(size):
        size_bit = "100ml"
    elif _is_90(size):
        size_bit = "90ml"
    elif _is_small(size):
        size_bit = "50ml"
    else:
        ml = _ml(size)
        size_bit = f"{int(round(ml))}ml" if ml else cheapest_pages_sz(size)
    return (
        f"As of {_build_date(ns)}, the cheapest tracked price for Dior Sauvage "
        f"{conc_short} {size_bit} is {_money(winner['offer']['price'])} at {winner['offer']['retailer']}."
    ), winner


def _black_answer(ns, rows):
    ninety = [item for item in rows if not item.get("gift") and _is_90(item.get("size"))]
    if not ninety:
        return None, None
    winner = min(ninety, key=lambda item: (item["offer"]["price"], item["offer"]["retailer"]))
    return (
        f"As of {_build_date(ns)}, the cheapest tracked price for Black Opium 90ml "
        f"is {_money(winner['offer']['price'])} at {winner['offer']['retailer']}."
    ), winner


def _eros_answer(ns, rows):
    solo = [item for item in rows if not item.get("gift")]
    if not solo:
        return None, None
    winner = min(solo, key=lambda item: (item["offer"]["price"], item["offer"]["retailer"]))
    size = cheapest_pages_sz(winner.get("size") or "")
    return (
        f"As of {_build_date(ns)}, the cheapest tracked Versace Eros is "
        f"{_money(winner['offer']['price'])} for {size} at {winner['offer']['retailer']}."
    ), winner


def _sauvage_faqs(ns, info, rows, answer):
    sizes = _sizes_tracked(rows)
    size_text = ", ".join(sizes) if sizes else "none"
    _long, conc_short = _conc_label(info["primary_row"])
    edt_rows = []
    for rel, row in ns.get("FRAGRANCE_PAGES") or []:
        if not cheapest_pages._matches(info["spec"], row):
            continue
        blob = _norm(f"{row.get('type') or ''} {row.get('name') or ''}")
        if "eau de toilette" in blob or re.search(r"\bedt\b", blob):
            offers = cheapest_pages.current_offers(ns, row)
            if offers:
                edt_rows.append((row, offers))
    if edt_rows:
        edt_bits = []
        for row, offers in edt_rows:
            low = min(offers, key=lambda item: item["price"])
            edt_bits.append(
                f"{cheapest_pages_sz(row.get('size'))} at {_money(low['price'])} at {low['retailer']}"
            )
        edt_answer = (
            f"This page prices the tracked {conc_short}. A tracked Eau de Toilette listing is "
            + "; ".join(edt_bits)
            + "."
        )
    else:
        edt_answer = (
            f"This page prices the tracked {conc_short}. No current Eau de Toilette listing "
            f"for Dior Sauvage is in this check."
        )
    value_extra = ""
    if PLAN.get("value_ok"):
        value_answer = (
            "This check can compare 100ml and 50ml only when both sizes are tracked. "
            "The catalog comparison of those two sizes is on the value page."
        )
        value_extra = (
            f"<p><a href='{ns['PREFIX']}{VALUE_PATH}'>Is a 100ml bottle better value than 50ml?</a></p>"
        )
    else:
        value_answer = (
            f"This check currently tracks {size_text} for Dior Sauvage {conc_short}. "
            "A 50ml bottle is not in the current tracked offers, so this page cannot say "
            "whether 100ml is the better value size from these prices alone."
        )
    return [
        ("What sizes are tracked?", f"The current tracked sizes on this page are {size_text}.", ""),
        ("EDP vs EDT, which is priced here?", edt_answer, ""),
        ("Is 100ml the best value size?", value_answer, value_extra),
        ("Where is the cheapest tracked price?", answer, ""),
    ]


def _black_faqs(ns, rows, answer):
    ninety = [item for item in rows if _is_90(item.get("size"))]
    fifty = [item for item in rows if _is_small(item.get("size"))]
    stores = []
    for item in ninety:
        name = item["offer"]["retailer"]
        if name not in stores:
            stores.append(name)
    store_text = ", ".join(stores) if stores else "none"
    if ninety and fifty:
        n = min(ninety, key=lambda item: item["offer"]["price"])
        f = min(fifty, key=lambda item: item["offer"]["price"])
        n_ml = _ml(n.get("size"))
        f_ml = _ml(f.get("size"))
        if n_ml and f_ml:
            n_u = n["offer"]["price"] / n_ml
            f_u = f["offer"]["price"] / f_ml
            per_answer = (
                f"The lowest tracked 90ml price is {_money(n['offer']['price'])} "
                f"({_unit(n_u)} per ml). The lowest tracked 50ml price is "
                f"{_money(f['offer']['price'])} ({_unit(f_u)} per ml)."
            )
        else:
            per_answer = "The tracked sizes on this page do not both parse as a volume."
    elif ninety:
        n = min(ninety, key=lambda item: item["offer"]["price"])
        per_answer = (
            f"Only the 90ml size has a current tracked price in this comparison pair. "
            f"The lowest 90ml price is {_money(n['offer']['price'])} at {n['offer']['retailer']}."
        )
    else:
        per_answer = "No current 90ml offer is tracked."
    extra = ""
    store_answer = f"The stores with a current tracked 90ml price are {store_text}."
    if PLAN.get("value_ok"):
        extra = (
            f"<p><a href='{ns['PREFIX']}{VALUE_PATH}'>100ml vs 50ml value</a></p>"
        )
        store_answer += " The 100ml vs 50ml comparison is on the value page."
    return [
        ("90ml vs 50ml, price per ml?", per_answer, ""),
        ("Which stores track the 90ml?", store_answer, extra),
        ("Where is the cheapest tracked 90ml price?", answer, ""),
    ]


def _eros_faqs(ns, rows, gifts, answer):
    solo_100 = _solo_100(rows)
    if solo_100:
        size_answer = "Yes. A solo 100ml Versace Eros bottle is in the current tracked offers."
    else:
        sizes = _sizes_tracked([item for item in rows if not item.get("gift")])
        size_text = ", ".join(sizes) if sizes else "none"
        size_answer = (
            f"No. The current tracked solo sizes are {size_text}. "
            "A solo 100ml bottle is not in this check."
        )
    solo = [item["offer"] for item in rows if not item.get("gift")]
    extra = ""
    if solo and gifts:
        solo_win = min(solo, key=lambda item: item["price"])
        gift_win = min(
            (offer for item in gifts for offer in item["offers"]),
            key=lambda item: item["price"],
        )
        if gift_win["price"] + 0.009 < solo_win["price"]:
            cmp_answer = (
                f"The lowest tracked gift set is {_money(gift_win['price'])} at {gift_win['retailer']}. "
                f"The lowest tracked solo bottle is {_money(solo_win['price'])} at {solo_win['retailer']}."
            )
        else:
            cmp_answer = (
                f"The lowest tracked solo bottle is {_money(solo_win['price'])} at {solo_win['retailer']}. "
                f"The lowest tracked gift set is {_money(gift_win['price'])} at {gift_win['retailer']}."
            )
    elif solo:
        solo_win = min(solo, key=lambda item: item["price"])
        cmp_answer = (
            f"No current Versace Eros gift set is in this check. "
            f"The lowest tracked solo bottle is {_money(solo_win['price'])} at {solo_win['retailer']}."
        )
    else:
        cmp_answer = "No current solo bottle is tracked."
    if PLAN.get("gifts_ok"):
        extra = (
            f"<p><a href='{ns['PREFIX']}{GIFTS_PATH}'>Best men's fragrance gift sets under $100</a></p>"
        )
    return [
        ("Is the 100ml bottle tracked?", size_answer, ""),
        ("Gift set vs solo bottle, which is cheaper?", cmp_answer, extra),
        ("Where is the cheapest tracked solo bottle?", answer, ""),
    ]


def write_upgraded(ns, info):
    spec = info["spec"]
    slug = spec["slug"]
    gifts = _eros_gifts(ns) if slug == "versace-eros" else []
    rows = _offer_rows(info, _gift_table_rows(ns, gifts) if slug == "versace-eros" else None)
    solo_rows = [item for item in rows if not item.get("gift")]
    if not solo_rows:
        print(f"cheapest: skip {slug} (no current verified price)")
        return None
    if slug == "dior-sauvage":
        h1 = _sauvage_h1(info)
        answer, winner = _sauvage_answer(ns, info, rows)
        faqs = _sauvage_faqs(ns, info, solo_rows, answer)
        related = [
            ("/fragrance-price-index/", "Fragrance price index"),
            ("/cheapest/versace-eros/", "Cheapest Versace Eros"),
            ("/cheapest/acqua-di-gio/", "Cheapest Acqua di Gio"),
            (f"/fragrance/{spec['frag']}/", "Dior Sauvage price page"),
            ("/cheapest/", "More cheapest-place pages"),
        ]
        if PLAN.get("value_ok"):
            related.insert(0, (VALUE_PATH, "100ml vs 50ml value"))
        llms = "Dior Sauvage EDP 100ml, cheapest tracked store and price, updated daily"
    elif slug == "black-opium":
        answer, winner = _black_answer(ns, rows)
        if not answer:
            print("cheapest: skip black-opium (no current 90ml offer)")
            return None
        h1 = "Cheapest Place to Buy YSL Black Opium 90ml (3 oz) Right Now"
        faqs = _black_faqs(ns, solo_rows, answer)
        related = [
            ("/cheapest/good-girl/", "Cheapest Good Girl"),
            ("/cheapest/light-blue/", "Cheapest Light Blue"),
            (f"/fragrance/{spec['frag']}/", "Black Opium price page"),
            ("/cheapest/", "More cheapest-place pages"),
        ]
        if PLAN.get("value_ok"):
            related.insert(0, (VALUE_PATH, "100ml vs 50ml value"))
        llms = "Black Opium 90ml, cheapest tracked store and price, updated daily"
    else:
        answer, winner = _eros_answer(ns, rows)
        if not answer:
            print("cheapest: skip versace-eros (no current solo offer)")
            return None
        size = cheapest_pages_sz(winner.get("size") or "")
        h1 = f"Cheapest Place to Buy Versace Eros {size} Right Now".replace("  ", " ")
        if _solo_100(rows):
            h1 = "Cheapest Place to Buy Versace Eros 100ml Right Now"
        faqs = _eros_faqs(ns, rows, gifts, answer)
        related = [
            (f"/fragrance/{spec['frag']}/", "Versace Eros price page"),
            ("/cheapest/", "More cheapest-place pages"),
        ]
        if PLAN.get("gifts_ok"):
            related.insert(0, (GIFTS_PATH, "Men's fragrance gift sets under $100"))
        llms = "Versace Eros, cheapest tracked solo size and price, updated daily"
        if not _solo_100(rows) and ("100ml" in h1 or "100 ml" in h1 or "100ml" in answer):
            raise SystemExit("versace-eros claimed 100ml without a solo 100ml offer")

    # Keep the hub and schema on the same solo winner the answer uses.
    info["winner"] = winner["offer"]
    info["answer"] = answer
    info["title"] = h1
    info["h1"] = h1
    info["llms"] = llms
    info["upgraded"] = True

    e = ns["e"]
    fit = ns.get("fit")
    title_cands = [
        h1,
        f"Cheapest {spec['short']} Right Now",
        f"Cheapest {spec['label']} Right Now",
    ]
    if slug == "dior-sauvage":
        title_cands = [
            "Cheapest Dior Sauvage EDP 100ml Right Now",
            "Cheapest Dior Sauvage EDP Right Now",
            h1,
        ]
    elif slug == "black-opium":
        title_cands = [
            "Cheapest YSL Black Opium 90ml Right Now",
            "Cheapest Black Opium 90ml Right Now",
            h1,
        ]
    elif slug == "versace-eros":
        size = cheapest_pages_sz(winner.get("size") or "")
        title_cands = [
            f"Cheapest Versace Eros {size} Right Now",
            "Cheapest Versace Eros Right Now",
            h1,
        ]
    title = fit(title_cands) if callable(fit) else next((c for c in title_cands if len(c) <= 60), title_cands[-1])
    if len(title) > 60:
        title = title[:60].rsplit(" ", 1)[0]
    info["title"] = title
    winner_item = info["sizes"][0]
    for item in info["sizes"]:
        if any(
            offer["retailer"] == winner["offer"]["retailer"]
            and offer["price"] == winner["offer"]["price"]
            for offer in item["offers"]
        ):
            winner_item = item
            break
    # Cheapest pages are hubs: each table sid must keep that row's product slug.
    ns["use_sid"]("cheapest", slug)
    desc = cheapest_pages._desc(ns, f"{answer} Compare current tracked store prices.")
    body = (
        f"<h1>{e(h1)}</h1>"
        + f"<p class='cheapest-answer'><b>{e(answer)}</b></p>"
        + cheapest_pages._byline(ns)
        + _table_html(ns, rows)
        + _history_block(ns, info)
        + _how_we_check(ns)
        + _faq_html(ns, faqs)
        + _related(ns, related)
    )
    # Keep the existing buy button and alert, after the answer sections.
    buy_row = dict(winner_item["row"])
    buy_row["price"] = winner["offer"]["price"]
    buy_row["retailer"] = winner["offer"]["retailer"]
    buy_row["url"] = winner["offer"]["url"]
    buy_row["checked"] = winner["offer"].get("checked") or buy_row.get("checked")
    buy_row["size"] = winner["offer"].get("size") or buy_row.get("size")
    body += ns["deal_top_cta"](buy_row) + ns["price_alert_form"](buy_row, priced=True)

    rel = f"cheapest/{slug}/index.html"
    lds = [ns["faqld"](_faq_pairs(faqs))]
    product = _product_ld(ns, info, solo_rows)
    if product:
        lds.insert(0, product)
    ns["page"](rel, title, desc, body, lds, price=winner["offer"]["price"])
    info["rel"] = rel
    print(f"cheapest: /cheapest/{slug}/ {winner['offer']['retailer']} ${winner['offer']['price']:.2f}")
    return info


def _value_faqs(ns, rows, answer):
    n = len(rows)
    cheaper = sum(1 for row in rows if row["saving"] > 0)
    return [
        (
            "How many fragrances are in this comparison?",
            f"{n} fragrances are tracked in both a 50ml-class size and a 100ml-class size.",
            "",
        ),
        (
            "Does the larger bottle always cost less per ml?",
            f"{cheaper} of the {n} tracked fragrances have a lower 100ml price per ml than the 50ml price per ml.",
            "",
        ),
        (
            "When does 50ml still win?",
            "The 50ml bottle still wins when the lower total price matters more than the price per ml, including a first try or a gift with a smaller outlay.",
            "",
        ),
        ("What does this page conclude?", answer, ""),
    ]


def _gift_faqs(ns, sets, answer):
    n = len(sets)
    low = sets[0]
    stores = []
    for item in sets:
        name = item["offer"]["retailer"]
        if name not in stores:
            stores.append(name)
    return [
        (
            "How many men's gift sets are tracked under $100?",
            f"{n} men's or unisex gift sets are tracked under $100.",
            "",
        ),
        (
            "What is the lowest tracked gift-set price?",
            f"The lowest tracked set is {_money(low['offer']['price'])} at {low['offer']['retailer']}.",
            "",
        ),
        (
            "Which stores have a tracked set under $100?",
            "The stores with a current tracked set on this page are " + ", ".join(stores) + ".",
            "",
        ),
        ("What does this page conclude?", answer, ""),
    ]


def _solo_note(ns, sets):
    bits = []
    pages = ns.get("FRAGRANCE_PAGES") or []
    for item in sets:
        row = item["row"]
        brand = _norm(row.get("brand"))
        name = _norm(row.get("name"))
        solo = None
        for _rel, frag in pages:
            if _is_set(frag):
                continue
            if _norm(frag.get("brand")) != brand:
                continue
            frag_name = _norm(frag.get("name"))
            core = name
            for bit in ("gift set", "giftset", "miniature set", "2 piece", "piece", "set"):
                core = core.replace(bit, " ")
            brand_tokens = set(_norm(row.get("brand")).split())
            tokens = [
                tok for tok in re.sub(r"\s+", " ", core).split()
                if len(tok) > 2 and tok not in brand_tokens and tok not in ("cologne", "perfume", "for", "men", "women")
            ]
            if "flame" not in name and "flame" in frag_name:
                continue
            if tokens and all(tok in frag_name for tok in tokens):
                offers = cheapest_pages.current_offers(ns, frag)
                if offers:
                    low = min(offers, key=lambda offer: offer["price"])
                    solo = (frag, low)
                    break
        set_price = item["offer"]["price"]
        label = ns["fullname"](row) if callable(ns.get("fullname")) else f"{row.get('brand') or ''} {row.get('name') or ''}".strip()
        if solo:
            frag, low = solo
            bits.append(
                f"{label} is {_money(set_price)} at {item['offer']['retailer']}. "
                f"A tracked solo {frag.get('name')} {cheapest_pages_sz(frag.get('size'))} "
                f"is {_money(low['price'])} at {low['retailer']}."
            )
        else:
            bits.append(
                f"{label} is {_money(set_price)} at {item['offer']['retailer']}. "
                "No matching solo bottle is in the current tracked fragrance rows."
            )
    if not bits:
        return ""
    return "<h2>Gift sets and solo bottles</h2>" + "".join(f"<p>{ns['e'](bit)}</p>" for bit in bits)


def write_value(ns):
    rows = PLAN.get("value") or _value_rows(ns)
    if len(rows) < 5:
        print(f"answers: skip {VALUE_SLUG} ({len(rows)} fragrances tracked in both sizes)")
        return None
    avg = sum(row["saving"] for row in rows) / len(rows)
    answer = (
        f"Across {len(rows)} fragrances tracked in both sizes, the larger bottle costs "
        f"{_pct(avg)}% less per ml than the smaller one on average, as of {_build_date(ns)}."
    )
    h1 = "Is a 100ml Perfume Bottle Better Value Than 50ml?"
    e = ns["e"]
    prefix = ns["PREFIX"]
    body_rows = []
    offer_rows = []
    for row in rows:
        href = f"{prefix}{row['href']}" if row["href"] else ""
        label = e(row["label"])
        name = f"<a href='{href}'>{label}</a>" if href else label
        body_rows.append(
            "<tr>"
            f"<td>{name}</td>"
            f"<td>{_unit(row['small_u'])}</td>"
            f"<td>{_unit(row['large_u'])}</td>"
            f"<td>{_pct(row['saving'])}%</td>"
            "</tr>"
        )
        for side in (row["small"], row["large"]):
            offer_rows.append({
                "offer": side["offer"],
                "row": side["row"],
                "slug": (side.get("rel") or "").split("/")[1] if side.get("rel") else "",
                "gift": False,
                "size": side.get("size") or "",
            })
    faqs = _value_faqs(ns, rows, answer)
    body = (
        f"<h1>{e(h1)}</h1>"
        + f"<p class='cheapest-answer'><b>{e(answer)}</b></p>"
        + cheapest_pages._byline(ns)
        + "<h2>Price per ml by fragrance</h2>"
        "<table><thead><tr><th>Fragrance</th><th>50ml $/ml</th><th>100ml $/ml</th><th>Saving %</th></tr></thead>"
        f"<tbody>{''.join(body_rows)}</tbody></table>"
        + _table_html(ns, offer_rows)
        + _how_we_check(ns)
        + "<h2>When 50ml still wins</h2>"
        "<p>The smaller bottle still wins when the lower total outlay matters more than the price per ml. "
        "That includes a first try of a scent and a gift where the smaller bottle is the intended present.</p>"
        + _faq_html(ns, faqs)
        + _related(ns, [
            ("/cheapest/", "Cheapest-place pages"),
            ("/fragrance-price-index/", "Fragrance price index"),
            ("/how-we-check-prices/", "How we check prices"),
        ])
    )
    desc = cheapest_pages._desc(ns, answer)
    article = {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": h1,
        "description": desc,
        "dateModified": (ns.get("D") or {}).get("updated") or "",
    }
    rel = f"answers/{VALUE_SLUG}/index.html"
    ns["page"](rel, h1, desc, body, [article, ns["faqld"](_faq_pairs(faqs))], feed=False)
    info = {
        "slug": VALUE_SLUG,
        "title": h1,
        "answer": answer,
        "llms": "100ml vs 50ml perfume value, average price-per-ml saving from tracked sizes",
        "rel": rel,
        "rows": rows,
        "avg": avg,
    }
    print(f"answers: {VALUE_PATH} {len(rows)} fragrances, {_pct(avg)}%")
    return info


def write_gifts(ns):
    sets = PLAN.get("gifts") or _mens_gift_sets(ns)
    if len(sets) < 3:
        print(f"answers: skip {GIFTS_SLUG} ({len(sets)} men's gift sets under $100)")
        return None
    low = sets[0]
    answer = (
        f"As of {_build_date(ns)}, {len(sets)} men's fragrance gift sets are tracked under $100, "
        f"starting at {_money(low['offer']['price'])} at {low['offer']['retailer']}."
    )
    h1 = "Best Men's Fragrance Gift Sets Under $100"
    ns["use_sid"]("answers", GIFTS_SLUG)
    e = ns["e"]
    ext_a = ns["ext_a"]
    body_rows = []
    items = []
    offer_rows = []
    for item in sets:
        row = item["row"]
        offer = item["offer"]
        label = ns["fullname"](row) if callable(ns.get("fullname")) else f"{row.get('brand') or ''} {row.get('name') or ''}".strip()
        contents = (row.get("contents") or row.get("size") or "").strip()
        body_rows.append(
            "<tr>"
            f"<td>{e(label)}</td>"
            f"<td>{e(contents)}</td>"
            f"<td>{ext_a(offer['url'], e(offer['retailer']), placement='table', product=_gift_slug(ns, row))}</td>"
            f"<td><b>${offer['price']:.2f}</b></td>"
            f"<td class=meta>{e(ns['checked_h'](offer.get('checked')))}</td>"
            "</tr>"
        )
        offer_rows.append({
            "offer": offer,
            "row": row,
            "slug": _gift_slug(ns, row),
            "gift": True,
            "size": offer.get("size") or row.get("size") or "",
        })
        product = {
            "@type": "Product",
            "name": label,
            "offers": {
                "@type": "Offer",
                "price": f"{offer['price']:.2f}",
                "priceCurrency": "USD",
                "availability": "https://schema.org/InStock",
                "url": offer["url"],
                "seller": {"@type": "Organization", "name": offer["retailer"]},
            },
        }
        items.append({"@type": "ListItem", "position": len(items) + 1, "item": product})
    faqs = _gift_faqs(ns, sets, answer)
    body = (
        f"<h1>{e(h1)}</h1>"
        + f"<p class='cheapest-answer'><b>{e(answer)}</b></p>"
        + cheapest_pages._byline(ns)
        + "<h2>Tracked gift sets</h2>"
        "<table><thead><tr><th>Set</th><th>Contents/size</th><th>Store</th><th>Price</th><th>Checked date</th></tr></thead>"
        f"<tbody>{''.join(body_rows)}</tbody></table>"
        + _table_html(ns, offer_rows)
        + _solo_note(ns, sets)
        + _how_we_check(ns)
        + _faq_html(ns, faqs)
        + _related(ns, [
            ("/gifts/", "Holiday fragrance gifts"),
            ("/fragrance-gift-sets/", "Fragrance gift sets"),
            ("/gifts/christmas-gift-sets-for-men-under-100/", "Christmas gift sets for men under $100"),
            ("/cheapest/versace-eros/", "Cheapest Versace Eros"),
        ])
    )
    desc = cheapest_pages._desc(ns, answer)
    itemlist = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": h1,
        "itemListElement": items,
    }
    rel = f"answers/{GIFTS_SLUG}/index.html"
    ns["page"](rel, h1, desc, body, [itemlist, ns["faqld"](_faq_pairs(faqs))], feed=False)
    info = {
        "slug": GIFTS_SLUG,
        "title": h1,
        "answer": answer,
        "llms": "Best men's fragrance gift sets under $100, tracked sets and prices",
        "rel": rel,
        "sets": sets,
    }
    print(f"answers: {GIFTS_PATH} {len(sets)} sets from ${low['offer']['price']:.2f}")
    return info


def _link_gift_hubs(ns):
    if not PLAN.get("gifts_ok"):
        return
    href = f"{ns['PREFIX']}{GIFTS_PATH}"
    chip = (
        f"<p class='chips'><a href='{href}'>Best men's fragrance gift sets under $100</a></p>"
    )
    for rel in GIFT_HUBS:
        path = os.path.join(ns["OUT"], rel)
        if not os.path.isfile(path):
            continue
        text = open(path, encoding="utf-8").read()
        if href in text:
            continue
        if "</h1>" in text:
            text = text.replace("</h1>", "</h1>" + chip, 1)
        else:
            continue
        open(path, "w", encoding="utf-8").write(text)


def write(ns):
    """Write /answers/ pages that the current catalog can support."""
    BUILT.clear()
    built = []
    value = write_value(ns)
    if value:
        built.append(value)
    gifts = write_gifts(ns)
    if gifts:
        built.append(gifts)
        _link_gift_hubs(ns)
    BUILT.extend(built)
    ns["ANSWER_PAGES"] = list(built)
    print(f"answer pages: {len(built)} written")
    return built


def append_llms(ns):
    built = ns.get("ANSWER_PAGES") or BUILT
    path = os.path.join(ns["OUT"], "llms.txt")
    if not os.path.isfile(path) or not built:
        return
    text = open(path, encoding="utf-8").read()
    marker = "## Late December hubs\n"
    lines = []
    for info in built:
        line = f"- {info['llms']}: {ns['BASE']}{ns['PREFIX']}/answers/{info['slug']}/"
        if line not in text:
            lines.append(line)
    if not lines:
        return
    block = "\n".join(lines) + "\n"
    if marker in text:
        text = text.replace(marker, block + "\n" + marker, 1)
    else:
        text = text.rstrip("\n") + "\n" + block
    open(path, "w", encoding="utf-8").write(text)
    print(f"llms.txt answer pages: {len(lines)} urls")
