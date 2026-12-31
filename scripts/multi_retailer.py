#!/usr/bin/env python3
"""Match one sealed bottle across the three feeds the daily refresh already reads.

A row is the same SKU only when the normalized brand, name, size, and
concentration agree. A miss leaves the single retailer already on the deal.
Prices come from the retailer payload. Nothing here invents a price, and no
affiliate click URL is requested.

Each request has its own timeout. The whole pass stops after a few minutes.
A timeout or a miss leaves that bottle on the single FragranceShop row.
"""
from __future__ import annotations

import copy
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

import links

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = "Mozilla/5.0 (compatible; ScentDealsDailyBot/1.0; +https://scentdealsdaily.com)"
PM = "https://www.perfumania.com"
FN_SEARCH = "https://www.fragrancenet.com/search?search="
PAUSE = float(os.environ.get("MULTI_PAUSE", "0.4"))
LIMIT = int(os.environ.get("MULTI_LIMIT", "30"))
# One hung response must not stall the daily refresh. The pass itself stops
# after a few minutes and leaves the rows it did not reach alone.
REQUEST_TIMEOUT = float(os.environ.get("MULTI_TIMEOUT", "10"))
TOTAL_BUDGET = float(os.environ.get("MULTI_BUDGET", "180"))
_deadline = None
_HANDLE = re.compile(r"^[a-z0-9][a-z0-9-]{2,}$")
_FN_LINK = re.compile(
    r"\[([^\]]{3,90})\]\((https://www\.fragrancenet\.com/(?:perfume|cologne)/[^)\s#]+)",
    re.I,
)


def _log(msg):
    print(msg, file=sys.stderr)


def _remaining():
    if _deadline is None:
        return REQUEST_TIMEOUT
    return _deadline - time.monotonic()


def _over_budget():
    return _deadline is not None and _remaining() <= 0


def _get(url, accept="application/json"):
    safe = links.safe_request_url(url)
    if not safe or links.is_tracking_url(safe) or links.is_internal_redirect(safe):
        _log("  multi refused tracking url (not requested)")
        return None
    if _over_budget():
        _log("  multi budget reached")
        return None
    timeout = min(REQUEST_TIMEOUT, _remaining())
    if timeout < 1:
        _log("  multi budget reached")
        return None
    req = urllib.request.Request(safe, headers={"User-Agent": UA, "Accept": accept})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            final = resp.geturl()
            if links.is_tracking_url(final) or links.is_internal_redirect(final):
                return None
            raw = resp.read()
    except Exception as exc:
        _log(f"  multi miss {exc.__class__.__name__} {safe.split('?', 1)[0]}")
        return None
    if accept == "application/json":
        try:
            return json.loads(raw.decode("utf-8", "replace"))
        except json.JSONDecodeError:
            return None
    return raw.decode("utf-8", "replace")


def _pace():
    if _over_budget():
        return
    time.sleep(min(PAUSE, max(0.0, _remaining())))


def _fn_fetch(url):
    """FragranceNet page with this pass's timeout. No reader fallback."""
    import fragrancenet
    if _over_budget():
        _log("  multi budget reached")
        return "blocked", ""
    timeout = min(REQUEST_TIMEOUT, _remaining())
    if timeout < 1:
        _log("  multi budget reached")
        return "blocked", ""
    return fragrancenet.fetch_text(url, timeout=timeout, reader=False)


def _money(value):
    try:
        price = round(float(value), 2)
    except (TypeError, ValueError):
        return None
    if price <= 0:
        return None
    return price


