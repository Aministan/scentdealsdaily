#!/usr/bin/env python3
"""Fail the build if the sitemap or any internal link points at no built page.

Reads only the built files in site/. It never requests a URL, so affiliate
tracking links are never opened. Redirect pages count as built pages.
"""
import html
import os
import re
import sys
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
HOSTS = {"scentdealsdaily.com", "www.scentdealsdaily.com"}
SKIP_SCHEMES = {"mailto", "tel", "javascript", "data", "sms"}


def built(path):
    """True when a site path has a built file. /x/ and /x both mean x/index.html."""
    path = urllib.parse.unquote(path)
    if not path.startswith("/"):
        path = "/" + path
    rel = path.lstrip("/")
    candidates = []
    if rel == "" or path.endswith("/"):
        candidates.append(os.path.join(rel, "index.html"))
    else:
        candidates.append(rel)
        candidates.append(os.path.join(rel, "index.html"))
        candidates.append(rel + ".html")
    return any(os.path.isfile(os.path.join(SITE, c)) for c in candidates)


def internal_path(href, page_path):
    """Site path for an internal href, else None. External links are not checked."""
    href = html.unescape((href or "").strip())
    if not href or href.startswith("#"):
        return None
    parts = urllib.parse.urlsplit(href)
    if parts.scheme in SKIP_SCHEMES:
        return None
    if parts.scheme in ("http", "https") or parts.netloc:
        if parts.netloc.lower() not in HOSTS:
            return None
        return parts.path or "/"
    if parts.scheme:
        return None
    return urllib.parse.urlsplit(urllib.parse.urljoin(page_path, href)).path


def main():
    bad = []
    sitemap = os.path.join(SITE, "sitemap.xml")
    if not os.path.isfile(sitemap):
        print("check_links: site/sitemap.xml is missing")
        return 1
    locs = re.findall(r"<loc>(.*?)</loc>", open(sitemap, encoding="utf-8").read())
    for loc in locs:
        path = urllib.parse.urlsplit(html.unescape(loc.strip())).path or "/"
        if not built(path):
            bad.append(f"sitemap: {path} has no built page")
    pages = links = 0
    href_re = re.compile(r"""href\s*=\s*(?:"([^"]*)"|'([^']*)')""", re.I)
    for dirpath, _dirs, files in os.walk(SITE):
        for name in files:
            if not name.endswith(".html"):
                continue
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, SITE).replace(os.sep, "/")
            page_path = "/" + (rel[: -len("index.html")] if rel.endswith("index.html") else rel)
            pages += 1
            text = open(full, encoding="utf-8", errors="replace").read()
            seen = set()
            for m in href_re.finditer(text):
                path = internal_path(m.group(1) if m.group(1) is not None else m.group(2), page_path)
                if path is None or path in seen:
                    continue
                seen.add(path)
                links += 1
                if not built(path):
                    bad.append(f"{page_path}: internal link {path} has no built page")
    if bad:
        for line in bad[:60]:
            print("BROKEN", line)
        print(f"check_links: {len(bad)} broken sitemap/internal links "
              f"({len(locs)} sitemap URLs, {pages} pages, {links} internal links)")
        return 1
    print(f"check_links: {len(locs)} sitemap URLs and {links} internal links "
          f"across {pages} pages all have built pages")
    return 0


if __name__ == "__main__":
    sys.exit(main())
