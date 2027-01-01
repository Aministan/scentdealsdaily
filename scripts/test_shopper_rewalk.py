#!/usr/bin/env python3
"""Shopper re-walk checks on the built site.

Reads built HTML only. Does not request any URL, including affiliate click URLs.
"""
from __future__ import annotations

import html as html_lib
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")


def fail(message):
    print(message, file=sys.stderr)
    raise SystemExit(1)


def read(rel):
    path = os.path.join(SITE, rel)
    if not os.path.isfile(path):
        fail(f"{rel} is missing")
    return open(path, encoding="utf-8").read()


def hott_price(html):
    prices = [float(p) for p in re.findall(r"\$(\d+\.\d{2})\s+at HottPerfume", html)]
    prices += [float(p) for p in re.findall(r"HottPerfume[^$]{0,40}\$(\d+\.\d{2})", html)]
    return prices[0] if prices else None


def main():
    under = []
    frag = os.path.join(SITE, "fragrance")
    for name in sorted(os.listdir(frag)):
        rel = f"fragrance/{name}/index.html"
        path = os.path.join(SITE, rel)
        if not os.path.isfile(path):
            continue
        html = open(path, encoding="utf-8").read()
        main = html.split("<main>", 1)[-1]
        if "HottPerfume" not in main:
            continue
        price = hott_price(main)
        if price is None or price + 1e-9 >= 50:
            continue
        under.append(rel)
        lead = re.search(r"Lowest verified price:.*?</p>", main)
        top = re.search(r"id='deal-top-cta'.*?</div>", main, re.S)
        blob = (lead.group(0) if lead else "") + (top.group(0) if top else "")
        if "GIFT26" in blob or "code-chip" in blob:
            fail(f"{rel}: GIFT26 shows next to a HottPerfume price under $50 (${price:.2f})")
    if len(under) < 1:
        print("coupon gate: no under-$50 HottPerfume bottle page in this build")
    else:
        print(f"coupon gate: {len(under)} under-$50 HottPerfume bottle pages hide GIFT26")

    gifts = read("gifts/index.html")
    title = html_lib.unescape(re.search(r"<title>(.*?)</title>", gifts).group(1))
    h1 = html_lib.unescape(re.search(r"<h1>(.*?)</h1>", gifts).group(1))
    if "Fragrance Gifts: Today's Best Deals" not in title and "Fragrance Gifts: Today's Best Deals" not in h1:
        fail(f"gifts title or H1 is not year-round ({title} / {h1})")
    year = ""
    deals_path = os.path.join(ROOT, "data", "deals.json")
    if os.path.isfile(deals_path):
        import json
        year = str(json.load(open(deals_path, encoding="utf-8")).get("updated") or "")[:4]
    seasonal = ("Christmas", "Holiday fragrance") + ((f"December {year}",) if year else ())
    for word in seasonal:
        if word in title or word in h1:
            fail(f"gifts title or H1 is still seasonal ({title} / {h1})")
    for rel in ("fragrance-gift-sets/index.html", "gifts/under-50/index.html", "best-sellers/index.html"):
        html = read(rel)
        title = html_lib.unescape(re.search(r"<title>(.*?)</title>", html).group(1))
        h1 = html_lib.unescape(re.search(r"<h1>(.*?)</h1>", html).group(1))
        for word in ("Christmas", f"December {year}" if year else "December", "Black Friday", "Cyber Monday"):
            if word in title or word in h1:
                fail(f"{rel}: seasonal title or H1 ({title} / {h1})")

    home = read("index.html")
    block = re.search(r"id='gifts-under-60'>(.*?)</section>", home, re.S)
    if not block:
        fail("homepage is missing Gifts under $60")
    prices = [float(p) for p in re.findall(r'class="price">\$(\d+\.\d{2})<', block.group(1))]
    if not prices or any(price < 30 or price >= 60 for price in prices):
        fail(f"Gifts under $60 is not a $30 to $60 spread: {prices}")
    bands = {0 if price < 40 else 1 if price < 50 else 2 for price in prices}
    if len(prices) >= 3 and len(bands) < 2:
        fail(f"Gifts under $60 prices are not spread out: {prices}")

    missing = 0
    checked = 0
    for match in re.finditer(r">Buy at ([^<]+)</a>", home):
        label = match.group(1)
        store = re.split(r"\s+[–-]\s+\$", label, 1)[0].strip()
        if store not in ("FragranceShop", "FragranceNet", "Perfumania", "eCosmetics", "HottPerfume"):
            continue
        checked += 1
        start = max(home.rfind("<article", 0, match.start()), home.rfind("<div class='fold-deal'", 0, match.start()), home.rfind("<div class='mix-deal'", 0, match.start()), home.rfind("<div class='lead-offer'", 0, match.start()))
        end = home.find("</article>", match.end())
        if end < 0:
            end = home.find("</div>", match.end())
        window = home[start if start >= 0 else max(0, match.start() - 400):end if end >= 0 else match.end() + 220]
        if "ship-note" not in window:
            missing += 1
            fail(f"homepage Buy at {store} has no shipping note")
    print(f"shipping notes: {checked} homepage buy buttons")

    men = read("men/index.html")
    cards = re.findall(r'<article class="card">.*?</article>', men, re.S)
    discounted = []
    plain = []
    for card in cards:
        off = re.search(r'data-off="(\d+)"', card)
        if off and int(off.group(1)) > 0:
            discounted.append(card)
        else:
            plain.append(card)
            if "data-off=" in card:
                fail("a card with no real discount still has a percent-off sort value")
    if not plain:
        fail("men hub has no card without a real discount, so the sort rule was not checked")
    print(f"percent sort: {len(discounted)} discounted cards, {len(plain)} without a real discount")
    code = "GIFT26"
    for rel in ("index.html", "men/index.html", "women/index.html"):
        path = os.path.join(SITE, rel)
        if not os.path.isfile(path):
            continue
        page = open(path, encoding="utf-8").read()
        for card in re.findall(r'<article class="card">.*?</article>', page, re.S):
            if code not in card and "hp-code" not in card:
                continue
            hott_prices = [float(p) for p in re.findall(r"HottPerfume[^$]{0,40}\$(\d+\.\d{2})", card)]
            if "Buy at HottPerfume" in card:
                buy = re.search(r"Buy at HottPerfume[^$]{0,20}\$(\d+\.\d{2})", card)
                if buy:
                    hott_prices.append(float(buy.group(1)))
            if not hott_prices or max(hott_prices) < 50:
                fail(f"{rel}: a code note is on a card with no HottPerfume offer of $50 or more")
            if "Buy at FragranceShop" in card and "Buy at HottPerfume" not in card and not hott_prices:
                fail(f"{rel}: FragranceShop card shows the HottPerfume code")
    print("coupon notes stay on HottPerfume offers of $50 or more")
    print("shopper rewalk checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
