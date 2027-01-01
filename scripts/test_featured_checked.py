#!/usr/bin/env python3
"""A bottle page shows one checked date for its featured offer.

Reads built HTML only. Does not request any URL.
"""
from __future__ import annotations

import html
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
PAGE = os.path.join(SITE, "fragrance", "calvin-klein-eternity-air-cologne", "index.html")
DATE = re.compile(r"\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{1,2},\s+\d{4}\b")


def fail(message):
    print(message, file=sys.stderr)
    raise SystemExit(1)


def featured_block(text):
    main = text.split("<main>", 1)[-1]
    end = main.find("price-history")
    if end < 0:
        end = main.find("Price comparison")
    if end < 0:
        end = main.find("Similar deals")
    return main[:end] if end > 0 else main[:4000]


def main():
    if not os.path.isfile(PAGE):
        fail("Eternity Air page is missing")
    text = open(PAGE, encoding="utf-8").read()
    block = featured_block(text)
    dates = DATE.findall(html.unescape(re.sub(r"<[^>]+>", " ", block)))
    uniq = []
    for day in dates:
        if day not in uniq:
            uniq.append(day)
    if len(uniq) > 1:
        fail(f"featured offer shows two checked dates: {uniq}")
    if not uniq:
        fail("featured offer is missing a checked date")
    if "stock not confirmed" in block.lower() and "stock was not confirmed" not in block.lower() and "stock not confirmed" not in block:
        fail("unconfirmed featured offer is not labeled")
    print(f"featured checked date: {uniq[0]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
