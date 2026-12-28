#!/usr/bin/env python3
"""Fragrance Discount Index from the live deal list.

Reads prices already stored on deal rows. Does not request any URL, including
affiliate click URLs. Tracking links are unwrapped as strings only.
"""
from __future__ import annotations

import csv
import datetime
import html
import io
import re
import statistics
import unicodedata

import links
import merchants

try:
    from zoneinfo import ZoneInfo
    ET = ZoneInfo("America/New_York")
except Exception:
    ET = datetime.timezone(datetime.timedelta(hours=-5))

BRAND_CANON = {"Lancome": "Lancôme", "Mont Blanc": "Montblanc", "Hermes": "Hermès"}
FRESH_HIDE_H = 72
APPROVED = tuple(merchants.AFFILIATE_COMMISSION)
RETAILER_HOST = {
    "FragranceShop": "fragranceshop.com",
    "Perfumania": "perfumania.com",
    "FragranceNet": "fragrancenet.com",
    "eCosmetics": "ecosmetics.com",
    "HottPerfume": "hottperfume.com",
}
# Same hosts and names the rest of the site leaves out, plus Gucci and Bright Crystal.
EXCLUDED = re.compile(
    r"bright\s+crystal|heavenscent|heaven\s+scent|gucci|ray-?ban|oakley|"
    r"amazon|ebay|walmart|perfumesamerica|nordstrom\s*rack|sephora",
    re.I,
)
BANNED_HOST = (
    "amazon.",
    "ebay.",
    "walmart.",
    "perfumesamerica.",
    "nordstromrack.",
    "sephora.",
)
SKIP_PRODUCT = re.compile(
    r"\b(tester|testers|decant|decants|unboxed|gift set|coffret|discovery set)\b",
    re.I,
)
CITE_URL = "https://scentdealsdaily.com/fragrance-price-index/"
CSV_NAME = "fragrance-price-index.csv"


def canon(brand):
    return BRAND_CANON.get(brand, brand)


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")


def bslug(brand):
    folded = unicodedata.normalize("NFKD", canon(brand)).encode("ascii", "ignore").decode()
    return slug(folded)


def frag_slug(deal):
    brand = deal.get("brand") or ""
    name = deal.get("name") or ""
    if deal.get("url_size"):
        return slug(f"{brand} {name} {deal.get('size') or ''}")
    return slug(f"{brand} {name}")


def _checked_dt(raw):
    match = re.match(r"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})Z", str(raw or ""))
    if not match:
        return None
    return datetime.datetime.strptime(match.group(1), "%Y-%m-%dT%H:%M:%S").replace(
        tzinfo=datetime.timezone.utc
    )


