#!/usr/bin/env python3
"""Render 12-15s v2 shorts into site/media/videos/.

Frame 0 already shows the bottle, the hook, and a slow push-in. Store prices
for the same size slide in, the lowest checked price turns gold with the
dollar gap, and the short ends on scentdealsdaily.com with an on-screen #ad
disclosure. Captions are burned in and show prices as numerals. No affiliate
or tracking URL is drawn or requested.

Prices come from data/deals.json. A store row is used only when that row was
checked within 48 hours, the store is allowed, and the size matches the bottle.
A missing comparison is skipped. Nothing is filled in.

Usage: render_v2_videos.py [--only montblanc] [--out-dir DIR] [--dry-prices]
Env: SDD_TTS_VOICE (default tries en-US-AndrewNeural, then en-US-BrianNeural),
SDD_TTS_RATE (default +5%).
"""
import argparse
import asyncio
import datetime
import json
import math
import os
import random
import re
import struct
import subprocess
import sys
import tempfile
import time
import wave

from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_newformat_videos as base

ROOT = base.ROOT
OUT_DIR = base.OUT_DIR
MANIFEST = base.MANIFEST
W, H = 1080, 1920
FPS = 30
NAVY = (14, 24, 48)
NAVY_ROW = (22, 36, 68)
GOLD = (224, 177, 90)
CREAM = (247, 241, 230)
WHITE = (255, 255, 255)
MUTED = (198, 192, 180)
MIN_SECONDS = 12.0
MAX_SECONDS = 15.0
# Extra guardrails for this format. The shared renderer already drops the
# marketplace stores named in EXCLUDED_STORES.
BLOCKED_BRANDS = ("gucci",)
BLOCKED_NAMES = ("bright crystal",)
FONT_BOLD = os.path.join(base.FONT_DIR, "BarlowCondensed-Bold.ttf")
FONT_XBOLD = os.path.join(base.FONT_DIR, "BarlowCondensed-ExtraBold.ttf")

SPECS = [
    {
        "file": "montblanc-legend-cologne-v2.mp4",
        "format": "v2-gap",
        "sku": "FS90750",
        "deal_id": "fs-montblanc-legend-edt-6-7",
        "image": "site/media/products/montblanc-legend-cologne.jpg",
        "title": "Montblanc Legend",
        "short": "Montblanc Legend",
        "spoken": "Montblanc Legend",
        "size_label": "6.7 oz",
        "knockout": True,
    },
    {
        "file": "versace-eros-flame-cologne-v2.mp4",
        "format": "v2-twoprice",
        "sku": "FS89324",
        "deal_id": "versace-eros-flame-eau-de-parfum-for-men",
        "image": "site/media/products/versace-eros-flame-cologne.jpg",
        "title": "Versace Eros Flame",
        "short": "Eros Flame",
        "spoken": "Eros Flame",
        "size_label": "3.4 oz",
        "knockout": True,
    },
    {
        "file": "giorgio-armani-code-cologne-v2.mp4",
        "format": "v2-question",
        "sku": "FS16013",
        "deal_id": "fs-armani-code-edt-4-2",
        "image": "site/media/products/giorgio-armani-code-cologne.jpg",
        "title": "Armani Code",
        "short": "Armani Code",
        "spoken": "Armani Code",
        "size_label": "4.2 oz",
        "knockout": True,
    },
    {
        "file": "azzaro-the-most-wanted-parfum-cologne-3-4-oz-v2.mp4",
        "format": "v2-gap",
        "sku": "FS1191490",
        "deal_id": "fs-azzaro-most-wanted-parfum-3-4",
        "image": "site/media/products/azzaro-the-most-wanted-parfum-cologne-3-4-oz.jpg",
        "title": "The Most Wanted Parfum",
        "short": "Most Wanted Parfum",
        "spoken": "Most Wanted Parfum",
        "size_label": "3.4 oz",
        "knockout": True,
        "backup": True,
    },
]


def face(path, size):
    return ImageFont.truetype(path, size)


def bold(size):
    return face(FONT_BOLD, size)


def xbold(size):
    return face(FONT_XBOLD, size)


def money(amount):
    return f"${float(amount):.2f}"


def gap_label(amount):
    amount = round(float(amount), 2)
    if abs(amount - round(amount)) < 0.001:
        return f"${int(round(amount))}"
    return money(amount)


def spoken_compact(amount):
    """Conversational price words. 109.99 is 'one oh nine ninety-nine'."""
    amount = round(float(amount), 2)
    dollars = int(amount)
    cents_n = int(round((amount - dollars) * 100))
    if dollars >= 100:
        hundreds, rest = divmod(dollars, 100)
        head = base.spoken_int(hundreds)
        if rest == 0:
            body = f"{head} hundred"
        elif rest < 10:
            body = f"{head} oh {base.spoken_int(rest)}"
        else:
            body = f"{head} {base.spoken_int(rest)}"
    else:
        body = base.spoken_int(dollars)
    if cents_n == 0:
        word = "dollar" if dollars == 1 else "dollars"
        return f"{body} {word}"
    return f"{body} {base.spoken_int(cents_n)}"


