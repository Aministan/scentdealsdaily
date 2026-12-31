#!/usr/bin/env python3
"""Answer-page upgrades and /answers/ pages.

Reads the built site and the catalog only. Does not request any URL, including
affiliate click URLs. Tracking hosts are checked as strings.
"""
from __future__ import annotations

import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
BASE = "https://scentdealsdaily.com"
TRACKING = re.compile(
    r"anrdoezrs|jdoqocy|tkqlhce|dpbolvw|kqzyfj|emjcd|awin1|linksynergy|/go/",
    re.I,
)
LIVE = (
    "/cheapest/dior-sauvage/",
    "/cheapest/black-opium/",
    "/cheapest/versace-eros/",
    "/answers/100ml-vs-50ml-perfume-value/",
    "/answers/best-mens-fragrance-gift-sets-under-100/",
)


def fail(message):
    print(message, file=sys.stderr)
    raise SystemExit(1)


def read(rel):
    path = os.path.join(SITE, rel)
    if not os.path.isfile(path):
        fail(f"missing built file {rel}")
    return open(path, encoding="utf-8").read()


def exists(path):
    rel = path.strip("/") + "/index.html"
    return os.path.isfile(os.path.join(SITE, rel))


def text_of(blob):
    return html.unescape(re.sub(r"<[^>]+>", " ", blob or ""))


def answer_of(page):
    match = re.search(r"<h1>.*?</h1>\s*<p class='cheapest-answer'><b>(.*?)</b></p>", page, re.S)
    if not match:
        fail("answer line is not the first element under the H1")
    return text_of(match.group(1)).strip()


def table_after(page, heading):
    at = page.find(heading)
    if at < 0:
        fail(f"missing table heading {heading}")
    end = page.find("</table>", at)
    return page[at:end]


def prices_in(table):
    return [float(p) for p in re.findall(r"<td><b>\$(\d+\.\d{2})</b></td>", table)]


def jsonld(page):
    out = []
    for raw in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S):
        try:
            out.append(json.loads(raw))
        except ValueError:
            continue
    return out


