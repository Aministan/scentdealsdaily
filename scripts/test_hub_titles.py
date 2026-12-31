#!/usr/bin/env python3
"""Gender hub titles and From $X values come from the cards rendered on that page.

Reads built HTML only. Does not request any URL.
"""
from __future__ import annotations

import html
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
HUBS = ("men/index.html", "women/index.html", "unisex/index.html")


def fail(message):
    print(message, file=sys.stderr)
    raise SystemExit(1)


def main():
    for rel in HUBS:
        path = os.path.join(SITE, rel)
        if not os.path.isfile(path):
            fail(f"{rel}: missing")
        text = open(path, encoding="utf-8").read()
        title = html.unescape(re.search(r"<title>(.*?)</title>", text, re.S).group(1))
        desc = html.unescape(re.search(r'<meta name="description" content="([^"]*)"', text).group(1))
        prices = [float(p) for p in re.findall(r'data-price="([0-9]+\.[0-9]{2})"', text)]
        offs = [int(p) for p in re.findall(r'data-off="(\d+)"', text)]
        if not prices:
            fail(f"{rel}: no rendered card prices")
        floor = min(prices)
        if f"${floor:.2f}" not in title:
            fail(f"{rel}: title {title!r} does not use the lowest rendered price ${floor:.2f}")
        if f"${floor:.2f}" not in desc:
            fail(f"{rel}: meta does not use the lowest rendered price ${floor:.2f}")
        if offs:
            mx = max(offs)
            if f"{mx}% Off" not in title and f"{mx}%" not in desc:
                fail(f"{rel}: title/meta do not use the rendered {mx}% off")
        print(f"{rel}: From ${floor:.2f} matches {len(prices)} rendered cards")
    return 0


if __name__ == "__main__":
    sys.exit(main())
