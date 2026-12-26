#!/usr/bin/env python3
"""Render calm 9:16 shorts into site/media/videos/.

Visuals follow the navy-and-gold bottle cards already on the site. Each short
opens with an honest hook, states the checked store and price, and ends on
that price plus scentdealsdaily.com. No affiliate URL is drawn or requested.
The card names the store and the price. It does not mention a compare-at,
list, or MSRP figure.

The price comes from data/deals.json at render time. A row is used only when
its checked time is within 48 hours, the retailer is allowed, and the brand
is not Ray-Ban or Oakley. A miss is skipped. Nothing is filled in.

Speech is a neural voice from edge-tts (free, no key). The default is
en-US-BrianMultilingualNeural at -5%: a conversational voice, short sentences,
and the pause a period already puts between them. en-US-AndrewNeural is still
available with SDD_TTS_VOICE. The whole line is synthesized in one pass with
natural spoken prices, then cleaned up (high-pass, light de-ess, gentle
compression, short fades). The music bed ducks under the voice and the final
mix is loudness-normalized to about -14 LUFS. If edge-tts is unreachable, a
local Piper voice (PIPER_MODEL, default en_US-ryan-high) or CMU Flite is used as a fallback. The click
and the music bed are generated in this script, so both are original.

Usage: render_newformat_videos.py [--only jazz] [--out-dir DIR] [--dry-prices]
Env: SDD_TTS_ENGINE (edge|piper), SDD_TTS_VOICE (default en-US-BrianMultilingualNeural), SDD_TTS_RATE (default -5%).

Each successful render updates site/media/videos/manifest.json with the SKU,
store, and price baked into that file. scripts/check_video_prices.py compares
the manifest with the current feed.
"""
import argparse
import datetime
import json
import math
import os
import shutil
import random
import struct
import subprocess
import tempfile
import time
import wave
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw, ImageFilter, ImageFont

import stock_state

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_DIR = os.path.join(ROOT, "scripts", "fonts")
OUT_DIR = os.path.join(ROOT, "site", "media", "videos")
MANIFEST = os.path.join(OUT_DIR, "manifest.json")
DEALS_PATH = os.path.join(ROOT, "data", "deals.json")
W, H = 1080, 1920
NAVY = (14, 24, 48)
GOLD = (224, 177, 90)
CREAM = (247, 241, 230)
MUTED = (198, 192, 180)
FPS = 30
XFADE = 0.40
HOOK_HOLD = 2.20
END_HOLD = 5.00
MAX_AGE = datetime.timedelta(hours=48)
ET = ZoneInfo("America/New_York")
# Marketplace and off-limits retailers. A video never names one of these.
EXCLUDED_STORES = (
    "amazon", "ebay", "walmart", "perfumesamerica", "nordstrom rack", "sephora",
)
EXCLUDED_BRANDS = ("ray-ban", "rayban", "oakley")
STORE_SPOKEN = {
    "FragranceShop": "Fragrance Shop",
    "FragranceNet": "Fragrance Net",
    "Perfumania": "Perfumania",
    "HottPerfume": "Hott Perfume",
}
_ONES = (
    "zero one two three four five six seven eight nine ten eleven twelve "
    "thirteen fourteen fifteen sixteen seventeen eighteen nineteen"
).split()
_TENS = "zero ten twenty thirty forty fifty sixty seventy eighty ninety".split()
_MONTHS = (
    "January February March April May June July August September October "
    "November December"
).split()
_ORDS = (
    "zeroth first second third fourth fifth sixth seventh eighth ninth tenth "
    "eleventh twelfth thirteenth fourteenth fifteenth sixteenth seventeenth "
    "eighteenth nineteenth twentieth twenty-first twenty-second twenty-third "
    "twenty-fourth twenty-fifth twenty-sixth twenty-seventh twenty-eighth "
    "twenty-ninth thirtieth thirty-first"
).split()

