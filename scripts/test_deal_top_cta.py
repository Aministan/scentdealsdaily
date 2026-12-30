#!/usr/bin/env python3
"""Priced fragrance pages keep a compact $XX at Store CTA under the H1.

Reads built HTML only. Does not request any URL, including affiliate click URLs.
"""
from __future__ import annotations

import html
import os
import re
import sys
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
SAMPLE = (
    "fragrance/calvin-klein-eternity-air-perfume/index.html",
    "fragrance/mackie-mackie-perfume/index.html",
    "fragrance/calvin-klein-free-cologne/index.html",
    "fragrance/juicy-couture-peace-love-juicy-couture-perfume/index.html",
    "fragrance/calvin-klein-beauty-perfume/index.html",
    "fragrance/montblanc-legend-blue-cologne/index.html",
)


def fail(message):
    print(message, file=sys.stderr)
    raise SystemExit(1)


def page_sid(slug):
    sid = f"deal-{slug}-cta"
    return sid[:64]


def check_page(rel, required=False):
    path = os.path.join(SITE, rel)
    if not os.path.isfile(path):
        if required:
            fail(f"{rel}: missing from the built site")
        print(f"{rel}: not built today, skip")
        return False
    text = open(path, encoding="utf-8").read()
    main = text.split("<main>", 1)[-1]
    h1 = re.search(r"<h1>(.*?)</h1>", main, re.S)
    if not h1:
        fail(f"{rel}: missing h1")
    h1_text = html.unescape(re.sub(r"<[^>]+>", "", h1.group(1)))
    priced = bool(re.search(r"\$\d+\.\d{2}", h1_text))
    if not priced:
        if required:
            fail(f"{rel}: sample page has no priced h1")
        return False
    h1_at = main.find("</h1>")
    cta_at = main.find("<div class='deal-top-cta' id='deal-top-cta'>")
    if h1_at < 0 or cta_at < 0 or main[h1_at + len("</h1>"):cta_at].strip():
        fail(f"{rel}: priced CTA is not directly under the H1")
    cta = re.search(r"<div class='deal-top-cta' id='deal-top-cta'>(.*?)</div>", main, re.S)
    if not cta:
        fail(f"{rel}: missing the above-fold priced CTA")
    block = cta.group(1)
    if "From this week's newsletter — price checked " not in block:
        fail(f"{rel}: newsletter arrival line missing")
    btn = re.search(r'<a\b[^>]*class="btn"[^>]*>([^<]+)</a>', block)
    if not btn:
        fail(f"{rel}: top CTA has no button")
    label = html.unescape(btn.group(1)).strip()
    if not re.fullmatch(r"\$\d+\.\d{2} at .+", label):
        fail(f"{rel}: top CTA label is {label!r}")
    price = re.search(r"\$\d+\.\d{2}", h1_text)
    if price and not label.startswith(price.group(0) + " at "):
        fail(f"{rel}: top CTA {label!r} does not match h1 price")
    href_m = re.search(r'href="([^"]+)"', block)
    if not href_m:
        fail(f"{rel}: top CTA has no href")
    raw = html.unescape(href_m.group(1))
    slug = rel.split("/")[1]
    if "sid=" in raw:
        sid_m = re.search(r"[?&]sid=([^&]+)", raw)
        sid = urllib.parse.unquote(sid_m.group(1)) if sid_m else ""
        if sid != page_sid(slug):
            fail(f"{rel}: top CTA sid {sid} != {page_sid(slug)}")
    elif "clickref=" not in raw and "linksynergy.com" not in raw:
        fail(f"{rel}: top CTA is missing sid or clickref")
    head = text.split("</head>", 1)[0]
    if "utm_medium=email" not in head or "from-email" not in head:
        fail(f"{rel}: newsletter arrival script missing from head")
    if "G-XKR2Q2MGNY" not in text or 'src="/channel.js"' not in text:
        fail(f"{rel}: GA4 or channel.js missing")
    return True


def main():
    if not os.path.isdir(os.path.join(SITE, "fragrance")):
        fail("site/fragrance is missing; run scripts/build.py first")
    checked = 0
    for rel in SAMPLE:
        if check_page(rel, required=False):
            checked += 1
    frag = os.path.join(SITE, "fragrance")
    for slug in sorted(os.listdir(frag)):
        rel = f"fragrance/{slug}/index.html"
        if rel in SAMPLE:
            continue
        if check_page(rel, required=False):
            checked += 1
    if checked < 1:
        fail("no priced fragrance pages had a top CTA")
    print(f"deal top cta: {checked} priced fragrance pages")


if __name__ == "__main__":
    main()
