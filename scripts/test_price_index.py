#!/usr/bin/env python3
"""Fragrance Discount Index page and CSV from the built site.

Reads generated files only. Does not request any URL, including affiliate click URLs.
"""
from __future__ import annotations

import csv
import datetime
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
SCRIPTS = os.path.join(ROOT, "scripts")
sys.path.insert(0, SCRIPTS)

import price_index  # noqa: E402

BASE = "https://scentdealsdaily.com"
PAGE = "fragrance-price-index/index.html"
CSV_REL = "fragrance-price-index/fragrance-price-index.csv"
CANON = BASE + "/fragrance-price-index/"
TRACKING = re.compile(
    r"anrdoezrs|jdoqocy|tkqlhce|dpbolvw|kqzyfj|emjcd|awin1|linksynergy|/go/|/out/|/redirect/|/r/",
    re.I,
)
BANNED = re.compile(
    r"\bgucci\b|bright\s+crystal|\bamazon\b|\bebay\b|\bwalmart\b|\bsephora\b|nordstrom\s*rack|perfumesamerica",
    re.I,
)


def fail(message):
    raise SystemExit(message)


def read(rel):
    path = os.path.join(SITE, rel)
    if not os.path.isfile(path):
        fail(f"missing built file {rel}")
    return open(path, encoding="utf-8").read()


def built(path):
    rel = (path or "").strip("/")
    if not rel:
        return os.path.isfile(os.path.join(SITE, "index.html"))
    return os.path.isfile(os.path.join(SITE, rel, "index.html"))


def main():
    if not os.path.isdir(SITE):
        fail("site/ is missing; run python3 scripts/build.py first")
    html = read(PAGE)
    csv_text = read(CSV_REL)
    if "<h1>Fragrance Discount Index</h1>" not in html:
        fail("index page is missing its heading")
    head = html.split("</head>", 1)[0]
    if 'rel="canonical" href="https://scentdealsdaily.com/fragrance-price-index/"' not in head:
        fail("index page canonical is not the production URL")
    if "G-XKR2Q2MGNY" not in html:
        fail("index page is missing GA4")
    if '<script src="/channel.js" defer></script>' not in html:
        fail("index page is missing channel.js")
    if 'content="noindex' in head:
        fail("index page is noindex")
    if "Brand discount table" not in html or "Retailer comparison" not in html:
        fail("index page is missing a required table")
    if "Median savings by brand" not in html or "index-bar-fill" not in html:
        fail("index page is missing the brand savings chart")
    if "Methodology" not in html or "Cite or embed" not in html:
        fail("index page is missing methodology or the citation box")
    if CANON not in html:
        fail("citation box does not link the canonical index URL")
    if "/fragrance-price-index/fragrance-price-index.csv" not in html:
        fail("index page does not link the CSV")
    if TRACKING.search(html) or TRACKING.search(csv_text):
        fail("index page or CSV contains an affiliate tracking URL")
    if BANNED.search(csv_text):
        fail("CSV includes an excluded brand, product, or retailer")

    blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
    types = []
    for raw in blocks:
        node = json.loads(raw)
        types.append(node.get("@type"))
    if "WebPage" not in types or "Dataset" not in types:
        fail(f"index JSON-LD types are {types}")
    dataset = next(json.loads(raw) for raw in blocks if json.loads(raw).get("@type") == "Dataset")
    downloads = dataset.get("distribution") or []
    if not downloads or downloads[0].get("contentUrl") != BASE + "/fragrance-price-index/fragrance-price-index.csv":
        fail("Dataset JSON-LD does not point at the CSV")

    sitemap = read("sitemap.xml")
    if CANON not in sitemap:
        fail("sitemap.xml is missing /fragrance-price-index/")
    llms = read("llms.txt")
    if CANON not in llms:
        fail("llms.txt is missing /fragrance-price-index/")
    home = read("index.html")
    if 'href="/fragrance-price-index/"' not in home and "href='/fragrance-price-index/'" not in home:
        fail("homepage footer is missing the Fragrance Discount Index link")
    if 'href="/fragrance-price-index/"' not in html and "href='/fragrance-price-index/'" not in html:
        fail("index page footer is missing the Fragrance Discount Index link")

    deals = json.load(open(os.path.join(ROOT, "data", "deals.json"), encoding="utf-8"))
    index = price_index.compute(
        deals.get("deals") or [],
        now=datetime.datetime.now(datetime.timezone.utc),
        updated=deals.get("updated"),
    )
    price_index.assert_publishable(index)
    rows = list(csv.DictReader(csv_text.splitlines()))
    if len(rows) != index["count"]:
        fail(f"CSV has {len(rows)} rows, index counted {index['count']}")
    if f"data-kpi='bottles'>{index['count']}<" not in html:
        fail("tracked bottle count on the page does not match the deal list")
    if f"data-kpi='median-pct'>{index['median_pct']:.1f}%<" not in html:
        fail("median percent on the page does not match the deal list")
    if f"data-kpi='avg-savings'>${index['avg_savings']:.2f}<" not in html:
        fail("average savings on the page does not match the deal list")
    label = price_index.display_date(deals.get("updated"))
    if f"data-kpi='updated'>{label}<" not in html:
        fail("last-updated date on the page does not match the deal file")

    header = csv_text.splitlines()[0]
    if header != "brand,fragrance,size,retail_price,best_price,pct_off,retailer,url":
        fail(f"CSV header is {header}")
    seen = set()
    for row in rows:
        url = row.get("url") or ""
        if not url.startswith(BASE + "/"):
            fail(f"CSV url is not a canonical site URL: {url}")
        path = url[len(BASE):]
        if path.startswith("/fragrance/"):
            if not built(path):
                fail(f"CSV url has no built fragrance page: {url}")
        elif path.startswith("/brands/"):
            if not built(path):
                fail(f"CSV url has no built brand page: {url}")
        elif path != "/fragrance-price-index/":
            fail(f"CSV url is not a site page: {url}")
        if row.get("retailer") not in price_index.APPROVED:
            fail(f"CSV retailer is not an approved store: {row.get('retailer')}")
        key = (row.get("brand"), row.get("fragrance"), row.get("size"))
        if key in seen:
            fail(f"CSV repeats {key}")
        seen.add(key)
        retail = float(row["retail_price"])
        best = float(row["best_price"])
        if best >= retail:
            fail(f"CSV best price is not below retail for {key}")
    if html.count("class='index-bar-fill'") != len(index["brands"]):
        fail("brand chart bar count does not match the brand table")
    if "<div class='index-scroll'><p class='hp-code'>" in html:
        fail("HottPerfume code note was inserted inside the brand table")
    print(
        f"fragrance price index: {index['count']} bottles, "
        f"median {index['median_pct']:.1f}% off, "
        f"average savings ${index['avg_savings']:.2f}, "
        f"{len(index['brands'])} brands, {len(index['retailers'])} retailers"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