# legacy_price is the price already on screen in an existing file. The renderer
# does not reuse it. scripts/check_video_prices.py uses it until a new render
# writes the manifest entry.
SPECS = [
    {
        "file": "le-male-le-parfum-newformat.mp4",
        "sku": "FS191154",
        "deal_id": "fs-jpg-le-male-le-parfum-4-2",
        "image": "site/media/products/jean-paul-gaultier-le-male-le-parfum-cologne.jpg",
        "title": "Le Male Le Parfum",
        "spoken": "Jean Paul Gaultier Le Male Le Parfum",
        "line": "Eau de Parfum Intense · 4.2 oz",
        "size_spoken": "four point two ounce",
        "knockout": True,
        "legacy_price": 98.95,
        "legacy_store": "FragranceShop",
        "legacy_checked": "2026-11-27T00:00:00Z",
    },
    {
        "file": "1-million-lucky-newformat.mp4",
        "sku": "FS88837",
        "deal_id": "fs-paco-1-million-lucky-edt-3-4",
        "image": "site/media/products/paco-rabanne-1-million-lucky-cologne.jpg",
        "title": "1 Million Lucky",
        "spoken": "Paco Rabanne One Million Lucky",
        "line": "Eau de Toilette · 3.4 oz",
        "size_spoken": "three point four ounce",
        "knockout": False,
        "legacy_price": 75.95,
        "legacy_store": "FragranceShop",
        "legacy_checked": "2026-11-27T00:00:00Z",
    },
    {
        "file": "replica-jazz-club-newformat.mp4",
        "sku": "FS1609839",
        "deal_id": "fs-mm-jazz-club-edt-3-4",
        "image": "site/media/products/maison-margiela-replica-jazz-club.jpg",
        "title": "Replica Jazz Club",
        "spoken": "Maison Margiela Replica Jazz Club",
        "line": "Eau de Toilette · 3.4 oz",
        "size_spoken": "three point four ounce",
        "knockout": True,
        "legacy_price": 81.95,
        "legacy_store": "FragranceShop",
        "legacy_checked": "2026-11-27T00:00:00Z",
    },
    {
        "file": "jean-paul-gaultier-ultra-male-cologne-newformat.mp4",
        "sku": "FS191156",
        "deal_id": "fs-jpg-ultra-male-edt-4-2",
        "image": "site/media/products/jean-paul-gaultier-ultra-male-cologne.jpg",
        "title": "Ultra Male",
        "spoken": "Jean Paul Gaultier Ultra Male",
        "line": "Eau de Toilette · 4.2 oz",
        "size_spoken": "four point two ounce",
        "knockout": True,
        "legacy_price": 77.95,
        "legacy_store": "FragranceShop",
        "legacy_checked": "2026-12-01T00:00:00Z",
    },
    {
        "file": "montblanc-legend-cologne-newformat.mp4",
        "sku": "FS90750",
        "deal_id": "fs-montblanc-legend-edt-6-7",
        "image": "site/media/products/montblanc-legend-cologne.jpg",
        "title": "Montblanc Legend",
        "spoken": "Montblanc Legend",
        "line": "Eau de Toilette · 6.7 oz",
        "size_spoken": "six point seven ounce",
        "knockout": False,
        "legacy_price": 54.95,
        "legacy_store": "FragranceShop",
        "legacy_checked": "2026-12-01T00:00:00Z",
    },
    {
        "file": "carolina-herrera-very-good-girl-perfume-newformat.mp4",
        "sku": "FS191812",
        "deal_id": "fs-ch-very-good-girl-edp-1-7",
        "image": "site/media/products/carolina-herrera-very-good-girl-perfume.jpg",
        "title": "Very Good Girl",
        "spoken": "Carolina Herrera Very Good Girl",
        "line": "Eau de Parfum · 1.7 oz",
        "size_spoken": "one point seven ounce",
        "knockout": True,
        "legacy_price": 80.95,
        "legacy_store": "FragranceShop",
        "legacy_checked": "2026-12-01T00:00:00Z",
    },
    {
        "file": "dior-sauvage-elixir-cologne-newformat.mp4",
        "sku": "FS190134",
        "deal_id": "fs-dior-sauvage-elixir-edp-2",
        "image": "site/media/products/dior-sauvage-elixir-cologne.jpg",
        "title": "Sauvage Elixir",
        "spoken": "Dior Sauvage Elixir",
        "line": "Eau de Parfum · 2.0 oz",
        "size_spoken": "two ounce",
        "knockout": False,
        "legacy_price": 129.99,
        "legacy_store": "HottPerfume",
        "legacy_checked": "2026-12-13T03:03:49Z",
    },
    {
        "file": "azzaro-the-most-wanted-parfum-cologne-3-4-oz-newformat.mp4",
        "sku": "FS1191490",
        "deal_id": "fs-azzaro-most-wanted-parfum-3-4",
        "image": "site/media/products/azzaro-the-most-wanted-parfum-cologne-3-4-oz.jpg",
        "title": "The Most Wanted Parfum",
        "spoken": "Azzaro The Most Wanted Parfum",
        "line": "Parfum · 3.4 oz",
        "size_spoken": "three point four ounce",
        "knockout": True,
    },
    {
        "file": "jean-paul-gaultier-le-male-elixir-cologne-newformat.mp4",
        "sku": "FS191152",
        "deal_id": "fs-jpg-le-male-elixir-parfum-4-2",
        "image": "site/media/products/jean-paul-gaultier-le-male-elixir-cologne.jpg",
        "title": "Le Male Elixir",
        "spoken": "Jean Paul Gaultier Le Male Elixir",
        "line": "Parfum · 4.2 oz",
        "size_spoken": "four point two ounce",
        "knockout": True,
    },
    {
        "file": "azzaro-the-most-wanted-intense-cologne-newformat.mp4",
        "sku": "FS190074",
        "deal_id": "fs-azzaro-most-wanted-intense-edp-3-4",
        "image": "site/media/products/azzaro-the-most-wanted-intense-cologne.jpg",
        "title": "The Most Wanted Intense",
        "spoken": "Azzaro The Most Wanted Intense",
        "line": "Eau de Parfum · 3.4 oz",
        "size_spoken": "three point four ounce",
        "knockout": True,
    },
    {
        "file": "giorgio-armani-acqua-di-gio-profondo-cologne-6-7-oz-newformat.mp4",
        "sku": "FS190162",
        "deal_id": "fs-armani-acqua-di-gio-profondo-edp-6-7",
        "image": "site/media/products/giorgio-armani-acqua-di-gio-profondo-cologne-6-7-oz.jpg",
        "title": "Acqua di Gio Profondo",
        "spoken": "Giorgio Armani Acqua di Gio Profondo",
        "line": "Eau de Parfum · 6.7 oz",
        "size_spoken": "six point seven ounce",
        "knockout": True,
    },
    {
        "file": "yves-saint-laurent-black-opium-perfume-3-0-oz-newformat.mp4",
        "sku": "FS42082",
        "deal_id": "fs-ysl-black-opium-edp-3-0",
        "image": "site/media/products/yves-saint-laurent-black-opium-perfume-3-0-oz.jpg",
        "title": "Black Opium",
        "spoken": "Yves Saint Laurent Black Opium",
        "line": "Eau de Parfum · 3.0 oz",
        "size_spoken": "three ounce",
        "knockout": True,
    },
    {
        "file": "lanc-me-la-vie-est-belle-perfume-3-4-oz-newformat.mp4",
        "sku": "FS36521",
        "deal_id": "fs-lancome-la-vie-est-belle-edp-3-4",
        "image": "site/media/products/lanc-me-la-vie-est-belle-perfume-3-4-oz.jpg",
        "title": "La Vie Est Belle",
        "spoken": "Lancome La Vie Est Belle",
        "line": "Eau de Parfum · 3.4 oz",
        "size_spoken": "three point four ounce",
        "knockout": True,
    },
    {
        "file": "giorgio-armani-acqua-di-gio-cologne-newformat.mp4",
        "sku": "FS254",
        "deal_id": "giorgio-armani-acqua-di-gio-eau-de-toilette-cologne-for-men",
        "image": "site/media/products/giorgio-armani-acqua-di-gio-cologne.jpg",
        "title": "Acqua di Gio",
        "spoken": "Giorgio Armani Acqua di Gio",
        "line": "Eau de Toilette · 3.4 oz",
        "size_spoken": "three point four ounce",
        "knockout": False,
    },
    {
        "file": "paco-rabanne-one-million-cologne-newformat.mp4",
        "sku": "FS23395",
        "deal_id": "fs-paco-one-million-edt-6-7",
        "image": "site/media/products/paco-rabanne-one-million-cologne.jpg",
        "title": "1 Million",
        "spoken": "Paco Rabanne One Million",
        "line": "Eau de Toilette · 6.7 oz",
        "size_spoken": "six point seven ounce",
        "knockout": False,
    },
    # Dec 17: ten more distinct sold bottles (winners.json, exact SKU in deals.json).
    # No MP4 yet; the daily refresh renders missing specs in CI and commits them.
    {
        "file": "carolina-herrera-good-girl-blush-perfume-newformat.mp4",
        "sku": "FS1191386",
        "deal_id": "fs-ch-good-girl-blush-edp-2-7",
        "image": "site/media/products/carolina-herrera-good-girl-blush-perfume.jpg",
        "title": "Good Girl Blush",
        "spoken": "Carolina Herrera Good Girl Blush",
        "line": "Eau de Parfum · 2.7 oz",
        "size_spoken": "two point seven ounce",
        "knockout": True,
    },
    {
        "file": "carolina-herrera-good-girl-perfume-5-1-oz-newformat.mp4",
        "sku": "FS89509",
        "deal_id": "fs-ch-good-girl-edp-5-1",
        "image": "site/media/products/carolina-herrera-good-girl-perfume-5-1-oz.jpg",
        "title": "Good Girl",
        "spoken": "Carolina Herrera Good Girl",
        "line": "Eau de Parfum · 5.1 oz",
        "size_spoken": "five point one ounce",
        "knockout": True,
    },
    {
        "file": "maison-margiela-replica-afternoon-delight-newformat.mp4",
        "sku": "FS1609727",
        "deal_id": "fs-mm-afternoon-delight-edt-3-4",
        "image": "site/media/products/maison-margiela-replica-afternoon-delight.jpg",
        "title": "Replica Afternoon Delight",
        "spoken": "Maison Margiela Replica Afternoon Delight",
        "line": "Eau de Toilette · 3.4 oz",
        "size_spoken": "three point four ounce",
        "knockout": True,
    },
    {
        "file": "giorgio-armani-code-cologne-newformat.mp4",
        "sku": "FS16013",
        "deal_id": "fs-armani-code-edt-4-2",
        "image": "site/media/products/giorgio-armani-code-cologne.jpg",
        "title": "Armani Code",
        "spoken": "Giorgio Armani Code",
        "line": "Eau de Toilette · 4.2 oz",
        "size_spoken": "four point two ounce",
        "knockout": True,
    },
    {
        "file": "paco-rabanne-invictus-cologne-newformat.mp4",
        "sku": "FS36327",
        "deal_id": "fs-paco-invictus-edt-3-4",
        "image": "site/media/products/paco-rabanne-invictus-cologne.jpg",
        "title": "Invictus",
        "spoken": "Paco Rabanne Invictus",
        "line": "Eau de Toilette · 3.4 oz",
        "size_spoken": "three point four ounce",
        "knockout": True,
    },
    {
        "file": "billie-eilish-eilish-no-2-perfume-newformat.mp4",
        "sku": "FS190082",
        "deal_id": "billie-eilish-no-2-eau-de-parfum-perfume-for-women",
        "image": "site/media/products/billie-eilish-eilish-no-2-perfume.jpg",
        "title": "Eilish No. 2",
        "spoken": "Billie Eilish Eilish Number Two",
        "line": "Eau de Parfum · 3.4 oz",
        "size_spoken": "three point four ounce",
        "knockout": True,
    },
    {
        "file": "calvin-klein-free-cologne-newformat.mp4",
        "sku": "FS21361",
        "deal_id": "calvin-klein-free-mens-eau-de-toilette-spray",
        "image": "site/media/products/calvin-klein-free-cologne.jpg",
        "title": "CK Free",
        "spoken": "Calvin Klein Free",
        "line": "Eau de Toilette · 3.4 oz",
        "size_spoken": "three point four ounce",
        "knockout": True,
    },
    {
        "file": "juicy-couture-peace-love-juicy-couture-perfume-newformat.mp4",
        "sku": "FS192762",
        "deal_id": "peace-love-juicy-couture-by-juicy-couture-for-women-edp-spray",
        "image": "site/media/products/juicy-couture-peace-love-juicy-couture-perfume.jpg",
        "title": "Peace Love & Juicy Couture",
        "spoken": "Juicy Couture Peace Love and Juicy Couture",
        "line": "Eau de Parfum · 3.4 oz",
        "size_spoken": "three point four ounce",
        "knockout": True,
    },
    {
        "file": "abercrombie-fitch-fierce-cologne-6-7-oz-newformat.mp4",
        "sku": "FS190011",
        "deal_id": "fs-abercrombie-fierce-cologne-6-7",
        "image": "site/media/products/abercrombie-fitch-fierce-cologne-6-7-oz.jpg",
        "title": "Fierce",
        "spoken": "Abercrombie and Fitch Fierce",
        "line": "Cologne · 6.7 oz",
        "size_spoken": "six point seven ounce",
        "knockout": True,
    },
    {
        "file": "calvin-klein-beauty-perfume-newformat.mp4",
        "sku": "FS22172",
        "deal_id": "calvin-klein-beauty-perfume-eau-de-parfum-for-women",
        "image": "site/media/products/calvin-klein-beauty-perfume.jpg",
        "title": "CK Beauty",
        "spoken": "Calvin Klein Beauty",
        "line": "Eau de Parfum · 3.4 oz",
        "size_spoken": "three point four ounce",
        "knockout": True,
    },
]


