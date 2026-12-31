#!/usr/bin/env python3
"""Hub-and-spoke internal links on the built site.

Reads generated HTML only. Does not request any URL, including affiliate click URLs.
"""
from __future__ import annotations

import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
SCRIPTS = os.path.join(ROOT, "scripts")
sys.path.insert(0, SCRIPTS)

import hub_spoke  # noqa: E402

HREF = re.compile(r"""href\s*=\s*(?:"([^"]*)"|'([^']*)')""", re.I)
TRACKING = re.compile(
    r"anrdoezrs|jdoqocy|tkqlhce|dpbolvw|kqzyfj|emjcd|awin1|linksynergy|/go/|/out/|/redirect/|/r/",
    re.I,
)

SWY = "fragrance/giorgio-armani-stronger-with-you-intensely-cologne/index.html"
SWY_BRAND = "brands/giorgio-armani/index.html"
SWY_HUB = "giorgio-armani-stronger-with-you-deals/index.html"
SWY_VS = "vs/stronger-with-you-intensely-vs-absolutely/index.html"
SWY_VS_LE_PARFUM = "vs/le-male-le-parfum-vs-stronger-with-you-intensely/index.html"
SAUVAGE_VS = "vs/sauvage-elixir-vs-le-male-elixir/index.html"
SAUVAGE = "fragrance/dior-sauvage-elixir-cologne/index.html"
LE_MALE_ELIXIR = "fragrance/jean-paul-gaultier-le-male-elixir-cologne/index.html"
LE_MALE_HUB = "jean-paul-gaultier-le-male-deals/index.html"
DIOR_BRAND = "brands/dior/index.html"
JPG_BRAND = "brands/jean-paul-gaultier/index.html"
BLACK_OPIUM = "fragrance/yves-saint-laurent-black-opium-perfume-3-0-oz/index.html"
BLACK_OPIUM_ALT = "fragrance/yves-saint-laurent-black-opium-perfume/index.html"
BLACK_OPIUM_HUB = "yves-saint-laurent-black-opium-deals/index.html"
BLACK_OPIUM_BRAND = "brands/yves-saint-laurent/index.html"
BLACK_OPIUM_VS = "vs/black-opium-vs-libre/index.html"


def fail(message):
    raise SystemExit(message)


def read(rel):
    path = os.path.join(SITE, rel)
    if not os.path.isfile(path):
        fail(f"missing built page {rel}")
    return open(path, encoding="utf-8").read()


def hrefs(text):
    found = []
    for left, right in HREF.findall(text or ""):
        found.append(left or right or "")
    return found


def has_href(text, path):
    needle = path if path.endswith("/") else path + "/"
    for href in hrefs(text):
        clean = href.split("?")[0].split("#")[0]
        if clean == needle or clean.endswith(needle):
            return True
    return False


def built(path):
    rel = path.lstrip("/")
    candidates = [rel]
    if rel.endswith("/") or rel == "":
        candidates.append(os.path.join(rel, "index.html"))
    else:
        candidates.append(rel + "/index.html")
        candidates.append(rel + ".html")
    return any(os.path.isfile(os.path.join(SITE, item)) for item in candidates)


def block(text, rel):
    if hub_spoke.MARK not in text:
        fail(f"{rel}: missing hub-spoke block")
    if text.count(hub_spoke.MARK) != 1:
        fail(f"{rel}: expected one hub-spoke block")
    chunk = text.split(hub_spoke.MARK, 1)[1]
    if f"id='{hub_spoke.BLOCK_ID}'" not in chunk.split("</section>", 1)[0]:
        fail(f"{rel}: hub-spoke section id missing")
    return chunk.split("</section>", 1)[0]


def _noindex(rel):
    path = os.path.join(SITE, rel)
    if not os.path.isfile(path):
        return False
    head = open(path, encoding="utf-8").read().split("</head>", 1)[0]
    return 'content="noindex' in head or "content='noindex" in head


def assert_pair(src_rel, dest_path):
    dest_rel = dest_path.strip("/") + "/index.html"
    if dest_path.startswith("/fragrance/") and _noindex(dest_rel):
        # An unpriced bottle stays on disk and leaves the index. Hub-spoke
        # does not have to keep a comparison linked to that bottle.
        return
    text = read(src_rel)
    if not has_href(text, dest_path):
        fail(f"{src_rel}: missing link to {dest_path}")
    if not os.path.isfile(os.path.join(SITE, dest_rel)):
        fail(f"{src_rel}: {dest_path} has no built page")


