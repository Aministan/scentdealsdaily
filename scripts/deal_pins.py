#!/usr/bin/env python3
"""1000x1500 Pinterest deal pins for proven-seller bottles.

Prices, stores, and the "lowest we've recorded" line come only from
data/deals.json and data/price-history.json. A bottle with no current
verified price, or no product photo already on disk, is skipped.
This file does not fetch a store page or an affiliate link.
"""
import datetime
import json
import os
import re
import sys

import merchants
import stock_state
import price_history
import pins as giftpins
from PIL import Image, ImageChops, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 1000, 1500
NAVY = (29, 27, 32)
CREAM = (250, 248, 245)
GOLD = (231, 183, 95)
WHITE = (255, 255, 255)
MUTED = (95, 90, 102)
MAX_PINS = 25
# Same hide window as scripts/build.py. A price older than this is not current.
FRESH_HIDE_H = 72
STORES = ("FragranceShop", "Perfumania", "FragranceNet", "eCosmetics", "HottPerfume")
# Brand deal hubs. A match only adds a bottle that already has a current price.
HUBS = (
    ("good-girl", lambda n: "carolina" in n and "good girl" in n and "bad boy" not in n),
    ("la-vie-est-belle", lambda n: ("lancome" in n or "lancôme" in n or "lanc" in n) and "vie est belle" in n),
    ("jazz-club", lambda n: "jazz club" in n),
    ("afternoon-delight", lambda n: "afternoon delight" in n),
    ("most-wanted", lambda n: "most wanted" in n and "wanted by night" not in n),
    ("1-million-lucky", lambda n: "million lucky" in n),
    ("dylan-blue-pour-femme", lambda n: "dylan blue" in n and "pour femme" in n),
    ("le-male", lambda n: "le male" in n or "ultra male" in n),
)
try:
    from zoneinfo import ZoneInfo
    ET = ZoneInfo("America/New_York")
except Exception:
    ET = datetime.timezone(datetime.timedelta(hours=-5))


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")


def frag_slug(d):
    """Same path build.py writes for a bottle page."""
    base = slug(f"{d.get('brand') or ''} {d.get('name') or ''}")
    if d.get("url_size"):
        return slug(f"{d.get('brand') or ''} {d.get('name') or ''} {d.get('size') or ''}")
    return base


def _parse(raw):
    m = re.match(r"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})Z", str(raw or ""))
    if not m:
        return None
    return datetime.datetime.strptime(m.group(1), "%Y-%m-%dT%H:%M:%S").replace(tzinfo=datetime.timezone.utc)


def price_is_current(raw, updated, now):
    dt = _parse(raw) or _parse(updated)
    if dt is None:
        return False
    return (now - dt).total_seconds() / 3600.0 <= FRESH_HIDE_H


def _price(d):
    price = d.get("price") if isinstance(d, dict) else None
    if isinstance(price, bool) or not isinstance(price, (int, float)) or price <= 0:
        return None
    return round(float(price), 2)


def _blocked(d):
    blob = " ".join(str(d.get(k) or "") for k in ("brand", "name", "retailer", "url")).lower()
    if "amazon" in blob:
        return True
    if "heaven" in blob and "scent" in blob:
        return True
    return False


def _orders(row):
    def n(value):
        return value if isinstance(value, int) and not isinstance(value, bool) else 0
    if not isinstance(row, dict):
        return 0
    return n(row.get("orders")) + n(row.get("orders_group_count"))


def _checked_label(raw, updated):
    dt = _parse(raw) or _parse(updated)
    if dt is None:
        return ""
    et = dt.astimezone(ET)
    return f"{et:%b} {et.day}, {et.year}"


def _history_keys(d):
    keys = []
    for key in (d.get("sku"), d.get("id")):
        if isinstance(key, str) and key.strip() and key.strip() not in keys:
            keys.append(key.strip())
    return keys