def top_deals(deals, limit=LIMIT):
    """Winner bottles first, then the rest of the file, up to `limit` priced rows."""
    path = os.path.join(ROOT, "data", "winners.json")
    winners = []
    if os.path.isfile(path):
        doc = json.load(open(path, encoding="utf-8"))
        winners = doc.get("winners") if isinstance(doc, dict) else []
    by_id = {d.get("id"): d for d in deals if d.get("id")}
    picked = []
    seen = set()
    for row in winners or []:
        deal = by_id.get(row.get("deal_id"))
        if deal is None or deal.get("id") in seen:
            continue
        if _money(deal.get("price")) is None:
            continue
        picked.append(deal)
        seen.add(deal.get("id"))
        if len(picked) >= limit:
            return picked
    rest = [d for d in deals if d.get("id") not in seen and _money(d.get("price")) is not None]
    rest.sort(key=lambda d: d.get("id") or "")
    for deal in rest:
        picked.append(deal)
        if len(picked) >= limit:
            break
    return picked


_SKU_NOISE = {"fs", "fl", "ch", "mm", "dg", "ysl", "jpg"}


def _norm(text):
    return (text or "").replace("'", "").replace("’", "").replace("`", "")


def _sig(deal):
    """Name tokens, plus a flanker that lives only in the product id (Wanted by Night)."""
    import fragranceshop as fs
    brand = deal.get("brand") or ""
    raw = fs.signature(deal.get("name") or "", brand, drop_gender=False)
    sig = fs.signature(_norm(deal.get("name") or ""), brand, drop_gender=False)
    handle = fs.signature((deal.get("id") or "").replace("-", " "), brand, drop_gender=False)
    for word in handle:
        if word in sig or word in raw or word in _SKU_NOISE or word == "intense" or len(word) < 3:
            continue
        sig.append(word)
    return sig


def _conc_sig(deal):
    import fragranceshop as fs
    sig = list(_sig(deal))
    blob = fs._fold(_norm(f"{deal.get('type') or ''} {deal.get('name') or ''}"))
    if "intense" in blob and "intense" not in sig:
        sig.append("intense")
    return sig


def _name_match(deal, title):
    """True when the retailer title is this bottle and not a flanker or a set."""
    import fragranceshop as fs
    title = _norm(title or "")
    if fs._blocked(title):
        return False
    brand = deal.get("brand") or ""
    if not fs._gender_ok(deal.get("gender"), title):
        return False
    sig = _sig(deal)
    psig = fs.signature(title, brand, drop_gender=False)
    if not sig or any(word not in psig for word in sig):
        return False
    # Retailers prefix a house code ("Ch Good Girl") that is not a flanker.
    extra = [word for word in psig if word not in sig and word not in fs._GENDER_WORDS and word not in _SKU_NOISE]
    if extra:
        return False
    nums = fs._numbers(f"{deal.get('name') or ''} {deal.get('id') or ''}")
    if nums and not all(fs._has_number(title, n) for n in nums):
        return False
    return True


def _conc_match(deal, label):
    import fragranceshop as fs
    deal_conc = fs.concentration(_norm(f"{deal.get('type') or ''} {deal.get('name') or ''} {deal.get('id') or ''}"))
    if not deal_conc:
        return False
    return fs._conc_ok(deal_conc, _norm(label), _conc_sig(deal))


def _size_match(deal_size, other):
    import fragranceshop as fs
    import fragrancenet
    return fragrancenet._close_enough(deal_size, other) or (
        fs.size_oz(deal_size) is not None and fs.size_oz(deal_size) == fs.size_oz(other)
    )


def _retailers(deal):
    names = set()
    if deal.get("retailer"):
        names.add(deal.get("retailer"))
    for comp in deal.get("comps") or []:
        if isinstance(comp, dict) and comp.get("retailer"):
            names.add(comp.get("retailer"))
    return names


