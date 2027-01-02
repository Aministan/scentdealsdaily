#!/usr/bin/env python3
"""Build-time X and Pinterest deal graphics for ScentDealsDaily.

Ports the approved renderer. Product photos are read from the local
site/media/products/<slug>.jpg already in the build. This file never
downloads a product image and never opens an affiliate tracking URL.

Comparison rule:
- Struck-through earlier price only when data/price-history.json has a
  higher earlier price at the same store for the same size, labeled with
  that store and date.
- Otherwise, if another tracked store has a higher live-checked price for
  the same size, show it as "Elsewhere: <Store> $X" with no strikethrough.
- Otherwise show no comparison.
- Never use list, MSRP, compare-at, or the feed's unverified was field.
- The % badge appears only for a same-store earlier price that is at least
  10% off.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import re
import sys
from decimal import Decimal, InvalidOperation, ROUND_DOWN
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo

try:
    from PIL import Image, ImageDraw, ImageFont, ImageOps
except ImportError:
    sys.exit("Pillow is required: python3 -m pip install Pillow")

import price_history
import stock_state

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets" / "social"
NAVY = "#161A4A"
GOLD = "#E7B75F"  # Only use on navy.
CREAM = "#FAF8F5"
RED = "#C0392B"
WHITE = "#FFFFFF"
INK = "#2B1C22"
MUTED = "#6E6469"
BORDER = "#D0C8C2"
STORES = ("FragranceShop", "Perfumania", "FragranceNet", "eCosmetics", "HottPerfume")
RENDERER_VERSION = "social-graphics-v1"
FRESH_HIDE_H = 72
ET = ZoneInfo("America/New_York")
TYPE_TAIL = re.compile(r"\s+(cologne|perfume|fragrance|parfum)$", re.I)

# Horizontal layout follows the locked v2 templates. Footer heights follow the spec.
FORMATS = {
    "x": dict(w=1080, h=1350, m=54, card_bottom=1208, footer=1230,
              header_top=162, brand=36, badge=48, name=56, size=43,
              price=96, comp=44, retail=41, footer_text=41),
    "pin": dict(w=1000, h=1500, m=50, card_bottom=1358, footer=1390,
                header_top=171, brand=34, badge=44, name=56, size=40,
                price=96, comp=44, retail=38, footer_text=38),
}


@lru_cache(maxsize=None)
def _inter_candidates(weight):
    bundled = ASSETS / "fonts"
    return [bundled / "Inter-Variable.ttf", bundled / f"Inter-{weight}.ttf"]


@lru_cache(maxsize=None)
def font(size, bold=False):
    weight = "ExtraBold" if bold == "extra" else ("Bold" if bold else "Regular")
    numeric = {"Regular": 400, "Bold": 700, "ExtraBold": 800}
    for p in _inter_candidates(weight):
        if not p.is_file():
            continue
        try:
            f = ImageFont.truetype(str(p), size)
            family, style = f.getname()
            if "inter" not in (family or "").lower():
                continue
            try:
                variations = f.get_variation_axes()
            except OSError:
                variations = None
            if variations:
                axes = []
                for axis in variations:
                    n = axis["name"]
                    if isinstance(n, bytes):
                        n = n.decode("utf-8", "ignore")
                    if n.lower() in ("weight", "wght"):
                        axes.append(numeric[weight])
                    elif n.lower() in ("optical size", "opsz"):
                        axes.append(max(axis["minimum"], min(axis["maximum"], size)))
                    else:
                        axes.append(axis["default"])
                f.set_variation_by_axes(axes)
            elif style != weight:
                continue
            return f
        except (OSError, ValueError, KeyError, AttributeError, NotImplementedError):
            continue

    name = "LiberationSans-Bold.ttf" if bold else "LiberationSans-Regular.ttf"
    for p in (ASSETS / name, Path("/usr/share/fonts/truetype/liberation") / name):
        try:
            return ImageFont.truetype(str(p), size)
        except OSError:
            continue
    raise ValueError(f"Could not load Inter or fallback font {name}. Restore {ASSETS}.")


def clean(value):
    return " ".join(str(value).split()) if value is not None else ""


def money(value):
    return "$" + f"{value:,.2f}"


def parse_price(value, field):
    try:
        d = Decimal(clean(value).removeprefix("$"))
        if not d.is_finite() or d <= 0 or d >= Decimal("100000"):
            raise ValueError
        if d != d.quantize(Decimal("0.01")):
            raise ValueError
    except (InvalidOperation, ValueError) as e:
        raise ValueError(f"--{field} must be a positive price below $100,000 with at most two decimals.") from e
    return d.quantize(Decimal("0.01"))


def money_amount(value):
    if isinstance(value, bool) or not isinstance(value, (int, float, str, Decimal)):
        return None
    try:
        amount = round(float(value), 2)
    except (TypeError, ValueError):
        return None
    if amount <= 0:
        return None
    return amount


def norm(s):
    return " ".join(re.sub(r"[^a-z0-9]+", " ", s.casefold()).split())


def mentions(label, store):
    return f" {norm(store)} " in f" {norm(label)} "


def checked_date(value):
    value = clean(value)
    try:
        dt = None
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            dt = datetime.datetime.strptime(value, "%Y-%m-%d")
        elif re.match(r"^\d{4}-\d{2}-\d{2}T", value):
            dt = datetime.datetime.fromisoformat(value.replace("Z", "+00:00"))
            if dt.tzinfo:
                dt = dt.astimezone(ET)
        else:
            for fmt in ("%b %d, %Y", "%B %d, %Y"):
                try:
                    dt = datetime.datetime.strptime(value, fmt)
                    break
                except ValueError:
                    pass
        if dt:
            return f"{dt.strftime('%b')} {dt.day}, {dt.year}"
    except ValueError:
        pass
    raise ValueError('--checked must be a date such as "Dec 31, 2026" or 2026-12-31.')


def validate(a):
    for field in ("title", "size", "store", "checked", "slug", "out"):
        value = getattr(a, field)
        if not clean(value):
            raise ValueError(f"--{field} is required.")
        if field != "out":
            setattr(a, field, clean(value))
    if a.format not in FORMATS:
        raise ValueError("--format must be x or pin.")
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", a.slug):
        raise ValueError("--slug must contain lowercase letters, numbers and single hyphens, without an extension.")
    if Path(a.out).suffix.lower() != ".png":
        raise ValueError("--out must end in .png.")

    a.price = parse_price(a.price, "price")
    a.checked = checked_date(a.checked)
    a.brand = clean(a.brand)

    active = []
    for kind in ("compare", "was"):
        p = getattr(a, kind + "_price")
        label = getattr(a, kind + "_label")
        if p is None and label is None:
            continue
        if p is None:
            raise ValueError(f"--{kind}-label requires --{kind}-price.")
        label = clean(label).rstrip(":").strip()
        if not label:
            raise ValueError(f"--{kind}-price requires a non-empty --{kind}-label.")
        if re.search(r"\b(msrp|list|retail price|original price|suggested|rrp)\b|m\.s\.r\.p", label, re.I):
            raise ValueError(f"--{kind}-label cannot describe a list, MSRP or original retail price.")
        if not re.search(r"[^\W\d_]", label):
            raise ValueError(f"--{kind}-label must name a store.")
        setattr(a, kind + "_price", parse_price(p, kind + "-price"))
        setattr(a, kind + "_label", label)
        active.append(kind)

    if len(active) > 1:
        raise ValueError("Use either --compare-price or --was-price, not both.")
    if a.compare_price is not None:
        if mentions(a.compare_label, a.store):
            raise ValueError("--compare-label must name a different store from --store.")
        if norm(a.compare_label) in {"today", "was", "now", "current", "other", "elsewhere", "online"}:
            raise ValueError("--compare-label must name another store.")
    if a.was_price is not None:
        if not mentions(a.was_label, a.store):
            raise ValueError(f"--was-label must name the same store ({a.store}) and the earlier date.")
        remainder = re.sub(re.escape(a.store), "", a.was_label, flags=re.I)
        if not re.search(r"\b(\d{1,4}|jan\w*|feb\w*|mar\w*|apr\w*|may|jun\w*|jul\w*|aug\w*|sep\w*|oct\w*|nov\w*|dec\w*)\b",
                         remainder, re.I):
            raise ValueError('--was-label must include the earlier date, for example "FragranceShop, Dec 12".')
        if a.was_price <= a.price:
            raise ValueError("--was-price must be higher than the current --price.")
    return a


def flatten(im):
    im = ImageOps.exif_transpose(im)
    if im.mode in ("RGBA", "LA", "P") or "transparency" in im.info:
        rgba = im.convert("RGBA")
        bg = Image.new("RGBA", rgba.size, WHITE)
        bg.alpha_composite(rgba)
        return bg.convert("RGB")
    return im.convert("RGB")


def trim_borders(im):
    """Remove plain white or black rows and columns from the outer edges."""
    im = flatten(im)
    w, h = im.size

    def plain(line):
        ex = line.getextrema()
        return all(lo >= 240 for lo, _ in ex) or all(hi <= 30 for _, hi in ex)

    box = [0, 0, w, h]
    while True:
        before = box.copy()
        l, t, r, b = box
        while t < b and plain(im.crop((l, t, r, t + 1))):
            t += 1
        if t == b:
            return im
        while b > t and plain(im.crop((l, b - 1, r, b))):
            b -= 1
        while l < r and plain(im.crop((l, t, l + 1, b))):
            l += 1
        while r > l and plain(im.crop((r - 1, t, r, b))):
            r -= 1
        box = [l, t, r, b]
        if box == before:
            break
    return im.crop(tuple(box))


def split_brand(title, explicit=""):
    if explicit:
        brand = explicit
    else:
        try:
            brands = json.loads((ASSETS / "brands.json").read_text(encoding="utf-8"))
        except FileNotFoundError:
            brands = []
        brand = ""
        for b in sorted(brands, key=len, reverse=True):
            if title.casefold() == b.casefold() or title.casefold().startswith(b.casefold() + " "):
                brand = b
                break
        if not brand:
            brand = title.split()[0]
    if title.casefold().startswith(brand.casefold() + " "):
        name = title[len(brand):].strip()
    else:
        name = title
    return brand, name


def width(text, f, tracking=0):
    if not tracking:
        return f.getlength(text)
    return sum(f.getlength(ch) for ch in text) + tracking * max(0, len(text) - 1)


def shorten(text, f, max_width):
    if width(text, f) <= max_width:
        return text
    s = text
    while s and width(s + "…", f) > max_width:
        s = s[:-1]
    return s + "…"


def wrap(text, f, max_width):
    lines, current = [], ""
    for word in text.split():
        trial = f"{current} {word}".strip()
        if width(trial, f) <= max_width:
            current = trial
            continue
        if current:
            lines.append(current)
            current = ""
        if width(word, f) <= max_width:
            current = word
        else:
            for ch in word:
                if current and width(current + ch, f) > max_width:
                    lines.append(current)
                    current = ch
                else:
                    current += ch
    if current:
        lines.append(current)
    return lines


def title_lines(name, f, max_width):
    lines = wrap(name, f, max_width)
    if len(lines) <= 1:
        return lines
    words = name.split()
    if len(lines) == 2:
        best = None
        for i in range(1, len(words)):
            pair = [" ".join(words[:i]), " ".join(words[i:])]
            ws = [width(x, f) for x in pair]
            if max(ws) <= max_width:
                score = abs(ws[0] - ws[1])
                if best is None or score < best[0]:
                    best = (score, pair)
        return best[1] if best else lines
    while words:
        words.pop()
        candidate = " ".join(words).rstrip(" ,-–&") + "…"
        shortened = wrap(candidate, f, max_width)
        if len(shortened) <= 2 and all(width(x, f) <= max_width for x in shortened):
            return shortened
    return [lines[0], shorten(lines[1], f, max_width)]


class Canvas:
    def __init__(self, cfg):
        self.cfg = cfg
        self.im = Image.new("RGB", (cfg["w"], cfg["h"]), CREAM)
        self.d = ImageDraw.Draw(self.im)
        self.boxes = []

    def rounded(self, box, radius, fill, outline=None, stroke=0):
        x0, y0, x1, y1 = map(int, box)
        size = (x1 - x0 + 1, y1 - y0 + 1)
        s = 3
        layers = [(0, outline, radius), (stroke, fill, max(1, radius - stroke))] if outline else [(0, fill, radius)]
        for inset, color, rad in layers:
            mask = Image.new("L", (size[0] * s, size[1] * s), 0)
            ImageDraw.Draw(mask).rounded_rectangle(
                (inset * s, inset * s, (size[0] - inset) * s - 1, (size[1] - inset) * s - 1),
                radius=rad * s, fill=255)
            self.im.paste(color, (x0, y0), mask.resize(size, Image.Resampling.LANCZOS))

    def text(self, x, baseline, text, f, fill, tracking=0, tag="text"):
        if not text.strip():
            return x + f.getlength(text)
        start = x
        if tracking:
            bounds = []
            for ch in text:
                if ch != " ":
                    bounds.append(self.d.textbbox((x, baseline), ch, font=f, anchor="ls"))
                    self.d.text((x, baseline), ch, font=f, fill=fill, anchor="ls")
                x += f.getlength(ch) + tracking
            x -= tracking
            box = (min(b[0] for b in bounds), min(b[1] for b in bounds),
                   max(b[2] for b in bounds), max(b[3] for b in bounds))
        else:
            box = self.d.textbbox((x, baseline), text.rstrip(), font=f, anchor="ls")
            self.d.text((x, baseline), text, font=f, fill=fill, anchor="ls")
            x += f.getlength(text)
        self.boxes.append((tag, text, box))
        return x

    def check(self, product_area):
        c = self.cfg
        for i, (tag, text, b) in enumerate(self.boxes):
            if tag == "footer":
                limits = (c["m"], c["footer"], c["w"] - c["m"], c["h"])
            else:
                limits = (c["m"], c["m"], c["w"] - c["m"], c["card_bottom"])
            if b[0] < limits[0] or b[1] < limits[1] or b[2] > limits[2] or b[3] > limits[3]:
                raise ValueError(f"Text outside its area: {text!r} {b}")
            p = product_area
            if min(b[2], p[2]) > max(b[0], p[0]) and min(b[3], p[3]) > max(b[1], p[1]):
                raise ValueError(f"Text overlaps the product area: {text!r}")
            for tag2, text2, b2 in self.boxes[i + 1:]:
                if tag == tag2 == "footer":
                    continue
                if min(b[2], b2[2]) > max(b[0], b2[0]) and min(b[3], b2[3]) > max(b[1], b2[1]):
                    raise ValueError(f"Overlapping text: {text!r} and {text2!r}")


def cap(f):
    return -f.getbbox("H", anchor="ls")[1]


def load_product_image(path):
    path = Path(path)
    if not path.is_file() or path.stat().st_size <= 0:
        raise ValueError(f"Product image is missing: {path}")
    with Image.open(path) as im:
        return ImageOps.exif_transpose(im).copy()


def render(a, product=None):
    a = validate(a)
    c = FORMATS[a.format]
    cv = Canvas(c)
    w, h, m = c["w"], c["h"], c["m"]
    left = m + 25
    right = w - m - 25
    avail = right - left

    # Discount badges describe only a real earlier price at the same store.
    reference = a.was_price
    pct = 0
    if reference is not None and reference > a.price:
        pct = int(((reference - a.price) / reference * 100).to_integral_value(rounding=ROUND_DOWN))

    brand, name = split_brand(a.title, a.brand)
    fn = font(c["name"], True)
    fs = font(c["size"])
    fp = font(c["price"], "extra")
    fc = font(c["comp"])
    fr = font(c["retail"])

    names = title_lines(name, fn, avail)
    if width(a.size, fs) > avail:
        raise ValueError("--size is too long to fit at the required font size.")

    price_text = money(a.price)
    price_w = width(price_text, fp)

    fl = font(34 if a.format == "x" else 32)
    options = []
    if a.compare_price is not None:
        comparison = (a.compare_label + " " + money(a.compare_price), False)
        options = [
            [[("Elsewhere:", False)], [comparison]],
            [[("Elsewhere: ", False), comparison]],
        ]
    elif a.was_price is not None:
        first = [("was ", False), (money(a.was_price), True)]
        options = [
            [first + [(" · " + a.was_label, False)]],
            [first, [(a.was_label, False)]],
        ]

    def segment_font(text):
        if a.compare_price is not None and text in ("Elsewhere:", "Elsewhere: "):
            return fl
        return fc

    def segments_width(line):
        return sum(segment_font(text).getlength(text) for text, _ in line)

    side = None
    price_gap = 32
    for opt in options:
        if all(segments_width(line) <= avail - price_w - price_gap for line in opt):
            side = opt
            break

    below = []
    if options and side is None:
        full_width_options = [options[1], options[0]] if a.compare_price is not None else options
        fit = next((opt for opt in full_width_options if all(segments_width(line) <= avail for line in opt)), None)
        if fit:
            below = fit
        elif a.compare_price is not None:
            label_lines = wrap(a.compare_label + " " + money(a.compare_price), fc, avail)
            below = [[("Elsewhere:", False)]] + [[(line, False)] for line in label_lines]
        else:
            below = [options[1][0]] + [[(line, False)] for line in wrap(a.was_label, fc, avail)]
        if len(below) > 3:
            raise ValueError("Comparison label is too long to fit at the required font size.")

    retail = f"at {a.store} · Checked {a.checked}"
    if width(retail, fr) <= avail:
        retailers = [retail]
    else:
        retailers = wrap(f"at {a.store}", fr, avail) + [f"Checked {a.checked}"]
    if len(retailers) > 3 or any(width(x, fr) > avail for x in retailers):
        raise ValueError("Store name is too long to fit at the required font size.")

    def draw_segments(x, baseline, segments):
        for text, strike in segments:
            end = cv.text(x, baseline, text, segment_font(text), MUTED, tag="comparison")
            if strike:
                y = round(baseline - cap(fc) * 0.48)
                cv.d.line((round(x), y, round(end), y), fill=MUTED, width=3)
            x = end

    blocks = []

    def add(height, gap, drawer):
        blocks.append((height, gap, drawer))

    for i, line in enumerate(names):
        height = c["name"] + 12 if i < len(names) - 1 else cap(fn) + 13
        add(height, 0, lambda y, line=line: cv.text(left, y + cap(fn), line, fn, INK, tag="name"))

    add(cap(fs) + 10, 12, lambda y: cv.text(left, y + cap(fs), a.size, fs, MUTED, tag="size"))

    price_h = cap(fp) + 4
    side_step = c["comp"] + 8
    row_h = price_h
    if side and len(side) == 2:
        row_h = max(price_h, side_step + cap(fc) + 10)

    def draw_price(y):
        baseline = y + (row_h + cap(fp)) / 2
        cv.text(left, baseline, price_text, fp, NAVY, tag="price")
        if side:
            x = left + price_w + price_gap
            total = (len(side) - 1) * side_step + cap(fc)
            cy = y + (row_h - total) / 2
            for i, line in enumerate(side):
                draw_segments(x, cy + cap(fc) + i * side_step, line)

    add(row_h, 28, draw_price)

    for i, line in enumerate(below):
        add(cap(fc) + 11, 22 if i == 0 else 8,
            lambda y, line=line: draw_segments(left, y + cap(fc), line))

    for i, line in enumerate(retailers):
        add(cap(fr) + 10, 38 if i == 0 else 8,
            lambda y, line=line: cv.text(left, y + cap(fr), line, fr, MUTED, tag="retailer"))

    content_h = sum(b[0] + b[1] for b in blocks)
    card_bottom = c["card_bottom"]
    text_top_gap = 42
    product_top = c["header_top"]
    product_bottom = int(card_bottom - 32 - content_h - text_top_gap)
    if product_bottom - product_top < 300:
        raise ValueError("Too much text to fit. Shorten the store name or comparison label.")

    cv.rounded((m, m, w - m - 1, card_bottom), 28, WHITE)

    if product is None:
        image_path = getattr(a, "image", None)
        if not image_path:
            raise ValueError("A local product image is required. This renderer does not fetch photos.")
        product = load_product_image(image_path)
    product = trim_borders(product)
    area = (left, product_top, right, product_bottom)
    cv.rounded(area, 12, WHITE, outline=BORDER, stroke=2)
    pad = 22
    fit_w = right - left - 2 * pad
    fit_h = product_bottom - product_top - 2 * pad
    scale = min(fit_w / product.width, fit_h / product.height)
    size = (max(1, round(product.width * scale)), max(1, round(product.height * scale)))
    product = product.resize(size, Image.Resampling.LANCZOS)
    px = left + (right - left - size[0]) // 2
    py = product_top + (product_bottom - product_top - size[1]) // 2
    cv.im.paste(product, (px, py))

    header_cy = (m + product_top) / 2
    brand_x = left
    if a.was_price is not None and pct >= 10:  # tiny savings badges look weak; hide under 10%
        fb = font(c["badge"], True)
        badge = f"-{pct}%"
        bw = round(width(badge, fb) + 52)
        bh = round(c["badge"] + (32 if a.format == "x" else 40))
        by0 = m
        cv.rounded((m, by0, m + bw, by0 + bh), 12, RED)
        header_cy = by0 + bh / 2
        cv.text(m + (bw - width(badge, fb)) / 2, header_cy + cap(fb) / 2,
                badge, fb, WHITE, tag="badge")
        brand_x = m + bw + 16

    fbr = font(c["brand"], True)
    brand_text = brand.upper()
    tracking = 2.0
    if width(brand_text, fbr, tracking) > right - brand_x:
        tracking = 1.0
    if width(brand_text, fbr, tracking) > right - brand_x:
        raise ValueError("Brand name is too long to fit.")
    cv.text(brand_x, header_cy + cap(fbr) / 2, brand_text, fbr, MUTED, tracking=tracking, tag="brand")

    y = product_bottom + text_top_gap
    for height, gap, drawer in blocks:
        y += gap
        drawer(y)
        y += height

    cv.d.rectangle((0, c["footer"], w - 1, h - 1), fill=NAVY)
    ff = font(c["footer_text"], True)
    baseline = c["footer"] + (h - c["footer"]) / 2 + cap(ff) / 2
    x = m
    for text, color in (("Scent", WHITE), ("Deals", GOLD), ("Daily.com", WHITE),
                        ("   ·   #ad", WHITE)):
        x = cv.text(x, baseline, text, ff, color, tag="footer")

    cv.check(area)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    cv.im.save(out, format="PNG", optimize=True)
    return cv.im


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--format", required=True, choices=("x", "pin"))
    p.add_argument("--slug", required=True, help="Product image slug on scentdealsdaily.com")
    p.add_argument("--title", required=True, help='"Brand Bottle", for example "Versace Eros Flame"')
    p.add_argument("--brand", default="", help="Optional explicit brand; otherwise detected from --title")
    p.add_argument("--size", required=True)
    p.add_argument("--price", required=True)
    p.add_argument("--store", required=True)
    p.add_argument("--compare-price")
    p.add_argument("--compare-label", help="Another store, for example Perfumania")
    p.add_argument("--was-price", help="Earlier price at the same store from price history")
    p.add_argument("--was-label", help='Same store and earlier date, for example "FragranceShop, Dec 12"')
    p.add_argument("--checked", required=True)
    p.add_argument("--image", help="Local product photo. Defaults to site/media/products/<slug>.jpg")
    p.add_argument("--out", required=True)
    return p


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")


def frag_slug(d):
    """Same path build.py writes for a bottle page."""
    base = slugify(f"{d.get('brand') or ''} {d.get('name') or ''}")
    if d.get("url_size"):
        return slugify(f"{d.get('brand') or ''} {d.get('name') or ''} {d.get('size') or ''}")
    return base


def display_size(size):
    return re.sub(r"\s+", " ", size or "").strip().rstrip(".")


def size_key(size):
    return display_size(size).casefold()


def display_name(deal):
    name = clean(deal.get("name") or "")
    stripped = TYPE_TAIL.sub("", name).strip()
    return stripped or name


def graphic_title(deal):
    brand = clean(deal.get("brand") or "")
    name = display_name(deal)
    if name.casefold().startswith(brand.casefold() + " ") or name.casefold() == brand.casefold():
        return name
    return f"{brand} {name}".strip()


def parse_checked(raw):
    return stock_state.parse_checked(raw)


def price_is_current(raw, now):
    dt = parse_checked(raw)
    if dt is None:
        return False
    return (now - dt).total_seconds() / 3600.0 <= FRESH_HIDE_H


def check_day(raw):
    dt = parse_checked(raw)
    if dt is None:
        day = str(raw or "")[:10]
        try:
            datetime.date.fromisoformat(day)
            return day
        except ValueError:
            return None
    return dt.astimezone(ET).date().isoformat()


def history_day_label(day, latest=None):
    try:
        stamp = datetime.date.fromisoformat(day)
    except (TypeError, ValueError):
        return ""
    if latest:
        try:
            if stamp.year != datetime.date.fromisoformat(latest).year:
                return f"{stamp:%b} {stamp.day}, {stamp.year}"
        except ValueError:
            pass
    return f"{stamp:%b} {stamp.day}"


def history_keys(deal):
    keys = []
    for key in (deal.get("sku"), deal.get("id")):
        if isinstance(key, str) and key.strip() and key.strip() not in keys:
            keys.append(key.strip())
    return keys


def same_size(deal_size, other_size):
    if not other_size:
        return True
    return size_key(deal_size) == size_key(other_size)


def live_offer(node, fallback_checked, now, deal_size):
    if not isinstance(node, dict):
        return None
    store = node.get("retailer") or ""
    if store not in STORES:
        return None
    if node.get("in_stock") is False:
        return None
    price = money_amount(node.get("price"))
    if price is None:
        return None
    checked = node.get("checked") or fallback_checked
    if not price_is_current(checked, now):
        return None
    if not same_size(deal_size, node.get("size")):
        return None
    return {"retailer": store, "price": price, "checked": checked, "size": node.get("size") or deal_size}


def featured_offer(deal, now):
    """The bottle's current verified buy-button offer, or None."""
    if not isinstance(deal, dict) or deal.get("in_stock") is False:
        return None
    if deal.get("retailer") not in STORES:
        return None
    if not deal.get("brand") or not deal.get("name") or not deal.get("url"):
        return None
    price = money_amount(deal.get("price"))
    if price is None:
        return None
    if not price_is_current(deal.get("checked"), now):
        return None
    return {
        "retailer": deal["retailer"],
        "price": price,
        "checked": deal.get("checked"),
        "size": deal.get("size") or "",
    }


