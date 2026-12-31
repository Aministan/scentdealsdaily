#!/usr/bin/env python3
"""HottPerfume reader code. One switch in data/config.json.

stores.HottPerfume.coupon.active turns the note on or off everywhere.
The sentence is the offer HottPerfume sent: extra 10% off orders of $50
or more. The live code comes from config. It is not a store price. Deal
pages keep the checked price and do not subtract 10% from a bottle price.
"""
from __future__ import annotations

import datetime
import json
import os
import re

try:
    from zoneinfo import ZoneInfo
    ET = ZoneInfo("America/New_York")
except Exception:
    ET = datetime.timezone(datetime.timedelta(hours=-5))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = os.path.join(ROOT, "data", "config.json")
DEALS = os.path.join(ROOT, "data", "deals.json")
RETAILER = "HottPerfume"


def _ended(coupon, now=None):
    """True when the config coupon carries an ends date that has passed (ET).

    ends is a YYYY-MM-DD day; the code stays live through 23:59:59 ET that
    day and hides from the next build after it. No ends date, no auto-hide.
    """
    raw = str(coupon.get("ends") or "").strip()
    if not raw:
        return False
    try:
        day = datetime.date.fromisoformat(raw[:10])
    except ValueError:
        return False
    end = datetime.datetime(day.year, day.month, day.day, 23, 59, 59, tzinfo=ET)
    if now is None:
        now = datetime.datetime.now(ET)
    elif now.tzinfo is None:
        now = now.replace(tzinfo=ET)
    return now.astimezone(ET) > end


def coupon_from(doc):
    """The active coupon dict, or None when the switch is off or the fields are empty."""
    if not isinstance(doc, dict):
        return None
    stores = doc.get("stores")
    if not isinstance(stores, dict):
        return None
    store = stores.get(RETAILER)
    if not isinstance(store, dict):
        return None
    coupon = store.get("coupon")
    if not isinstance(coupon, dict) or coupon.get("active") is not True:
        return None
    code = str(coupon.get("code") or "").strip()
    terms = str(coupon.get("terms") or "").strip()
    if not code or not terms:
        return None
    if _ended(coupon):
        return None
    return {
        "code": code,
        "terms": terms,
        "min_order": coupon.get("min_order"),
        "percent_off": coupon.get("percent_off"),
        "ends": str(coupon.get("ends") or "").strip() or None,
    }