def detail_for(d, history, updated):
    """'Lowest we've recorded' only when price_history.recorded_low says so."""
    price = _price(d)
    merchant = d.get("retailer") or ""
    is_low = False
    if price is not None and merchant in price_history.MERCHANTS:
        for key in _history_keys(d):
            if price_history.recorded_low(price_history.points_for(history, key, merchant), price):
                is_low = True
                break
    if is_low:
        return "Lowest we've recorded", True
    label = _checked_label(d.get("checked"), updated)
    if not label:
        return "", False
    return f"Price checked {label}", False


def _load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _photo(photo_dir, *names):
    for name in names:
        name = (name or "").strip().strip("/")
        if not name or "/" in name or name.startswith("."):
            continue
        path = os.path.join(photo_dir, name + ".jpg")
        if os.path.isfile(path) and os.path.getsize(path) > 0:
            return path
    return ""


def _eligible(d, updated, now):
    if not isinstance(d, dict) or _blocked(d):
        return False
    if d.get("in_stock") is False:
        return False
    if d.get("retailer") not in STORES:
        return False
    if not d.get("brand") or not d.get("name"):
        return False
    if _price(d) is None:
        return False
    return stock_state.is_fresh(d, updated, now, max_age_h=48)


def select_bottles(deals, winners, config, updated, now, photo_dir):
    """Proven sellers first, then a deal-page or hub lead that still has a price. Cap 25."""
    by_id = {}
    by_slug = {}
    by_sku = {}
    for d in deals:
        if not isinstance(d, dict):
            continue
        if d.get("id"):
            by_id[d["id"]] = d
        if d.get("sku"):
            by_sku.setdefault(d["sku"], d)
        if d.get("brand") and d.get("name"):
            by_slug[frag_slug(d)] = d
    chosen = {}

    def add(d, orders, lead, source):
        if not _eligible(d, updated, now):
            return
        page = frag_slug(d)
        if not re.fullmatch(r"[a-z0-9-]+", page or ""):
            return
        winner_slug = source if isinstance(source, str) else ""
        photo = _photo(photo_dir, page, winner_slug)
        if not photo:
            print(f"deal pin skip {page}: no product photo")
            return
        prev = chosen.get(page)
        if prev:
            prev["orders"] = max(prev["orders"], orders)
            prev["lead"] = prev["lead"] or lead
            return
        chosen[page] = {"deal": d, "slug": page, "orders": orders, "lead": lead, "photo": photo}

    for row in (winners.get("winners") or []) if isinstance(winners, dict) else []:
        if not isinstance(row, dict):
            continue
        orders = _orders(row)
        if orders <= 0:
            continue
        d = None
        if row.get("deal_id") in by_id:
            d = by_id[row["deal_id"]]
        elif row.get("sku") in by_sku:
            d = by_sku[row["sku"]]
        elif row.get("slug") in by_slug:
            d = by_slug[row["slug"]]
        if d is None:
            continue
        add(d, orders, False, row.get("slug") or "")

    for raw in (config.get("roundups") or []) if isinstance(config, dict) else []:
        if not isinstance(raw, dict) or not str(raw.get("slug") or "").endswith("-deal"):
            continue
        lead_id = raw.get("lead_id")
        d = by_id.get(lead_id) if lead_id else None
        if d is None:
            continue
        add(d, 0, True, "")

    for _name, match in HUBS:
        hits = []
        for d in deals:
            if not _eligible(d, updated, now):
                continue
            blob = f"{d.get('brand') or ''} {d.get('name') or ''}".lower()
            if match(blob):
                hits.append(d)
        if not hits:
            continue
        hits.sort(key=lambda d: (-_orders_for(d, winners), _price(d) or 0, d.get("id") or ""))
        add(hits[0], _orders_for(hits[0], winners), True, frag_slug(hits[0]))

    ranked = sorted(chosen.values(), key=lambda r: (-r["orders"], not r["lead"], r["slug"]))
    leads = [r for r in ranked if r["lead"]]
    rest = [r for r in ranked if not r["lead"]]
    # Keep a deal-page lead inside the cap when a one-order bottle would crowd it out.
    picked = []
    seen = set()
    for row in leads + rest:
        if row["slug"] in seen:
            continue
        seen.add(row["slug"])
        picked.append(row)
        if len(picked) >= MAX_PINS:
            break
    return picked