def earlier_same_store(deal, offer, history):
    """Most recent higher earlier price at this store for this size/SKU."""
    store = offer["retailer"]
    current = offer["price"]
    check = check_day(offer.get("checked"))
    keys = set(history_keys(deal))
    if not keys or store not in STORES:
        return None
    best = None
    for row in history or []:
        if not isinstance(row, dict):
            continue
        if row.get("sku") not in keys or row.get("merchant") != store:
            continue
        day = str(row.get("date") or "")[:10]
        try:
            datetime.date.fromisoformat(day)
        except ValueError:
            continue
        if check and day >= check:
            continue
        price = money_amount(row.get("price"))
        if price is None or price <= current + 1e-9:
            continue
        if best is None or day > best["date"] or (day == best["date"] and price > best["price"]):
            best = {"store": store, "price": price, "date": day}
    return best


def other_live_higher(deal, offer, now):
    """Highest live-checked same-size price at another tracked store, if higher."""
    found = []
    deal_size = deal.get("size") or offer.get("size") or ""
    fallback = deal.get("checked")
    for comp in deal.get("comps") or []:
        row = live_offer(comp, fallback, now, deal_size)
        if row and row["retailer"] != offer["retailer"] and row["price"] > offer["price"] + 1e-9:
            found.append(row)
    also = deal.get("also")
    also_rows = also if isinstance(also, list) else [also]
    for item in also_rows:
        row = live_offer(item, fallback, now, deal_size)
        if row and row["retailer"] != offer["retailer"] and row["price"] > offer["price"] + 1e-9:
            found.append(row)
    if not found:
        return None
    found.sort(key=lambda row: (-row["price"], row["retailer"]))
    top = found[0]
    return {"store": top["retailer"], "price": top["price"], "checked": top.get("checked")}