def _consider(deal, offer):
    """Add one verified price. Keep the buy button on the higher-commission close store.

    A price that would move the button under the 15% floor is left off.
    """
    import merchants
    retailer = offer.get("retailer")
    price = _money(offer.get("price"))
    url = offer.get("url") or ""
    if retailer not in merchants.AFFILIATE_COMMISSION or price is None or not url:
        return False
    if links.is_tracking_url(url) or links.is_internal_redirect(url):
        return False
    if retailer in _retailers(deal):
        return False
    trial = copy.deepcopy(deal)
    comps = [c for c in (trial.get("comps") or []) if isinstance(c, dict) and c.get("retailer") != retailer]
    if trial.get("url") and _money(trial.get("price")) is not None and trial.get("retailer") not in {c.get("retailer") for c in comps}:
        comps.append({
            "retailer": trial.get("retailer"),
            "price": trial.get("price"),
            "url": trial.get("url"),
            "checked": trial.get("checked"),
            "size": trial.get("size"),
            "in_stock": trial.get("in_stock") is not False,
        })
    comps.append({
        "retailer": retailer,
        "price": price,
        "url": url,
        "checked": offer.get("checked"),
        "size": offer.get("size") or trial.get("size"),
        "in_stock": offer.get("in_stock") is not False,
    })
    trial["comps"] = comps
    offers = [{"retailer": c.get("retailer"), "price": c.get("price"), "url": c.get("url")} for c in comps]
    chosen = merchants.prefer(offers)
    if not chosen:
        return False
    if chosen.get("retailer") != trial.get("retailer"):
        was = _money(offer.get("was")) if chosen.get("retailer") == retailer else _money(trial.get("was"))
        new_price = _money(chosen.get("price"))
        if was is None or was <= new_price:
            return False
        pct = round((1 - new_price / was) * 100)
        if pct < 15:
            return False
        trial["retailer"] = chosen["retailer"]
        trial["price"] = new_price
        trial["url"] = chosen["url"]
        trial["was"] = was
        trial["pct_off"] = pct
        trial.pop("was_label", None)
        if offer.get("checked") and chosen.get("retailer") == retailer:
            trial["checked"] = offer.get("checked")
        previous = {"retailer": deal.get("retailer"), "price": deal.get("price"), "url": deal.get("url")}
        if previous.get("url") and previous.get("retailer") != chosen.get("retailer"):
            trial["also"] = previous
    elif not merchants.apply_deal(trial):
        # Same button. apply_deal is a no-op when the button does not move.
        pass
    again = merchants.prefer([
        {"retailer": c.get("retailer"), "price": c.get("price"), "url": c.get("url")}
        for c in trial.get("comps") or []
    ])
    if not again or again.get("retailer") != trial.get("retailer"):
        return False
    deal.clear()
    deal.update(trial)
    return True


def _pm_suggest(query):
    url = PM + "/search/suggest.json?" + urllib.parse.urlencode({
        "q": query,
        "resources[type]": "product",
        "resources[limit]": 8,
    })
    _pace()
    data = _get(url)
    if not isinstance(data, dict):
        return []
    products = ((data.get("resources") or {}).get("results") or {}).get("products") or []
    return products if isinstance(products, list) else []


def _pm_offer(deal, now):
    import fragranceshop as fs
    queries = []
    brand = (deal.get("brand") or "").strip()
    name = (deal.get("name") or "").strip()
    if brand and name:
        queries.append(f"{brand} {name}")
    if name:
        queries.append(name)
    seen = []
    handles = []
    for query in queries[:2]:
        for product in _pm_suggest(query):
            handle = (product.get("handle") or "").strip()
            title = product.get("title") or ""
            if not _HANDLE.fullmatch(handle) or handle in handles:
                continue
            if not _name_match(deal, f"{product.get('vendor') or ''} {title}".strip()) and not _name_match(deal, title):
                continue
            handles.append(handle)
            seen.append(product)
            if len(handles) >= 2:
                break
        if handles:
            break
    for handle in handles:
        _pace()
        doc = _get(f"{PM}/products/{handle}.json")
        product = (doc or {}).get("product") if isinstance(doc, dict) else None
        if not isinstance(product, dict):
            continue
        title = product.get("title") or ""
        if not _name_match(deal, title):
            continue
        blob = f"{title} {product.get('product_type') or ''}"
        if fs._blocked(blob):
            continue
        _pace()
        live = _get(f"{PM}/products/{handle}.js")
        stock = {}
        if isinstance(live, dict):
            stock = {v.get("id"): v.get("available") for v in live.get("variants") or []}
        for variant in product.get("variants") or []:
            label = f"{variant.get('title') or ''} {product.get('product_type') or ''}"
            if fs._blocked(label):
                continue
            if stock.get(variant.get("id")) is not True:
                continue
            if not _size_match(deal.get("size"), variant.get("title") or ""):
                continue
            if not _conc_match(deal, label):
                continue
            price = _money(variant.get("price"))
            if price is None:
                continue
            was = _money(variant.get("compare_at_price"))
            url = f"{PM}/products/{handle}?variant={variant.get('id')}"
            return {
                "retailer": "Perfumania",
                "price": price,
                "was": was if was and was > price else None,
                "url": url,
                "checked": now,
                "size": (variant.get("title") or "").strip() or deal.get("size"),
            }
    return None