def cents(amount):
    return int(round(float(amount) * 100))


def spoken_int(n):
    n = int(n)
    if n < 0 or n > 999:
        raise ValueError(f"price word out of range: {n}")
    if n < 20:
        return _ONES[n]
    if n < 100:
        tens, rest = divmod(n, 10)
        return _TENS[tens] if rest == 0 else f"{_TENS[tens]}-{_ONES[rest]}"
    hundreds, rest = divmod(n, 100)
    head = f"{_ONES[hundreds]} hundred"
    return head if rest == 0 else f"{head} {spoken_int(rest)}"


def spoken_price(amount):
    amount = round(float(amount), 2)
    dollars = int(amount)
    cents_n = int(round((amount - dollars) * 100))
    if cents_n == 0:
        word = "dollar" if dollars == 1 else "dollars"
        return f"{spoken_int(dollars)} {word}"
    return f"{spoken_int(dollars)} {spoken_int(cents_n)}"


def load_feed(path=DEALS_PATH):
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict) or not isinstance(data.get("deals"), list):
        raise SystemExit(f"{path} has no deals list")
    return data


def _checked_dt(deal):
    raw = deal.get("checked") or ""
    return datetime.datetime.strptime(raw, "%Y-%m-%dT%H:%M:%SZ").replace(
        tzinfo=datetime.timezone.utc
    )


