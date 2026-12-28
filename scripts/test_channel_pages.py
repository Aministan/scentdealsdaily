#!/usr/bin/env python3
"""Fail if published HTML with CJ or Awin links lacks /channel.js.

Deploy publishes site/ after scripts/build.py. This test reads that same
directory. It does not request any URL, including affiliate click URLs.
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
CHANNEL_TAG = '<script src="/channel.js" defer></script>'
CHANNEL_SRC = re.compile(
    r"""<script\b[^>]*\bsrc\s*=\s*["']/channel\.js["'][^>]*>""",
    re.I,
)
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


def head_of(text):
    return text.split("</head>", 1)[0]


def main():
    if not os.path.isdir(SITE):
        fail("site/ is missing; run scripts/build.py first")
    pages = 0
    affiliate_pages = 0
    missing = []
    duplicate = []
    head_missing = []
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
                homepage_affiliates = sum(
                    1 for href in page_hrefs(text) if AFFILIATE.search(href or "")
                )
            if not has_affiliate_link(text):
                continue
            affiliate_pages += 1
            if text.count(CHANNEL_TAG) != 1 or len(stamps) != 1:
                if text.count(CHANNEL_TAG) == 0 and len(stamps) == 0:
                    missing.append(rel)
                else:
                    duplicate.append(
                        f"{rel} (tag={text.count(CHANNEL_TAG)} src={len(stamps)})"
                    )
            elif CHANNEL_TAG not in head_of(text):
                head_missing.append(rel)
    if not homepage_seen:
        fail("homepage index.html is missing from site/")
    home = open(os.path.join(SITE, HOMEPAGE), encoding="utf-8").read()
    if homepage_affiliates < 1:
        fail("homepage has no CJ or Awin affiliate hrefs to stamp")
    if home.count(CHANNEL_TAG) != 1:
        fail("homepage does not load /channel.js defer exactly once")
    if CHANNEL_TAG not in head_of(home):
        fail("homepage <head> is missing <script src=\"/channel.js\" defer>")
    if missing:
        fail("affiliate pages missing /channel.js: " + ", ".join(missing[:12]))
    if duplicate:
        fail("affiliate pages do not load /channel.js defer exactly once: " + ", ".join(duplicate[:12]))
    if head_missing:
        fail("affiliate pages missing /channel.js defer in <head>: " + ", ".join(head_missing[:12]))
    if affiliate_pages < 10:
        fail(f"channel.js page audit saw too few affiliate pages ({affiliate_pages})")
    print(
        f"channel.js pages: {affiliate_pages} affiliate pages load the click stamp once in <head>; "
        f"homepage has {homepage_affiliates} CJ/Awin hrefs; scanned {pages} HTML files in site/"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
