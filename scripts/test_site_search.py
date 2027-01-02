#!/usr/bin/env python3
"""Header search index, search page, and hub filters are in the built site.

Reads built files only. Does not request any URL.
"""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")


def fail(message):
    print(message, file=sys.stderr)
    raise SystemExit(1)


def main():
    index_path = os.path.join(SITE, "search-index.json")
    js_path = os.path.join(SITE, "search.js")
    if not os.path.isfile(index_path) or not os.path.isfile(js_path):
        fail("search index or search.js is missing")
    data = json.load(open(index_path, encoding="utf-8"))
    bottles = data.get("bottles") if isinstance(data, dict) else data
    if not isinstance(bottles, list) or len(bottles) < 10:
        fail("search index has too few bottles")
    for row in bottles[:5]:
        url = str(row.get("url") or "")
        if not row.get("title") or not (url.startswith("/fragrance/") or url.startswith("/dupe/")):
            fail(f"search row is incomplete: {row}")
    home = open(os.path.join(SITE, "index.html"), encoding="utf-8").read()
    if 'id="site-search"' not in home and "id='site-search'" not in home:
        fail("homepage header is missing the search form")
    if 'action="/search/"' not in home and "action='/search/'" not in home:
        fail("homepage header is missing the search form")
    if 'src="/search.js"' not in home:
        fail("homepage does not load search.js")
    search = open(os.path.join(SITE, "search", "index.html"), encoding="utf-8").read()
    if ('id="search-results"' not in search and "id='search-results'" not in search) or "/fragrance/" not in search:
        fail("search page does not list bottle links without JavaScript")
    if 'article class="card"' not in search and "article class='card'" not in search:
        fail("search page does not render product cards")
    men = open(os.path.join(SITE, "men", "index.html"), encoding="utf-8").read()
    if ('id="hub-filters"' not in men and "id='hub-filters'" not in men) or "Under $25" not in men or "Under $60" not in men or "All retailers" not in men:
        fail("men hub is missing budget or retailer filters")
    if "hub-empty" not in men:
        fail("men hub is missing the empty-state message")
    if "Under $50" not in search or "Under $60" not in search or "Under $100" not in search:
        fail("search page is missing the budget chips")
    if "Similar scent for less" not in search or "/dupe/dior-sauvage-elixir-dupe-lattafa-asad/" not in search:
        fail("search page is missing the Sauvage dupe card")
    if "sauvage" not in " ".join(str(row.get("title") or "") for row in bottles).lower() or not any("dior-sauvage-eau-de-parfum" in str(row.get("url") or "") for row in bottles):
        fail("search index does not include Dior Sauvage Eau de Parfum")
    blob = " ".join(f"{row.get('title') or ''} {row.get('name') or ''}" for row in bottles).lower()
    if "bright crystal" in blob:
        fail("search index still lists Versace Bright Crystal")
    search_html = search.lower()
    if "bright crystal" in search_html:
        fail("search page still lists Versace Bright Crystal")
    missing = [row.get("url") for row in bottles if not str(row.get("image") or "").startswith("/media/products/")]
    if missing:
        fail("search entries missing a site-hosted image: " + ", ".join(str(u) for u in missing[:8]))
    for row in bottles:
        image = str(row.get("image") or "")
        path = os.path.join(SITE, image.lstrip("/"))
        if not os.path.isfile(path):
            fail(f"search image is not on disk: {image}")
    print(f"site search: {len(bottles)} bottles, header form, hub filters")
    return 0


if __name__ == "__main__":
    sys.exit(main())