def check_representatives():
    # Stronger With You Intensely <-> brand, line hub, and comparison.
    assert_pair(SWY, "/brands/giorgio-armani/")
    assert_pair(SWY, "/giorgio-armani-stronger-with-you-deals/")
    assert_pair(SWY, "/vs/stronger-with-you-intensely-vs-absolutely/")
    assert_pair(SWY, "/vs/le-male-le-parfum-vs-stronger-with-you-intensely/")
    assert_pair(SWY_BRAND, "/giorgio-armani-stronger-with-you-deals/")
    assert_pair(SWY_BRAND, "/vs/stronger-with-you-intensely-vs-absolutely/")
    armani_block = block(read(SWY_BRAND), SWY_BRAND)
    if has_href(armani_block, "/vs/le-male-elixir-vs-ultra-male/"):
        fail(f"{SWY_BRAND}: popular comparisons include a pair with no Giorgio Armani bottle")
    if has_href(armani_block, "/azzaro-the-most-wanted-deals/"):
        fail(f"{SWY_BRAND}: line hubs include a hub for another brand")
    assert_pair(SWY_HUB, "/brands/giorgio-armani/")
    assert_pair(SWY_HUB, "/fragrance/giorgio-armani-stronger-with-you-intensely-cologne/")
    assert_pair(SWY_HUB, "/vs/stronger-with-you-intensely-vs-absolutely/")
    assert_pair(SWY_VS, "/brands/giorgio-armani/")
    assert_pair(SWY_VS, "/giorgio-armani-stronger-with-you-deals/")
    assert_pair(SWY_VS, "/fragrance/giorgio-armani-stronger-with-you-intensely-cologne/")
    assert_pair(SWY_VS, "/vs/le-male-le-parfum-vs-stronger-with-you-intensely/")
    assert_pair(SWY_VS_LE_PARFUM, "/giorgio-armani-stronger-with-you-deals/")
    assert_pair(SWY_VS_LE_PARFUM, "/jean-paul-gaultier-le-male-deals/")

    # Sauvage Elixir vs Le Male Elixir <-> both brand hubs, Le Male chooser, bottles.
    assert_pair(SAUVAGE_VS, "/brands/dior/")
    assert_pair(SAUVAGE_VS, "/brands/jean-paul-gaultier/")
    assert_pair(SAUVAGE_VS, "/jean-paul-gaultier-le-male-deals/")
    sauvage_block = block(read(SAUVAGE_VS), SAUVAGE_VS)
    if has_href(sauvage_block, "/azzaro-the-most-wanted-deals/"):
        fail(f"{SAUVAGE_VS}: explore block links a hub that includes neither compared bottle")
    assert_pair(SAUVAGE_VS, "/fragrance/dior-sauvage-elixir-cologne/")
    assert_pair(SAUVAGE_VS, "/fragrance/jean-paul-gaultier-le-male-elixir-cologne/")
    assert_pair(SAUVAGE, "/brands/dior/")
    assert_pair(SAUVAGE, "/vs/sauvage-elixir-vs-le-male-elixir/")
    assert_pair(LE_MALE_ELIXIR, "/brands/jean-paul-gaultier/")
    assert_pair(LE_MALE_ELIXIR, "/jean-paul-gaultier-le-male-deals/")
    assert_pair(LE_MALE_ELIXIR, "/vs/sauvage-elixir-vs-le-male-elixir/")
    assert_pair(DIOR_BRAND, "/vs/sauvage-elixir-vs-le-male-elixir/")
    assert_pair(JPG_BRAND, "/jean-paul-gaultier-le-male-deals/")
    assert_pair(JPG_BRAND, "/vs/sauvage-elixir-vs-le-male-elixir/")
    assert_pair(LE_MALE_HUB, "/brands/jean-paul-gaultier/")
    assert_pair(LE_MALE_HUB, "/vs/sauvage-elixir-vs-le-male-elixir/")
    assert_pair(LE_MALE_HUB, "/fragrance/jean-paul-gaultier-le-male-elixir-cologne/")

    # Black Opium bottle, brand hub, line hub, and comparison.
    opium_page = BLACK_OPIUM if os.path.isfile(os.path.join(SITE, BLACK_OPIUM)) else BLACK_OPIUM_ALT
    assert_pair(opium_page, "/brands/yves-saint-laurent/")
    assert_pair(opium_page, "/yves-saint-laurent-black-opium-deals/")
    assert_pair(opium_page, "/vs/black-opium-vs-libre/")
    if os.path.isfile(os.path.join(SITE, BLACK_OPIUM_ALT)):
        assert_pair(BLACK_OPIUM_ALT, "/yves-saint-laurent-black-opium-deals/")
        assert_pair(BLACK_OPIUM_ALT, "/vs/black-opium-vs-libre/")
    assert_pair(BLACK_OPIUM_BRAND, "/yves-saint-laurent-black-opium-deals/")
    assert_pair(BLACK_OPIUM_BRAND, "/vs/black-opium-vs-libre/")
    assert_pair(BLACK_OPIUM_HUB, "/brands/yves-saint-laurent/")
    assert_pair(BLACK_OPIUM_HUB, "/vs/black-opium-vs-libre/")
    assert_pair(BLACK_OPIUM_VS, "/brands/yves-saint-laurent/")
    assert_pair(BLACK_OPIUM_VS, "/yves-saint-laurent-black-opium-deals/")
    print("hub-spoke representatives: Stronger With You, Sauvage/Le Male Elixir, and Black Opium are bidirectional")