def choose_comparison(deal, offer, history, now):
    """Pick at most one comparison. List/MSRP/was fields are ignored."""
    earlier = earlier_same_store(deal, offer, history)
    if earlier:
        pct = int(((Decimal(str(earlier["price"])) - Decimal(str(offer["price"])))
                   / Decimal(str(earlier["price"])) * 100).to_integral_value(rounding=ROUND_DOWN))
        label = f"{earlier['store']}, {history_day_label(earlier['date'], check_day(offer.get('checked')))}"
        return {
            "kind": "was",
            "store": earlier["store"],
            "price": earlier["price"],
            "date": earlier["date"],
            "label": label,
            "pct": pct,
            "badge": pct >= 10,
        }
    other = other_live_higher(deal, offer, now)
    if other:
        return {
            "kind": "elsewhere",
            "store": other["store"],
            "price": other["price"],
            "label": other["store"],
            "badge": False,
        }
    return None


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def asset_fingerprint():
    parts = [RENDERER_VERSION]
    for rel in (
        "fonts/Inter-Variable.ttf",
        "LiberationSans-Bold.ttf",
        "LiberationSans-Regular.ttf",
        "brands.json",
    ):
        path = ASSETS / rel
        parts.append(rel + ":" + (sha256_file(path) if path.is_file() else "missing"))
    return hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()