def spoken_gap(amount):
    amount = round(float(amount), 2)
    if abs(amount - round(amount)) < 0.001:
        n = int(round(amount))
        word = "dollar" if n == 1 else "dollars"
        return f"{base.spoken_int(n)} {word}"
    return spoken_compact(amount)


def size_ounces(text):
    match = re.search(r"(\d+(?:\.\d+)?)\s*oz", str(text or ""), re.I)
    return float(match.group(1)) if match else None


def spoken_size(text):
    ounces = size_ounces(text)
    if ounces is None:
        return str(text or "").replace(".", " point ")
    whole = int(ounces)
    frac = int(round((ounces - whole) * 10))
    head = base.spoken_int(whole)
    if frac:
        return f"{head} point {base.spoken_int(frac)} ounces"
    unit = "ounce" if whole == 1 else "ounces"
    return f"{head} {unit}"


def blocked_product(deal, spec):
    brand = (deal.get("brand") or "").lower()
    name = f"{deal.get('name') or ''} {spec.get('title') or ''} {spec.get('spoken') or ''}".lower()
    if any(token in brand or token in name for token in BLOCKED_BRANDS):
        return "brand not allowed"
    if any(token in name for token in BLOCKED_NAMES):
        return "brand not allowed"
    if not base.allowed_brand(deal.get("brand") or ""):
        return "brand not allowed"
    return None


def same_size(deal, row):
    deal_size = size_ounces(deal.get("size"))
    row_size = size_ounces(row.get("size"))
    if row_size is None:
        return deal_size is not None
    return deal_size is not None and abs(row_size - deal_size) < 0.051


def fresh_offers(deal, feed, now=None):
    """Same-size checked rows, one per allowed store, lowest price kept."""
    best = {}
    for row in base.offers_for(deal):
        store = row.get("retailer") or ""
        if not store or not base.allowed_store(store):
            continue
        if not same_size(deal, row):
            continue
        if not base.fresh(row, now, feed.get("updated")):
            continue
        try:
            price = round(float(row["price"]), 2)
        except (TypeError, ValueError):
            continue
        prev = best.get(store)
        if prev is None or price < prev["price"]:
            best[store] = {
                "store": store,
                "price": price,
                "checked": row.get("checked"),
                "size": deal.get("size"),
            }
    return sorted(best.values(), key=lambda row: (row["price"], row["store"]))


def checked_stamp(offers):
    stamps = []
    for row in offers:
        parsed = base.stock_state.parse_checked(row.get("checked"))
        if parsed:
            stamps.append(parsed)
    if not stamps:
        return "", ""
    moment = min(stamps).astimezone(base.ET)
    shown = f"{moment.strftime('%b')} {moment.day}"
    return shown, moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def resolve(spec, feed, now=None):
    deal = base.find_deal(feed, spec)
    if not deal:
        return None, "no current feed price within 48h"
    reason = blocked_product(deal, spec)
    if reason:
        return None, reason
    offers = fresh_offers(deal, feed, now)
    if len(offers) < 2:
        return None, "need two fresh same-size store prices"
    low, high = offers[0], offers[-1]
    gap = round(high["price"] - low["price"], 2)
    if gap < 1:
        return None, "price gap is under $1"
    shown, checked_iso = checked_stamp(offers)
    product = {
        "file": spec["file"],
        "format": spec["format"],
        "image": spec["image"],
        "title": spec["title"],
        "short": spec["short"],
        "spoken": spec["spoken"],
        "size_label": spec["size_label"],
        "size_spoken": spoken_size(deal.get("size") or spec["size_label"]),
        "knockout": spec["knockout"],
        "sku": spec["sku"],
        "deal_id": spec["deal_id"],
        "offers": offers,
        "low": low,
        "high": high,
        "gap": gap,
        "store": low["store"],
        "price": money(low["price"]),
        "price_value": low["price"],
        "checked": shown,
        "checked_iso": low.get("checked") or checked_iso,
    }
    product["speech"], product["captions"] = build_script(product)
    low_speech = product["speech"].lower()
    for banned in ("hurry", "today only", "insane", "compare-at", "msrp", "list price", "compliment", "gift26"):
        if banned in low_speech:
            raise SystemExit(f"speech refused ({banned}): {product['speech']}")
    return product, None