def fresh(deal, now=None, feed_updated=None):
    # Blocked/stale-unknown and verified out-of-stock rows are never rendered.
    return stock_state.is_fresh(deal, feed_updated, now, max_age_h=48)


def allowed_store(name):
    folded = (name or "").lower().replace("-", " ").replace("_", " ")
    return not any(block in folded for block in EXCLUDED_STORES)


def allowed_brand(name):
    folded = (name or "").lower().replace("-", " ")
    return not any(block in folded for block in EXCLUDED_BRANDS)


def find_deal(feed, spec):
    deals = feed.get("deals") or []
    deal_id = spec.get("deal_id")
    if deal_id:
        for deal in deals:
            if deal.get("id") == deal_id:
                return deal
    sku = spec.get("sku")
    hits = [deal for deal in deals if sku and deal.get("sku") == sku]
    if len(hits) == 1:
        return hits[0]
    return None


def offers_for(deal):
    """Lead price first, then each compared store. Each row carries its own checked time."""
    rows = [{
        "retailer": deal.get("retailer") or "",
        "price": deal.get("price"),
        "url": deal.get("url") or "",
        "checked": deal.get("checked"),
        "brand": deal.get("brand") or "",
        "in_stock": deal.get("in_stock"),
        "stock_state": deal.get("stock_state"),
        "price_kept": deal.get("price_kept"),
    }]
    for comp in deal.get("comps") or []:
        if isinstance(comp, dict):
            rows.append({
                "retailer": comp.get("retailer") or "",
                "price": comp.get("price"),
                "url": comp.get("url") or "",
                "checked": comp.get("checked") or deal.get("checked"),
                "brand": deal.get("brand") or "",
                "in_stock": comp.get("in_stock"),
                "stock_state": comp.get("stock_state"),
                "price_kept": comp.get("price_kept"),
            })
    also = deal.get("also")
    if isinstance(also, dict):
        rows.append({
            "retailer": also.get("retailer") or "",
            "price": also.get("price"),
            "url": also.get("url") or "",
            "checked": also.get("checked") or deal.get("checked"),
            "brand": deal.get("brand") or "",
            "in_stock": also.get("in_stock"),
            "stock_state": also.get("stock_state"),
            "price_kept": also.get("price_kept"),
        })
    return [row for row in rows if row.get("price") not in (None, "")]


def pick_offer(deal, store=None):
    rows = offers_for(deal)
    if store:
        for row in rows:
            if row["retailer"] == store:
                return row
        return None
    return rows[0] if rows else None