def load(path=CONFIG):
    try:
        doc = json.load(open(path, encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return coupon_from(doc)


def caption_line(retailer):
    """One caption sentence when the buy button is HottPerfume. Empty for every other store."""
    if retailer != RETAILER:
        return ""
    coupon = load()
    if not coupon:
        return ""
    return (
        f"Extra 10% off orders of $50 or more at HottPerfume with code {coupon['code']}. "
        "The price is before the code."
    )


def site_button(deal):
    """The buy-button store for one bottle. Does not mutate the deal.

    Same rule as the site: HottPerfume when its live price ties or beats the
    other stores, then the 15% compare-at floor. A higher HottPerfume price
    stays off the button.
    """
    import merchants
    if not isinstance(deal, dict):
        return {}
    also = deal.get("also")
    trial = {
        "retailer": deal.get("retailer"),
        "price": deal.get("price"),
        "url": deal.get("url"),
        "was": deal.get("was"),
        "pct_off": deal.get("pct_off"),
        "checked": deal.get("checked"),
        "in_stock": deal.get("in_stock"),
        "comps": deal.get("comps"),
        "also": dict(also) if isinstance(also, dict) else also,
    }
    merchants.apply_deal(trial)
    return trial


def _slug(text):
    return re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")


def page_path(deal):
    text = f"{deal.get('brand') or ''} {deal.get('name') or ''}"
    if deal.get("url_size"):
        text = f"{text} {deal.get('size') or ''}"
    return "/fragrance/" + _slug(text) + "/"


def retailer_for_page(page, deals_path=DEALS):
    """Buy-button store for a bottle page, or "" when the page is not a deal row."""
    page = page or ""
    if not page.startswith("/"):
        page = "/" + page
    page = page.split("?", 1)[0].split("#", 1)[0]
    if not page.endswith("/"):
        page += "/"
    try:
        doc = json.load(open(deals_path, encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return ""
    for deal in doc.get("deals") or []:
        if isinstance(deal, dict) and page_path(deal) == page:
            return site_button(deal).get("retailer") or ""
    return ""


if __name__ == "__main__":
    _doc = {"stores": {"HottPerfume": {"coupon": {"active": True, "code": "GIFT26", "terms": "Extra 10% off orders of $50 or more", "ends": "2020-01-01"}}}}
    if coupon_from(_doc) is not None:
        raise SystemExit("an ends date in the past did not hide the coupon")
    _doc["stores"]["HottPerfume"]["coupon"]["ends"] = "2999-01-01"
    if coupon_from(_doc) is None:
        raise SystemExit("a future ends date hid the coupon early")
    _doc["stores"]["HottPerfume"]["coupon"]["ends"] = ""
    if coupon_from(_doc) is None:
        raise SystemExit("a blank ends date hid an open-ended coupon")
    coupon = load()
    if not coupon:
        import json as _json
        _cfg = _json.load(open(CONFIG, encoding="utf-8"))
        _raw = _cfg["stores"]["HottPerfume"]["coupon"]
        if _raw.get("active") is True and _ended(_raw):
            print("hott coupon: ends date passed, coupon hidden")
            raise SystemExit(0)
        raise SystemExit(f"config coupon: {coupon}")
    if coupon.get("code") != "GIFT26":
        raise SystemExit(f"config coupon: {coupon}")
    if coupon.get("terms") != "Extra 10% off orders of $50 or more":
        raise SystemExit(f"terms drifted: {coupon.get('terms')}")
    if coupon.get("percent_off") != 10 or coupon.get("min_order") != 50:
        raise SystemExit("coupon numbers drifted")
    if coupon.get("ends"):
        raise SystemExit("GIFT26 has no listed expiry; do not invent an ends date")
    line = caption_line("HottPerfume")
    if "GIFT26" not in line or "orders of $50 or more" not in line or "before the code" not in line:
        raise SystemExit(line)
    if caption_line("FragranceShop") or caption_line("Perfumania") or caption_line(""):
        raise SystemExit("the code leaked onto another store")
    if "stack" in line.lower() or re.search(r"\$\d", line.replace("$50", "")):
        raise SystemExit(f"caption invented a price or a stack claim: {line}")
    off = coupon_from({"stores": {"HottPerfume": {"coupon": {"active": False, "code": "GIFT26", "terms": "Extra 10% off orders of $50 or more"}}}})
    if off is not None:
        raise SystemExit("active false did not turn the coupon off")
    sample = {
        "retailer": "FragranceShop",
        "price": 93.95,
        "url": "https://www.fragranceshop.com/product/good-girl/",
        "was": 200,
        "comps": [{"retailer": "HottPerfume", "price": 89.99, "url": "https://hottperfume.com/good-girl", "checked": "2026-12-12T04:22:09Z"}],
    }
    if site_button(sample).get("retailer") != "HottPerfume":
        raise SystemExit("a lower HottPerfume price should be the button")
    if sample.get("retailer") != "FragranceShop":
        raise SystemExit("site_button mutated the deal")
    higher = {
        "retailer": "FragranceShop",
        "price": 88.95,
        "url": "https://www.fragranceshop.com/product/donna/",
        "was": 180,
        "comps": [{"retailer": "HottPerfume", "price": 89.99, "url": "https://hottperfume.com/donna"}],
    }
    if site_button(higher).get("retailer") != "FragranceShop":
        raise SystemExit("a higher HottPerfume price should stay off the button")
    if caption_line(site_button(higher).get("retailer")):
        raise SystemExit("a second-option bottle got a HottPerfume caption")
    print("hott coupon ok")
