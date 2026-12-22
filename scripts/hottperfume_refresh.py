#!/usr/bin/env python3
"""Re-read HottPerfume public product pages into data/hottperfume.json.

BigCommerce storefront only: the product sitemap, each product page, and the
product-attributes endpoint for a size that is in stock. Awin deeplinks are
built as text and never requested. A failed pass keeps the file already on disk.

The pull waits between products. A file checked within about 18 hours is left
as it is, so a run that already has today's catalog does not crawl the store
again. A normal refresh re-checks only the bottles already matched to the site.
The full sitemap crawl is the weekly discovery pass. Open-box bottles and
Versace Bright Crystal, including Absolu, are left out.
"""
from __future__ import annotations

import datetime
import http.cookiejar
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import links

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FEED_PATH = os.path.join(ROOT, "data", "hottperfume.json")
ORIGIN = "https://hottperfume.com"
SITEMAP = ORIGIN + "/xmlsitemap.php?type=products&page=1"
UA = "Mozilla/5.0 (compatible; ScentDealsDailyBot/1.0; +https://scentdealsdaily.com)"
PAUSE = float(os.environ.get("HP_PAUSE", "1.0"))
MATCH_PAUSE = float(os.environ.get("HP_MATCH_PAUSE", "0.25"))
ATTR_PAUSE = float(os.environ.get("HP_ATTR_PAUSE", "0.4"))
FRESH_HOURS = float(os.environ.get("HP_FRESH_HOURS", "18"))
MATCH_WORKERS = max(1, int(os.environ.get("HP_WORKERS", "6")))
AWIN_MID = "87957"
AWIN_AFFID = "3128392"
_SKIP = re.compile(
    r"bright crystal|open\s*-?\s*box|no\s*-?\s*box|without box|\bunboxed\b|\btester\b|\btesters\b",
    re.I,
)


def _log(msg):
    print(msg, file=sys.stderr)


def _allowed(url):
    if not isinstance(url, str) or not url.startswith("https://"):
        return False
    if links.is_tracking_url(url) or links.is_internal_redirect(url):
        return False
    return links.host_is(links.host_of(url), "hottperfume.com")


def _get(opener, url, data=None, headers=None, timeout=30):
    if not _allowed(url):
        _log("hottperfume refresh refused a non-store URL")
        return None
    head = {"User-Agent": UA}
    if headers:
        head.update(headers)
    req = urllib.request.Request(url, data=data, headers=head)
    try:
        with opener.open(req, timeout=timeout) as resp:
            final = resp.geturl()
            if not _allowed(final):
                return None
            return resp.read()
    except Exception as exc:
        _log(f"hottperfume refresh miss {exc.__class__.__name__} {url.split('?', 1)[0]}")
        return None


def _opener():
    jar = http.cookiejar.CookieJar()
    return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))


def _nojs_clickref(product_url):
    slug = (product_url or "").rstrip("/").rsplit("/", 1)[-1].lower()
    slug = re.sub(r"[^a-z0-9]+", "-", slug).strip("-")
    ref = "nojs-" + slug if slug else "nojs-site"
    return ref[:50].rstrip("-")


def deeplink(url):
    if not _allowed(url):
        return ""
    return (
        "https://www.awin1.com/cread.php?awinmid="
        + AWIN_MID
        + "&awinaffid="
        + AWIN_AFFID
        + "&clickref="
        + _nojs_clickref(url)
        + "&ued="
        + urllib.parse.quote(url, safe="")
    )


def _jsonld_product(html):
    for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S):
        try:
            data = json.loads(block)
        except json.JSONDecodeError:
            continue
        nodes = data if isinstance(data, list) else [data]
        if isinstance(data, dict) and isinstance(data.get("@graph"), list):
            nodes = data["@graph"]
        for node in nodes:
            if isinstance(node, dict) and node.get("@type") == "Product":
                return node
    return {}


