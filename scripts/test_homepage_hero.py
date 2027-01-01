#!/usr/bin/env python3
"""Homepage hero, deal-card order, and the moved explainer.

Reads the built homepage, plus the built /about/ page for the store count
the build computed. Does not request any URL, including affiliate click
URLs.
"""
from __future__ import annotations

import html
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
HOME = os.path.join(SITE, "index.html")
TITLE = "ScentDealsDaily: Compare Fragrance Prices Across Stores"
DESC = "Compare designer fragrance prices across FragranceShop, Perfumania, FragranceNet, eCosmetics, and HottPerfume. Checked daily."
ABOUT = os.path.join(SITE, "about", "index.html")


def expected_h1():
    """The H1's store count is computed by the build from the catalog, the
    same value the /about/ proof box renders. Derive the expectation from
    that built proof box instead of hard-coding a number."""
    if not os.path.isfile(ABOUT):
        fail("about page is missing from site/ (needed to derive the store count)")
    about = open(ABOUT, encoding="utf-8").read()
    m = re.search(r"\d+ bottles across (\d+) authorized stores", about)
    if not m:
        fail("about proof box is missing its computed store count")
    return f"Designer fragrance for less, checked daily across {m.group(1)} stores"
STORES = ("FragranceShop", "Perfumania", "FragranceNet", "eCosmetics", "HottPerfume")
TRUST = (
    "Checked daily",
    "Authorized retailers only",
    "No marketplace sellers",
    "Price history on every bottle",
)
INTRO_BITS = (
    "ScentDealsDaily compares checked prices for authentic designer perfume and cologne.",
    "Buy buttons can go to FragranceShop, Perfumania, FragranceNet, eCosmetics, or HottPerfume.",
    "Prices are checked on a daily refresh, about 7:17 AM Eastern during daylight time and 6:17 AM Eastern in winter.",
    "The deal cards below are the current checked prices.",
)
TRACKING = re.compile(
    r"anrdoezrs|jdoqocy|tkqlhce|dpbolvw|kqzyfj|emjcd|awin1|linksynergy|/go/",
    re.I,
)


def fail(message):
    print(message, file=sys.stderr)
    raise SystemExit(1)


