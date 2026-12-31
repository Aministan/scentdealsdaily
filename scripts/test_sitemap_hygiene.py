#!/usr/bin/env python3
"""Expired sale archives and utility pages stay out of sitemap.xml.

Reads the built site only. Does not request any URL, including affiliate click URLs.
"""
from __future__ import annotations

import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
BASE = "https://scentdealsdaily.com"

EXPIRED = (
    "/black-friday/",
    "/black-friday/azzaro/",
    "/black-friday/billie-eilish/",
    "/black-friday/burberry/",
    "/black-friday/calvin-klein/",
    "/black-friday/carolina-herrera/",
    "/black-friday/clinique/",
    "/black-friday/dior/",
    "/black-friday/giorgio-armani/",
    "/black-friday/hugo-boss/",
    "/black-friday/jean-paul-gaultier/",
    "/black-friday/lancome/",
    "/black-friday/montblanc/",
    "/black-friday/paco-rabanne/",
    "/black-friday/valentino/",
    "/black-friday/versace/",
    "/black-friday/yves-saint-laurent/",
    "/black-friday-fragrance-deals/",
    "/black-friday-cologne-deals/",
    "/black-friday-perfume-deals/",
    "/black-friday-fragrance-deals-under-30/",
    "/gifts/best-selling-perfume-deals-black-friday/",
    "/gifts/best-selling-cologne-gifts-black-friday/",
    "/gifts/black-friday-best-selling-perfume-gifts/",
    "/gifts/black-friday-calvin-klein-under-30/",
    "/gifts/black-friday-unisex-fragrance-deals/",
    "/gifts/black-friday-designer-cologne/",
    "/gifts/black-friday-gift-sets/",
    "/gifts/best-selling-mens-cologne-black-friday/",
    "/gifts/good-girl-black-friday-deal/",
    "/gifts/la-vie-est-belle-black-friday-deal/",
    "/cyber-monday-fragrance-deals/",
    "/cyber-monday-cologne-deals/",
    "/cyber-monday-perfume-deals/",
    "/best/cyber-monday-cologne-deal/",
    "/gifts/cyber-monday-famous-fragrance-deals/",
    "/gifts/cyber-monday-luxury-fragrance-deals/",
    "/gifts/cyber-monday-womens-perfume-under-100/",
)
UTILITY = ("/sponsor/", "/privacy/", "/disclosure/")
ACTIVE = (
    "/",
    "/boxing-day-fragrance-deals/",
    "/after-christmas-fragrance-deals/",
    "/new-years-eve-fragrance-deals/",
    "/best-sellers/",
    "/fragrance-gift-sets/",
    "/men/",
    "/women/",
    "/brands/",
    "/dupes/",
    "/cheapest/",
)


def fail(message):
    raise SystemExit(message)


def read(rel):
    path = os.path.join(SITE, rel)
    if not os.path.isfile(path):
        fail(f"missing built file {rel}")
    return open(path, encoding="utf-8").read()


def page_rel(path):
    if path == "/":
        return "index.html"
    return path.strip("/") + "/index.html"


def sitemap_locs():
    text = read("sitemap.xml")
    return re.findall(r"<loc>(.*?)</loc>", text)


def main():
    locs = sitemap_locs()
    locset = set(locs)
    if len(locs) != len(locset):
        fail("sitemap.xml has duplicate URLs")

    llms = read("llms.txt")
    feed = read("feed.xml")

    for path in EXPIRED:
        rel = page_rel(path)
        if not os.path.isfile(os.path.join(SITE, rel)):
            # Today's price check can omit a sale archive that no longer has its bottles.
            continue
        html = read(rel)
        if 'content="noindex,follow"' not in html.split("</head>", 1)[0]:
            fail(f"{path} is missing noindex,follow")
        loc = BASE + path
        if loc in locset:
            fail(f"{path} is still in sitemap.xml")
        if loc in llms:
            fail(f"{path} is still in llms.txt")
        if loc in feed:
            fail(f"{path} is still in feed.xml")
        if "Buy at " not in html and path.startswith("/gifts/"):
            fail(f"{path} lost its Buy buttons")

    for path in UTILITY:
        rel = page_rel(path)
        html = read(rel)
        loc = BASE + path
        if loc in locset:
            fail(f"{path} is still in sitemap.xml")
        if f'href="{path}"' not in html and f"href='{path}'" not in html:
            # Footer links are root-relative on every page, including the utility page itself.
            home = read("index.html")
            if f'href="{path}"' not in home and f"href='{path}'" not in home:
                fail(f"{path} is no longer linked from the homepage footer")

    for path in ACTIVE:
        rel = page_rel(path)
        if not os.path.isfile(os.path.join(SITE, rel)):
            fail(f"active hub {path} is missing from the built site")
        html = read(rel)
        head = html.split("</head>", 1)[0]
        if 'content="noindex' in head:
            fail(f"{path} is noindex")
        loc = BASE + path
        if loc not in locset:
            fail(f"{path} is missing from sitemap.xml")
        if "G-XKR2Q2MGNY" not in html:
            fail(f"{path} is missing GA4")

    home = read("index.html")
    if "/gifts/black-friday-gift-sets/" in home:
        fail("homepage still links the expired Black Friday gift-set archive")
    if 'href="/fragrance-gift-sets/"' not in home and "href='/fragrance-gift-sets/'" not in home:
        fail("homepage is missing the active gift-set hub")

    print(
        f"sitemap hygiene: {len(locs)} urls; "
        f"{len(EXPIRED)} expired sale archives noindex and unlisted; "
        f"{len(UTILITY)} utility pages unlisted; "
        f"{len(ACTIVE)} active hubs indexed"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
