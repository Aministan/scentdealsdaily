#!/usr/bin/env python3
"""Attach in-stock eCosmetics bottles that match a bottle already on the site.

The catalog is data/ecosmetics_feed.json, a trimmed CJ product pull. A row is
the same bottle only when the brand, name, concentration, and size agree.
Nothing here invents a price. The CJ click URL is stored and never requested.
"""
from __future__ import annotations

import json
import os
import re
import sys

import links
import multi_retailer as mr
import fragranceshop as fs

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FEED_PATH = os.path.join(ROOT, "data", "ecosmetics_feed.json")
RETAILER = "eCosmetics"
_SIZE_TOK = re.compile(r"^\d+oz$|^\d+ml$")
_CONC_STRIP = (
    "eau de parfum intense",
    "eau de toilette",
    "eau de cologne",
    "eau de parfum",
    "extrait de parfum",
)
_INSPIRED = re.compile(r"\binspired\b", re.I)


def _log(msg):
    print(msg, file=sys.stderr)


def load_feed(path=FEED_PATH):
    """Matched catalog rows. Missing file is an empty list."""
    try:
        data = json.load(open(path, encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return [], None
    if isinstance(data, list):
        return data, None
    if not isinstance(data, dict):
        return [], None
    products = data.get("products")
    if not isinstance(products, list):
        products = []
    return products, data.get("checked")


def _money(value):
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, dict):
        if (value.get("currency") or "USD").upper() != "USD":
            return None
        value = value.get("amount")
    try:
        price = round(float(value), 2)
    except (TypeError, ValueError):
        return None
    if price <= 0:
        return None
    return price


def live_price(product):
    """Catalog selling price. salePrice wins when the pull included one."""
    if not isinstance(product, dict):
        return None
    sale = product.get("salePrice")
    if sale not in (None, "", 0):
        amount = _money(sale)
        if amount is not None:
            return amount
    return _money(product.get("price"))


def plain_link(product):
    """Plain eCosmetics product URL. A tracking URL is refused."""
    url = product.get("link") if isinstance(product, dict) else ""
    if not isinstance(url, str) or not url.startswith("https://"):
        return ""
    if links.is_tracking_url(url) or links.is_internal_redirect(url):
        return ""
    host = links.host_of(url)
    if not links.host_is(host, "ecosmetics.com"):
        return ""
    return url


def click_url(product):
    """CJ click URL stored for the buy button. Not requested."""
    raw = product.get("clickUrl") if isinstance(product, dict) else None
    if not isinstance(raw, str) or not raw:
        code = product.get("linkCode") if isinstance(product, dict) else None
        raw = code.get("clickUrl") if isinstance(code, dict) else ""
    if not isinstance(raw, str) or not links.affiliate_link_ok(raw):
        return ""
    if not links.is_tracking_url(raw):
        return ""
    return raw


def _fold(text):
    return fs._fold(mr._norm(text or ""))


def _residue(text):
    folded = _fold(text).replace("-", " ").replace("_", " ")
    for phrase in _CONC_STRIP:
        folded = folded.replace(phrase, " ")
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", folded)).strip()


def _bright_crystal(text):
    folded = _fold(text)
    return "bright crystal" in folded and "absolu" not in folded


def _brands_related(deal_brand, eco_brand):
    left = set(fs._tokens(deal_brand or "")) | set(fs._brand_tokens(deal_brand or ""))
    right = set(fs._tokens(eco_brand or "")) | set(fs._brand_tokens(eco_brand or ""))
    left = {word for word in left if len(word) > 2 and word not in fs._GENERIC}
    right = {word for word in right if len(word) > 2 and word not in fs._GENERIC}
    return bool(left and right and (left & right))


def _product_sig(title, deal_brand, eco_brand):
    ban = set(fs._tokens(eco_brand or "")) | set(fs._brand_tokens(eco_brand or ""))
    out = []
    for word in fs.signature(title, deal_brand, drop_gender=False):
        if word in ban or word in fs._GENDER_WORDS or word in mr._SKU_NOISE:
            continue
        if len(word) <= 1 or _SIZE_TOK.fullmatch(word):
            continue
        out.append(word)
    return out


_NAME_DROP = {
    "cologne", "perfume", "spray", "fragrance", "for", "men", "man", "mens",
    "women", "woman", "womens", "pour", "homme", "femme", "the",
}


def _name_phrase(deal):
    """Fragrance words from the deal name. 'Eau' stays when it is part of the name."""
    words = [word for word in _residue(deal.get("name") or "").split() if word not in _NAME_DROP]
    return " ".join(words)


def _name_phrase_ok(deal, title):
    """'Eau Sauvage' is not 'Sauvage'. The name phrase has to appear intact."""
    phrase = _name_phrase(deal)
    if not phrase:
        return False
    return f" {phrase} " in f" {_residue(title)} "


def _flanker_ok(deal, title):
    """'Le Parfum' is a different bottle from the eau de parfum of the same name."""
    title_left = _residue(title)
    deal_left = _residue(f"{deal.get('name') or ''} {deal.get('id') or ''}")
    if re.search(r"\ble parfum\b", title_left) and not re.search(r"\ble parfum\b", deal_left):
        return False
    title_parfum = bool(re.search(r"\bparfum\b", title_left))
    deal_parfum = bool(re.search(r"\bparfum\b", deal_left))
    return title_parfum == deal_parfum


def _in_stock(product):
    return (product.get("availability") or "").strip().lower() == "in stock"


def same_bottle(deal, product):
    """Exact brand, name, concentration, and size. Sets, testers, and flankers miss."""
    if not isinstance(deal, dict) or not isinstance(product, dict):
        return False
    if not _in_stock(product):
        return False
    title = product.get("title") or ""
    if not title or fs._blocked(title) or _INSPIRED.search(title):
        return False
    blob = f"{deal.get('brand') or ''} {deal.get('name') or ''} {deal.get('id') or ''} {title}"
    if _bright_crystal(blob):
        return False
    if not plain_link(product) or not click_url(product):
        return False
    if live_price(product) is None:
        return False
    if not _brands_related(deal.get("brand"), product.get("brand")):
        return False
    if not fs._gender_ok(deal.get("gender"), title):
        return False
    deal_conc = fs.concentration(mr._norm(f"{deal.get('type') or ''} {deal.get('name') or ''} {deal.get('id') or ''}"))
    got_conc = fs.concentration(mr._norm(title))
    if not deal_conc or got_conc != deal_conc:
        return False
    deal_oz = fs.size_oz(deal.get("size") or "")
    if deal_oz is None or deal_oz != fs.size_oz(title):
        return False
    if not _name_phrase_ok(deal, title) or not _flanker_ok(deal, title):
        return False
    sig = mr._sig(deal)
    psig = _product_sig(title, deal.get("brand") or "", product.get("brand") or "")
    if not sig or any(word not in psig for word in sig):
        return False
    if any(word not in sig for word in psig):
        return False
    nums = fs._numbers(f"{deal.get('name') or ''} {deal.get('id') or ''}")
    if nums and not all(fs._has_number(title, n) for n in nums):
        return False
    return True


def _other_prices(deal):
    prices = []
    if deal.get("retailer") != RETAILER:
        amount = _money(deal.get("price"))
        if amount is not None:
            prices.append(amount)
    for comp in deal.get("comps") or []:
        if not isinstance(comp, dict) or comp.get("retailer") == RETAILER:
            continue
        amount = _money(comp.get("price"))
        if amount is not None:
            prices.append(amount)
    also = deal.get("also")
    if isinstance(also, dict) and also.get("retailer") != RETAILER:
        amount = _money(also.get("price"))
        if amount is not None:
            prices.append(amount)
    return prices


def _keeps_discount(deal, price):
    """Featuring this price still clears the 15% floor against the stored compare-at."""
    was = _money(deal.get("was"))
    if was is None or was <= price:
        return False
    return round((1 - price / was) * 100) >= 15


def _bucket(products):
    """In-stock rows grouped by ounce and concentration, so a pass is not a full scan."""
    grouped = {}
    for product in products or []:
        if not isinstance(product, dict) or not _in_stock(product):
            continue
        title = product.get("title") or ""
        ounce = fs.size_oz(title)
        conc = fs.concentration(mr._norm(title))
        if ounce is None or not conc:
            continue
        grouped.setdefault((ounce, conc), []).append(product)
    return grouped


def choose(deal, products):
    """One in-stock row, or None when the bottle is missing or ambiguous."""
    if isinstance(products, dict):
        ounce = fs.size_oz(deal.get("size") or "")
        conc = fs.concentration(mr._norm(f"{deal.get('type') or ''} {deal.get('name') or ''} {deal.get('id') or ''}"))
        products = products.get((ounce, conc), []) if ounce is not None and conc else []
    hits = [product for product in products or [] if same_bottle(deal, product)]
    if not hits:
        return None
    keys = {_residue(product.get("title") or "") for product in hits}
    if len(keys) != 1:
        return None
    hits.sort(key=lambda product: (live_price(product), str(product.get("id") or "")))
    return hits[0]


def _offer(product, checked, size):
    row = {
        "retailer": RETAILER,
        "price": live_price(product),
        "url": plain_link(product),
        "checked": checked,
        "size": size,
        "in_stock": True,
    }
    compare = _money(product.get("compareAt"))
    if compare is not None and compare > row["price"]:
        row["was"] = compare
    return row


def attach(deals, checked=None):
    """Add an eCosmetics comp where the bottle matches.

    The buy button is unchanged here. merchants.prefer moves it only when this
    price is lower than every other store and the 15% floor still holds.
    A cheaper price that would drop the deal under 15% off is left out.
    Returns the number of bottles that now list eCosmetics.
    """
    products, feed_checked = load_feed()
    grouped = _bucket(products)
    if checked is None:
        checked = feed_checked
    if not isinstance(checked, str) or not checked:
        checked = None
    listed = 0
    for deal in deals or []:
        if not isinstance(deal, dict):
            continue
        original = [c for c in (deal.get("comps") or []) if isinstance(c, dict)]
        comps = [c for c in original if c.get("retailer") != RETAILER]
        product = choose(deal, grouped)
        if product is None:
            if len(comps) != len(original):
                deal["comps"] = comps
            continue
        def _remember(retailer, price, url, checked_at):
            if not retailer or retailer == RETAILER or retailer in {c.get("retailer") for c in comps}:
                return
            amount = _money(price)
            if amount is None or not url or links.is_tracking_url(url):
                return
            comps.append({
                "retailer": retailer,
                "price": amount,
                "url": url,
                "checked": checked_at,
                "size": deal.get("size"),
            })

        _remember(deal.get("retailer"), deal.get("price"), deal.get("url"), deal.get("checked"))
        also = deal.get("also") if isinstance(deal.get("also"), dict) else {}
        _remember(also.get("retailer"), also.get("price"), also.get("url"), also.get("checked") or deal.get("checked"))
        price = live_price(product)
        others = _other_prices(deal)
        cheaper = bool(others) and price < min(others) - 0.001
        if cheaper and not _keeps_discount(deal, price):
            if comps:
                deal["comps"] = comps
            continue
        if not others and deal.get("retailer") != RETAILER:
            # No other live price to compare. Leave the bottle as it is.
            continue
        offer = _offer(product, checked or deal.get("checked"), deal.get("size"))
        comps.append(offer)
        deal["comps"] = comps
        listed += 1
    if listed:
        _log(f"ecosmetics: {listed} matching bottles")
    else:
        _log("ecosmetics: no matching bottles")
    return listed


def finish(deals):
    """Use eCosmetics' own compare-at once it is the buy button.

    The number has to already be on the comp. This does not invent one.
    """
    for deal in deals or []:
        if not isinstance(deal, dict) or deal.get("retailer") != RETAILER:
            continue
        comp = next((c for c in (deal.get("comps") or []) if isinstance(c, dict) and c.get("retailer") == RETAILER), None)
        was = _money(comp.get("was")) if isinstance(comp, dict) else None
        price = _money(deal.get("price"))
        if was is None or price is None or was <= price:
            continue
        pct = round((1 - price / was) * 100)
        if pct < 15:
            continue
        deal["was"] = was
        deal["pct_off"] = pct
        deal.pop("was_label", None)


_CLICKS = None


def click_for(url):
    """CJ click URL for a plain product link already in the feed. Does not request it."""
    global _CLICKS
    if _CLICKS is None:
        _CLICKS = {}
        products, _checked = load_feed()
        for product in products:
            link = plain_link(product)
            click = click_url(product)
            if link and click:
                _CLICKS[link] = click
    if not isinstance(url, str) or not url or links.is_tracking_url(url):
        return ""
    return _CLICKS.get(url, "")


def _sample_deal(**kwargs):
    base = {
        "id": "sample-bottle",
        "brand": "Lancome",
        "name": "Libre Perfume",
        "size": "3.0 oz.",
        "type": "Eau de Parfum",
        "gender": "women",
        "price": 100.0,
        "was": 160.0,
        "retailer": "FragranceShop",
        "url": "https://www.fragranceshop.com/product/libre/",
    }
    base.update(kwargs)
    return base


def _sample_product(**kwargs):
    base = {
        "id": "1",
        "title": "Yves Saint Laurent Libre Eau De Parfum - 3Oz",
        "brand": "Yves Saint Laurent",
        "price": {"amount": "120.00", "currency": "USD"},
        "salePrice": None,
        "availability": "in stock",
        "link": "https://www.ecosmetics.com/product/libre/",
        "linkCode": {"clickUrl": "https://www.dpbolvw.net/click-101905413-14096339?url=https%3A%2F%2Fwww.ecosmetics.com%2Fproduct%2Flibre%2F"},
    }
    base.update(kwargs)
    return base


if __name__ == "__main__":
    libre = _sample_deal(brand="Yves Saint Laurent", name="Libre Perfume", id="fs-ysl-libre-edp-3")
    plain = _sample_product()
    flanker = _sample_product(
        id="2",
        title="Yves Saint Laurent Libre Le Parfum Eau De Parfum - 3Oz",
        link="https://www.ecosmetics.com/product/libre-le-parfum/",
    )
    if not same_bottle(libre, plain):
        raise SystemExit("libre eau de parfum should match")
    if same_bottle(libre, flanker):
        raise SystemExit("libre le parfum is a different bottle")
    crystal = _sample_deal(brand="Versace", name="Bright Crystal", id="bright-crystal", type="Eau de Toilette", gender="women", size="3.0 oz.")
    crystal_row = _sample_product(title="Versace Bright Crystal Eau De Toilette 3Oz", brand="Versace", link="https://www.ecosmetics.com/product/bright-crystal/")
    if same_bottle(crystal, crystal_row):
        raise SystemExit("bright crystal is excluded")
    out = _sample_product(availability="out of stock")
    if same_bottle(libre, out):
        raise SystemExit("out of stock should miss")
    edt = _sample_product(title="Yves Saint Laurent Libre Eau De Toilette - 3Oz")
    if same_bottle(libre, edt):
        raise SystemExit("eau de toilette is a different concentration")
    eau = _sample_deal(brand="Dior", name="Eau Sauvage Cologne", id="fs-dior-eau-sauvage-edt-3-4", type="Eau de Toilette", gender="men", size="3.4 oz.")
    sauvage_edt = _sample_product(title="Christian Dior Sauvage Eau De Toilette - 3.4Oz", brand="Christian Dior", link="https://www.ecosmetics.com/product/sauvage-edt/")
    eau_edt = _sample_product(title="Christian Dior Eau Sauvage Eau De Toilette - 3.4Oz", brand="Christian Dior", link="https://www.ecosmetics.com/product/eau-sauvage-edt/")
    if same_bottle(eau, sauvage_edt):
        raise SystemExit("sauvage is not eau sauvage")
    if not same_bottle(eau, eau_edt):
        raise SystemExit("eau sauvage eau de toilette should match")
    small = _sample_product(title="Yves Saint Laurent Libre Eau De Parfum - 1Oz")
    if same_bottle(libre, small):
        raise SystemExit("1 oz is a different size")
    if click_url(plain).startswith("https://www.dpbolvw.net/") is False:
        raise SystemExit("click url should be kept")
    print("ecosmetics ok")