def _bcdata(html):
    marker = "var BCData = "
    start = html.find(marker)
    if start < 0:
        return {}
    start += len(marker)
    if start >= len(html) or html[start] != "{":
        return {}
    depth = 0
    for i, ch in enumerate(html[start:], start):
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                try:
                    return json.loads(html[start:i + 1])
                except json.JSONDecodeError:
                    return {}
    return {}


def _sizes(html):
    return re.findall(
        r'name="attribute\[(\d+)\]"\s+value="(\d+)"[\s\S]{0,700}?<span class="form-option-variant">([^<]+)</span>',
        html,
    )


def _product_id(html):
    match = re.search(r'name="product_id"\s+value="(\d+)"', html)
    if match:
        return match.group(1)
    match = re.search(r'pid="product_id_(\d+)"', html)
    return match.group(1) if match else ""


def _image(bc):
    raw = ((bc.get("product_attributes") or {}).get("image") or {}).get("data") or ""
    if not isinstance(raw, str) or not raw.startswith("http"):
        return ""
    return raw.replace("{:size}", "1280x1280")


def _price_from_attr(payload):
    data = payload.get("data") if isinstance(payload, dict) else None
    if not isinstance(data, dict):
        return None, False
    price = ((data.get("price") or {}).get("without_tax") or {}).get("value")
    try:
        amount = round(float(price), 2)
    except (TypeError, ValueError):
        amount = None
    if amount is not None and amount <= 0:
        amount = None
    return amount, bool(data.get("instock"))


def parse_page(html, url):
    """Rows for one product page before per-size prices are filled in.

    Each row still needs a price. This does not request anything.
    """
    if not isinstance(html, str) or not _allowed(url):
        return []
    product = _jsonld_product(html)
    title = (product.get("name") or "").strip()
    brand = product.get("brand") if isinstance(product.get("brand"), dict) else {}
    brand_name = (brand.get("name") or "").strip()
    if not title or not brand_name or _SKIP.search(f"{title} {brand_name}"):
        return []
    bc = _bcdata(html)
    attrs = (bc.get("product_attributes") or {})
    in_stock = {str(item) for item in (attrs.get("in_stock_attributes") or [])}
    base_in = bool(attrs.get("instock"))
    base_price = ((attrs.get("price") or {}).get("without_tax") or {}).get("value")
    image = _image(bc)
    product_id = _product_id(html)
    sizes = _sizes(html)
    rows = []
    if sizes and product_id:
        for attr_id, value_id, label in sizes:
            label = re.sub(r"\s+", " ", label).strip()
            if not label or value_id not in in_stock:
                continue
            rows.append({
                "title": title,
                "brand": brand_name,
                "size": label,
                "available": True,
                "condition": "new",
                "product_url": url.split("?", 1)[0],
                "image_url": image,
                "hottperfume_product_id": product_id,
                "_attr": attr_id,
                "_value": value_id,
                "compare_at_price": None,
            })
        return rows
    if not base_in:
        return []
    try:
        amount = round(float(base_price), 2)
    except (TypeError, ValueError):
        return []
    if amount <= 0:
        return []
    size = ""
    match = re.search(r"(\d+(?:\.\d+)?)\s*oz\b", title, re.I)
    if match:
        size = match.group(1) + " oz"
    rows.append({
        "title": title,
        "brand": brand_name,
        "size": size or None,
        "price": amount,
        "compare_at_price": None,
        "available": True,
        "condition": "new",
        "product_url": url.split("?", 1)[0],
        "image_url": image,
        "hottperfume_product_id": product_id,
        "upc": None,
    })
    return rows