def build_script(product):
    """Return spoken line and caption units. Prices on screen stay numerals."""
    low, high = product["low"], product["high"]
    fmt = product["format"]
    units = []

    def add(say, show=None):
        units.append({"say": say, "show": show if show is not None else say})

    if fmt == "v2-gap":
        add("Same bottle.")
        add(spoken_gap(product["gap"]).capitalize() + " apart.", f"{gap_label(product['gap'])} apart.")
        add(f"{product['spoken']},")
        add(product["size_spoken"] + ".", product["size_label"] + ".")
        add(spoken_compact(low["price"]).capitalize() + f" at {base.STORE_SPOKEN.get(low['store'], low['store'])}.",
            f"{money(low['price'])} at {low['store']}.")
        add(spoken_compact(high["price"]).capitalize() + f" at {base.STORE_SPOKEN.get(high['store'], high['store'])}.",
            f"{money(high['price'])} at {high['store']}.")
        gap_words = spoken_gap(product["gap"]).capitalize()
        if gap_words.endswith(" dollars"):
            gap_words = gap_words[: -len(" dollars")]
        add(gap_words + " less.", f"{gap_label(product['gap'])} less.")
    elif fmt == "v2-twoprice":
        add(spoken_compact(low["price"]).capitalize() + " or " + spoken_compact(high["price"]) + "?",
            f"{money(low['price'])} or {money(high['price'])}?")
        for row in product["offers"]:
            add(
                f"{money_store(row)}.",
                f"{money(row['price'])}, {row['store']}.",
            )
    else:
        add(f"Which store has {product['short']} cheapest?")
        add(product["size_spoken"].capitalize() + ".", product["size_label"] + ".")
        revealed = sorted(product["offers"], key=lambda row: -row["price"])
        for row in revealed:
            add(
                spoken_compact(row["price"]).capitalize()
                + f" at {base.STORE_SPOKEN.get(row['store'], row['store'])}.",
                f"{money(row['price'])} at {row['store']}.",
            )
    add("Compare every store at Scent Deals Daily dot com.", "Compare every store at scentdealsdaily.com.")
    speech = " ".join(unit["say"] for unit in units)
    return speech, units


def money_store(row):
    return f"{spoken_compact(row['price']).capitalize()}, {base.STORE_SPOKEN.get(row['store'], row['store'])}"


def load_manifest():
    return base.load_manifest()


def record_render(product, rendered_at):
    data = load_manifest()
    videos = [row for row in data["videos"] if row.get("file") != product["file"]]
    videos.append({
        "file": product["file"],
        "path": f"site/media/videos/{product['file']}",
        "sku": product["sku"],
        "deal_id": product["deal_id"],
        "store": product["store"],
        "price": product["price_value"],
        "checked": product["checked_iso"],
        "rendered": rendered_at,
        "source": "render-v2",
        "format": product["format"],
        "offers": [
            {"store": row["store"], "price": row["price"], "checked": row["checked"]}
            for row in product["offers"]
        ],
    })
    return base.write_manifest(videos, rendered_at)


def synth_voice(text, mp3_path):
    """Neural voice plus word boundaries. Andrew first, then Brian."""
    import edge_tts

    voices = []
    preferred = os.environ.get("SDD_TTS_VOICE", "").strip()
    if preferred:
        voices.append(preferred)
    for voice in ("en-US-AndrewNeural", "en-US-BrianNeural", "en-US-BrianMultilingualNeural"):
        if voice not in voices:
            voices.append(voice)
    rate = os.environ.get("SDD_TTS_RATE", "+5%")
    last_error = None
    for voice in voices:
        for attempt in range(3):
            try:
                words = asyncio.run(_stream_voice(edge_tts, text, voice, rate, mp3_path))
                if words and os.path.getsize(mp3_path) > 1000:
                    return voice, rate, words
            except Exception as exc:
                last_error = exc
                time.sleep(1.5 * (attempt + 1))
    raise SystemExit(f"edge-tts failed: {last_error}")


async def _stream_voice(edge_tts, text, voice, rate, mp3_path):
    communicate = edge_tts.Communicate(text, voice, rate=rate, boundary="WordBoundary")
    words = []
    with open(mp3_path, "wb") as handle:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                handle.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                words.append({
                    "text": chunk["text"],
                    "start": chunk["offset"] / 10_000_000,
                    "end": (chunk["offset"] + chunk["duration"]) / 10_000_000,
                })
    return words


def clean_voice(raw_mp3, wav_path):
    """Run the existing voice cleanup, which already trims leading silence."""
    raw_wav = wav_path + ".raw.wav"
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error", "-i", raw_mp3, "-ar", "44100", "-ac", "1", raw_wav,
    ])
    before = leading_silence(raw_wav)
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error", "-i", raw_wav, "-af", base.VOICE_CHAIN,
        "-ar", "44100", "-ac", "1", wav_path,
    ])
    after = leading_silence(wav_path)
    os.remove(raw_wav)
    # Word times are measured on the raw clip. Shift them by the silence the chain removed.
    return max(0.0, before - after)


