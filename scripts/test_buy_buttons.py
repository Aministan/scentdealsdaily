#!/usr/bin/env python3
"""Every product-card Buy button belongs to that card's product and store.

Reads built HTML only. Affiliate hrefs are checked as strings and never opened.
"""
from __future__ import annotations

import html
import json
import os
import re
import sys
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
DEALS = os.path.join(ROOT, "data", "deals.json")
TRACKING = re.compile(
    r"anrdoezrs|jdoqocy|tkqlhce|dpbolvw|kqzyfj|emjcd|awin1|linksynergy|/go/",
    re.I,
)
STORE_HOST = {
    "fragranceshop.com": "FragranceShop",
    "perfumania.com": "Perfumania",
    "fragrancenet.com": "FragranceNet",
    "ecosmetics.com": "eCosmetics",
    "hottperfume.com": "HottPerfume",
}


def fail(message):
    print(message, file=sys.stderr)
    raise SystemExit(1)


def dest_url(href):
    raw = html.unescape(href or "")
    parts = urllib.parse.urlsplit(raw)
    qs = urllib.parse.parse_qs(parts.query)
    for key in ("url", "ued", "murl"):
        if qs.get(key):
            return urllib.parse.unquote(qs[key][0])
    return raw


def store_of(url):
    host = urllib.parse.urlsplit(url).netloc.lower()
    for needle, name in STORE_HOST.items():
        if needle in host:
            return name
    return ""


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")


def load_deals():
    data = json.load(open(DEALS, encoding="utf-8"))
    rows = []
    for d in data.get("deals") or []:
        if not isinstance(d, dict):
            continue
        base = slug(f"{d.get('brand') or ''} {d.get('name') or ''}")
        size_slug = slug(f"{d.get('brand') or ''} {d.get('name') or ''} {d.get('size') or ''}")
        urls = [d.get("url") or ""]
        for comp in d.get("comps") or []:
            if isinstance(comp, dict) and comp.get("url"):
                urls.append(comp["url"])
        also = d.get("also") if isinstance(d.get("also"), dict) else None
        if also and also.get("url"):
            urls.append(also["url"])
        rows.append({
            "id": d.get("id"),
            "slugs": {base, size_slug},
            "urls": [u.split("?")[0].rstrip("/").lower() for u in urls if u],
            "retailer": d.get("retailer"),
        })
    return rows


def card_product(card):
    key = re.search(r'data-product="([^"]+)"', card)
    if key:
        return key.group(1)
    href = re.search(r'href="(/fragrance/[^"]+/)"', card) or re.search(r"href='(/fragrance/[^']+/)'", card)
    if href:
        return href.group(1).strip("/").split("/")[-1]
    return ""


def main():
    deals = load_deals()
    pages = [
        os.path.join(SITE, "index.html"),
        os.path.join(SITE, "men", "index.html"),
        os.path.join(SITE, "women", "index.html"),
        os.path.join(SITE, "unisex", "index.html"),
    ]
    checked = 0
    for path in pages:
        if not os.path.isfile(path):
            fail(f"{path}: missing")
        text = open(path, encoding="utf-8").read()
        rel = os.path.relpath(path, SITE)
        cards = re.findall(r"<article\b[^>]*class=['\"][^'\"]*\bcard\b[^'\"]*['\"][^>]*>(.*?)</article>", text, re.S)
        if not cards:
            fail(f"{rel}: no product cards")
        # Orphan buy buttons sit outside a card.
        stripped = re.sub(r"<article\b[^>]*class=['\"][^'\"]*\bcard\b[^'\"]*['\"][^>]*>.*?</article>", "", text, flags=re.S)
        if re.search(r">Buy at [^<]+</a>", stripped.split("<main>", 1)[-1].split("</main>", 1)[0]):
            # Lead and fold buttons are allowed outside cards; a lone button after a list is not.
            selling = re.search(r"id='(?:selling-now|people-buying)'>(.*?)</section>", text, re.S)
            if selling and re.search(r">Buy at [^<]+</a>", selling.group(1)) and "<article" not in selling.group(1):
                fail(f"{rel}: selling list still has an orphan Buy button")
        for i, card in enumerate(cards, 1):
            btn = re.search(r'<a\b[^>]*class="btn"[^>]*href="([^"]+)"[^>]*>([^<]+)</a>', card)
            if not btn:
                btn = re.search(r"<a\b[^>]*class=\"btn\"[^>]*>([^<]+)</a>", card)
                href_m = re.search(r'href="([^"]+)"', card[card.find("class=\"btn\"")-80:] if "class=\"btn\"" in card else "")
            if not btn:
                fail(f"{rel}: card {i} has no Buy button")
            href = html.unescape(btn.group(1) if btn.lastindex >= 1 and btn.group(1).startswith("http") else "")
            if not href:
                href_m = re.search(r'<a\b[^>]*class="btn"[^>]*href="([^"]+)"', card)
                href = html.unescape(href_m.group(1)) if href_m else ""
            label = html.unescape(re.search(r">([^<]+)</a>", btn.group(0)).group(1)).strip()
            if not label.startswith("Buy at "):
                fail(f"{rel}: card {i} button is {label!r}")
            store = re.split(r"\s+[–-]\s+\$", label[len("Buy at "):], 1)[0].strip()
            price = re.search(r"\$(\d+\.\d{2})", label)
            card_price = re.search(r'class="price">\$(\d+\.\d{2})<', card) or re.search(r"class='price'>\$(\d+\.\d{2})<", card)
            if price and card_price and price.group(1) != card_price.group(1):
                fail(f"{rel}: card {i} button price {price.group(1)} != card {card_price.group(1)}")
            if f"at {store}" not in card and store not in card:
                fail(f"{rel}: card {i} store {store} is not on the card")
            dest = dest_url(href)
            dest_store = store_of(dest) or store_of(href)
            if dest_store and dest_store != store:
                fail(f"{rel}: card {i} button store {store} does not match href store {dest_store}")
            product = card_product(card)
            dest_l = dest.split("?")[0].rstrip("/").lower()
            matched = False
            for deal in deals:
                if product and product not in deal["slugs"] and product != deal["id"]:
                    continue
                if any(dest_l == u or dest_l in u or u in dest_l for u in deal["urls"]):
                    matched = True
                    break
                if product and product in deal["slugs"]:
                    matched = True
                    break
            if product and not matched:
                # Destination path should still name the same bottle when the slug is on the card.
                token = product.replace("-cologne", "").replace("-perfume", "")
                if token and token not in dest_l and token not in href.lower():
                    fail(f"{rel}: card {i} href is not the same product as {product}")
            if TRACKING.search(href) and "nofollow" not in btn.group(0):
                fail(f"{rel}: card {i} affiliate button lost rel nofollow")
            checked += 1
    print(f"buy buttons: {checked} card buttons match their product and store")
    return 0


if __name__ == "__main__":
    sys.exit(main())