def button_offer(deal):
    """The site's buy-button store, with that store's checked time.

    HottPerfume wins a tie or a lower live price. A higher HottPerfume price
    stays off the button. The 15% compare-at floor is the same one the site uses.
    """
    import hott_coupon
    chosen = hott_coupon.site_button(deal)
    retailer = chosen.get("retailer") or ""
    for row in offers_for(deal):
        if row.get("retailer") != retailer:
            continue
        try:
            if abs(float(row.get("price")) - float(chosen.get("price"))) < 0.009:
                return row
        except (TypeError, ValueError):
            continue
    if not retailer:
        return None
    return {
        "retailer": retailer,
        "price": chosen.get("price"),
        "url": chosen.get("url") or "",
        "checked": chosen.get("checked"),
        "brand": deal.get("brand") or "",
    }


def checked_label(deal):
    moment = _checked_dt(deal).astimezone(ET)
    shown = f"{moment.strftime('%b')} {moment.day}, {moment.year}"
    spoken = f"{_MONTHS[moment.month - 1]} {_ORDS[moment.day]}"
    return shown, spoken


def resolve(spec, feed, now=None):
    """Return (product, reason). product is None when the short must not be made.

    An existing short keeps the store already named on screen when that store
    still has a fresh price. HottPerfume replaces that store when its checked
    price is fresh and ties or beats the other stores, the same rule as the site.
    """
    deal = find_deal(feed, spec)
    if not deal:
        return None, "no current feed price within 48h"
    offer = None
    preferred = button_offer(deal)
    if preferred and preferred.get("retailer") == "HottPerfume" and fresh(preferred, now, feed.get("updated")):
        offer = preferred
    named = spec.get("legacy_store")
    if offer is None and named:
        current = pick_offer(deal, named)
        if current and allowed_store(current["retailer"]) and fresh(current, now, feed.get("updated")):
            offer = current
    if offer is None:
        offer = preferred
    if not offer:
        return None, "no current feed price within 48h"
    retailer = offer.get("retailer") or ""
    if not allowed_store(retailer):
        return None, f"store not allowed: {retailer}"
    if not allowed_brand(offer.get("brand") or "") or not allowed_brand(spec.get("spoken") or ""):
        return None, "brand not allowed"
    if not fresh(offer, now, feed.get("updated")):
        return None, "price not confirmed in the latest check"
    shown, spoken_day = checked_label(offer)
    price = round(float(offer["price"]), 2)
    store_spoken = STORE_SPOKEN.get(retailer, retailer)
    speech = (
        f"{spec['spoken']}. "
        f"The {spec['size_spoken']} bottle. "
        f"{store_spoken} has it for {spoken_price(price)}."
    )
    coupon = ""
    if retailer == "HottPerfume":
        import hott_coupon
        coupon = hott_coupon.caption_line(retailer)
        if coupon:
            speech = speech + " " + coupon
    low = speech.lower()
    for banned in ("hurry", "today only", "compare-at", "compare at", "msrp", "list price", "compliment"):
        if banned in low:
            raise SystemExit(f"speech refused ({banned}): {speech}")
    product = {
        "file": spec["file"],
        "image": spec["image"],
        "title": spec["title"],
        "line": spec["line"],
        "knockout": spec["knockout"],
        "price": f"${price:.2f}",
        "price_value": price,
        "store": retailer,
        "checked": shown,
        "checked_spoken": spoken_day,
        "checked_iso": offer.get("checked"),
        "sku": spec["sku"],
        "deal_id": spec["deal_id"],
        "speech": speech,
        "coupon": coupon,
    }
    return product, None


def load_manifest(path=MANIFEST):
    if not os.path.isfile(path):
        return {"updated": None, "videos": []}
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        return {"updated": None, "videos": []}
    videos = data.get("videos") if isinstance(data.get("videos"), list) else []
    return {"updated": data.get("updated"), "videos": videos}


def legacy_entry(spec):
    if spec.get("legacy_price") is None:
        return None
    return {
        "file": spec["file"],
        "path": f"site/media/videos/{spec['file']}",
        "sku": spec["sku"],
        "deal_id": spec["deal_id"],
        "store": spec.get("legacy_store"),
        "price": round(float(spec["legacy_price"]), 2),
        "checked": spec.get("legacy_checked"),
        "rendered": None,
        "source": "legacy-on-screen",
    }


def write_manifest(videos, updated, path=MANIFEST):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    payload = {"updated": updated, "videos": sorted(videos, key=lambda row: row["file"])}
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2)
        handle.write("\n")
    return payload


def record_render(product, rendered_at, path=MANIFEST):
    data = load_manifest(path)
    videos = [row for row in data["videos"] if row.get("file") != product["file"]]
    videos.append({
        "file": product["file"],
        "path": f"site/media/videos/{product['file']}",
        "sku": product["sku"],
        "deal_id": product["deal_id"],
        "store": product["store"],
        "price": product["price_value"],
        "checked": product["checked_iso"],
        "rendered": rendered_at,
        "source": "render",
    })
    return write_manifest(videos, rendered_at, path)


def font(name, size):
    path = os.path.join(FONT_DIR, name)
    return ImageFont.truetype(path, size)


def display(size):
    try:
        return font("PlayfairDisplay-Variable.ttf", size)
    except Exception:
        return font("SourceSans3-Semibold.ttf", size)


def sans(size, semibold=False):
    return font("SourceSans3-Semibold.ttf" if semibold else "SourceSans3-Regular.ttf", size)


def text_width(draw, text, face):
    return draw.textlength(text, font=face)


def center(draw, text, y, face, fill):
    width = text_width(draw, text, face)
    draw.text(((W - width) / 2, y), text, font=face, fill=fill)
    return y


def wrap(draw, text, face, max_width):
    words = text.split()
    lines, cur = [], ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if text_width(draw, trial, face) <= max_width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines or [text]