def leading_silence(path, threshold=500):
    with wave.open(path, "r") as handle:
        rate = handle.getframerate()
        frames = handle.readframes(handle.getnframes())
    samples = struct.unpack("<" + "h" * (len(frames) // 2), frames)
    for index, sample in enumerate(samples):
        if abs(sample) >= threshold:
            return index / rate
    return 0.0


def trailing_silence(path, threshold=500):
    with wave.open(path, "r") as handle:
        rate = handle.getframerate()
        frames = handle.readframes(handle.getnframes())
    samples = struct.unpack("<" + "h" * (len(frames) // 2), frames)
    for index in range(len(samples) - 1, -1, -1):
        if abs(samples[index]) >= threshold:
            return (len(samples) - 1 - index) / rate
    return 0.0


def wav_seconds(path):
    with wave.open(path, "r") as handle:
        return handle.getnframes() / float(handle.getframerate())


def align_captions(units, words, shift):
    """Attach start/end times to caption units from TTS word boundaries."""
    spoken = []
    for unit in units:
        for token in re.findall(r"[A-Za-z0-9$]+(?:[.'-][A-Za-z0-9]+)?|[^\s]", unit["say"]):
            if re.search(r"[A-Za-z0-9]", token):
                spoken.append(token)
    timed = []
    cursor = 0
    for token in spoken:
        needle = re.sub(r"[^a-z0-9]", "", token.lower())
        found = None
        for index in range(cursor, len(words)):
            hay = re.sub(r"[^a-z0-9]", "", words[index]["text"].lower())
            if hay == needle or needle.startswith(hay) or hay.startswith(needle):
                found = words[index]
                cursor = index + 1
                break
        if found is None and cursor < len(words):
            found = words[cursor]
            cursor += 1
        if found is None:
            continue
        timed.append({
            "say": token,
            "start": max(0.0, found["start"] - shift),
            "end": max(0.0, found["end"] - shift),
        })
    # Walk units and consume the timed spoken tokens that belong to each say string.
    cursor = 0
    aligned = []
    for unit in units:
        need = [tok for tok in re.findall(r"[A-Za-z0-9$]+(?:[.'-][A-Za-z0-9]+)?", unit["say"])]
        chunk = timed[cursor:cursor + len(need)]
        cursor += len(need)
        if chunk:
            start, end = chunk[0]["start"], chunk[-1]["end"]
        elif aligned:
            start = aligned[-1]["end"]
            end = start + 0.35
        else:
            start, end = 0.05, 0.4
        aligned.append({"show": unit["show"], "start": start, "end": end, "words": chunk})
    return aligned


def caption_at(aligned, t):
    for index, unit in enumerate(aligned):
        start = unit["start"] - 0.02
        if index + 1 < len(aligned):
            end = aligned[index + 1]["start"]
        else:
            end = unit["end"] + 0.28
        if start <= t < end:
            return unit
    return None


def write_wav(path, samples, rate=44100):
    base.write_wav(path, samples, rate)


def synth_beat(path, seconds):
    """Original light beat, one pulse every 0.5 s. No borrowed recording."""
    rate = 44100
    n = int(seconds * rate)
    rng = random.Random(11)
    out = []
    for i in range(n):
        t = i / rate
        beat = t % 0.5
        half = t % 0.25
        kick = math.sin(2 * math.pi * 68 * beat) * math.exp(-beat * 26) * 0.22
        hat = 0.0
        if half < 0.03:
            hat = (rng.uniform(-1, 1)) * math.exp(-half * 90) * 0.06
        bass = math.sin(2 * math.pi * 110 * t) * 0.03
        fade = 1.0
        if t < 0.15:
            fade = t / 0.15
        elif t > seconds - 0.2:
            fade = max(0.0, (seconds - t) / 0.2)
        out.append((kick + hat + bass) * fade * 32767)
    write_wav(path, out, rate)


def synth_tick(path):
    base.synth_click(path)


def ease(x):
    x = 0.0 if x < 0 else 1.0 if x > 1 else x
    return x * x * (3 - 2 * x)


def lerp(a, b, x):
    return a + (b - a) * x


def cutout_backdrop(image, tol=18):
    """Clear the studio backdrop that touches the photo edge. Keep the bottle."""
    image = image.convert("RGBA")
    pixels = image.load()
    width, height = image.size
    border = []
    for x in range(width):
        border.append(pixels[x, 0][:3])
        border.append(pixels[x, height - 1][:3])
    for y in range(height):
        border.append(pixels[0, y][:3])
        border.append(pixels[width - 1, y][:3])
    mid = tuple(sorted(channel[i] for channel in border)[len(border) // 2] for i in range(3))

    def near(x, y):
        r, g, b, _a = pixels[x, y]
        return abs(r - mid[0]) <= tol and abs(g - mid[1]) <= tol and abs(b - mid[2]) <= tol

    seen = bytearray(width * height)
    stack = [(x, 0) for x in range(width)] + [(x, height - 1) for x in range(width)]
    stack += [(0, y) for y in range(height)] + [(width - 1, y) for y in range(height)]
    cleared = 0
    while stack:
        x, y = stack.pop()
        index = y * width + x
        if seen[index]:
            continue
        seen[index] = 1
        if not near(x, y):
            continue
        r, g, b, _a = pixels[x, y]
        pixels[x, y] = (r, g, b, 0)
        cleared += 1
        if x + 1 < width:
            stack.append((x + 1, y))
        if x:
            stack.append((x - 1, y))
        if y + 1 < height:
            stack.append((x, y + 1))
        if y:
            stack.append((x, y - 1))
    if cleared < width * height * 0.08 or cleared > width * height * 0.92:
        return image
    # The backdrop is not one flat color. Clear a pale fringe that still touches
    # the removed area, without eating a darker bottle edge.
    for _pass in range(3):
        fringe = []
        for y in range(height):
            for x in range(width):
                r, g, b, a = pixels[x, y]
                if a == 0 or min(r, g, b) < 188:
                    continue
                if abs(r - mid[0]) > 30 or abs(g - mid[1]) > 30 or abs(b - mid[2]) > 30:
                    continue
                if any(
                    0 <= nx < width and 0 <= ny < height and pixels[nx, ny][3] == 0
                    for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1))
                ):
                    fringe.append((x, y))
        if not fringe:
            break
        for x, y in fringe:
            r, g, b, _a = pixels[x, y]
            pixels[x, y] = (r, g, b, 0)
    # Floor reflections are lighter than the bottle and touch the cleared backdrop.
    stack = []
    for y in range(height):
        for x in range(width):
            if pixels[x, y][3] == 0:
                stack.append((x, y))
    seen = bytearray(width * height)
    while stack:
        x, y = stack.pop()
        index = y * width + x
        if seen[index]:
            continue
        seen[index] = 1
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if not (0 <= nx < width and 0 <= ny < height):
                continue
            r, g, b, a = pixels[nx, ny]
            if a == 0 or min(r, g, b) < 200:
                continue
            pixels[nx, ny] = (r, g, b, 0)
            stack.append((nx, ny))
    return image


def load_bottle(product):
    image = Image.open(os.path.join(ROOT, product["image"])).convert("RGBA")
    if product.get("knockout"):
        image = cutout_backdrop(image)
    bounds = image.getbbox()
    if bounds:
        image = image.crop(bounds)
    # As large as the vertical frame allows. A wide box-and-bottle shot is
    # limited by width; a single bottle can fill about 58% of the height.
    max_w, max_h = 1000, 1120
    scale = min(max_w / image.width, max_h / image.height)
    image = image.resize(
        (max(1, int(image.width * scale)), max(1, int(image.height * scale))),
        Image.Resampling.LANCZOS,
    )
    return image


def paste_bottle(canvas, bottle, cx, cy, scale):
    width = max(1, int(bottle.width * scale))
    height = max(1, int(bottle.height * scale))
    sprite = bottle.resize((width, height), Image.Resampling.LANCZOS)
    canvas.paste(sprite, (int(cx - width / 2), int(cy - height / 2)), sprite)


def text_size(draw, text, font):
    box = draw.textbbox((0, 0), text, font=font, stroke_width=0)
    return box[2] - box[0], box[3] - box[1]


def draw_centered(draw, text, y, font, fill, stroke=5, max_width=880):
    # Shrink until the line fits the safe width.
    size = font.size
    path = font.path
    while size > 28:
        font = face(path, size)
        width, _ = text_size(draw, text, font)
        if width <= max_width:
            break
        size -= 2
    width, height = text_size(draw, text, font)
    x = (W - width) / 2
    x = min(max(x, 80), W - 80 - width)
    draw.text((x, y), text, font=font, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))
    return height


def draw_hook(draw, product, y, gold_bits):
    if product["format"] == "v2-gap":
        draw_centered(draw, "SAME BOTTLE.", y, xbold(92), WHITE, stroke=6)
        draw_centered(draw, f"{gap_label(product['gap'])} APART.", y + 100, xbold(108), GOLD, stroke=6)
    elif product["format"] == "v2-twoprice":
        draw_centered(
            draw,
            f"{money(product['low']['price'])} OR {money(product['high']['price'])}?",
            y,
            xbold(86),
            GOLD,
            stroke=6,
        )
        draw_centered(draw, "SAME BOTTLE.", y + 100, xbold(72), WHITE, stroke=5)
    else:
        draw_centered(draw, "WHICH STORE HAS", y, xbold(78), WHITE, stroke=6)
        draw_centered(draw, f"{product['short'].upper()} CHEAPEST?", y + 92, xbold(78), GOLD, stroke=6)


def row_progress(t, appear):
    if t < appear:
        return 0.0
    return ease((t - appear) / 0.35)


def draw_row(canvas, draw, store, price, size_label, y, progress, gold=False, dim=False):
    if progress <= 0:
        return
    width = 860
    height = 92
    x = int(lerp(W + 20, (W - width) / 2, progress))
    fill = (36, 48, 28) if gold else NAVY_ROW
    outline = GOLD if gold else (70, 86, 120)
    draw.rounded_rectangle((x, y, x + width, y + height), radius=18, fill=fill, outline=outline, width=3)
    label = f"{store}  ·  {size_label}"
    color = GOLD if gold else (CREAM if not dim else MUTED)
    draw.text((x + 28, y + 22), label, font=bold(40), fill=color)
    price_font = xbold(52)
    pw, _ = text_size(draw, price, price_font)
    draw.text((x + width - pw - 28, y + 16), price, font=price_font, fill=GOLD if gold else WHITE)


def draw_captions(draw, aligned, t):
    unit = caption_at(aligned, t)
    if not unit:
        return
    words = unit["show"].split()
    if not words:
        return
    font = xbold(54)
    # Active word is the spoken word whose window contains t, mapped onto the
    # displayed caption. Price numerals stay gold for the whole price phrase.
    active = None
    for word in unit.get("words") or []:
        if word["start"] <= t <= word["end"] + 0.05:
            active = word["say"]
            break
    pieces = []
    for word in words:
        gold = word.startswith("$") or (active and active.lower().strip(".,?") in word.lower())
        pieces.append((word, GOLD if gold else WHITE))
    gap = 14
    widths = [text_size(draw, word, font)[0] for word, _ in pieces]
    total = sum(widths) + gap * (len(pieces) - 1)
    # Keep captions inside the TikTok-safe band.
    if total > 880:
        font = xbold(44)
        widths = [text_size(draw, word, font)[0] for word, _ in pieces]
        total = sum(widths) + gap * (len(pieces) - 1)
    x = (W - total) / 2
    x = min(max(x, 70), W - 70 - total)
    y = 1368
    for (word, fill), width in zip(pieces, widths):
        draw.text((x, y), word, font=font, fill=fill, stroke_width=5, stroke_fill=(0, 0, 0))
        x += width + gap


def scene_times(duration):
    """Beat times that stay inside a 12-15 s clip and change at least every 2 s."""
    # Loop tail returns to the hook composition in the last 1.15 s.
    tail = 1.15
    cta = max(9.0, duration - tail - 2.0)
    return {
        "hook_end": 2.0,
        "row1": 2.05,
        "row2": 3.55,
        "row3": 5.05,
        "punch": 5.15,
        "gold": 6.55,
        "payoff": 8.15,
        "cta": cta,
        "tail": duration - tail,
        "duration": duration,
    }


def fit_pose(bottle, top, bottom, zoom):
    """Place the sprite under `top` and above `bottom`, then apply the push-in."""
    avail = max(1, bottom - top)
    scale = min(1.0, avail / max(bottle.height, 1)) * zoom
    height = bottle.height * scale
    if height > avail:
        scale = avail / max(bottle.height, 1)
        height = avail
    return top + height / 2, scale


def product_pose(bottle, t, beats):
    """Return (center_y, scale). Scale 1.0 is the loaded sprite size."""
    duration = beats["duration"]
    if t < 2.0:
        zoom = 1.0 + 0.06 * (t / 2.0)
        return fit_pose(bottle, 420, 1280, zoom)
    if t >= beats["tail"]:
        tail_x = ease((t - beats["tail"]) / max(0.01, duration - beats["tail"]))
        hook_y, hook_s = fit_pose(bottle, 420, 1280, 1.0)
        mid_y, mid_s = fit_pose(bottle, 250, 900, 1.0)
        return lerp(mid_y, hook_y, tail_x), lerp(mid_s, hook_s, tail_x)
    if t < beats["cta"]:
        lift = ease(min(1.0, (t - 2.0) / 0.4))
        zoom = 1.0 + 0.04 * ((t - 2.0) / max(0.01, beats["tail"] - 2.0))
        if beats["punch"] <= t < beats["punch"] + 0.55:
            zoom += 0.03 * math.sin(math.pi * (t - beats["punch"]) / 0.55)
        hook_y, hook_s = fit_pose(bottle, 420, 1280, zoom)
        mid_y, mid_s = fit_pose(bottle, 250, 870, zoom)
        return lerp(hook_y, mid_y, lift), lerp(hook_s, mid_s, lift)
    return fit_pose(bottle, 240, 940, 1.02)


def render_frame(product, bottle, aligned, t, beats):
    image = Image.new("RGB", (W, H), NAVY)
    bottle_y, bottle_scale = product_pose(bottle, t, beats)
    paste_bottle(image, bottle, W / 2, bottle_y, bottle_scale)

    shade = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    shade_draw = ImageDraw.Draw(shade)
    shade_draw.rectangle((0, 1288, W, 1520), fill=(8, 12, 24, 170))
    image = Image.alpha_composite(image.convert("RGBA"), shade).convert("RGB")
    draw = ImageDraw.Draw(image)

    draw.text((W / 2, 78), "ScentDealsDaily", font=bold(32), fill=GOLD, anchor="mt")

    show_hook = t < 2.0 or t >= beats["tail"]
    if show_hook:
        draw_hook(draw, product, 150, True)
    elif t < beats["cta"]:
        draw_centered(draw, product["title"].upper(), 128, xbold(58), CREAM, stroke=4)
        draw_centered(draw, product["size_label"], 190, bold(34), MUTED, stroke=3)

    offers = product["offers"]
    order = sorted(offers, key=lambda row: -row["price"]) if product["format"] == "v2-question" else list(offers)
    appear = [beats["row1"], beats["row2"], beats["row3"]]
    if beats["hook_end"] <= t < beats["payoff"]:
        base_y = 900
        for index, row in enumerate(order[:3]):
            progress = row_progress(t, appear[index])
            gold = t >= beats["gold"] and row["store"] == product["low"]["store"]
            dim = t >= beats["gold"] and row["store"] != product["low"]["store"]
            if product["format"] == "v2-question" and t < appear[index]:
                draw_row(image, draw, "Checked store", "$?", product["size_label"], base_y + index * 108, 1.0, dim=True)
                continue
            draw_row(
                image, draw, row["store"], money(row["price"]), product["size_label"],
                base_y + index * 108, 1.0 if product["format"] == "v2-question" else progress,
                gold=gold, dim=dim,
            )
        if t >= beats["gold"]:
            draw_centered(
                draw,
                f"LOWEST WE CHECKED   {gap_label(product['gap'])} LESS",
                1236,
                bold(36),
                GOLD,
                stroke=3,
            )

    if beats["payoff"] <= t < beats["cta"]:
        draw_centered(draw, f"{product['short']}  {product['size_label']}", 980, xbold(52), WHITE, stroke=4)
        draw_centered(
            draw,
            f"{money(product['low']['price'])} at {product['low']['store']}",
            1050,
            xbold(58),
            GOLD,
            stroke=4,
        )
        draw_centered(
            draw,
            f"{gap_label(product['gap'])} less than {product['high']['store']}",
            1124,
            bold(40),
            CREAM,
            stroke=3,
        )

    if beats["cta"] <= t < beats["tail"]:
        draw_centered(draw, "Compare every store at", 980, bold(46), CREAM, stroke=4)
        draw_centered(draw, "scentdealsdaily.com", 1040, xbold(68), GOLD, stroke=5)
        draw_centered(draw, "link in bio", 1120, bold(38), CREAM, stroke=3)
        draw_centered(draw, "#ad  ·  Affiliate links may earn us a commission", 1180, bold(32), GOLD, stroke=3)

    if product.get("checked"):
        draw_centered(draw, f"checked {product['checked']}", 1488, bold(28), MUTED, stroke=2)
    if t >= beats["cta"]:
        draw_centered(draw, "#ad", 1448, bold(28), GOLD, stroke=3)

    draw_captions(draw, aligned, t)
    return image


def mix_audio(voice, bed, tick, out_wav, duration, voice_start, tick_times):
    delays = "".join(
        f"[3:a]adelay={int(moment * 1000)}|{int(moment * 1000)},volume=0.28,aformat=channel_layouts=stereo[t{i}];"
        for i, moment in enumerate(tick_times)
    )
    tick_labels = "".join(f"[t{i}]" for i in range(len(tick_times)))
    tick_mix = (
        f"{tick_labels}amix=inputs={len(tick_times)}:duration=longest:normalize=0[ticks];"
        if tick_times else "anullsrc=r=44100:cl=stereo,atrim=0:0.1[ticks];"
    )
    vs = int(voice_start * 1000)
    filt = (
        f"[1:a]aformat=channel_layouts=stereo,apad=whole_dur={duration:.3f},volume=0.55[bedraw];"
        f"[0:a]adelay={vs}|{vs},aformat=channel_layouts=stereo,apad=whole_dur={duration:.3f},asplit=2[voice][vkey];"
        f"[bedraw][vkey]sidechaincompress=threshold=0.02:ratio=7:attack=30:release=280[bed];"
        + delays + tick_mix +
        f"[bed][voice][ticks]amix=inputs=3:duration=first:normalize=0,"
        f"loudnorm=I=-14:TP=-1.5:LRA=7,aresample=44100,"
        f"afade=t=out:st={max(0.0, duration - 0.18):.3f}:d=0.18[a]"
    )
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error",
        "-i", voice, "-i", bed, "-i", tick, "-i", tick,
        "-filter_complex", filt, "-map", "[a]", "-ar", "44100", "-ac", "2", out_wav,
    ])


def encode(product, bottle, aligned, beats, audio_wav, out_path):
    duration = beats["duration"]
    frames = int(round(duration * FPS))
    partial = out_path + ".partial.mp4"
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", audio_wav,
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-profile:v", "high", "-crf", "20",
        "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-ac", "2",
        "-movflags", "+faststart", "-shortest",
        partial,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for index in range(frames):
            frame = render_frame(product, bottle, aligned, index / FPS, beats)
            proc.stdin.write(frame.tobytes())
        proc.stdin.close()
        code = proc.wait()
    except Exception:
        proc.kill()
        raise
    if code != 0:
        raise SystemExit(f"ffmpeg failed for {product['file']}")
    os.replace(partial, out_path)


def probe(path):
    raw = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries",
        "format=duration:stream=codec_type,codec_name,width,height",
        "-of", "json", path,
    ], text=True)
    return json.loads(raw)


