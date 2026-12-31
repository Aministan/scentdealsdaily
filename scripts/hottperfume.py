#!/usr/bin/env python3
"""Attach in-stock HottPerfume bottles that match a bottle already on the site.

The catalog is data/hottperfume.json, one row per size. A row is the same
bottle when the brand, name, concentration, and size agree. Word order can
differ, and a title that omits concentration can still match when it does not
name a different one. Nothing here invents a price. The Awin deeplink is
stored and never requested. HottPerfume's compare-at / RRP is not a was price.

HottPerfume is the buy button when its price is equal to or lower than every
other live store price. A higher price is only another row to compare.
A catalog older than three days is not attached. A missing row is skipped.
"""
from __future__ import annotations

import datetime
import json
import os
import re
import sys

import links
import multi_retailer as mr
import fragranceshop as fs

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FEED_PATH = os.path.join(ROOT, "data", "hottperfume.json")
RETAILER = "HottPerfume"
AWIN_MID = "87957"
AWIN_AFFID = "3128392"
MAX_AGE = datetime.timedelta(days=3)
_SIZE_TOK = re.compile(r"^\d+oz$|^\d+ml$")
_CONC_PHRASES = (
    "eau de parfum intense",
    "eau de toilette",
    "eau de cologne",
    "eau de parfum",
    "extrait de parfum",
)
_OPEN = re.compile(
    r"open\s*-?\s*box|no\s*-?\s*box|without box|\bunboxed\b|\btester\b|\btesters\b",
    re.I,
)
_INSPIRED = re.compile(r"\binspired\b", re.I)
_CONC_WORD = {"parfum", "extrait", "edt", "edp", "edc"}
# "eau" stays when it is the name (Eau Sauvage), after the concentration phrase is gone.
_DROP = set(fs._GENERIC) - {"eau"}


def _log(msg):
    print(msg, file=sys.stderr)