def canvas():
    image = Image.new("RGB", (W, H), NAVY)
    draw = ImageDraw.Draw(image)
    inset = 42
    draw.rectangle((inset, inset, W - inset, H - inset), outline=GOLD, width=3)
    return image, draw


def knock_white(image, tol=18):
    """Clear near-white pixels that touch the photo edge. Leave interior whites."""
    image = image.convert("RGBA")
    pixels = image.load()
    width, height = image.size
    seen = bytearray(width * height)
    stack = []

    def near(x, y):
        r, g, b, _a = pixels[x, y]
        return r >= 255 - tol and g >= 255 - tol and b >= 255 - tol

    for x in range(width):
        stack.append((x, 0))
        stack.append((x, height - 1))
    for y in range(height):
        stack.append((0, y))
        stack.append((width - 1, y))
    cleared = 0
    while stack:
        x, y = stack.pop()
        index = y * width + x
        if seen[index]:
            continue
        seen[index] = 1
        if not near(x, y):
            continue
        r, g, b, _a = pixels[x, y]
        pixels[x, y] = (r, g, b, 0)
        cleared += 1
        if x + 1 < width:
            stack.append((x + 1, y))
        if x:
            stack.append((x - 1, y))
        if y + 1 < height:
            stack.append((x, y + 1))
        if y:
            stack.append((x, y - 1))
    # A photo that is mostly white margin still keeps the bottle. Abort only when
    # the flood reaches so far that a white box has been eaten with the backdrop.
    if cleared > width * height * 0.88:
        return None
    # One pass to drop a thin white fringe next to cleared pixels.
    fringe = []
    for y in range(height):
        for x in range(width):
            r, g, b, a = pixels[x, y]
            if a == 0 or min(r, g, b) < 248:
                continue
            if any(
                0 <= nx < width and 0 <= ny < height and pixels[nx, ny][3] == 0
                for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1))
            ):
                fringe.append((x, y))
    for x, y in fringe:
        r, g, b, _a = pixels[x, y]
        pixels[x, y] = (r, g, b, 0)
    return image


def load_bottle(rel, knockout, max_w, max_h):
    image = Image.open(os.path.join(ROOT, rel)).convert("RGBA")
    if knockout:
        cut = knock_white(image)
        if cut is not None:
            image = cut
    bounds = image.getbbox()
    if bounds:
        image = image.crop(bounds)
    scale = min(max_w / image.width, max_h / image.height)
    if abs(scale - 1) > 0.01:
        image = image.resize(
            (max(1, int(image.width * scale)), max(1, int(image.height * scale))),
            Image.Resampling.LANCZOS,
        )
    if image.mode != "RGBA":
        image = image.convert("RGBA")
    # Soften a hard cut edge against the navy field.
    if knockout:
        alpha = image.getchannel("A").filter(ImageFilter.GaussianBlur(0.6))
        image.putalpha(alpha)
    return image


def paste_center(base, sprite, y):
    x = (W - sprite.width) // 2
    base.paste(sprite, (x, int(y)), sprite)


def draw_wordmark(draw, y):
    face = sans(34, semibold=True)
    center(draw, "ScentDealsDaily", y, face, GOLD)
    rule_w = 92
    draw.rectangle(((W - rule_w) / 2, y + 52, (W + rule_w) / 2, y + 56), fill=GOLD)


def card_hook(product):
    image, draw = canvas()
    draw_wordmark(draw, 250)
    title_face = display(78)
    lines = wrap(draw, product["title"], title_face, 900)
    y = 520
    hook = display(64)
    center(draw, "The price we checked", y, hook, CREAM)
    y = 700
    for line in lines:
        center(draw, line, y, title_face, CREAM)
        y += 96
    center(draw, product["line"], y + 20, sans(36), MUTED)
    return image


def card_product(product):
    image, draw = canvas()
    draw_wordmark(draw, 78)
    title_face = display(68)
    lines = wrap(draw, product["title"], title_face, 920)
    y = 180
    for line in lines:
        center(draw, line, y, title_face, CREAM)
        y += 82
    center(draw, product["line"], y + 4, sans(32), MUTED)
    bottle = load_bottle(product["image"], product["knockout"], 860, 820)
    paste_center(image, bottle, 430)
    price_y = 1320
    center(draw, product["price"], price_y, display(108), GOLD)
    center(draw, f"at {product['store']}", price_y + 130, sans(36, semibold=True), CREAM)
    if product.get("coupon"):
        import hott_coupon
        code = (hott_coupon.load() or {}).get("code") or ""
        center(draw, "before code · extra 10% off $50+", price_y + 186, sans(26), CREAM)
        if code:
            center(draw, f"code {code}", price_y + 228, sans(28), GOLD)
    center(draw, checked_line(product), 1728, sans(28), MUTED)
    center(draw, "#ad · Affiliate links may earn us a commission", 1790, sans(26), GOLD)
    return image


def card_end(product):
    image, draw = canvas()
    draw_wordmark(draw, 280)
    center(draw, "The price we checked", 520, display(58), CREAM)
    lines = wrap(draw, product["title"], display(64), 920)
    y = 640
    for line in lines:
        center(draw, line, y, display(64), CREAM)
        y += 80
    center(draw, product["price"], y + 40, display(120), GOLD)
    center(draw, f"at {product['store']}", y + 190, sans(40, semibold=True), CREAM)
    if product.get("coupon"):
        import hott_coupon
        code = (hott_coupon.load() or {}).get("code") or ""
        center(draw, "before code · extra 10% off $50+", y + 260, sans(28), CREAM)
        if code:
            center(draw, f"code {code}", y + 310, sans(32), GOLD)
    center(draw, "scentdealsdaily.com", 1500, display(52), CREAM)
    center(draw, checked_line(product), 1620, sans(30), MUTED)
    center(draw, "#ad · Affiliate links may earn us a commission", 1690, sans(26), GOLD)
    return image


