#!/usr/bin/env python3
"""llms.txt Top pages and Last updated stamp.

Reads the built site only. Does not request any URL, including affiliate click URLs.
"""
from __future__ import annotations

import datetime
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
BASE = "https://scentdealsdaily.com"
STAMP = re.compile(r"Last updated (\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z)\.")
TRACKING = re.compile(
    r"anrdoezrs|jdoqocy|tkqlhce|dpbolvw|kqzyfj|emjcd|awin1|linksynergy|/go/|/out/|/redirect/|/r/",
    re.I,
)
BANNED = re.compile(
    r"\bgucci\b|bright\s+crystal|heavenscent|heaven\s+scent|ray-?ban|oakley|"
    r"\bamazon\b|\bebay\b|\bwalmart\b|\bsephora\b|nordstrom\s*rack|perfumesamerica",
    re.I,
)
HUBS = (
    ("/women/", "women/index.html"),
    ("/men/", "men/index.html"),
)
PRODUCTS = (
    (
        "Jean Paul Gaultier Le Male Le Parfum",
        "fragrance/jean-paul-gaultier-le-male-le-parfum-cologne/index.html",
        "/fragrance/jean-paul-gaultier-le-male-le-parfum-cologne/",
    ),
    (
        "Valentino Uomo Born in Roma Intense",
        "fragrance/valentino-uomo-born-in-roma-intense-cologne/index.html",
        "/fragrance/valentino-uomo-born-in-roma-intense-cologne/",
    ),
    (
        "Burberry London perfume",
        "fragrance/burberry-london-perfume/index.html",
        "/fragrance/burberry-london-perfume/",
    ),
)
LATE_DECEMBER = (
    "/new-years-eve-fragrance-deals/",
    "/after-christmas-fragrance-deals/",
    "/boxing-day-fragrance-deals/",
    "/best-sellers/",
)


def fail(message):
    raise SystemExit(message)


def read(rel):
    path = os.path.join(SITE, rel)
    if not os.path.isfile(path):
        fail(f"missing built file {rel}")
    return open(path, encoding="utf-8").read()


def indexed(rel):
    path = os.path.join(SITE, rel)
    if not os.path.isfile(path):
        return False
    head = open(path, encoding="utf-8").read().split("</head>", 1)[0]
    return 'content="noindex' not in head and "content='noindex" not in head


def section(text, heading):
    marker = f"## {heading}\n"
    if marker not in text:
        fail(f"llms.txt is missing ## {heading}")
    rest = text.split(marker, 1)[1]
    nxt = rest.find("\n## ")
    return rest if nxt < 0 else rest[:nxt]


def parse_stamp(raw):
    return datetime.datetime.strptime(raw, "%Y-%m-%dT%H:%M:%SZ").replace(
        tzinfo=datetime.timezone.utc
    )


def main():
    llms = read("llms.txt")
    if TRACKING.search(llms):
        fail("llms.txt contains an affiliate tracking URL")

    stamp_match = STAMP.search(llms.splitlines()[1] if llms.splitlines() else "")
    if not stamp_match:
        fail("llms.txt is missing a Last updated stamp on the summary line")
    stamp = parse_stamp(stamp_match.group(1))
    deals = json.load(open(os.path.join(ROOT, "data", "deals.json"), encoding="utf-8"))
    data_raw = str(deals.get("updated") or "")
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", data_raw):
        data_stamp = parse_stamp(data_raw)
        if stamp < data_stamp:
            fail(f"Last updated {stamp_match.group(1)} is older than data {data_raw}")
    now = datetime.datetime.now(datetime.timezone.utc)
    if stamp > now + datetime.timedelta(minutes=5):
        fail(f"Last updated {stamp_match.group(1)} is in the future")

    top_at = llms.find("## Top pages\n")
    late_at = llms.find("## Late December hubs\n")
    deals_at = llms.find("## Today's deals")
    if late_at < 0:
        fail("llms.txt is missing ## Late December hubs")
    if deals_at < 0:
        fail("llms.txt is missing ## Today's deals")
    if top_at < 0:
        fail("llms.txt is missing ## Top pages")
    if not (0 <= top_at < late_at < deals_at):
        fail("## Top pages is not near the top, ahead of Late December hubs and today's deals")

    top = section(llms, "Top pages")
    late = section(llms, "Late December hubs")
    if BANNED.search(top):
        fail("Top pages lists an excluded retailer or product")

    listed = 0
    for path, rel in HUBS:
        url = BASE + path
        exists = indexed(rel)
        if exists:
            if url not in top:
                fail(f"Top pages is missing {path}")
            listed += 1
        elif url in top:
            fail(f"Top pages lists {path} but that page was not built")

    for label, rel, path in PRODUCTS:
        url = BASE + path
        exists = indexed(rel)
        if exists:
            if url not in top:
                fail(f"Top pages is missing {label} at {path}")
            listed += 1
        elif url in top:
            fail(f"Top pages lists {path} but that page was not built")

    if listed == 0:
        fail("Top pages listed none of the requested hubs or product pages")

    for path in LATE_DECEMBER:
        if BASE + path not in late:
            fail(f"Late December hubs is missing {path}")

    answers_at = llms.find("## Cheapest store answers\n")
    if answers_at < 0:
        fail("llms.txt is missing ## Cheapest store answers")
    if not (top_at < answers_at < late_at):
        fail("## Cheapest store answers is not right under Top pages")
    answers = section(llms, "Cheapest store answers")
    if BASE + "/cheapest/" not in answers:
        fail("Cheapest store answers is missing the /cheapest/ hub")
    if BANNED.search(answers):
        fail("Cheapest store answers lists an excluded retailer or product")

    print(
        f"llms.txt: Top pages lists {listed} requested urls; "
        f"Last updated {stamp_match.group(1)}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