def _orders_for(d, winners):
    best = 0
    keys = {d.get("id"), d.get("sku"), frag_slug(d)}
    for row in (winners.get("winners") or []) if isinstance(winners, dict) else []:
        if not isinstance(row, dict):
            continue
        if row.get("deal_id") in keys or row.get("sku") in keys or row.get("slug") in keys:
            best = max(best, _orders(row))
    return best


def _trim(im):
    """Drop the near-white margin already in the product photo so the bottle fills the pin."""
    im = im.convert("RGBA")
    white = Image.new("RGBA", im.size, (255, 255, 255, 255))
    diff = ImageChops.difference(im, white).convert("L")
    mask = diff.point(lambda p: 255 if p > 14 else 0)
    box = mask.getbbox()
    if not box:
        return im
    pad = 12
    x0, y0, x1, y1 = box
    return im.crop((max(0, x0 - pad), max(0, y0 - pad), min(im.width, x1 + pad), min(im.height, y1 + pad)))


def _fit(path, max_w, max_h):
    im = _trim(Image.open(path))
    scale = min(max_w / im.width, max_h / im.height)
    im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.Resampling.LANCZOS)
    plate = Image.new("RGBA", (max_w, max_h), (255, 255, 255, 0))
    plate.paste(im, ((max_w - im.width) // 2, (max_h - im.height) // 2), im)
    return plate


def render_pin(dest, photo, price, store, detail, site_host="scentdealsdaily.com"):
    """Draw one pin. The headline is the checked price and the store name."""
    headline_price = f"${price:.2f}"
    headline_store = f"at {store}"
    if "$" in detail or re.search(r"\d+\.\d{2}", detail):
        raise SystemExit(f"deal pin detail must not restate a price ({detail})")
    low = detail == "Lowest we've recorded"
    if low and "ever" in detail.lower():
        raise SystemExit("deal pin detail must not say ever")
    if not low and "lowest" in detail.lower():
        raise SystemExit(f"deal pin claims a recorded low that was not verified ({detail})")
    im = Image.new("RGB", (W, H), CREAM)
    draw = ImageDraw.Draw(im)
    draw.rectangle((0, 0, W, 300), fill=NAVY)
    price_font = None
    for size in (104, 92, 80, 68):
        font = giftpins._font(giftpins.SERIF, size, 620)
        if giftpins._width(headline_price, font) <= 860:
            price_font = font
            break
    if price_font is None:
        raise SystemExit(f"deal pin price does not fit: {headline_price}")
    store_font = None
    for size in (42, 36, 30, 26):
        font = giftpins._font(giftpins.SANS, size)
        if giftpins._width(headline_store, font) <= 860:
            store_font = font
            break
    if store_font is None:
        raise SystemExit(f"deal pin store does not fit: {headline_store}")
    giftpins._center(draw, headline_price, 58, price_font, CREAM, W // 2)
    giftpins._center(draw, headline_store, 188, store_font, GOLD, W // 2)
    draw.rectangle((W // 2 - 48, 262, W // 2 + 48, 266), fill=GOLD)
    photo_im = _fit(photo, 840, 880)
    card = Image.new("RGB", (880, 920), WHITE)
    card.paste(photo_im, (30, 30), photo_im)
    im.paste(card, (60, 340))
    if detail:
        detail_font = giftpins._font(giftpins.SANS_REG, 32)
        if giftpins._width(detail, detail_font) > 900:
            detail_font = giftpins._font(giftpins.SANS_REG, 26)
        giftpins._center(draw, detail, 1296, detail_font, NAVY, W // 2)
    host = (site_host or "scentdealsdaily.com").lower().removeprefix("https://").removeprefix("http://").strip("/")
    url_font = giftpins._font(giftpins.SANS, 28)
    giftpins._tracked(draw, host, 1388, url_font, GOLD, W // 2, 2)
    os.makedirs(os.path.dirname(dest) or ".", exist_ok=True)
    im.save(dest, "PNG")
    if Image.open(dest).size != (W, H):
        raise SystemExit(f"deal pin {dest} is not {W}x{H}")
    return {"price": headline_price, "store": headline_store, "detail": detail, "host": host}


def generate(dest, photo_dir, site_url="https://scentdealsdaily.com", now=None):
    """Write pins and index.json. Returns the pin rows."""
    deals_doc = _load(os.path.join(ROOT, "data", "deals.json"))
    winners = _load(os.path.join(ROOT, "data", "winners.json"))
    config = _load(os.path.join(ROOT, "data", "config.json"))
    history = price_history.load()
    updated = deals_doc.get("updated") if isinstance(deals_doc, dict) else ""
    deals = deals_doc.get("deals") if isinstance(deals_doc, dict) else []
    if not isinstance(deals, list):
        raise SystemExit("data/deals.json has no deals list")
    # Same buy-button choice the pages use. This does not write deals.json back.
    merchants.apply_rows(deals)
    now = now or datetime.datetime.now(datetime.timezone.utc)
    picked = select_bottles(deals, winners, config, updated, now, photo_dir)
    os.makedirs(dest, exist_ok=True)
    site = (site_url or "https://scentdealsdaily.com").rstrip("/")
    generated = now.astimezone(ET).date().isoformat()
    rows = []
    keep = set()
    for item in picked:
        d = item["deal"]
        price = _price(d)
        store = d.get("retailer") or ""
        # Re-read the deal. Never the winners.json unit price.
        if price is None or store not in STORES:
            continue
        detail, is_low = detail_for(d, history, updated)
        if not detail:
            print(f"deal pin skip {item['slug']}: no checked date")
            continue
        fn = item["slug"] + ".png"
        drawn = render_pin(os.path.join(dest, fn), item["photo"], price, store, detail, site_host=site.split("://", 1)[-1])
        if drawn["price"] != f"${price:.2f}" or drawn["store"] != f"at {store}":
            raise SystemExit(f"deal pin headline drifted for {item['slug']}")
        if is_low and drawn["detail"] != "Lowest we've recorded":
            raise SystemExit(f"deal pin low line drifted for {item['slug']}")
        if not is_low and "lowest" in drawn["detail"].lower():
            raise SystemExit(f"deal pin invented a low for {item['slug']}")
        page = f"{site}/fragrance/{item['slug']}/"
        rows.append({
            "slug": item["slug"],
            "url": page,
            "price": price,
            "store": store,
            "image": f"/media/pins/deals/{fn}",
            "generated": generated,
        })
        keep.add(fn)
        print(f"deal pin {item['slug']}: {drawn['price']} {drawn['store']} · {drawn['detail']}")
    for fn in os.listdir(dest):
        if fn.endswith(".png") and fn not in keep:
            os.remove(os.path.join(dest, fn))
    rows.sort(key=lambda r: r["slug"])
    payload = {"generated": generated, "pins": rows}
    blob = json.dumps(payload, indent=2)
    for host in ("anrdoezrs", "jdoqocy", "tkqlhce", "dpbolvw", "kqzyfj", "awin1.com", "linksynergy"):
        if host in blob:
            raise SystemExit("deal pin index contains an affiliate host")
    with open(os.path.join(dest, "index.json"), "w", encoding="utf-8") as fh:
        fh.write(blob + "\n")
    print(f"deal pins: {len(rows)} written to {dest}")
    return rows


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "site", "media", "pins", "deals")
    photos = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "site", "media", "products")
    generate(out, photos, site_url=os.environ.get("SITE_URL", "https://scentdealsdaily.com"))