def frame_zero_has_bottle(path):
    raw = subprocess.check_output([
        "ffmpeg", "-v", "error", "-i", path, "-frames:v", "1",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
    ])
    image = Image.frombytes("RGB", (W, H), raw)
    pixels = image.load()
    changed = 0
    # Center band where the bottle sits on the opening frame.
    for y in range(520, 1280, 4):
        for x in range(220, 860, 4):
            r, g, b = pixels[x, y]
            if abs(r - NAVY[0]) + abs(g - NAVY[1]) + abs(b - NAVY[2]) > 40:
                changed += 1
    return changed > 800, image


def verify(path):
    info = probe(path)
    duration = float(info["format"]["duration"])
    video = next(stream for stream in info["streams"] if stream["codec_type"] == "video")
    audio = [stream for stream in info["streams"] if stream["codec_type"] == "audio"]
    problems = []
    if not (MIN_SECONDS - 0.05 <= duration <= MAX_SECONDS + 0.05):
        problems.append(f"duration {duration:.2f}s outside 12-15s")
    if video.get("width") != W or video.get("height") != H:
        problems.append(f"resolution {video.get('width')}x{video.get('height')}")
    if not audio:
        problems.append("no audio stream")
    ok, _ = frame_zero_has_bottle(path)
    if not ok:
        problems.append("frame 0 does not show the bottle")
    return {
        "duration": round(duration, 2),
        "width": video.get("width"),
        "height": video.get("height"),
        "audio": audio[0]["codec_name"] if audio else None,
        "frame0_bottle": ok,
        "problems": problems,
    }


