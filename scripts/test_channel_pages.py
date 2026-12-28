#!/usr/bin/env python3
"""Fail if a generated page with CJ or Awin links lacks /channel.js.

Reads built HTML as text. Does not request any URL, including affiliate click URLs.
"""
from __future__ import annotations

import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
HREF = re.compile(r"""href\s*=\s*(?:"([^"]*)"|'([^']*)')""", re.I)
AFFILIATE = re.compile(
    r"anrdoezrs|jdoqocy|tkqlhce|dpbolvw|kqzyfj|emjcd|awin1",
    re.I,
)
CHANNEL_SRC = re.compile(r"""<script\b[^>]*\bsrc\s*=\s*["']/channel\.js["'][^>]*>""", re.I)
HOMEPAGE = "index.html"


def fail(message):
    print(message, file=sys.stderr)
    raise SystemExit(1)


def page_hrefs(text):
    hrefs = []
    for match in HREF.finditer(text):
        hrefs.append(match.group(1) if match.group(1) is not None else match.group(2))
    return hrefs


def has_affiliate_link(text):
    return any(AFFILIATE.search(href or "") for href in page_hrefs(text))


def main():
    if not os.path.isdir(SITE):
        fail("site/ is missing; run scripts/build.py first")
    pages = 0
    affiliate_pages = 0
    missing = []
    duplicate = []
    homepage_seen = False
    homepage_affiliates = 0
    for dirpath, _dirs, files in os.walk(SITE):
        for name in files:
            if not name.endswith(".html"):
                continue
            path = os.path.join(dirpath, name)
            rel = os.path.relpath(path, SITE).replace(os.sep, "/")
            text = open(path, encoding="utf-8").read()
            pages += 1
            stamps = CHANNEL_SRC.findall(text)
            if rel == HOMEPAGE:
                homepage_seen = True
                homepage_affiliates = sum(1 for href in page_hrefs(text) if AFFILIATE.search(href or ""))
            if not has_affiliate_link(text):
                continue
            affiliate_pages += 1
            if len(stamps) == 0:
                missing.append(rel)
            elif len(stamps) != 1:
                duplicate.append(f"{rel} ({len(stamps)})")
    if not homepage_seen:
        fail("homepage index.html is missing from site/")
    if homepage_affiliates < 1:
        fail("homepage has no CJ or Awin affiliate hrefs to stamp")
    home = open(os.path.join(SITE, HOMEPAGE), encoding="utf-8").read()
    if len(CHANNEL_SRC.findall(home)) != 1:
        fail("homepage does not load /channel.js exactly once")
    if missing:
        fail("affiliate pages missing /channel.js: " + ", ".join(missing[:12]))
    if duplicate:
        fail("affiliate pages load /channel.js more than once: " + ", ".join(duplicate[:12]))
    if affiliate_pages < 10:
        fail(f"channel.js page audit saw too few affiliate pages ({affiliate_pages})")
    print(
        f"channel.js pages: {affiliate_pages} affiliate pages load the click stamp once; "
        f"homepage has {homepage_affiliates} CJ/Awin hrefs; scanned {pages} HTML files"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