def _fn_candidates(deal):
    query = urllib.parse.quote_plus(" ".join(bit for bit in (deal.get("brand"), deal.get("name")) if bit))
    if not query:
        return []
    _pace()
    status, body = _fn_fetch(FN_SEARCH + query)
    if status != "ok" or not body:
        return []
    import fragranceshop as fs
    found = []
    seen = set()
    for name, url in _FN_LINK.findall(body):
        url = url.split("#")[0]
        if url in seen or not _name_match(deal, name):
            continue
        path = urllib.parse.urlparse(url).path.replace("-", " ")
        if fs._blocked(name) or fs._blocked(path):
            continue
        if re.search(r"\b(mini|gift|set|travel|body|hair|lotion|shower|cream|mist|elixir)\b", path, re.I):
            # elixir in the path is a different bottle unless the deal name says elixir
            if "elixir" in path and "elixir" not in " ".join(_sig(deal)):
                continue
            if re.search(r"\b(mini|gift|set|travel|body|hair|lotion|shower|cream|mist)\b", path, re.I):
                continue
        seen.add(url)
        found.append((name, url))
    found.sort(key=lambda item: (0 if _conc_match(deal, item[1].replace("-", " ")) else 1, len(item[1])))
    return found[:3]


def _fn_offer(deal, now):
    import fragrancenet
    import fragranceshop as fs
    for _name, url in _fn_candidates(deal):
        if not links.host_is(links.host_of(url), "fragrancenet.com"):
            continue
        _pace()
        status, body = _fn_fetch(url)
        if status != "ok":
            continue
        page = fragrancenet.parse_page(body, url)
        if not page:
            continue
        label = f"{page.get('conc') or ''} {url}"
        if not _conc_match(deal, label) and not _conc_match(deal, url.replace("-", " ")):
            continue
        offer = fragrancenet.pick(page, deal.get("size") or "")
        if offer is None:
            # 100 ml is filed as 3.3 oz or 3.4 oz. Try the other label once.
            oz = fs.size_oz(deal.get("size") or "")
            alt = {3.4: "3.3 oz", 3.3: "3.4 oz", 1.7: "1.6 oz", 1.6: "1.7 oz"}.get(oz)
            if alt:
                offer = fragrancenet.pick(page, alt)
        if not offer or not offer.get("in_stock"):
            continue
        if not _size_match(deal.get("size"), offer.get("size") or ""):
            continue
        return {
            "retailer": "FragranceNet",
            "price": offer["price"],
            "was": offer.get("was"),
            "url": offer["url"],
            "checked": now,
            "size": offer.get("size") or deal.get("size"),
            "in_stock": True,
        }
    return None