def check_blocks_and_targets():
    pages = 0
    links = 0
    for dirpath, _, files in os.walk(SITE):
        for name in files:
            if name != "index.html":
                continue
            path = os.path.join(dirpath, name)
            rel = os.path.relpath(path, SITE).replace(os.sep, "/")
            text = open(path, encoding="utf-8").read()
            if hub_spoke.MARK not in text:
                continue
            pages += 1
            chunk = block(text, rel)
            if TRACKING.search(chunk):
                fail(f"{rel}: hub-spoke block contains a tracking URL")
            for href in hrefs(chunk):
                if href.startswith(("http://", "https://", "mailto:", "#")):
                    fail(f"{rel}: hub-spoke href is not a site path ({href})")
                local = href.split("?")[0].split("#")[0]
                if not local.startswith("/"):
                    fail(f"{rel}: hub-spoke href is not rooted ({href})")
                if not built(local):
                    fail(f"{rel}: hub-spoke link {local} has no built page")
                links += 1
            if rel.startswith("fragrance/") and "Compare this fragrance" not in chunk:
                fail(f"{rel}: fragrance hub-spoke heading missing")
            if rel.startswith("brands/") and rel != "brands/index.html" and "Popular comparisons" not in chunk:
                fail(f"{rel}: brand hub-spoke heading missing")
            if rel.startswith("vs/") and rel != "vs/index.html" and "Explore more" not in chunk:
                fail(f"{rel}: comparison hub-spoke heading missing")
    if pages < 20:
        fail(f"hub-spoke blocks landed on only {pages} pages")
    print(f"hub-spoke targets: {links} internal links across {pages} blocks all resolve")


def check_vs_page_kept_clean():
    text = read(SWY_VS)
    main = text.split("<main>", 1)[1].split("</main>", 1)[0]
    if "Side by side" not in main:
        fail(f"{SWY_VS}: side-by-side table missing")
    if "Best price" not in main and "Price checked" not in main:
        fail(f"{SWY_VS}: above-the-fold offer missing")
    # Related comparisons belong in the hub-spoke block, not a dump of every pair.
    before = main.split(hub_spoke.MARK, 1)[0]
    dumped = [href for href in hrefs(before) if href.startswith("/vs/") and href.rstrip("/") != "/vs"]
    if len(dumped) > 4:
        fail(f"{SWY_VS}: comparison page still lists {len(dumped)} /vs/ links before the hub-spoke block")
    if "G-XKR2Q2MGNY" not in text:
        fail(f"{SWY_VS}: GA4 missing")
    if "we tested" in main.lower() or "hands-on" in main.lower() or "in our wear test" in main.lower():
        fail(f"{SWY_VS}: fabricated testing claim")
    print("hub-spoke vs page: fold offers stay, related comparisons stay in the explore block")


def main():
    if not os.path.isdir(SITE):
        fail("site/ is missing; run python3 scripts/build.py first")
    check_representatives()
    check_blocks_and_targets()
    check_vs_page_kept_clean()
    print("hub-spoke link tests ok")


if __name__ == "__main__":
    main()
