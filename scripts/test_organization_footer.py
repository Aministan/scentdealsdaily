#!/usr/bin/env python3
"""Homepage Organization sameAs matches the sitewide footer profile links.

Reads the built site only. Does not request any URL, including affiliate
click URLs or the profile URLs themselves.
"""
from __future__ import annotations

import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
SAME_AS = (
    "https://x.com/ScentDealsDly",
    "https://www.pinterest.com/scentdealsdaily/",
    "https://www.youtube.com/channel/UCMgBCS9zxKDOuRY623kdihg",
    "https://www.tiktok.com/@scentdealsdaily",
)
LABELS = {
    "https://x.com/ScentDealsDly": "X",
    "https://www.pinterest.com/scentdealsdaily/": "Pinterest",
    "https://www.youtube.com/channel/UCMgBCS9zxKDOuRY623kdihg": "YouTube",
    "https://www.tiktok.com/@scentdealsdaily": "TikTok",
}
TRACKING = re.compile(
    r"anrdoezrs|jdoqocy|tkqlhce|dpbolvw|kqzyfj|emjcd|awin1|linksynergy|/go/",
    re.I,
)


def fail(message):
    print(message, file=sys.stderr)
    raise SystemExit(1)


def walk(node):
    if isinstance(node, dict):
        yield node
        for value in node.values():
            yield from walk(value)
    elif isinstance(node, list):
        for value in node:
            yield from walk(value)


def organizations(text):
    found = []
    for raw in re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, re.S):
        try:
            block = json.loads(raw)
        except ValueError:
            continue
        for node in walk(block):
            kind = node.get("@type")
            if kind == "Organization" or (isinstance(kind, list) and "Organization" in kind):
                if node.get("name") == "ScentDealsDaily" and node.get("sameAs"):
                    found.append(node)
    return found


def footer_profiles(text):
    foot = text.split("<footer>", 1)
    if len(foot) != 2:
        fail("page is missing a footer")
    footer = foot[1].split("</footer>", 1)[0]
    links = []
    for tag, label in re.findall(r"<a\b([^>]*)>(.*?)</a>", footer, re.S):
        href_m = re.search(r"""href\s*=\s*(?:"([^"]*)"|'([^']*)')""", tag, re.I)
        if not href_m:
            continue
        href = html.unescape(href_m.group(1) or href_m.group(2) or "")
        rel_probe = re.search(r"""rel\s*=\s*(?:"([^"]*)"|'([^']*)')""", tag, re.I)
        rel_text = (rel_probe.group(1) or rel_probe.group(2) or "") if rel_probe else ""
        if href not in LABELS or "me" not in rel_text.split():
            continue
        rel_m = re.search(r"""rel\s*=\s*(?:"([^"]*)"|'([^']*)')""", tag, re.I)
        rel = (rel_m.group(1) or rel_m.group(2) or "") if rel_m else ""
        links.append((href, html.unescape(re.sub(r"<[^>]+>", "", label)).strip(), rel, tag))
    return footer, links


def main():
    home_path = os.path.join(SITE, "index.html")
    if not os.path.isfile(home_path):
        fail("homepage index.html is missing")
    home = open(home_path, encoding="utf-8").read()
    orgs = organizations(home)
    if len(orgs) != 1:
        fail(f"homepage expected one ScentDealsDaily Organization with sameAs, found {len(orgs)}")
    org = orgs[0]
    if org.get("url") != "https://scentdealsdaily.com/":
        fail(f"Organization url is {org.get('url')!r}")
    logo = org.get("logo")
    if isinstance(logo, dict):
        logo = logo.get("url")
    if not isinstance(logo, str) or not logo.startswith("https://scentdealsdaily.com/"):
        fail(f"Organization logo is {logo!r}")
    logo_path = logo.split("scentdealsdaily.com", 1)[-1]
    if not os.path.isfile(os.path.join(SITE, logo_path.lstrip("/"))):
        fail(f"Organization logo file is missing ({logo})")
    same = org.get("sameAs")
    if same != list(SAME_AS):
        fail(f"Organization sameAs is {same!r}")

    checked = 0
    for dirpath, _dirs, files in os.walk(SITE):
        for name in files:
            if not name.endswith(".html"):
                continue
            rel = os.path.relpath(os.path.join(dirpath, name), SITE).replace(os.sep, "/")
            text = open(os.path.join(dirpath, name), encoding="utf-8").read()
            if "<footer>" not in text:
                continue
            footer, links = footer_profiles(text)
            hrefs = [href for href, _label, _rel, _tag in links]
            if hrefs != list(SAME_AS):
                fail(f"{rel}: footer profile links {hrefs} do not match Organization sameAs")
            for href, label, rel_attr, tag in links:
                if label != LABELS[href]:
                    fail(f"{rel}: footer label for {href} is {label!r}")
                tokens = set(rel_attr.split())
                if "me" not in tokens:
                    fail(f"{rel}: footer profile link {href} is missing rel=me")
                if "target=" in tag and "_blank" in tag and "noopener" not in tokens:
                    fail(f"{rel}: footer profile link {href} opens a new tab without noopener")
                if TRACKING.search(href):
                    fail(f"{rel}: footer profile link looks like a tracking URL")
            if "Makeup deals:" not in footer or "MakeupDealsDaily" not in footer:
                fail(f"{rel}: footer is missing the Makeup deals line")
            makeup = re.search(
                r"""Makeup deals:\s*<a\b([^>]*)>MakeupDealsDaily</a>""",
                footer,
            )
            if not makeup:
                fail(f"{rel}: MakeupDealsDaily is not a footer link")
            attrs = makeup.group(1)
            if 'href="https://makeupdealsdaily.com/"' not in attrs and "href='https://makeupdealsdaily.com/'" not in attrs:
                fail(f"{rel}: MakeupDealsDaily href is not https://makeupdealsdaily.com/")
            if re.search(r"nofollow", attrs, re.I):
                fail(f"{rel}: MakeupDealsDaily link is nofollow")
            checked += 1
    if checked < 1:
        fail("no footers were checked")
    if list(SAME_AS) != [href for href, _label, _rel, _tag in footer_profiles(home)[1]]:
        fail("homepage Organization sameAs does not match the homepage footer links")
    print(f"organization footer: sameAs matches footer profile links on {checked} pages")
    return 0


if __name__ == "__main__":
    sys.exit(main())