def input_hash(payload):
    blob = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def render_args(fmt, slug, title, size, price, store, checked, out, comparison, image):
    ns = argparse.Namespace(
        format=fmt, slug=slug, title=title, brand="", size=size, price=str(price),
        store=store, compare_price=None, compare_label=None, was_price=None,
        was_label=None, checked=checked, out=str(out), image=str(image),
    )
    if comparison and comparison.get("kind") == "was":
        ns.was_price = str(comparison["price"])
        ns.was_label = comparison["label"]
    elif comparison and comparison.get("kind") == "elsewhere":
        ns.compare_price = str(comparison["price"])
        ns.compare_label = comparison["label"]
    return ns


def load_manifest(path):
    try:
        doc = json.load(open(path, encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    graphics = doc.get("graphics") if isinstance(doc, dict) else None
    return graphics if isinstance(graphics, dict) else {}


def generate(deals, photo_dir, out_dir, history=None, feed_updated=None, now=None,
             manifest_path=None, site_url="https://scentdealsdaily.com"):
    """Write X and pin graphics plus data/social_graphics.json."""
    now = now or datetime.datetime.now(datetime.timezone.utc)
    history = history if history is not None else price_history.load()
    photo_dir = Path(photo_dir)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = Path(manifest_path or (ROOT / "data" / "social_graphics.json"))
    previous = load_manifest(manifest_path)
    assets = asset_fingerprint()
    graphics = {}
    keep = set()
    rendered = skipped = reused = 0

    for deal in deals or []:
        blob = f"{deal.get('brand') or ''} {deal.get('name') or ''}".lower()
        if "bright crystal" in blob:
            skipped += 1
            continue
        offer = featured_offer(deal, now)
        if not offer:
            continue
        slug = frag_slug(deal)
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug or ""):
            continue
        photo = photo_dir / f"{slug}.jpg"
        if not photo.is_file() or photo.stat().st_size <= 0:
            print(f"social graphic skip {slug}: no product image")
            skipped += 1
            continue
        comparison = choose_comparison(deal, offer, history, now)
        title = graphic_title(deal)
        size = display_size(deal.get("size") or "")
        checked = offer.get("checked")
        payload = {
            "slug": slug,
            "title": title,
            "size": size,
            "price": offer["price"],
            "store": offer["retailer"],
            "checked": checked,
            "comparison": comparison,
            "photo": sha256_file(photo),
            "assets": assets,
        }
        digest = input_hash(payload)
        x_name = f"{slug}-x.png"
        pin_name = f"{slug}-pin.png"
        x_path = out_dir / x_name
        pin_path = out_dir / pin_name
        prev = previous.get(slug) if isinstance(previous.get(slug), dict) else {}
        reuse = (
            prev.get("hash") == digest
            and prev.get("checked") == checked
            and x_path.is_file() and pin_path.is_file()
            and x_path.stat().st_size > 0 and pin_path.stat().st_size > 0
        )
        if reuse:
            reused += 1
        else:
            try:
                product = load_product_image(photo)
                for fmt, dest in (("x", x_path), ("pin", pin_path)):
                    try:
                        render(render_args(fmt, slug, title, size, offer["price"], offer["retailer"],
                                           checked, dest, comparison, photo), product=product.copy())
                    except ValueError as exc:
                        if "Overlapping text" not in str(exc):
                            raise
                        render(render_args(fmt, slug, title, size, offer["price"], offer["retailer"],
                                           checked, dest, None, photo), product=product.copy())
            except (ValueError, OSError) as exc:
                print(f"social graphic skip {slug}: {exc}")
                skipped += 1
                if not (x_path.is_file() and pin_path.is_file()):
                    for dest in (x_path, pin_path):
                        if dest.is_file():
                            dest.unlink()
                continue
            rendered += 1
            print(f"social graphic {slug}: ${offer['price']:.2f} at {offer['retailer']}")
        keep.add(x_name)
        keep.add(pin_name)
        graphics[slug] = {
            "x": f"/media/social/{x_name}",
            "pin": f"/media/social/{pin_name}",
            "page": f"{site_url.rstrip('/')}/fragrance/{slug}/",
            "price": offer["price"],
            "store": offer["retailer"],
            "checked": checked,
            "comparison": comparison,
            "hash": digest,
        }

    for fn in os.listdir(out_dir):
        if fn.endswith(".png") and fn not in keep:
            os.remove(out_dir / fn)

    payload = {
        "generated": now.astimezone(ET).date().isoformat(),
        "graphics": dict(sorted(graphics.items())),
    }
    blob = json.dumps(payload, indent=2) + "\n"
    for host in ("anrdoezrs", "jdoqocy", "tkqlhce", "dpbolvw", "kqzyfj", "awin1.com", "linksynergy"):
        if host in blob:
            raise SystemExit("social graphics manifest contains an affiliate host")
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(blob, encoding="utf-8")
    print(f"social graphics: {len(graphics)} bottles, {rendered} rendered, {reused} unchanged, {skipped} skipped")
    return payload


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--build":
        deals_doc = json.load(open(ROOT / "data" / "deals.json", encoding="utf-8"))
        generate(
            deals_doc.get("deals") or [],
            ROOT / "site" / "media" / "products",
            ROOT / "site" / "media" / "social",
            feed_updated=deals_doc.get("updated"),
            site_url=os.environ.get("SITE_URL", "https://scentdealsdaily.com"),
        )
        return
    p = parser()
    a = p.parse_args()
    if not a.image:
        a.image = str(ROOT / "site" / "media" / "products" / f"{a.slug}.jpg")
    try:
        im = render(a)
    except (ValueError, OSError) as e:
        p.exit(2, f"error: {e}\n")
    print(f"{a.out} ({im.width}x{im.height})")


if __name__ == "__main__":
    main()