def _fill_prices(opener, url, rows):
    priced = []
    for row in rows:
        if row.get("price"):
            priced.append(row)
            continue
        product_id = row.get("hottperfume_product_id") or ""
        attr = row.get("_attr")
        value = row.get("_value")
        if not product_id or not attr or not value:
            continue
        time.sleep(ATTR_PAUSE)
        body = urllib.parse.urlencode({
            "action": "add",
            "product_id": product_id,
            "qty[]": "1",
            f"attribute[{attr}]": value,
        }).encode()
        raw = _get(
            opener,
            f"{ORIGIN}/remote/v1/product-attributes/{product_id}",
            data=body,
            headers={
                "Content-Type": "application/x-www-form-urlencoded",
                "X-Requested-With": "XMLHttpRequest",
                "Accept": "application/json",
                "Referer": url,
            },
        )
        if not raw:
            continue
        try:
            payload = json.loads(raw.decode("utf-8", "replace"))
        except json.JSONDecodeError:
            continue
        amount, instock = _price_from_attr(payload)
        if amount is None or not instock:
            continue
        image = _image({"product_attributes": payload.get("data") or {}}) or row.get("image_url") or ""
        clean = {key: value for key, value in row.items() if not key.startswith("_")}
        clean["price"] = amount
        clean["image_url"] = image
        clean["upc"] = (payload.get("data") or {}).get("upc")
        link = deeplink(clean["product_url"])
        if not link or not links.affiliate_link_ok(link):
            continue
        clean["awin_deeplink"] = link
        priced.append(clean)
    for row in priced:
        if "awin_deeplink" not in row:
            link = deeplink(row.get("product_url") or "")
            if link and links.affiliate_link_ok(link):
                row["awin_deeplink"] = link
    return [row for row in priced if row.get("awin_deeplink") and row.get("price")]


def _sitemap(opener):
    raw = _get(opener, SITEMAP)
    if not raw:
        return []
    text = raw.decode("utf-8", "replace")
    urls = []
    for loc in re.findall(r"<loc>([^<]+)</loc>", text):
        loc = loc.replace("&amp;", "&").strip()
        if _allowed(loc) and "/xmlsitemap.php" not in loc:
            urls.append(loc.split("?", 1)[0])
    # One page of the product sitemap. A later page is named in the index, not here.
    return list(dict.fromkeys(urls))


def _age_hours(checked):
    import hottperfume
    dt = hottperfume.checked_dt(checked)
    if dt is None:
        return None
    return (datetime.datetime.now(datetime.timezone.utc) - dt).total_seconds() / 3600.0


def scope_from(argv=None, env=None):
    """full crawls the sitemap. matched re-checks bottles the site already tracks."""
    args = list(sys.argv[1:] if argv is None else argv)
    if "--full" in args:
        return "full"
    raw = env if env is not None else os.environ.get("HP_SCOPE", "matched")
    return "full" if str(raw or "").strip().lower() == "full" else "matched"


def _norm_url(url):
    if not isinstance(url, str):
        return ""
    return url.split("?", 1)[0].rstrip("/")