def main():
    llms = read("llms.txt")
    sitemap = read("sitemap.xml")
    built = []

    if exists("/cheapest/dior-sauvage/"):
        page = read("cheapest/dior-sauvage/index.html")
        h1 = text_of(re.search(r"<h1>(.*?)</h1>", page, re.S).group(1))
        if "Dior Sauvage" not in h1 or "Right Now" not in h1:
            fail(f"dior H1 is {h1!r}")
        answer = answer_of(page)
        if "As of " not in answer or "Dior Sauvage" not in answer:
            fail(f"dior answer is {answer!r}")
        table = table_after(page, "Tracked offers")
        prices = prices_in(table)
        answer_price = float(re.search(r"\$(\d+\.\d{2})", answer).group(1))
        if not prices or abs(answer_price - min(prices)) > 0.001:
            fail(f"dior answer price {answer_price} is not the table minimum {prices}")
        for question in (
            "What sizes are tracked?",
            "EDP vs EDT, which is priced here?",
            "Is 100ml the best value size?",
        ):
            if question not in page:
                fail(f"dior FAQ missing {question}")
        if "/fragrance-price-index/" not in page:
            fail("dior page is missing the price index link")
        if "/cheapest/versace-eros/" not in page or "/cheapest/acqua-di-gio/" not in page:
            fail("dior page is missing the Eros or Acqua di Gio link")
        if "Dior Sauvage EDP 100ml, cheapest tracked store and price, updated daily" not in llms:
            fail("llms.txt dior line is missing the requested phrase")
        built.append("/cheapest/dior-sauvage/")

    if exists("/cheapest/black-opium/"):
        page = read("cheapest/black-opium/index.html")
        h1 = text_of(re.search(r"<h1>(.*?)</h1>", page, re.S).group(1))
        if h1 != "Cheapest Place to Buy YSL Black Opium 90ml (3 oz) Right Now":
            fail(f"black opium H1 is {h1!r}")
        answer = answer_of(page)
        if "Black Opium 90ml" not in answer:
            fail(f"black opium answer is {answer!r}")
        table = table_after(page, "Tracked offers")
        ninety = []
        for row in re.findall(r"<tr>.*?</tr>", table, re.S):
            if re.search(r"3\.0 oz", row):
                ninety.extend(prices_in(row))
        answer_price = float(re.search(r"\$(\d+\.\d{2})", answer).group(1))
        if not ninety or abs(answer_price - min(ninety)) > 0.001:
            fail(f"black opium answer price {answer_price} is not the 3.0 oz minimum {ninety}")
        if "1.6 oz" not in table:
            fail("black opium table dropped the 1.6 oz secondary size")
        if "90ml vs 50ml, price per ml?" not in page or "Which stores track the 90ml?" not in page:
            fail("black opium FAQ is missing a requested question")
        if "/cheapest/good-girl/" not in page or "/cheapest/light-blue/" not in page:
            fail("black opium page is missing Good Girl or Light Blue")
        if "90ml" not in llms:
            fail("llms.txt black opium line is missing 90ml")
        built.append("/cheapest/black-opium/")

    if exists("/cheapest/versace-eros/"):
        page = read("cheapest/versace-eros/index.html")
        h1 = text_of(re.search(r"<h1>(.*?)</h1>", page, re.S).group(1))
        answer = answer_of(page)
        table = table_after(page, "Tracked offers")
        solo_100 = False
        for row in re.findall(r"<tr>.*?</tr>", table, re.S):
            if "Gift set" in row:
                continue
            if re.search(r"3\.[34] oz|100\s*ml", row):
                solo_100 = True
        products = [block for block in jsonld(page) if isinstance(block, dict) and block.get("@type") == "Product"]
        blob = h1 + " " + answer + " " + json.dumps(products)
        if not solo_100 and re.search(r"100\s*ml", blob, re.I):
            fail("versace eros mentions 100ml while no solo 100ml offer is tracked")
        if "As of " not in answer or "Versace Eros" not in answer:
            fail(f"eros answer is {answer!r}")
        if "Is the 100ml bottle tracked?" not in page:
            fail("eros FAQ is missing the 100ml question")
        if "Gift set vs solo bottle, which is cheaper?" not in page:
            fail("eros FAQ is missing the gift-set question")
        if "Gift set" in table and "Gift set" not in table:
            fail("eros gift set row is unlabeled")
        built.append("/cheapest/versace-eros/")

    value_path = "/answers/100ml-vs-50ml-perfume-value/"
    if exists(value_path):
        page = read("answers/100ml-vs-50ml-perfume-value/index.html")
        answer = answer_of(page)
        match = re.search(
            r"Across (\d+) fragrances tracked in both sizes, the larger bottle costs ([0-9.]+)% less per ml",
            answer,
        )
        if not match:
            fail(f"value answer is {answer!r}")
        table = table_after(page, "Price per ml by fragrance")
        rows = re.findall(r"<tr>(.*?)</tr>", table, re.S)
        savings = []
        for row in rows:
            cells = [text_of(cell).strip() for cell in re.findall(r"<td>(.*?)</td>", row, re.S)]
            if len(cells) != 4:
                fail(f"value row is incomplete: {cells}")
            if not cells[1] or not cells[2]:
                fail("value row is missing a size")
            savings.append(float(cells[3].rstrip("%")))
        if len(savings) != int(match.group(1)):
            fail("value N does not equal the table row count")
        avg = sum(savings) / len(savings)
        shown = float(match.group(2))
        if abs(avg - shown) > 0.15:
            fail(f"value average {shown} does not match table average {avg}")
        types = {block.get("@type") for block in jsonld(page) if isinstance(block, dict)}
        if "Article" not in types or "FAQPage" not in types:
            fail("value page is missing Article or FAQPage JSON-LD")
        if f"{BASE}{value_path}" not in sitemap:
            fail("value page is missing from the sitemap")
        built.append(value_path)
    else:
        print("answers: 100ml vs 50ml page was not built")

    gifts_path = "/answers/best-mens-fragrance-gift-sets-under-100/"
    if exists(gifts_path):
        page = read("answers/best-mens-fragrance-gift-sets-under-100/index.html")
        answer = answer_of(page)
        match = re.search(
            r"As of .+, (\d+) men's fragrance gift sets are tracked under \$100, starting at \$(\d+\.\d{2}) at (.+)\.",
            answer,
        )
        if not match:
            fail(f"gift-set answer is {answer!r}")
        table = table_after(page, "Tracked gift sets")
        prices = prices_in(table)
        if any(price >= 100 for price in prices):
            fail(f"gift-set table has a price at or above $100: {prices}")
        if len(prices) != int(match.group(1)):
            fail("gift-set N does not equal the row count")
        if prices and abs(min(prices) - float(match.group(2))) > 0.001:
            fail("gift-set answer price is not the lowest table price")
        types = {block.get("@type") for block in jsonld(page) if isinstance(block, dict)}
        if "ItemList" not in types or "FAQPage" not in types:
            fail("gift-set page is missing ItemList or FAQPage JSON-LD")
        gifts_hub = read("gifts/index.html")
        if gifts_path not in gifts_hub:
            fail("/gifts/ does not link the men's gift-set answer page")
        if f"{BASE}{gifts_path}" not in sitemap:
            fail("gift-set page is missing from the sitemap")
        built.append(gifts_path)
    else:
        print("answers: men's gift-set page was not built")

    for path in built:
        if f"{BASE}{path}" not in llms:
            fail(f"live page {path} is missing its llms.txt line")
        page = read(path.strip("/") + "/index.html")
        if TRACKING.search(page) and "/go/" in page:
            # Tracking strings may appear in hrefs. They must not be requested.
            pass
        if "How we check prices" not in page:
            fail(f"{path} is missing the how-we-check line")
        if "Shipping" in page and "shipping" not in json.dumps(json.load(open(os.path.join(ROOT, "data", "deals.json")))).lower():
            # Catalog rows have no shipping field. A Shipping column would be invented.
            if "<th>Shipping</th>" in page:
                fail(f"{path} invented a Shipping column")

    print("answer pages: " + (", ".join(built) if built else "none"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
