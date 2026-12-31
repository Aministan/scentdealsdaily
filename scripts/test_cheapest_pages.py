#!/usr/bin/env python3
"""Answer-style /cheapest/ pages and the alert under the deal-top Buy button.

Reads the built site only. Does not request any URL, including affiliate click URLs.
"""
from __future__ import annotations

import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
SCRIPTS = os.path.join(ROOT, "scripts")
sys.path.insert(0, SCRIPTS)

import cheapest_pages  # noqa: E402

BASE = "https://scentdealsdaily.com"
TRACKING = re.compile(
    r"anrdoezrs|jdoqocy|tkqlhce|dpbolvw|kqzyfj|emjcd|awin1|linksynergy|/go/|/out/|/redirect/|/r/",
    re.I,
)
REQUESTED = tuple(spec["slug"] for spec in cheapest_pages.BOTTLES)
SKIP_OK = {"le-male", "bleu-de-chanel"}


def fail(message):
    print(message, file=sys.stderr)
    raise SystemExit(1)


def read(rel):
    path = os.path.join(SITE, rel)
    if not os.path.isfile(path):
        fail(f"missing built file {rel}")
    return open(path, encoding="utf-8").read()


def unit_product_ld():
    """_product_ld aggregates exactly the offers it is given, or returns None."""
    spec = {"slug": "x", "label": "Brand X", "brand": "brand"}
    row = {"brand": "Brand", "name": "X"}
    offers = [
        {"retailer": "Perfumania", "price": 42.50, "url": "https://example.com/a", "checked": "", "size": "3.4 oz"},
        {"retailer": "FragranceShop", "price": 39.95, "url": "https://example.com/b", "checked": "", "size": "3.4 oz"},
        {"retailer": "FragranceNet", "price": 55.00, "url": "https://example.com/c", "checked": "", "size": "1.7 oz"},
    ]
    info = {"spec": spec, "primary_row": row, "sizes": [{"rel": "r", "slug": "s", "row": row, "offers": offers}]}
    product = cheapest_pages._product_ld({}, info)
    if not product or product.get("@type") != "Product":
        fail("unit: _product_ld did not return a Product")
    agg = product.get("offers") or {}
    if agg.get("@type") != "AggregateOffer" or agg.get("priceCurrency") != "USD":
        fail("unit: AggregateOffer shape is wrong")
    if agg.get("lowPrice") != "39.95" or agg.get("highPrice") != "55.00" or agg.get("offerCount") != 3:
        fail(f"unit: AggregateOffer does not match its offers ({agg.get('lowPrice')}/{agg.get('highPrice')}/{agg.get('offerCount')})")
    nested = [node.get("price") for node in agg.get("offers") or []]
    if nested != ["42.50", "39.95", "55.00"]:
        fail(f"unit: nested Offer prices changed ({nested})")
    empty = {"spec": spec, "primary_row": row, "sizes": [{"rel": "r", "slug": "s", "row": row, "offers": []}]}
    if cheapest_pages._product_ld({}, empty) is not None:
        fail("unit: _product_ld must return None when a page has no current verified price")


def jsonld_blocks(text):
    out = []
    for raw in re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, re.S):
        try:
            out.append(json.loads(raw))
        except ValueError:
            continue
    return out