def write_wav(path, samples, rate=44100):
    with wave.open(path, "w") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(rate)
        frames = b"".join(struct.pack("<h", max(-32767, min(32767, int(s)))) for s in samples)
        handle.writeframes(frames)


def synth_bed(path, seconds):
    """Quiet original pad. Two low fifths, no borrowed recording."""
    rate = 44100
    n = int(seconds * rate)
    tones = (146.83, 220.00, 293.66)  # D3, A3, D4
    out = []
    for i in range(n):
        t = i / rate
        fade = 1.0
        if t < 1.2:
            fade = t / 1.2
        elif t > seconds - 1.4:
            fade = max(0.0, (seconds - t) / 1.4)
        trem = 0.85 + 0.15 * math.sin(2 * math.pi * 0.18 * t)
        sample = 0.0
        for freq in tones:
            sample += math.sin(2 * math.pi * freq * t)
        sample = sample / len(tones) * 0.045 * fade * trem
        out.append(sample * 32767)
    write_wav(path, out, rate)


def synth_click(path):
    """Short original cap click: a damped noise burst, not a sampled recording."""
    rate = 44100
    n = int(0.09 * rate)
    rng = random.Random(27)
    prev = 0.0
    out = []
    for i in range(n):
        t = i / rate
        noise = rng.uniform(-1, 1)
        # Simple high-pass so it reads as a click rather than a thud.
        hp = noise - prev
        prev = noise
        env = math.exp(-t * 55)
        out.append(hp * env * 0.55 * 32767)
    write_wav(path, out, rate)


# Spoken once at the end of every short, matching the end card.
def checked_line(product):
    return f"Price checked {product['checked']} and may change"


def outro_for(product):
    spoken = product.get("checked_spoken", "November twenty-seventh")
    return f"Price checked {spoken}. More at Scent Deals Daily dot com."


TTS_VOICE = os.environ.get("SDD_TTS_VOICE", "en-US-BrianMultilingualNeural")
TTS_RATE = os.environ.get("SDD_TTS_RATE", "-5%")
# Voice cleanup: drop rumble, tame harsh "s" sounds, even out level, soft edges.
VOICE_CHAIN = (
    "silenceremove=start_periods=1:start_threshold=-50dB,"
    "areverse,silenceremove=start_periods=1:start_threshold=-50dB,areverse,"
    "highpass=f=85,lowpass=f=12000,"
    "deesser=i=0.35:m=0.5:f=0.5,"
    "acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120:makeup=2,"
    "afade=t=in:d=0.04"
)


# Local neural fallback: download once from huggingface.co/rhasspy/piper-voices
# (en/en_US/ryan/high) and `pip install piper-tts`.
DEFAULT_PIPER = os.path.expanduser("~/.local/share/piper-voices/en_US-ryan-high.onnx")


def _tool(name):
    found = shutil.which(name)
    if found:
        return found
    candidate = os.path.expanduser(os.path.join("~", ".local", "bin", name))
    if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
        return candidate
    return None


def _raw_tts(text, path):
    """Synthesize the whole line in one pass. Returns the raw audio path."""
    raw = path + ".raw.mp3"
    edge = _tool("edge-tts")
    if os.environ.get("SDD_TTS_ENGINE", "edge") == "edge" and edge:
        for attempt in range(4):
            try:
                subprocess.check_call(
                    [edge, "--voice", TTS_VOICE, f"--rate={TTS_RATE}",
                     "--text", text, "--write-media", raw],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                )
                return raw
            except subprocess.CalledProcessError:
                time.sleep(3 * (attempt + 1))  # service hiccup or rate limit
        print("edge-tts failed 4 times; trying local fallback")
    model = os.environ.get("PIPER_MODEL", DEFAULT_PIPER)
    if model and os.path.exists(model):
        raw = path + ".raw.wav"
        subprocess.run(
            ["piper", "--model", model, "--length_scale", "1.08",
             "--sentence_silence", "0.25", "--output_file", raw],
            input=text, text=True, check=True,
        )
        return raw
    if shutil.which("flite"):
        raw = path + ".raw.wav"
        subprocess.check_call(["flite", "-voice", "slt", "--setf",
                               "duration_stretch=1.12", "-t", text, "-o", raw])
        return raw
    raise SystemExit("no TTS engine available (pip install edge-tts)")


def speak(text, path):
    raw = _raw_tts(text, path)
    subprocess.check_call(
        ["ffmpeg", "-y", "-v", "error", "-i", raw, "-af", VOICE_CHAIN,
         "-ar", "44100", "-ac", "1", path]
    )


