#!/usr/bin/env python3
"""Generated bottle copy must not double a brand or use the wrong article.

Reads the built site only. Does not request any URL.
"""
from __future__ import annotations

import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
DOUBLED = re.compile(
    r"\b(Gianni Versace Versace|Versace Versace|Hugo Boss Boss Boss|Calvin Klein Calvin Klein)\b"
)
BAD_ARTICLE = re.compile(r"\b(a eau|a Eau|It is a eau|It is a Eau)\b")


def fail(message):
    print(message, file=sys.stderr)
    raise SystemExit(1)


def main():
    checked = 0
    for dirpath, _, files in os.walk(SITE):
        for name in files:
            if name != "index.html":
                continue
            path = os.path.join(dirpath, name)
            text = open(path, encoding="utf-8").read()
            rel = os.path.relpath(path, SITE)
            if DOUBLED.search(text):
                fail(f"{rel}: doubled brand name")
            if BAD_ARTICLE.search(text):
                fail(f"{rel}: wrong article before a vowel sound")
            checked += 1
    if checked < 20:
        fail("too few pages to check generated text")
    print(f"generated text: {checked} pages, no doubled brands or a/an misses")
    return 0


if __name__ == "__main__":
    sys.exit(main())