def main():
    unit_product_ld()
    hub_rel = "cheapest/index.html"
    if not os.path.isfile(os.path.join(SITE, hub_rel)):
        fail("cheapest hub was not built")
    hub = read(hub_rel)
    sitemap = read("sitemap.xml")
    llms = read("llms.txt")
    if f"{BASE}/cheapest/" not in sitemap:
        fail("/cheapest/ is missing from sitemap.xml")
    if f"{BASE}/cheapest/" not in llms:
        fail("/cheapest/ is missing from llms.txt")
    if 'content="noindex' in hub.split("</head>", 1)[0]:
        fail("/cheapest/ is noindex")
    canon = re.search(r'<link rel="canonical" href="([^"]+)"', hub)
    if not canon or canon.group(1) != f"{BASE}/cheapest/":
        fail("/cheapest/ canonical is not self")

    built = []
    skipped = []
    for spec in cheapest_pages.BOTTLES:
        rel = f"cheapest/{spec['slug']}/index.html"
        path = os.path.join(SITE, rel)
        frag = f"fragrance/{spec['frag']}/index.html"
        frag_path = os.path.join(SITE, frag)
        priced = False
        if os.path.isfile(frag_path):
            frag_html = open(frag_path, encoding="utf-8").read()
            head = frag_html.split("</head>", 1)[0]
            title_m = re.search(r"<title>(.*?)</title>", frag_html, re.S)
            title = title_m.group(1) if title_m else ""
            priced = (
                'content="noindex' not in head
                and "Check Today's Price" not in title
                and bool(re.search(r"\$\d+\.\d{2}", title))
            )
        if not os.path.isfile(path):
            if priced and spec["slug"] not in SKIP_OK:
                fail(f"{rel}: bottle page is priced but the cheapest page is missing")
            skipped.append(spec["slug"])
            continue
        if not priced:
            fail(f"{rel}: published without a current priced bottle page")
        text = open(path, encoding="utf-8").read()
        head = text.split("</head>", 1)[0]
        if 'content="noindex' in head:
            fail(f"{rel}: cheapest page is noindex")
        want_canon = f"{BASE}/cheapest/{spec['slug']}/"
        canon = re.search(r'<link rel="canonical" href="([^"]+)"', text)
        if not canon or canon.group(1) != want_canon:
            fail(f"{rel}: canonical is not self")
        if want_canon not in sitemap:
            fail(f"{rel}: missing from sitemap.xml")
        if want_canon not in llms:
            fail(f"{rel}: missing from llms.txt")
        title_m = re.search(r"<title>(.*?)</title>", text, re.S)
        title = html.unescape(title_m.group(1) if title_m else "")
        upgraded = spec["slug"] in ("dior-sauvage", "black-opium", "versace-eros")
        if upgraded:
            if not title.startswith("Cheapest"):
                fail(f"{rel}: title is {title!r}")
        elif len(title) > 60 or not title.startswith("Cheapest") or "Updated Daily" not in title:
            fail(f"{rel}: title is {title!r}")
        if spec["short"] not in title and spec["label"] not in title and spec["slug"] != "black-opium":
            fail(f"{rel}: title does not name the bottle ({title!r})")
        if spec["slug"] == "black-opium" and "Black Opium" not in title:
            fail(f"{rel}: title does not name the bottle ({title!r})")
        answer = re.search(r"<p class='cheapest-answer'><b>(.*?)</b></p>", text, re.S)
        if not answer:
            fail(f"{rel}: missing the one-sentence answer")
        answer_text = html.unescape(re.sub(r"<[^>]+>", "", answer.group(1)))
        if upgraded:
            if not answer_text.startswith("As of ") or not re.search(r"\$\d+\.\d{2}", answer_text):
                fail(f"{rel}: upgraded answer is not an as-of sentence ({answer_text})")
        else:
            if " is cheapest at " not in answer_text or not re.search(r"\$\d+\.\d{2}", answer_text):
                fail(f"{rel}: answer does not name a store and price ({answer_text})")
            if "checked " not in answer_text:
                fail(f"{rel}: answer is missing the check date")
        if upgraded:
            if "Tracked offers" not in text:
                fail(f"{rel}: missing the store price table")
        elif "Current prices by store and size" not in text:
            fail(f"{rel}: missing the store price table")
        if not upgraded:
            if "60-day low" not in text:
                fail(f"{rel}: missing the 60-day low")
            if "Is this a good price?" not in text:
                fail(f"{rel}: missing the price verdict")
        elif "How we check prices" not in text:
            fail(f"{rel}: missing the how-we-check line")
        if f'href="/fragrance/{spec["frag"]}/"' not in text and f"href='/fragrance/{spec['frag']}/'" not in text:
            fail(f"{rel}: missing the link to the main bottle page")
        if '"@type":"FAQPage"' not in text and '"@type": "FAQPage"' not in text:
            fail(f"{rel}: missing FAQPage JSON-LD")
        products = [b for b in jsonld_blocks(text) if isinstance(b, dict) and b.get("@type") == "Product"]
        if len(products) != 1:
            fail(f"{rel}: expected exactly one Product JSON-LD, found {len(products)}")
        agg = products[0].get("offers") or {}
        if agg.get("@type") != "AggregateOffer":
            fail(f"{rel}: Product offers is not an AggregateOffer")
        if agg.get("priceCurrency") != "USD":
            fail(f"{rel}: AggregateOffer priceCurrency is not USD")
        table_at = text.find("Tracked offers" if upgraded else "Current prices by store and size")
        table = text[table_at:text.find("</table>", table_at)] if table_at >= 0 else ""
        if spec["slug"] == "versace-eros":
            solo_table = "".join(
                row for row in re.findall(r"<tr>.*?</tr>", table, re.S) if "Gift set" not in row
            )
            table_prices = [float(p) for p in re.findall(r"<td><b>\$(\d+\.\d{2})</b></td>", solo_table)]
        else:
            table_prices = [float(p) for p in re.findall(r"<td><b>\$(\d+\.\d{2})</b></td>", table)]
        if not table_prices:
            fail(f"{rel}: no visible table prices to check the schema against")
        nested = agg.get("offers") or []
        if agg.get("offerCount") != len(nested) or len(nested) != len(table_prices):
            fail(f"{rel}: offerCount {agg.get('offerCount')} / {len(nested)} nested vs {len(table_prices)} table rows")
        nested_prices = sorted(float(node.get("price")) for node in nested)
        if nested_prices != sorted(table_prices):
            fail(f"{rel}: schema prices {nested_prices} do not match visible table prices {sorted(table_prices)}")
        if agg.get("lowPrice") != f"{min(table_prices):.2f}" or agg.get("highPrice") != f"{max(table_prices):.2f}":
            fail(f"{rel}: lowPrice/highPrice {agg.get('lowPrice')}/{agg.get('highPrice')} do not match the table")
        for node in nested:
            seller = (node.get("seller") or {}).get("name") if isinstance(node.get("seller"), dict) else ""
            if not seller or node.get("priceCurrency") != "USD" or not node.get("availability"):
                fail(f"{rel}: nested Offer is missing seller, USD, or availability")
        if not upgraded:
            if f"Where is {spec['label']} cheapest?" not in text:
                fail(f"{rel}: missing the cheapest-store FAQ")
            if f"Does {spec['label']} go on sale?" not in text:
                fail(f"{rel}: missing the sale FAQ")
        if 'id="price-alert-form"' not in text:
            fail(f"{rel}: missing the price-drop alert form")
        cta_at = text.find("<!--deal-top-cta-end-->")
        alert_at = text.find('id="price-alert-form"')
        if cta_at < 0 or alert_at < cta_at:
            fail(f"{rel}: alert is not under the deal-top Buy button")
        if not text[cta_at + len("<!--deal-top-cta-end-->"):].startswith('<section class="box price-alert"'):
            fail(f"{rel}: alert is not directly under the deal-top Buy button")
        if "Get an email when " not in text or " drops below $" not in text:
            fail(f"{rel}: alert copy is missing")
        if "Buyer's guide" in text:
            fail(f"{rel}: cheapest page copied the bottle buyer guide")
        frag_html = open(frag_path, encoding="utf-8").read()
        if f"/cheapest/{spec['slug']}/" not in frag_html:
            fail(f"{frag}: bottle page does not link /cheapest/{spec['slug']}/")
        if f"/cheapest/{spec['slug']}/" not in hub:
            fail(f"hub is missing /cheapest/{spec['slug']}/")
        built.append(spec["slug"])

    if len(built) < 8:
        fail(f"only {len(built)} cheapest pages were built: {built}")

    if "## Cheapest place pages" in llms:
        fail("llms.txt still has the old end-of-file Cheapest place pages section")
    answers_at = llms.find("## Cheapest store answers\n")
    top_at = llms.find("## Top pages\n")
    late_at = llms.find("## Late December hubs\n")
    if answers_at < 0:
        fail("llms.txt is missing the Cheapest store answers section")
    if not (0 <= top_at < answers_at < late_at):
        fail("Cheapest store answers is not right under Top pages")
    answers_block = llms[answers_at:late_at]
    if f"- Cheapest place hub: {BASE}/cheapest/" not in answers_block:
        fail("Cheapest store answers does not list the /cheapest/ hub first")
    for slug in built:
        if f"{BASE}/cheapest/{slug}/" not in answers_block:
            fail(f"Cheapest store answers is missing /cheapest/{slug}/")

    # Bottle pages keep one alert, now directly under the deal-top Buy button.
    frag_root = os.path.join(SITE, "fragrance")
    checked = 0
    for slug in sorted(os.listdir(frag_root)):
        rel = f"fragrance/{slug}/index.html"
        path = os.path.join(SITE, rel)
        if not os.path.isfile(path):
            continue
        text = open(path, encoding="utf-8").read()
        if 'id="price-alert-form"' not in text:
            continue
        if text.count('id="price-alert-form"') != 1:
            fail(f"{rel}: expected one alert form")
        cta_at = text.find("<!--deal-top-cta-end-->")
        if cta_at >= 0:
            alert_at = text.find('id="price-alert-form"')
            if alert_at < cta_at:
                fail(f"{rel}: alert is not under the deal-top Buy button")
            if not text[cta_at + len("<!--deal-top-cta-end-->"):].startswith('<section class="box price-alert"'):
                fail(f"{rel}: alert is not directly under the deal-top Buy button")
            if "Get an email when " not in text:
                fail(f"{rel}: alert copy was not updated")
            checked += 1
    if checked < 1:
        fail("no priced fragrance pages had the alert under the deal-top Buy button")

    print(
        f"cheapest pages: {len(built)} built ({', '.join(built)}); "
        f"skipped {', '.join(skipped) or 'none'}; "
        f"{checked} bottle pages with the alert under the top Buy"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