def load_feed(path=FEED_PATH):
    """Catalog rows and the checked time. A missing file is an empty list."""
    try:
        data = json.load(open(path, encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return [], None
    if isinstance(data, list):
        return data, None
    if not isinstance(data, dict):
        return [], None
    products = data.get("products")
    if not isinstance(products, list):
        products = []
    return products, data.get("checked")


def checked_dt(raw):
    if not isinstance(raw, str) or not raw:
        return None
    text = raw.strip().replace("Z", "+00:00")
    try:
        dt = datetime.datetime.fromisoformat(text)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=datetime.timezone.utc)
    return dt.astimezone(datetime.timezone.utc)


def is_fresh(raw, now=None):
    """True when the catalog was checked within the last three days."""
    dt = checked_dt(raw)
    if dt is None:
        return False
    if now is None:
        now = datetime.datetime.now(datetime.timezone.utc)
    return now - dt <= MAX_AGE


def _money(value):
    if isinstance(value, bool) or value is None or value == "":
        return None
    try:
        price = round(float(value), 2)
    except (TypeError, ValueError):
        return None
    if price <= 0:
        return None
    return price


def live_price(product):
    """Selling price. The compare-at / RRP is ignored."""
    if not isinstance(product, dict):
        return None
    return _money(product.get("price"))


def plain_link(product):
    """Plain HottPerfume product URL. A tracking URL is refused."""
    url = ""
    if isinstance(product, dict):
        url = product.get("product_url") or product.get("link") or ""
    if not isinstance(url, str) or not url.startswith("https://"):
        return ""
    if links.is_tracking_url(url) or links.is_internal_redirect(url):
        return ""
    if not links.host_is(links.host_of(url), "hottperfume.com"):
        return ""
    return url


def nojs_clickref(product_url):
    """Static fallback clickref baked in at build time, so an Awin sale with
    no JavaScript stamp still reports the bottle instead of a blank clickref.
    channel.js replaces the nojs- prefix with the visitor channel at click."""
    slug = (product_url or "").rstrip("/").rsplit("/", 1)[-1].lower()
    slug = re.sub(r"[^a-z0-9]+", "-", slug).strip("-")
    ref = "nojs-" + slug if slug else "nojs-site"
    return ref[:50].rstrip("-")


def _with_nojs_clickref(link, product_url):
    if not link or "clickref=" in link:
        return link
    ref = nojs_clickref(product_url)
    if "&ued=" in link:
        return link.replace("&ued=", "&clickref=" + ref + "&ued=", 1)
    return link + "&clickref=" + ref


def deeplink_for(url):
    """Awin deeplink built as text. Not requested."""
    if not isinstance(url, str) or not url or links.is_tracking_url(url):
        return ""
    if not links.host_is(links.host_of(url), "hottperfume.com"):
        return ""
    import urllib.parse
    return (
        "https://www.awin1.com/cread.php?awinmid="
        + AWIN_MID
        + "&awinaffid="
        + AWIN_AFFID
        + "&clickref="
        + nojs_clickref(url)
        + "&ued="
        + urllib.parse.quote(url, safe="")
    )


def click_url(product):
    """Stored Awin deeplink, or one built from the plain URL. Not requested."""
    raw = product.get("awin_deeplink") if isinstance(product, dict) else ""
    if isinstance(raw, str) and links.affiliate_link_ok(raw) and links.is_tracking_url(raw):
        return _with_nojs_clickref(raw, plain_link(product) if isinstance(product, dict) else "")
    return deeplink_for(plain_link(product) if isinstance(product, dict) else "")


def _fold(text):
    return fs._fold(mr._norm(text or ""))


def _bright_crystal(text):
    return "bright crystal" in _fold(text)


def _ban(brand):
    ban = set(fs._tokens(brand or "")) | set(fs._brand_tokens(brand or ""))
    low = _fold(brand or "")
    if "ysl" in low or "saint laurent" in low or "yves" in low:
        ban |= {"ysl", "yves", "saint", "laurent"}
    if "armani" in low:
        ban |= {"armani", "giorgio", "emporio"}
    if "dior" in low:
        ban |= {"dior", "christian"}
    if "dolce" in low or "gabbana" in low:
        ban |= {"dolce", "gabbana"}
    if "gaultier" in low or low.strip() == "jpg":
        ban |= {"jean", "paul", "gaultier", "jpg"}
    if "rabanne" in low:
        ban |= {"paco", "rabanne"}
    if "lancome" in low or "lanc" in low:
        ban |= {"lancome"}
    if "juicy" in low or "couture" in low:
        ban |= {"juicy", "couture"}
    if "herrera" in low or "carolina" in low:
        ban |= {"carolina", "herrera"}
    if "valentino" in low:
        ban |= {"valentino"}
    if "versace" in low:
        ban |= {"versace", "gianni"}
    return ban


def _brands_related(deal_brand, product_brand):
    left = {word for word in _ban(deal_brand) if len(word) > 2 and word not in fs._GENERIC}
    right = {word for word in _ban(product_brand) if len(word) > 2 and word not in fs._GENERIC}
    return bool(left and right and (left & right))


def _residue(text):
    folded = _fold(text).replace("-", " ").replace("_", " ")
    for phrase in _CONC_PHRASES:
        folded = folded.replace(phrase, " ")
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", folded)).strip()


def name_tokens(text, brand):
    """Name words. Order does not matter. Concentration words are not part of the name."""
    ban = _ban(brand)
    words = _residue(text).split()
    out = []
    for word in words:
        if word in ban or word in _DROP or word in _CONC_WORD:
            continue
        if len(word) <= 1 or word.isdigit() or _SIZE_TOK.fullmatch(word):
            continue
        if word not in out:
            out.append(word)
    return out


def concentration_of(text):
    return fs.concentration(mr._norm(text or ""))


def deal_concentration(deal):
    return concentration_of(f"{deal.get('type') or ''} {deal.get('name') or ''} {deal.get('id') or ''}")


def product_concentration(product):
    title = product.get("title") or ""
    size = product.get("size") or ""
    return concentration_of(f"{title} {size}")


def product_size(product):
    got = fs.size_oz(product.get("size") or "")
    if got is None:
        got = fs.size_oz(product.get("title") or "")
    return got


def _in_stock(product):
    if not isinstance(product, dict):
        return False
    available = product.get("available")
    if available is False:
        return False
    if isinstance(available, str) and available.strip().lower() in ("out of stock", "false", "0"):
        return False
    condition = (product.get("condition") or "new").strip().lower()
    if condition and condition not in ("new", "sealed"):
        return False
    return True


def _skipped(product):
    title = product.get("title") or ""
    blob = f"{title} {product.get('brand') or ''}"
    if not title or fs._blocked(title) or _INSPIRED.search(title) or _OPEN.search(blob):
        return True
    if _bright_crystal(blob):
        return True
    return False


def same_bottle(deal, product):
    """Brand, name, concentration, and size. Sets, testers, open-box, and Bright Crystal miss."""
    if not isinstance(deal, dict) or not isinstance(product, dict):
        return False
    if not _in_stock(product) or _skipped(product):
        return False
    if not plain_link(product) or not click_url(product) or live_price(product) is None:
        return False
    if not _brands_related(deal.get("brand"), product.get("brand")):
        return False
    title = product.get("title") or ""
    if not fs._gender_ok(deal.get("gender"), f"{title} {product.get('brand') or ''}"):
        return False
    deal_oz = fs.size_oz(deal.get("size") or "")
    got_oz = product_size(product)
    if deal_oz is None or got_oz is None or abs(deal_oz - got_oz) > 0.02:
        return False
    deal_conc = deal_concentration(deal)
    got_conc = product_concentration(product)
    if not deal_conc:
        return False
    if got_conc and got_conc != deal_conc:
        return False
    deal_name = name_tokens(f"{deal.get('name') or ''} {deal.get('id') or ''}", deal.get("brand"))
    # The id can carry a flanker the title also has. Prefer the name, then add id words
    # that are real flankers rather than catalog noise.
    named = name_tokens(deal.get("name") or "", deal.get("brand"))
    if named:
        deal_name = named
    product_name = name_tokens(title, product.get("brand") or deal.get("brand"))
    if not deal_name or not product_name:
        return False
    if set(deal_name) != set(product_name):
        return False
    # "Eau Sauvage" keeps eau. A plain Sauvage title does not.
    if ("eau" in deal_name) != ("eau" in product_name):
        return False
    nums = fs._numbers(f"{deal.get('name') or ''} {deal.get('id') or ''}")
    if nums and not all(fs._has_number(title, n) for n in nums):
        return False
    return True


def _bucket(products):
    grouped = {}
    for product in products or []:
        if not isinstance(product, dict) or not _in_stock(product) or _skipped(product):
            continue
        ounce = product_size(product)
        if ounce is None:
            continue
        grouped.setdefault(ounce, []).append(product)
    return grouped


def choose(deal, products):
    """One in-stock row, or None when the bottle is missing or the price disagrees."""
    if isinstance(products, dict):
        ounce = fs.size_oz(deal.get("size") or "")
        products = [] if ounce is None else products.get(ounce, [])
    hits = [product for product in products or [] if same_bottle(deal, product)]
    if not hits:
        return None
    prices = {live_price(product) for product in hits}
    if len(prices) != 1:
        return None
    hits.sort(key=lambda product: str(product.get("hottperfume_product_id") or product.get("product_url") or ""))
    return hits[0]


def _offer(product, checked, size):
    """Live selling price only. compare_at_price is not copied.

    A row refreshed on its own keeps that timestamp. The catalog file time is
    the fallback for rows the last full crawl checked together.
    """
    stamp = checked
    own = product.get("checked") if isinstance(product, dict) else None
    if isinstance(own, str) and own.strip():
        stamp = own
    return {
        "retailer": RETAILER,
        "price": live_price(product),
        "url": plain_link(product),
        "checked": stamp,
        "size": size,
        "in_stock": True,
    }


def _usable_products(products, feed_checked):
    """Rows whose own check, or the catalog file check, is still inside three days."""
    usable = []
    for product in products or []:
        if not isinstance(product, dict):
            continue
        own = product.get("checked")
        stamp = own if isinstance(own, str) and own.strip() else feed_checked
        if is_fresh(stamp):
            usable.append(product)
    return usable


def _other_prices(deal):
    prices = []
    if deal.get("retailer") != RETAILER:
        amount = _money(deal.get("price"))
        if amount is not None:
            prices.append(amount)
    for comp in deal.get("comps") or []:
        if not isinstance(comp, dict) or comp.get("retailer") == RETAILER:
            continue
        amount = _money(comp.get("price"))
        if amount is not None:
            prices.append(amount)
    also = deal.get("also")
    if isinstance(also, dict) and also.get("retailer") != RETAILER:
        amount = _money(also.get("price"))
        if amount is not None:
            prices.append(amount)
    return prices


def _newer_checked(current, prior):
    """Keep a newer stamp already stored on the deal. A rebuild must not roll it backward."""
    best = current if isinstance(current, str) else ""
    best_dt = checked_dt(best)
    for raw in prior or []:
        if not isinstance(raw, str) or not raw:
            continue
        dt = checked_dt(raw)
        if dt and (best_dt is None or dt > best_dt):
            best, best_dt = raw, dt
    return best or current


def _hott_checked(deal):
    times = []
    if isinstance(deal, dict) and deal.get("retailer") == RETAILER:
        times.append(deal.get("checked"))
    for comp in (deal.get("comps") if isinstance(deal, dict) else None) or []:
        if isinstance(comp, dict) and comp.get("retailer") == RETAILER:
            times.append(comp.get("checked"))
    return times


def _strip(deal):
    original = [c for c in (deal.get("comps") or []) if isinstance(c, dict)]
    comps = [c for c in original if c.get("retailer") != RETAILER]
    if len(comps) != len(original):
        deal["comps"] = comps
    return comps


def _restore(deal):
    """Put the button back on another store when this catalog no longer has the bottle."""
    if deal.get("retailer") != RETAILER:
        return
    others = []
    for comp in deal.get("comps") or []:
        if not isinstance(comp, dict) or comp.get("retailer") == RETAILER:
            continue
        if _money(comp.get("price")) is None or not comp.get("url"):
            continue
        others.append(comp)
    if not others:
        return
    import merchants
    chosen = merchants.prefer(others) or min(others, key=lambda row: (_money(row.get("price")), row.get("retailer") or ""))
    deal["retailer"] = chosen.get("retailer")
    deal["price"] = _money(chosen.get("price"))
    deal["url"] = chosen.get("url")
    if chosen.get("checked"):
        deal["checked"] = chosen.get("checked")
    was = _money(deal.get("was"))
    price = _money(deal.get("price"))
    if was is not None and price is not None and was > price:
        deal["pct_off"] = round((1 - price / was) * 100)


def attach(deals, checked=None):
    """Add a HottPerfume comp where the bottle matches.

    The buy button is unchanged here. merchants.prefer moves it when this
    price is equal to or lower than the other stores. A stale catalog strips
    any HottPerfume row and leaves the other stores. Returns how many bottles
    now list HottPerfume.
    """
    products, feed_checked = load_feed()
    if checked is None:
        checked = feed_checked
    usable = _usable_products(products, feed_checked)
    if not usable:
        for deal in deals or []:
            if isinstance(deal, dict):
                _strip(deal)
                _restore(deal)
        _log("hottperfume: catalog is missing or older than 3 days; prices left off")
        return 0
    grouped = _bucket(usable)
    listed = 0
    used = {}
    picks = []
    for deal in deals or []:
        if not isinstance(deal, dict):
            continue
        prior_checked = _hott_checked(deal)
        comps = _strip(deal)
        product = choose(deal, grouped)
        if product is None:
            _restore(deal)
            continue
        key = plain_link(product) + "|" + str(product_size(product))
        picks.append((deal, product, comps, key, prior_checked))
        used.setdefault(key, []).append(deal_concentration(deal))
    for deal, product, comps, key, prior_checked in picks:
        concs = {item for item in used.get(key, []) if item}
        if len(concs) > 1 and not product_concentration(product):
            _restore(deal)
            continue
        price = live_price(product)
        if not _other_prices(deal) and deal.get("retailer") != RETAILER:
            # No other live price on this row. The published-page fill covers that case.
            _restore(deal)
            continue
        offer = _offer(product, _newer_checked(checked, prior_checked), deal.get("size"))
        if "was" in offer or "compare_at_price" in offer:
            raise RuntimeError("HottPerfume offer must not carry a was price")
        comps.append(offer)
        deal["comps"] = comps
        listed += 1
        _ = price
    if listed:
        _log(f"hottperfume: {listed} matching bottles")
    else:
        _log("hottperfume: no matching bottles")
    return listed


def page_fills(deals, live_slugs):
    """Published pages with no live price row, when this catalog has the bottle.

    A page whose bottle is already on a live deal is left to that deal, so a
    higher HottPerfume price cannot become the only price on a second URL.
    """
    products, checked = load_feed()
    products = _usable_products(products, checked)
    if not products:
        return []
    grouped = _bucket(products)
    taken = set()
    for deal in deals or []:
        if not isinstance(deal, dict):
            continue
        product = choose(deal, grouped)
        if product is not None:
            taken.add(id(product))
    path = os.path.join(ROOT, "data", "published_fragrances.json")
    try:
        doc = json.load(open(path, encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    live = set(live_slugs or [])
    found = []
    for spec in doc.get("pages") or []:
        if not isinstance(spec, dict):
            continue
        slug = spec.get("slug") or ""
        if not slug or slug in live:
            continue
        product = choose(spec, grouped)
        if product is None or id(product) in taken:
            continue
        found.append((spec, _offer(product, checked, spec.get("size"))))
    return found


def match_page(spec, products=None):
    """One catalog row for a published page, or None."""
    if products is None:
        products, checked = load_feed()
    else:
        _, checked = load_feed()
    products = _usable_products(products, checked)
    if not products or not isinstance(spec, dict):
        return None
    product = choose(spec, _bucket(products))
    if product is None:
        return None
    return _offer(product, checked, spec.get("size"))


_CLICKS = None


def click_for(url):
    """Awin deeplink for a plain product link already in the feed. Does not request it."""
    global _CLICKS
    if _CLICKS is None:
        _CLICKS = {}
        products, _checked = load_feed()
        for product in products:
            link = plain_link(product)
            click = click_url(product)
            if link and click:
                _CLICKS[link] = click
    if not isinstance(url, str) or not url or links.is_tracking_url(url):
        return ""
    built = deeplink_for(url)
    stored = _CLICKS.get(url, "")
    if stored and links.affiliate_link_ok(stored):
        return stored
    if built and links.affiliate_link_ok(built):
        return built
    return ""


def _sample_deal(**kwargs):
    base = {
        "id": "sample-bottle",
        "brand": "Yves Saint Laurent",
        "name": "Libre Perfume",
        "size": "3.0 oz.",
        "type": "Eau de Parfum",
        "gender": "women",
        "price": 100.0,
        "was": 160.0,
        "retailer": "FragranceShop",
        "url": "https://www.fragranceshop.com/product/libre/",
    }
    base.update(kwargs)
    return base


def _sample_product(**kwargs):
    base = {
        "title": "YSL Libre - 3 oz Eau de parfum",
        "brand": "YSL - Yves Saint Laurent",
        "size": "3 oz",
        "price": 94.99,
        "compare_at_price": 185,
        "available": True,
        "condition": "new",
        "product_url": "https://hottperfume.com/ysl-libre/",
    }
    base.update(kwargs)
    base["awin_deeplink"] = deeplink_for(base["product_url"])
    return base


if __name__ == "__main__":
    libre = _sample_deal()
    plain = _sample_product()
    if not same_bottle(libre, plain):
        raise SystemExit("libre eau de parfum should match")
    offer = _offer(plain, "2026-12-10T18:28:00Z", "3.0 oz.")
    if "was" in offer or offer["price"] != 94.99:
        raise SystemExit("offer must be the selling price without a was")
    edt = _sample_product(title="Lancome La Vie Est Belle - 3.4 oz Eau de toilette", brand="Lancôme", size="3.4 oz", product_url="https://hottperfume.com/la-vie-est-belle-edt/")
    lveb = _sample_deal(brand="Lancôme", name="La Vie Est Belle Perfume", id="fs-lancome-la-vie-est-belle-edp-3-4", type="Eau de Parfum", gender="women", size="3.4 oz.")
    if same_bottle(lveb, edt):
        raise SystemExit("la vie est belle eau de toilette must not match eau de parfum")
    crystal = _sample_product(title="Versace Bright Crystal Absolu", brand="Versace", size="3.0 oz", product_url="https://hottperfume.com/bright-crystal/")
    crystal_deal = _sample_deal(brand="Versace", name="Bright Crystal Absolu Perfume", id="bright-crystal-absolu", type="Eau de Parfum", gender="women", size="3.0 oz.")
    if same_bottle(crystal_deal, crystal):
        raise SystemExit("bright crystal is excluded")
    opened = _sample_product(title="YSL Libre Open Box", condition="open box")
    if same_bottle(libre, opened):
        raise SystemExit("open box is excluded")
    donna = _sample_deal(brand="Valentino", name="Donna Born In Roma Perfume", id="valentino-donna-born-in-roma", type="Eau de Parfum", gender="women", size="1.7 oz.")
    donna_row = _sample_product(title="Valentino Born In Roma Donna Eau de parfum", brand="Valentino", size="1.7 oz", price=89.99, product_url="https://hottperfume.com/donna/")
    if not same_bottle(donna, donna_row):
        raise SystemExit("reordered donna born in roma should match")
    elixir = _sample_deal(brand="Dior", name="Sauvage Elixir Cologne", id="fs-dior-sauvage-elixir-edp-2", type="Eau de Parfum", gender="men", size="2.0 oz.")
    elixir_row = _sample_product(title="Dior Sauvage Elixir", brand="DIOR", size="2.0 oz", price=129.99, product_url="https://hottperfume.com/sauvage-elixir/")
    if not same_bottle(elixir, elixir_row):
        raise SystemExit("sauvage elixir should match when the title omits concentration")
    edp = _sample_deal(brand="Dior", name="Sauvage Eau de Parfum", id="fs-dior-sauvage-edp-3-4", type="Eau de Parfum", gender="men", size="3.4 oz.")
    if same_bottle(edp, elixir_row):
        raise SystemExit("sauvage elixir must not match sauvage eau de parfum")
    male = _sample_deal(brand="Jean Paul Gaultier", name="Le Male Elixir Cologne", id="fs-jpg-le-male-elixir-parfum-4-2", type="Parfum", gender="men", size="4.2 oz.")
    male_row = _sample_product(title="Le Male Elixir - Parfum", brand="Jean Paul Gaultier", size="4.2 oz", price=109.99, product_url="https://hottperfume.com/le-male-elixir/")
    if not same_bottle(male, male_row):
        raise SystemExit("le male elixir should match")
    ultra = _sample_deal(brand="Jean Paul Gaultier", name="Ultra Male Cologne", id="fs-jpg-ultra-male-edt-4-2", type="Eau de Toilette", gender="men", size="4.2 oz.")
    ultra_row = _sample_product(title="Jean Paul Gaultier Ultra Male", brand="Jean Paul Gaultier", size="4.2 oz", price=84.99, product_url="https://hottperfume.com/ultra-male/")
    if not same_bottle(ultra, ultra_row):
        raise SystemExit("ultra male should match when the title omits concentration")
    eau = _sample_deal(brand="Dior", name="Eau Sauvage Cologne", id="fs-dior-eau-sauvage-edt-3-4", type="Eau de Toilette", gender="men", size="3.4 oz.")
    sauvage_edt = _sample_product(title="Dior Sauvage Eau de toilette", brand="DIOR", size="3.4 oz", product_url="https://hottperfume.com/sauvage-edt/")
    if same_bottle(eau, sauvage_edt):
        raise SystemExit("sauvage is not eau sauvage")
    if not is_fresh("2026-12-10T18:28:00Z", datetime.datetime(2026, 12, 12, 18, 0, tzinfo=datetime.timezone.utc)):
        raise SystemExit("a two-day-old catalog should still be fresh")
    if is_fresh("2026-12-10T18:28:00Z", datetime.datetime(2026, 12, 14, 18, 0, tzinfo=datetime.timezone.utc)):
        raise SystemExit("a catalog older than 3 days should be stale")
    if "awin1.com" not in click_url(plain) or not links.affiliate_link_ok(click_url(plain)):
        raise SystemExit("awin deeplink should pass the string check")
    if _newer_checked("2026-12-10T18:28:00Z", ["2026-12-11T14:36:51Z"]) != "2026-12-11T14:36:51Z":
        raise SystemExit("a newer stored check should not roll back to the catalog stamp")
    if _newer_checked("2026-12-12T18:28:00Z", ["2026-12-11T14:36:51Z"]) != "2026-12-12T18:28:00Z":
        raise SystemExit("a newer catalog stamp should replace the stored check")
    print("hottperfume ok")