def render_product(product, work, out_dir):
    stem = os.path.splitext(product["file"])[0]
    raw = os.path.join(work, stem + ".mp3")
    voice = os.path.join(work, stem + "-voice.wav")
    voice_name, rate, words = synth_voice(product["speech"], raw)
    shift = clean_voice(raw, voice)
    aligned = align_captions(product["captions"], words, shift)
    voice_len = wav_seconds(voice)
    last_word = max(0.0, words[-1]["end"] - shift)
    if voice_len + 0.35 < last_word:
        raise SystemExit(
            f"{product['file']}: cleaned voice {voice_len:.2f}s ends before the last word at {last_word:.2f}s"
        )
    first_word = aligned[0]["start"] if aligned else 0.0
    if first_word > 0.2:
        raise SystemExit(f"{product['file']}: first word starts at {first_word:.2f}s")
    if voice_len > MAX_SECONDS - 0.08:
        raise SystemExit(
            f"{product['file']}: voice {voice_len:.2f}s leaves no room inside {MAX_SECONDS:.0f}s"
        )
    duration = min(MAX_SECONDS, max(MIN_SECONDS, voice_len + 0.16))
    # Keep a visual change through the tail so the clip does not end on silence.
    beats = scene_times(duration)
    bottle = load_bottle(product)
    bed = os.path.join(work, stem + "-bed.wav")
    tick = os.path.join(work, stem + "-tick.wav")
    mix = os.path.join(work, stem + "-mix.wav")
    synth_beat(bed, duration)
    synth_tick(tick)
    ticks = [beats["row1"], beats["row2"], beats["gold"], beats["cta"]]
    if len(product["offers"]) > 2:
        ticks.append(beats["row3"])
    mix_audio(voice, bed, tick, mix, duration, 0.0, ticks)
    out = os.path.join(out_dir, product["file"])
    encode(product, bottle, aligned, beats, mix, out)
    report = verify(out)
    if report["problems"]:
        raise SystemExit(f"{product['file']}: " + "; ".join(report["problems"]))
    print(
        f"wrote {out} ({report['duration']:.2f}s, {report['width']}x{report['height']}, "
        f"audio {report['audio']}, voice {voice_name} {rate}, first word {first_word:.2f}s)"
    )
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", action="append", default=[])
    parser.add_argument("--out-dir", default=OUT_DIR)
    parser.add_argument("--dry-prices", action="store_true")
    parser.add_argument("--backup", action="store_true", help="include the backup bottle")
    args = parser.parse_args()
    os.makedirs(args.out_dir, exist_ok=True)
    feed = base.load_feed()
    now = datetime.datetime.now(datetime.timezone.utc)
    selected = []
    for spec in SPECS:
        if spec.get("backup") and not args.backup and not args.only:
            continue
        blob = " ".join(str(spec.get(key) or "") for key in ("file", "sku", "deal_id", "title", "format"))
        if args.only and not any(part.lower() in blob.lower() for part in args.only):
            continue
        selected.append(spec)
    if args.only and not selected:
        raise SystemExit("no product matched --only")
    rendered_at = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    failed = False
    with tempfile.TemporaryDirectory(prefix="sdd-v2-") as work:
        for spec in selected:
            product, reason = resolve(spec, feed, now)
            if product is None:
                print(f"skip {spec['file']}: {reason}")
                failed = True
                continue
            offers = ", ".join(f"{row['store']} {money(row['price'])}" for row in product["offers"])
            print(f"{spec['file']}: {offers} gap {gap_label(product['gap'])} checked {product['checked']}")
            print(f"  {product['speech']}")
            if args.dry_prices:
                continue
            render_product(product, work, args.out_dir)
            if os.path.abspath(args.out_dir) == os.path.abspath(OUT_DIR):
                record_render(product, rendered_at)
    if failed and not args.dry_prices:
        raise SystemExit("one or more videos were not rendered")


if __name__ == "__main__":
    main()