def _num(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if value <= 0:
        return None
    return float(value)


def excluded_text(*parts):
    blob = " ".join(str(part or "") for part in parts)
    return bool(EXCLUDED.search(blob))


def _plain_url(url):
    if not isinstance(url, str) or not url:
        return ""
    plain = links.retailer_url(url) or url
    if links.is_tracking_url(plain) or links.is_internal_redirect(plain):
        return ""
    return plain


def _host_ok(retailer, url):
    plain = _plain_url(url)
    host = links.host_of(plain)
    if not host:
        return False
    if any(bad in host for bad in BANNED_HOST):
        return False
    want = RETAILER_HOST.get(retailer)
    if not want:
        return False
    return links.host_is(host, want)


def _offer_current(checked, fallback, now, hide_h=FRESH_HIDE_H):
    stamp = _checked_dt(checked) or _checked_dt(fallback)
    if stamp is None:
        return False
    return (now - stamp).total_seconds() / 3600.0 <= hide_h


def _offers(deal, now, updated):
    """Lowest current approved price per retailer. Stale and banned hosts stay out."""
    found = {}
    fallback = deal.get("checked") or updated

    def add(node):
        if not isinstance(node, dict):
            return
        retailer = node.get("retailer")
        if retailer not in APPROVED:
            return
        if not _offer_current(node.get("checked"), fallback, now):
            return
        price = _num(node.get("price"))
        if price is None:
            return
        if not _host_ok(retailer, node.get("url")):
            return
        previous = found.get(retailer)
        if previous is None or price < previous:
            found[retailer] = price

    add(deal)
    for comp in deal.get("comps") or []:
        add(comp)
    also = deal.get("also")
    if isinstance(also, list):
        for item in also:
            add(item)
    else:
        add(also)
    return found


def _pct(was, price):
    return round((1.0 - price / was) * 100.0, 1)


def _median(values):
    if not values:
        return None
    return round(float(statistics.median(values)), 1)


def _money(value):
    return round(float(value), 2)


def compute(deals, now=None, updated=None):
    """Index rows and summary stats from the live deal list.

    A bottle is included when it has a stored retail price, at least one current
    approved offer below that retail price, and it is not an excluded product.
    """
    now = now or datetime.datetime.now(datetime.timezone.utc)
    updated_raw = updated or ""
    rows = []
    for deal in deals or []:
        if not isinstance(deal, dict):
            continue
        if deal.get("in_stock") is False:
            continue
        brand = canon(deal.get("brand") or "")
        name = str(deal.get("name") or "").strip()
        size = str(deal.get("size") or "").strip()
        if not brand or not name:
            continue
        blob = " ".join(
            str(deal.get(key) or "")
            for key in ("brand", "name", "type", "size", "retailer", "url")
        )
        if excluded_text(blob) or SKIP_PRODUCT.search(blob):
            continue
        was = _num(deal.get("was"))
        if was is None:
            continue
        offers = _offers(deal, now, updated_raw or deal.get("checked"))
        if not offers:
            continue
        best_price = min(offers.values())
        if best_price >= was:
            continue
        tied = sorted(ret for ret, price in offers.items() if abs(price - best_price) < 0.009)
        listed = deal.get("retailer")
        retailer = listed if listed in tied else tied[0]
        pct = _pct(was, best_price)
        rows.append(
            {
                "id": deal.get("id") or "",
                "brand": brand,
                "brand_slug": bslug(brand),
                "fragrance": name,
                "size": size,
                "frag_slug": frag_slug(deal),
                "retail": _money(was),
                "best": _money(best_price),
                "savings": _money(was - best_price),
                "pct": pct,
                "retailer": retailer,
                "offers": {key: _money(value) for key, value in offers.items()},
            }
        )
    rows.sort(key=lambda row: (-row["pct"], row["best"], row["brand"].lower(), row["fragrance"].lower()))

    brands = []
    grouped = {}
    for row in rows:
        grouped.setdefault(row["brand"], []).append(row)
    for brand, items in grouped.items():
        best = max(items, key=lambda row: (row["pct"], -row["best"], row["fragrance"]))
        brands.append(
            {
                "brand": brand,
                "brand_slug": bslug(brand),
                "count": len(items),
                "median_pct": _median([row["pct"] for row in items]),
                "best": best,
            }
        )
    brands.sort(key=lambda item: (-item["median_pct"], -item["count"], item["brand"].lower()))

    retailers = []
    for retailer in APPROVED:
        pcts = []
        wins = 0
        for row in rows:
            price = row["offers"].get(retailer)
            if price is None:
                continue
            pcts.append(_pct(row["retail"], price))
            low = min(row["offers"].values())
            if abs(price - low) < 0.009:
                wins += 1
        if not pcts:
            continue
        retailers.append(
            {
                "retailer": retailer,
                "offers": len(pcts),
                "median_pct": _median(pcts),
                "wins": wins,
            }
        )
    retailers.sort(key=lambda item: (-item["median_pct"], -item["wins"], item["retailer"]))

    savings = [row["savings"] for row in rows]
    return {
        "updated": updated_raw,
        "rows": rows,
        "brands": brands,
        "retailers": retailers,
        "count": len(rows),
        "median_pct": _median([row["pct"] for row in rows]) if rows else None,
        "avg_savings": round(sum(savings) / len(savings), 2) if savings else None,
    }


def display_date(updated):
    stamp = _checked_dt(updated)
    if stamp is None:
        return ""
    local = stamp.astimezone(ET)
    return f"{local:%b} {local.day}, {local.year}"


def _href_for(row, built, prefix):
    frag = f"/fragrance/{row['frag_slug']}/"
    brand = f"/brands/{row['brand_slug']}/"
    if built(frag):
        return prefix + frag
    if built(brand):
        return prefix + brand
    return prefix + "/fragrance-price-index/"


def _abs_url(path, base, prefix):
    if path.startswith("http://") or path.startswith("https://"):
        return path
    if prefix and path.startswith(prefix):
        path = path[len(prefix):] or "/"
    if not path.startswith("/"):
        path = "/" + path
    return f"{base.rstrip('/')}{path}"


def csv_text(index, base, prefix, built):
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(
        ["brand", "fragrance", "size", "retail_price", "best_price", "pct_off", "retailer", "url"]
    )
    for row in index["rows"]:
        href = _href_for(row, built, prefix)
        writer.writerow(
            [
                row["brand"],
                row["fragrance"],
                row["size"],
                f"{row['retail']:.2f}",
                f"{row['best']:.2f}",
                f"{row['pct']:.1f}",
                row["retailer"],
                _abs_url(href, base, prefix),
            ]
        )
    return buf.getvalue()


def _e(text):
    return html.escape(str(text or ""), quote=True)


def _link(href, label):
    return f"<a href='{_e(href)}'>{_e(label)}</a>"


def page_copy(index, updated_label):
    median = index["median_pct"]
    count = index["count"]
    avg = index["avg_savings"]
    title = f"Fragrance Discount Index: {median:.1f}% Off"
    if len(title) > 60:
        title = "Fragrance Discount Index"
    desc = (
        f"Median discount on {count} tracked bottles is {median:.1f}% off retail, "
        f"about ${avg:.2f} saved per bottle. Checked {updated_label}."
    )
    if len(desc) > 160:
        desc = (
            f"Median discount on {count} tracked bottles is {median:.1f}% off retail. "
            f"Checked {updated_label}."
        )
    return title, desc


def html_body(index, prefix, built, updated_label, csv_href):
    median = index["median_pct"]
    avg = index["avg_savings"]
    count = index["count"]
    brands = index["brands"]
    max_median = max((item["median_pct"] for item in brands), default=0) or 1

    kpis = (
        "<div class='index-kpis'>"
        f"<div class='index-kpi'><p class='kpi-value' data-kpi='median-pct'>{median:.1f}%</p>"
        "<p class='kpi-label'>Median % off retail</p></div>"
        f"<div class='index-kpi'><p class='kpi-value' data-kpi='avg-savings'>${avg:.2f}</p>"
        "<p class='kpi-label'>Average savings per bottle</p></div>"
        f"<div class='index-kpi'><p class='kpi-value' data-kpi='bottles'>{count}</p>"
        "<p class='kpi-label'>Tracked bottles</p></div>"
        f"<div class='index-kpi'><p class='kpi-value' data-kpi='updated'>{_e(updated_label)}</p>"
        "<p class='kpi-label'>Last updated</p></div>"
        "</div>"
    )

    brand_rows = []
    for rank, item in enumerate(brands, 1):
        best = item["best"]
        hub = f"{prefix}/brands/{item['brand_slug']}/"
        brand_html = _link(hub, item["brand"]) if built(f"/brands/{item['brand_slug']}/") else _e(item["brand"])
        deal_href = _href_for(best, built, prefix)
        deal_label = f"{best['fragrance']} {best['size']}".strip()
        deal_html = (
            f"{_link(deal_href, deal_label)} · {best['pct']:.1f}% off at {_e(best['retailer'])}"
        )
        brand_rows.append(
            "<tr>"
            f"<td>{rank}</td>"
            f"<td>{brand_html}</td>"
            f"<td>{item['count']}</td>"
            f"<td>{item['median_pct']:.1f}%</td>"
            f"<td>{deal_html}</td>"
            "</tr>"
        )
    brand_table = (
        "<section class='box'><h2 style='margin-top:0'>Brand discount table</h2>"
        "<p>Brands ranked by the median percent off the stored retail price. "
        "The best current deal is the bottle with the largest discount in this check.</p>"
        "<div class='index-scroll'><table class='index-table'>"
        "<thead><tr><th>Rank</th><th>Brand</th><th>Bottles</th><th>Median % off</th><th>Best current deal</th></tr></thead>"
        f"<tbody>{''.join(brand_rows)}</tbody></table></div></section>"
    )

    retailer_rows = []
    for item in index["retailers"]:
        retailer_rows.append(
            "<tr>"
            f"<td>{_e(item['retailer'])}</td>"
            f"<td>{item['offers']}</td>"
            f"<td>{item['median_pct']:.1f}%</td>"
            f"<td>{item['wins']}</td>"
            "</tr>"
        )
    retailer_table = (
        "<section class='box'><h2 style='margin-top:0'>Retailer comparison</h2>"
        "<p>Median percent off retail uses that store's current price on each bottle it prices. "
        "A best-price win is a bottle where that store is at the lowest price, including a tie.</p>"
        "<div class='index-scroll'><table class='index-table'>"
        "<thead><tr><th>Retailer</th><th>Offers</th><th>Median % off retail</th><th>Best-price wins</th></tr></thead>"
        f"<tbody>{''.join(retailer_rows)}</tbody></table></div></section>"
    )

    bars = []
    for item in brands:
        width = max(2.0, round(item["median_pct"] / max_median * 100.0, 1))
        bars.append(
            "<div class='index-bar-row'>"
            f"<span class='index-bar-label'>{_e(item['brand'])}</span>"
            f"<span class='index-bar-track'><span class='index-bar-fill' style='width:{width}%'></span></span>"
            f"<span class='index-bar-value'>{item['median_pct']:.1f}%</span>"
            "</div>"
        )
    chart = (
        "<section class='box'><h2 style='margin-top:0'>Median savings by brand</h2>"
        "<p>Each bar is that brand's median percent off the stored retail price. "
        "The longest bar is the brand with the highest median.</p>"
        f"<div class='index-bars' role='img' aria-label='Median percent off retail by brand'>{''.join(bars)}</div>"
        "</section>"
    )

    cite = (
        f"ScentDealsDaily Fragrance Discount Index. Median {median:.1f}% off retail and "
        f"${avg:.2f} average savings across {count} tracked bottles, updated {updated_label}. {CITE_URL}"
    )
    embed = (
        f'<p>Source: <a href="{CITE_URL}">ScentDealsDaily Fragrance Discount Index</a> '
        f"({updated_label}). Median {median:.1f}% off retail across {count} bottles.</p>"
    )
    methodology = (
        "<section class='box'><h2 style='margin-top:0'>Methodology</h2>"
        "<p>This index is rebuilt on every site build from the live deal list. "
        "Each bottle needs a stored retail price and at least one current price from FragranceShop, "
        "Perfumania, FragranceNet, eCosmetics, or HottPerfume. A price older than 72 hours is left out. "
        "Retail is the compare-at price already stored for that bottle. "
        "The best discounter price is the lowest current price among those stores. "
        "Percent off is (retail − best price) ÷ retail. The median is the middle value of those percents. "
        "Average savings is the mean of retail minus the best price.</p>"
        "<p>Amazon, eBay, Walmart, Sephora, Nordstrom Rack, and PerfumesAmerica are excluded by host. "
        "Gucci, Versace Bright Crystal including Absolu, Ray-Ban, Oakley, and Heavenscent are excluded by name. "
        "Testers, decants, unboxed bottles, and gift sets are left out. "
        "A bottle that has dropped out of the price check is not given an old price. "
        "Ulta and other compare-at-only stores are not discounters here. "
        "This page does not open affiliate click URLs. The CSV links each bottle to its ScentDealsDaily page.</p>"
        f"<p><a href='{prefix}/how-we-check-prices/'>How we check prices</a> · "
        f"<a href='{_e(csv_href)}'>Download the CSV</a></p>"
        "</section>"
    )
    cite_box = (
        "<section class='box' id='cite'><h2 style='margin-top:0'>Cite or embed</h2>"
        f"<p>Link the index at <a href='{CITE_URL}'>{CITE_URL}</a>. "
        "The figures below are the ones on this page.</p>"
        f"<pre class='cite'>{_e(cite)}</pre>"
        "<p>Embed this line:</p>"
        f"<pre class='cite'>{_e(embed)}</pre>"
        "</section>"
    )
    return (
        "<h1>Fragrance Discount Index</h1>"
        f"<p class='sub'>Median discount, average savings, and retailer comparison for tracked designer bottles. "
        f"Prices checked {_e(updated_label)}.</p>"
        + kpis
        + f"<p><a class='btn' style='max-width:340px' href='{_e(csv_href)}'>Download fragrance-price-index.csv</a></p>"
        + brand_table
        + retailer_table
        + chart
        + methodology
        + cite_box
    )


def jsonld(index, title, desc, canonical, csv_url, updated):
    stamp = updated or ""
    webpage = {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "name": title,
        "url": canonical,
        "description": desc,
        "dateModified": stamp,
        "isPartOf": {
            "@type": "WebSite",
            "name": "ScentDealsDaily",
            "url": "https://scentdealsdaily.com/",
        },
        "publisher": {
            "@type": "Organization",
            "name": "ScentDealsDaily",
            "url": "https://scentdealsdaily.com/",
        },
    }
    dataset = {
        "@context": "https://schema.org",
        "@type": "Dataset",
        "name": "ScentDealsDaily Fragrance Discount Index",
        "description": desc,
        "url": canonical,
        "creator": {
            "@type": "Organization",
            "name": "ScentDealsDaily",
            "url": "https://scentdealsdaily.com/",
        },
        "publisher": {
            "@type": "Organization",
            "name": "ScentDealsDaily",
            "url": "https://scentdealsdaily.com/",
        },
        "dateModified": stamp,
        "license": canonical,
        "isAccessibleForFree": True,
        "distribution": [
            {
                "@type": "DataDownload",
                "encodingFormat": "text/csv",
                "contentUrl": csv_url,
            }
        ],
        "variableMeasured": [
            {
                "@type": "PropertyValue",
                "name": "median percent off retail",
                "value": index["median_pct"],
                "unitText": "percent",
            },
            {
                "@type": "PropertyValue",
                "name": "average savings per bottle",
                "value": index["avg_savings"],
                "unitText": "USD",
            },
            {
                "@type": "PropertyValue",
                "name": "tracked bottles",
                "value": index["count"],
            },
        ],
    }
    return [webpage, dataset]


def assert_publishable(index):
    if index["count"] < 1:
        raise SystemExit("fragrance price index: no tracked bottles passed the filters")
    if index["median_pct"] is None or index["avg_savings"] is None:
        raise SystemExit("fragrance price index: summary stats are missing")
    for row in index["rows"]:
        blob = f"{row['brand']} {row['fragrance']} {row['retailer']}"
        if excluded_text(blob):
            raise SystemExit(f"fragrance price index: excluded row leaked ({blob})")
        if row["retailer"] not in APPROVED:
            raise SystemExit(f"fragrance price index: unapproved retailer {row['retailer']}")
        if row["best"] >= row["retail"]:
            raise SystemExit(f"fragrance price index: {row['id']} is not below retail")