def render_product(product, work, out_dir=OUT_DIR):
    hook = card_hook(product)
    mid = card_product(product)
    end = card_end(product)
    stem = os.path.splitext(product["file"])[0]
    hook_p = os.path.join(work, stem + "-hook.png")
    mid_p = os.path.join(work, stem + "-mid.png")
    end_p = os.path.join(work, stem + "-end.png")
    hook.save(hook_p)
    mid.save(mid_p)
    end.save(end_p)
    voice = os.path.join(work, stem + "-voice.wav")
    spoken = product["speech"] + " " + outro_for(product)
    speak(spoken, voice)

    def voice_seconds():
        return float(
            subprocess.check_output(
                ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", voice],
                text=True,
            ).strip()
        )

    def timeline(voice_len):
        voice_start = 0.45
        product_span = max(12.0, voice_start + voice_len + 1.3)
        first_offset = HOOK_HOLD - XFADE
        combined = first_offset + product_span
        offset2 = combined - XFADE
        total = offset2 + END_HOLD
        return voice_start, product_span, first_offset, offset2, total

    voice_len = voice_seconds()
    voice_start, product_span, first_offset, offset2, total = timeline(voice_len)
    coupon = (product.get("coupon") or "").strip()
    if total > 25 and coupon and product["speech"].rstrip().endswith(coupon):
        # The card still names the code. The spoken line keeps the price so the
        # short stays inside 15-25 seconds.
        spoken = product["speech"][: -len(coupon)].strip() + " " + outro_for(product)
        speak(spoken, voice)
        voice_len = voice_seconds()
        voice_start, product_span, first_offset, offset2, total = timeline(voice_len)
    if not 15 <= total <= 25:
        raise SystemExit(f"{product['file']}: duration {total:.2f}s is outside 15-25")
    bed = os.path.join(work, stem + "-bed.wav")
    click = os.path.join(work, stem + "-click.wav")
    synth_bed(bed, total)
    synth_click(click)
    out = os.path.join(out_dir, product["file"])
    filter_v = (
        f"[0:v]scale={W}:{H},format=yuv420p,setpts=PTS-STARTPTS,fps={FPS},settb=1/{FPS}[v0];"
        f"[1:v]scale={W}:{H},format=yuv420p,setpts=PTS-STARTPTS,fps={FPS},settb=1/{FPS}[v1];"
        f"[2:v]scale={W}:{H},format=yuv420p,setpts=PTS-STARTPTS,fps={FPS},settb=1/{FPS}[v2];"
        f"[v0][v1]xfade=transition=fade:duration={XFADE}:offset={first_offset:.3f}[vx];"
        f"[vx][v2]xfade=transition=fade:duration={XFADE}:offset={offset2:.3f}[v]"
    )
    vs = int(voice_start * 1000)
    filter_a = (
        # Warm the generated pad and keep it well under the voice.
        f"[3:a]lowpass=f=1800,volume=0.30,aformat=channel_layouts=stereo,apad=whole_dur={total:.3f}[bedraw];"
        f"[4:a]adelay={vs}|{vs},aformat=channel_layouts=stereo,apad=whole_dur={total:.3f},asplit=2[voice][vkey];"
        # Duck the bed about 8-10 dB while the voice is talking, smooth release.
        f"[bedraw][vkey]sidechaincompress=threshold=0.02:ratio=6:attack=40:release=450[bed];"
        f"[5:a]volume=0.35,adelay=280|280,aformat=channel_layouts=stereo,apad=whole_dur={total:.3f}[click];"
        f"[bed][voice][click]amix=inputs=3:duration=first:normalize=0,"
        f"loudnorm=I=-14:TP=-1.5:LRA=7,aresample=44100,"
        f"afade=t=out:st={max(0.0, total - 0.6):.3f}:d=0.6[a]"
    )
    partial = out + ".partial.mp4"
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-framerate", str(FPS), "-loop", "1", "-t", f"{HOOK_HOLD:.3f}", "-i", hook_p,
        "-framerate", str(FPS), "-loop", "1", "-t", f"{product_span:.3f}", "-i", mid_p,
        "-framerate", str(FPS), "-loop", "1", "-t", f"{END_HOLD:.3f}", "-i", end_p,
        "-i", bed, "-i", voice, "-i", click,
        "-filter_complex", filter_v + ";" + filter_a,
        "-map", "[v]", "-map", "[a]",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-profile:v", "high", "-crf", "20",
        "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-ac", "2",
        "-movflags", "+faststart",
        "-t", f"{total:.3f}",
        partial,
    ]
    try:
        subprocess.check_call(cmd)
    except Exception:
        if os.path.exists(partial):
            os.remove(partial)
        raise
    os.replace(partial, out)
    print(f"wrote {out} ({total:.2f}s, voice {voice_len:.2f}s, {product['store']} {product['price']})")
    return hook_p, mid_p, end_p, out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", action="append", default=[], help="render products whose file, sku, or deal id contains this. Repeatable.")
    parser.add_argument("--out-dir", default=OUT_DIR)
    parser.add_argument("--dry-prices", action="store_true", help="print the feed price and speech, and do not render")
    args = parser.parse_args()
    os.makedirs(args.out_dir, exist_ok=True)
    feed = load_feed()
    now = datetime.datetime.now(datetime.timezone.utc)
    selected = []
    for spec in SPECS:
        blob = " ".join(str(spec.get(key) or "") for key in ("file", "sku", "deal_id"))
        if args.only and not any(part in blob for part in args.only):
            continue
        selected.append(spec)
    if args.only and not selected:
        raise SystemExit("no product matched --only")
    rendered_at = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    failed = False
    with tempfile.TemporaryDirectory(prefix="sdd-video-") as work:
        for spec in selected:
            product, reason = resolve(spec, feed, now)
            if product is None:
                print(f"skip {spec['file']}: {reason}")
                failed = True
                continue
            print(f"{spec['sku']} {product['store']} {product['price']} checked {product['checked_iso']}")
            print(f"  {product['speech']}")
            if args.dry_prices:
                continue
            render_product(product, work, args.out_dir)
            if os.path.abspath(args.out_dir) == os.path.abspath(OUT_DIR):
                record_render(product, rendered_at)
    if failed and not args.dry_prices:
        raise SystemExit("one or more videos were not rendered")


if __name__ == "__main__":
    main()