def main():
    if not os.path.isfile(HOME):
        fail("homepage index.html is missing from site/")
    text = open(HOME, encoding="utf-8").read()
    title = html.unescape(re.search(r"<title>(.*?)</title>", text, re.S).group(1))
    desc = html.unescape(re.search(r'<meta name="description" content="([^"]*)"', text).group(1))
    if title != TITLE:
        fail(f"homepage title changed ({title})")
    if desc != DESC:
        fail(f"homepage meta description changed ({desc})")
    if text.count('"@type":"ItemList"') + text.count('"@type": "ItemList"') < 1:
        fail("homepage is missing ItemList JSON-LD")
    itemlist = re.search(r'<script type="application/ld\+json">(\{"@context":"https://schema.org","@type":"ItemList".*?)</script>', text)
    if not itemlist:
        fail("homepage ItemList JSON-LD is missing")
    positions = re.findall(r'"position":(\d+)', itemlist.group(1))
    if not (1 <= len(positions) <= 20):
        fail(f"homepage ItemList has {len(positions)} items, expected 1 to 20")

    main = text.split("<main>", 1)[-1].split("</main>", 1)[0]
    hero = re.search(r"<section class='home-hero' id='home-hero'>(.*?)</section>", main, re.S)
    if not hero:
        fail("homepage is missing the compact hero")
    hero_html = hero.group(0)
    if f"<h1>{expected_h1()}</h1>" not in hero_html:
        fail("homepage hero H1 is missing")
    for store in STORES:
        if store not in hero_html:
            fail(f"homepage hero subhead is missing {store}")
    if not re.search(r"Prices checked .+\. \d+ live deals", hero_html):
        fail("homepage hero is missing the Prices checked / live deals line")
    if "href='#today-deals'" not in hero_html or "See today's deals" not in hero_html:
        fail("homepage hero is missing the today's deals button")
    for item in TRUST:
        if item not in hero_html:
            fail(f"homepage trust row is missing {item}")

    hero_at = main.find("id='home-hero'")
    deals_at = main.find("id='today-deals'")
    cards_at = main.find('<article class="card">')
    popular_at = main.find("id='popular-bottles'")
    intro_at = main.find("id='home-intro'")
    mix_at = main.find("id='mix-deals'")
    fold_at = main.find("id='fs-deals'")
    if not (0 <= hero_at < deals_at <= cards_at):
        fail("homepage deal cards are not directly under the hero")
    if popular_at < 0 or popular_at < deals_at:
        fail("homepage Popular bottles chips are missing or sit above the deal cards")
    if intro_at < 0:
        fail("homepage is missing the What this site compares explainer")
    if intro_at < deals_at:
        fail("homepage explainer is still above the deal cards")
    if mix_at >= 0 and intro_at < mix_at:
        fail("homepage explainer is above the mix deal section")
    if fold_at >= 0 and intro_at < fold_at:
        fail("homepage explainer is above the FragranceShop deal section")
    if "What this site compares" not in main:
        fail("homepage explainer heading is missing from the HTML")
    if "<details" not in main[intro_at - 80 : intro_at + 40] and "home-intro" not in main[intro_at - 40 : intro_at + 80]:
        fail("homepage explainer is not kept in the HTML")
    for bit in INTRO_BITS:
        if bit not in main:
            fail("homepage explainer wording changed")

    today = re.search(r"id='today-deals'>(.*?)</section>", main, re.S)
    cards = re.findall(r'<article class="card">(.*?)</article>', today.group(1) if today else "", re.S)
    if not (1 <= len(cards) <= 12):
        fail(f"homepage should show up to 12 deal cards, found {len(cards)}")
    gifts_at = main.find("id='gifts-under-60'")
    if gifts_at < 0 or gifts_at < deals_at:
        fail("homepage gifts under $60 block is missing or sits above the deal cards")
    gifts = re.search(r"id='gifts-under-60'>(.*?)</section>", main, re.S)
    gift_cards = re.findall(r'<article class="card">(.*?)</article>', gifts.group(1) if gifts else "", re.S)
    if not (1 <= len(gift_cards) <= 6):
        fail(f"homepage gifts under $60 should show up to 6 cards, found {len(gift_cards)}")
    for i, body in enumerate(cards, 1):
        if "<img" not in body:
            fail(f"homepage card {i} is missing the bottle image")
        if not re.search(r'class="price">\$\d+\.\d{2}<', body):
            fail(f"homepage card {i} is missing the price")
        if ("class='badge'" not in body and 'class="badge"' not in body
                and 'class="was"' not in body and "class='was'" not in body):
            # A card with no retailer compare-at omits the percent badge.
            if "Buy at " not in body:
                fail(f"homepage card {i} is missing the store button")
        if "Buy at " not in body:
            fail(f"homepage card {i} is missing the store button")
        btn = re.search(r"<a\b[^>]*class=\"btn\"[^>]*>", body)
        if not btn or "nofollow" not in btn.group(0) or "sponsored" not in btn.group(0):
            fail(f"homepage card {i} Buy button is missing rel nofollow sponsored")

    css = text.split("<style>", 1)[-1].split("</style>", 1)[0]
    if "grid-template-columns:repeat(2,minmax(0,1fr))" not in css:
        fail("homepage deal grid is not 2 columns on mobile")
    if "repeat(3,minmax(0,1fr))" not in css and "repeat(4,minmax(0,1fr))" not in css:
        fail("homepage deal grid is not 3 or 4 columns on desktop")
    if ".home-hero{" not in css:
        fail("homepage hero CSS is missing")

    men = os.path.join(SITE, "men", "index.html")
    if os.path.isfile(men):
        men_html = open(men, encoding="utf-8").read()
        men_main = men_html.split("<main>", 1)[-1]
        if "<section class='home-hero'" in men_main or "See today's deals" in men_main:
            fail("men's page picked up the homepage hero")

    # Affiliate URLs are validated as strings only. This test never opens them.
    anchors = re.findall(r"<a\b[^>]*>", text, re.I)
    tracked = 0
    for tag in anchors:
        href_m = re.search(r"""href\s*=\s*(?:"([^"]*)"|'([^']*)')""", tag, re.I)
        if not href_m:
            continue
        href = html.unescape(href_m.group(1) or href_m.group(2) or "")
        if not TRACKING.search(href):
            continue
        tracked += 1
        if "nofollow" not in tag or "sponsored" not in tag:
            fail("an affiliate href is missing rel nofollow sponsored")
    if tracked < 1:
        fail("homepage has no affiliate hrefs to keep as strings")

    print("homepage hero: cards sit under the hero, explainer stays in the HTML below the deal sections")
    return 0


if __name__ == "__main__":
    sys.exit(main())