def tracked_product_urls(products):
    """Plain HottPerfume URLs for bottles already on a deal, published page, or winner.

    The sitemap is not read. Awin deeplinks are not returned and are not requested.
    """
    import hottperfume
    grouped = hottperfume._bucket(products)
    want = set()
    specs = []

    def take_rows(rows):
        for row in rows or []:
            if not isinstance(row, dict):
                continue
            specs.append(row)
            link = row.get("url") or ""
            if links.is_tracking_url(link) or links.is_internal_redirect(link):
                continue
            if links.host_is(links.host_of(link), "hottperfume.com"):
                want.add(_norm_url(link))

    try:
        deals = json.load(open(os.path.join(ROOT, "data", "deals.json"), encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        deals = {}
    if isinstance(deals, dict):
        take_rows(deals.get("deals"))
        take_rows(deals.get("gifts"))
        take_rows(deals.get("dupes"))
    try:
        published = json.load(open(os.path.join(ROOT, "data", "published_fragrances.json"), encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        published = {}
    pages = published.get("pages") if isinstance(published, dict) else []
    take_rows(pages)
    by_slug = {}
    for page in pages or []:
        if isinstance(page, dict) and page.get("slug"):
            by_slug[page["slug"]] = page
    try:
        winners = json.load(open(os.path.join(ROOT, "data", "winners.json"), encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        winners = {}
    for row in (winners.get("winners") if isinstance(winners, dict) else []) or []:
        if isinstance(row, dict) and row.get("slug") in by_slug:
            specs.append(by_slug[row["slug"]])
    for spec in specs:
        if not spec.get("brand") or not spec.get("name"):
            continue
        product = hottperfume.choose(spec, grouped)
        if product is None:
            continue
        link = hottperfume.plain_link(product)
        if link:
            want.add(_norm_url(link))
    urls = []
    seen = set()
    for product in products or []:
        link = hottperfume.plain_link(product) if isinstance(product, dict) else ""
        key = _norm_url(link)
        if not key or key not in want or key in seen:
            continue
        seen.add(key)
        urls.append(link.split("?", 1)[0])
    return urls


def _fetch_page(url, pause):
    """One public product page. Returns (url, rows or None). None means the fetch failed."""
    opener = _opener()
    if pause:
        time.sleep(pause)
    raw = _get(opener, url)
    if not raw:
        return url, None
    html = raw.decode("utf-8", "replace")
    pending = parse_page(html, url)
    return url, _fill_prices(opener, url, pending)


def _write(path, payload):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=1)
        fh.write("\n")
    os.replace(tmp, path)


def _load_doc(path):
    try:
        data = json.load(open(path, encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def _full_update(path):
    opener = _opener()
    urls = _sitemap(opener)
    if len(urls) < 50:
        _log(f"hottperfume refresh: sitemap returned {len(urls)} urls; kept the previous file")
        return False
    rows = []
    for i, url in enumerate(urls, 1):
        time.sleep(PAUSE)
        raw = _get(opener, url)
        if not raw:
            continue
        html = raw.decode("utf-8", "replace")
        pending = parse_page(html, url)
        rows.extend(_fill_prices(opener, url, pending))
        if i % 50 == 0:
            _log(f"hottperfume refresh: {i}/{len(urls)} pages, {len(rows)} sizes")
    if len(rows) < 200:
        _log(f"hottperfume refresh: only {len(rows)} sizes; kept the previous file")
        return False
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    for row in rows:
        row.pop("checked", None)
    payload = {
        "checked": now,
        "checked_note": "Pulled from hottperfume.com public product pages.",
        "source": "HottPerfume public BigCommerce storefront: product sitemap, product pages, and the product-attributes endpoint. No Awin URL is requested.",
        "advertiser_id": AWIN_MID,
        "publisher_id": AWIN_AFFID,
        "network": "Awin",
        "commission": "12.5%",
        "products": rows,
    }
    _write(path, payload)
    _log(f"hottperfume refresh: wrote {len(rows)} sizes from the full catalog")
    return True


def _matched_update(path, force=False):
    """Re-check product pages the site already matches. Other catalog rows stay."""
    import hottperfume
    doc = _load_doc(path)
    products, checked = hottperfume.load_feed(path)
    age = _age_hours(checked)
    matched_age = _age_hours(doc.get("matched_checked"))
    fresh = (age is not None and age < FRESH_HOURS) or (matched_age is not None and matched_age < FRESH_HOURS)
    if not force and fresh and products:
        shown = matched_age if matched_age is not None and (age is None or matched_age < age) else age
        _log(f"hottperfume refresh: catalog is {shown:.1f}h old; left as it is")
        return False
    urls = tracked_product_urls(products)
    if len(urls) < 5:
        _log(f"hottperfume refresh: only {len(urls)} matched pages; kept the previous file")
        return False
    _log(f"hottperfume refresh: checking {len(urls)} matched pages with {MATCH_WORKERS} workers")
    found = {}
    with ThreadPoolExecutor(max_workers=MATCH_WORKERS) as pool:
        for url, rows in pool.map(lambda item: _fetch_page(item, MATCH_PAUSE), urls):
            found[_norm_url(url)] = rows
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    kept = []
    replaced = set()
    for product in products:
        link = hottperfume.plain_link(product) if isinstance(product, dict) else ""
        key = _norm_url(link)
        if key not in found:
            kept.append(product)
            continue
        if key in replaced:
            continue
        rows = found[key]
        if rows is None:
            kept.append(product)
            continue
        replaced.add(key)
        for row in rows:
            clean = {k: v for k, v in row.items() if not str(k).startswith("_")}
            clean["checked"] = now
            kept.append(clean)
    if len(kept) < 200:
        _log(f"hottperfume refresh: matched pass left {len(kept)} sizes; kept the previous file")
        return False
    doc["products"] = kept
    doc["matched_checked"] = now
    doc["matched_note"] = "Matched bottles were re-read from public product pages. The full sitemap crawl is separate."
    if not doc.get("checked"):
        doc["checked"] = now
    _write(path, doc)
    refreshed = sum(1 for rows in found.values() if rows is not None)
    _log(f"hottperfume refresh: updated {refreshed} matched pages, {len(kept)} sizes kept")
    return True


def update(path=FEED_PATH, force=False, scope=None):
    """Refresh prices. Normal runs check matched bottles. scope=full crawls the sitemap.

    Returns True when a new file was written. A miss keeps the previous file.
    """
    chosen = scope or scope_from()
    if chosen == "full":
        return _full_update(path)
    return _matched_update(path, force=force)


if __name__ == "__main__":
    if scope_from(["--full"], env="matched") != "full":
        raise SystemExit("full flag")
    if scope_from([], env="matched") != "matched":
        raise SystemExit("matched is the normal scope")
    if scope_from([], env="full") != "full":
        raise SystemExit("HP_SCOPE=full")
    sample = """
    <script type="application/ld+json">{"@type":"Product","name":"Givenchy Ange ou Demon Eau de Parfum","brand":{"@type":"Brand","name":"GIVENCHY"}}</script>
    <script>var BCData = {"product_attributes":{"in_stock_attributes":[508],"instock":true,"price":{"without_tax":{"value":74.99}}}};</script>
    <input type="hidden" name="product_id" value="645">
    <input class="form-radio" type="radio" name="attribute[191]" value="508" checked>
    <label class="form-option"><span class="form-option-variant">3.4 oz</span></label>
    """
    rows = parse_page(sample, "https://hottperfume.com/givenchy-ange-ou-demon-eau-de-parfum/")
    if len(rows) != 1 or rows[0]["size"] != "3.4 oz" or rows[0]["brand"] != "GIVENCHY":
        raise SystemExit(f"parser missed the sample size: {rows}")
    crystal = parse_page(sample.replace("Ange ou Demon", "Bright Crystal Absolu"), "https://hottperfume.com/bright-crystal/")
    if crystal:
        raise SystemExit("bright crystal should be skipped")
    if not deeplink("https://hottperfume.com/a/").startswith("https://www.awin1.com/cread.php?awinmid=87957"):
        raise SystemExit("deeplink shape")
    if deeplink("https://www.awin1.com/cread.php"):
        raise SystemExit("a tracking URL must not be wrapped")
    sample_urls = tracked_product_urls([
        {"title": "Sample", "brand": "Sample", "size": "1 oz", "price": 10, "available": True,
         "product_url": "https://hottperfume.com/sample", "awin_deeplink": deeplink("https://hottperfume.com/sample")},
    ])
    if any("awin1.com" in url for url in sample_urls):
        raise SystemExit("matched refresh must not queue an Awin URL")
    print("hottperfume refresh ok")
    if "--full" in sys.argv or "--matched" in sys.argv:
        update()
