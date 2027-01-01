#!/usr/bin/env python3
"""Awin clickref coverage: links.with_clickref units, social caption
stamping, and a scan of the built site.

Reads the built site only. Does not request any URL, including affiliate
click URLs.
"""
from __future__ import annotations

import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import links
import social_links

AWIN = (
    "https://www.awin1.com/cread.php?awinmid=117109&awinaffid=3128392"
    "&ued=https%3A%2F%2Fsimpletics.com%2Fproducts%2Ffull-styling-kit"
)
AWIN_URL = re.compile(r"https?://[^\s\"'<>)\]]*awin1\.com[^\s\"'<>)\]]*")


def unit_with_clickref():
    stamped = links.with_clickref(AWIN, "site", "cologne-gifts-for-dad")
    assert "clickref=site-cologne-gifts-for-dad&ued=" in stamped, stamped
    assert stamped.startswith("https://www.awin1.com/cread.php?awinmid=117109"), stamped

    kept = AWIN.replace("&ued=", "&clickref=nojs-full-styling-kit&ued=")
    assert links.with_clickref(kept, "site", "other-page") == kept

    plain = "https://simpletics.com/products/full-styling-kit"
    assert links.with_clickref(plain, "site", "x") == plain
    cj = "https://www.anrdoezrs.net/click-101905413-12345?url=https%3A%2F%2Fexample.com%2F"
    assert links.with_clickref(cj, "site", "x") == cj
    assert links.with_clickref("", "site", "x") == ""
    assert links.with_clickref(None, "site", "x") is None

    derived = links.with_clickref(AWIN, "site")
    assert "clickref=site-full-styling-kit&ued=" in derived, derived

    capped = links.with_clickref(AWIN, "site", "a" * 80)
    ref = re.search(r"clickref=([^&]+)", capped).group(1)
    assert len(ref) <= links.CLICKREF_MAX, ref
    assert not ref.endswith("-"), ref

    frag = links.with_clickref(AWIN + "#buy", "site", "men")
    assert frag.endswith("#buy") and "clickref=site-men&ued=" in frag, frag


def unit_social_stamps():
    page = "/fragrance/jean-paul-gaultier-le-male-elixir-cologne/"
    slug = "jean-paul-gaultier-le-male-elixir-cologne"
    body = f"Checked deal {AWIN}"
    assert f"clickref=x-{slug}" in social_links.buffer_text("x", body, page)
    assert f"clickref=pin-{slug}" in social_links.pin_caption(body, page)
    assert f"clickref=yt-{slug}" in social_links.video_caption("youtube", body, page)
    assert f"clickref=tt-{slug}" in social_links.video_caption("tiktok", body, page)
    clean = social_links.buffer_text("x", "No affiliate link here", page)
    assert "clickref=" not in clean
    kept = social_links.buffer_text("x", f"Deal {AWIN.replace('&ued=', '&clickref=nojs-kit&ued=')}", page)
    assert "clickref=nojs-kit" in kept and "clickref=x-" not in kept


def built_site_scan():
    total = 0
    lacking = []
    for dirpath, _, files in os.walk(SITE):
        for fn in files:
            if not fn.endswith((".html", ".txt", ".xml")):
                continue
            path = os.path.join(dirpath, fn)
            text = open(path, encoding="utf-8").read()
            for match in AWIN_URL.finditer(text):
                total += 1
                if "clickref=" not in match.group(0):
                    lacking.append(f"{os.path.relpath(path, SITE)}: {match.group(0)[:120]}")
    assert total > 0, "no Awin links found in the built site"
    assert not lacking, "Awin links missing clickref:\n" + "\n".join(lacking[:10])
    men = open(os.path.join(SITE, "men", "index.html"), encoding="utf-8").read()
    assert "clickref=site-men" in men, "men page Simpletics links are not stamped site-men"
    dad = open(os.path.join(SITE, "gifts", "cologne-gifts-for-dad", "index.html"), encoding="utf-8").read()
    assert "clickref=site-cologne-gifts-for-dad" in dad
    return total


if __name__ == "__main__":
    unit_with_clickref()
    unit_social_stamps()
    total = built_site_scan()
    print(f"awin clickref: units ok; {total} Awin links in the built site, all carry a clickref")