def attach(deals, now):
    """Fill comparison prices on the top deals. Returns how many rows gained a retailer.

    Stops when the time budget is spent. Rows not reached keep the single
    retailer already on the deal. A request that times out is a miss.
    """
    global _deadline
    _deadline = time.monotonic() + TOTAL_BUDGET
    targets = top_deals(deals)
    gained = 0
    stopped = False
    for deal in targets:
        if _over_budget():
            stopped = True
            break
        have = _retailers(deal)
        added = False
        if "Perfumania" not in have:
            offer = _pm_offer(deal, now)
            if offer and _consider(deal, offer):
                added = True
                _log(f"  multi pm {deal.get('id')} ${offer['price']:.2f}")
        if _over_budget():
            if added:
                gained += 1
            stopped = True
            break
        if "FragranceNet" not in _retailers(deal):
            offer = _fn_offer(deal, now)
            if offer and _consider(deal, offer):
                added = True
                _log(f"  multi fn {deal.get('id')} ${offer['price']:.2f}")
        if added:
            gained += 1
    if stopped:
        _log(f"multi-retailer: time budget reached after {gained}/{len(targets)}; remaining rows stay on the single retailer")
    else:
        _log(f"multi-retailer: {gained}/{len(targets)} top bottles gained another approved price")
    return gained


def _self_test():
    deal = {
        "id": "fs-jpg-le-male-le-parfum-4-2",
        "brand": "Jean Paul Gaultier",
        "name": "Le Male Le Parfum",
        "size": "4.2 oz.",
        "type": "Eau de Parfum Intense",
        "gender": "men",
    }
    if not _name_match(deal, "Le Male Le Parfum Cologne"):
        raise SystemExit("le male le parfum title should match")
    if _name_match(deal, "Le Beau Le Parfum Cologne"):
        raise SystemExit("le beau is a different bottle")
    if _name_match(deal, "Le Male Elixir Cologne"):
        raise SystemExit("elixir is a different bottle")
    if not _conc_match(deal, "Eau De Parfum Spray"):
        raise SystemExit("perfumania files this intense bottle as eau de parfum")
    if _conc_match(deal, "Eau de Toilette"):
        raise SystemExit("eau de toilette is a different concentration")
    if not _size_match("4.2 oz.", "4.2 oz."):
        raise SystemExit("4.2 oz should match")
    if _size_match("4.2 oz.", "6.7 oz."):
        raise SystemExit("6.7 oz is a different size")
    jazz = {"brand": "Maison Margiela", "name": "Replica Jazz Club", "type": "Eau de Toilette", "size": "3.4 oz.", "gender": "unisex", "id": "fs-mm-jazz-club-edt-3-4"}
    if _name_match(jazz, "Replica Under the Lemon Trees"):
        raise SystemExit("a different replica must not match jazz club")
    if not _name_match(jazz, "Replica Jazz Club"):
        raise SystemExit("jazz club title should match")
    night = {"brand": "Azzaro", "name": "Wanted Cologne", "id": "azzaro-wanted-by-night-cologne-eau-de-parfum-for-men", "type": "Eau de Parfum", "gender": "men"}
    if not _name_match(night, "Wanted by Night Cologne"):
        raise SystemExit("wanted by night should match the id flanker")
    if _name_match(night, "The Most Wanted Parfum Cologne"):
        raise SystemExit("most wanted is not wanted by night")
    homme = {"brand": "Yves Saint Laurent", "name": "L'Homme Cologne", "id": "fs-ysl-lhomme-edt-3-3", "type": "Eau de Toilette", "gender": "men"}
    if not _name_match(homme, "L'Homme Cologne"):
        raise SystemExit("l'homme should match")
    global _deadline
    saved = _deadline
    _deadline = time.monotonic() + 30
    if _get("https://www.anrdoezrs.net/click-1-1") is not None:
        raise SystemExit("a tracking url was not refused")
    _deadline = time.monotonic() - 1
    if _get("https://www.perfumania.com/products/example.json") is not None:
        raise SystemExit("a spent budget still returned a body")
    if _fn_fetch("https://www.fragrancenet.com/search?search=test") != ("blocked", ""):
        raise SystemExit("a spent budget still fetched FragranceNet")
    _deadline = saved
    print("multi_retailer ok")


if __name__ == "__main__":
    _self_test()
