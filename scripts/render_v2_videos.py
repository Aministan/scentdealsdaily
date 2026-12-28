#!/usr/bin/env python3
"""Render 12-14s v2 shorts into site/media/videos/.

Frame 0 already shows the bottle, the hook, and a slow push-in. Store prices
for the same size slide in, the lowest checked price turns gold with the
dollar gap, and the short ends on scentdealsdaily.com with an on-screen #ad
disclosure. Captions are burned in and show prices as numerals. No affiliate
or tracking URL is drawn or requested.

Prices come from data/deals.json. A store row is used only when that row was
checked within 48 hours, the store is allowed, and the size matches the bottle.
A missing comparison is skipped. Nothing is filled in.

Text, captions, price cards, the date badge, and the CTA stay inside the
TikTok / YouTube Shorts safe zone: y=210..1490 and x=70..930.

Usage: render_v2_videos.py [--only montblanc] [--out-dir DIR] [--dry-prices]
Env: SDD_TTS_VOICE (default en-US-BrianNeural), SDD_TTS_RATE (default +8%).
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
from collections import deque

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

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
MAX_SECONDS = 14.0
# TikTok / YouTube Shorts UI chrome. Nothing readable sits outside this box.
SAFE_TOP = 210
SAFE_BOTTOM = 1490
SAFE_LEFT = 70
SAFE_RIGHT = 930
SAFE_WIDTH = SAFE_RIGHT - SAFE_LEFT
# Centered plates must stay inside x=70..930, so the widest centered box is 780.
CENTER_WIDTH = 2 * min(W / 2 - SAFE_LEFT, SAFE_RIGHT - W / 2)
CAPTION_TOP = 1284
CAPTION_BOTTOM = 1392
DATE_TOP = 1410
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
    """Natural neural voice plus word boundaries. Brian first, then Andrew."""
    import edge_tts

    voices = []
    preferred = os.environ.get("SDD_TTS_VOICE", "").strip()
    if preferred:
        voices.append(preferred)
    for voice in (
        "en-US-BrianNeural",
        "en-US-AndrewMultilingualNeural",
        "en-US-AndrewNeural",
        "en-US-BrianMultilingualNeural",
    ):
        if voice not in voices:
            voices.append(voice)
    rate = os.environ.get("SDD_TTS_RATE", "+8%")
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
    communicate = edge_tts.Communicate(
        text, voice, rate=rate, pitch="+0Hz", boundary="WordBoundary",
    )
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
    """Quiet original pad. No borrowed recording."""
    rate = 44100
    n = int(seconds * rate)
    out = []
    for i in range(n):
        t = i / rate
        trem = 0.82 + 0.18 * math.sin(2 * math.pi * 0.16 * t)
        sample = (
            math.sin(2 * math.pi * 110.0 * t) * 0.018
            + math.sin(2 * math.pi * 164.81 * t) * 0.012
            + math.sin(2 * math.pi * 220.0 * t) * 0.008
        ) * trem
        fade = 1.0
        if t < 0.18:
            fade = t / 0.18
        elif t > seconds - 0.16:
            fade = max(0.0, (seconds - t) / 0.16)
        out.append(sample * fade * 32767)
    write_wav(path, out, rate)


def synth_pop(path):
    """Short original UI pop for a price reveal."""
    rate = 44100
    n = int(0.11 * rate)
    out = []
    for i in range(n):
        t = i / rate
        env = math.exp(-t * 38)
        sample = math.sin(2 * math.pi * 740 * t) * env * 0.42
        sample += math.sin(2 * math.pi * 1180 * t) * env * 0.16
        out.append(sample * 32767)
    write_wav(path, out, rate)


def synth_whoosh(path):
    """Short original whoosh. Filtered noise, not a sampled recording."""
    rate = 44100
    n = int(0.20 * rate)
    rng = random.Random(41)
    prev = 0.0
    out = []
    for i in range(n):
        t = i / rate
        noise = rng.uniform(-1, 1)
        hp = noise - prev
        prev = noise
        env = math.sin(math.pi * min(1.0, t / 0.20)) ** 1.4
        sweep = 0.35 + 0.65 * (t / 0.20)
        out.append(hp * env * sweep * 0.22 * 32767)
    write_wav(path, out, rate)


def ease(x):
    x = 0.0 if x < 0 else 1.0 if x > 1 else x
    return x * x * (3 - 2 * x)


def ease_out(x):
    x = 0.0 if x < 0 else 1.0 if x > 1 else x
    return 1.0 - (1.0 - x) ** 3


def note(overlays, name, box):
    if overlays is None:
        return
    x0, y0, x1, y1 = box
    overlays.append((name, (float(x0), float(y0), float(x1), float(y1))))


def flood_from_border(walk):
    height, width = walk.shape
    seen = np.zeros((height, width), dtype=bool)
    out = np.zeros((height, width), dtype=bool)
    queue = deque()
    for x in range(width):
        queue.append((x, 0))
        queue.append((x, height - 1))
    for y in range(height):
        queue.append((0, y))
        queue.append((width - 1, y))
    while queue:
        x, y = queue.popleft()
        if not (0 <= x < width and 0 <= y < height) or seen[y, x]:
            continue
        seen[y, x] = True
        if not walk[y, x]:
            continue
        out[y, x] = True
        queue.extend(((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))
    return out


def grow_from(seed, walk):
    height, width = seed.shape
    out = seed.copy()
    seen = seed.copy()
    ys, xs = np.where(seed)
    queue = deque(zip(xs.tolist(), ys.tolist()))
    while queue:
        x, y = queue.popleft()
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= nx < width and 0 <= ny < height and not seen[ny, nx] and walk[ny, nx]:
                seen[ny, nx] = True
                out[ny, nx] = True
                queue.append((nx, ny))
    return out


def pad_source(image, pad=64):
    """Give a tight studio crop room so a nozzle on the edge is never sliced."""
    rgb = image.convert("RGB")
    arr = np.asarray(rgb).astype(np.int16)
    border = np.concatenate([arr[0], arr[-1], arr[:, 0], arr[:, -1]], axis=0)
    bg = tuple(int(v) for v in np.median(border, axis=0))
    canvas = Image.new("RGB", (rgb.width + 2 * pad, rgb.height + 2 * pad), bg)
    canvas.paste(rgb, (pad, pad))
    return canvas, bg


def cutout_backdrop(image):
    """Clear the studio backdrop. Keep pale nozzles and drop floor reflections."""
    canvas, bg = pad_source(image, 64)
    blur = canvas.filter(ImageFilter.GaussianBlur(0.6))
    arr = np.asarray(blur).astype(np.int16)
    raw = np.asarray(canvas).astype(np.int16)
    bg_arr = np.array(bg, dtype=np.int16)
    dist = np.abs(arr - bg_arr).sum(axis=2)
    gray = np.asarray(ImageOps.grayscale(blur)).astype(np.float32)
    gy, gx = np.gradient(gray)
    grad = np.hypot(gx, gy)
    # Walk only through backdrop-colored pixels that are not a product edge.
    # A pale spray nozzle stays because its rim is a real edge.
    walk = (dist < 42) & (grad < 9.5)
    bgmask = flood_from_border(walk)
    mn = raw.min(axis=2)
    mx = raw.max(axis=2)
    sat = mx - mn
    pale = ((dist < 78) & (mn > 165) & (sat < 40)) | ((mn > 150) & (sat < 50) & (dist < 120))
    grow = grow_from(bgmask, bgmask | pale)
    keep = ~grow
    mask = Image.fromarray((keep.astype(np.uint8) * 255))
    mask = mask.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MinFilter(3))
    filled_src = np.asarray(mask) > 0
    exterior = flood_from_border(~filled_src)
    filled = ~exterior
    alpha = Image.fromarray((filled.astype(np.uint8) * 255)).filter(ImageFilter.GaussianBlur(0.7))
    out = canvas.convert("RGBA")
    out.putalpha(alpha)
    return out


def load_bottle(product):
    image = Image.open(os.path.join(ROOT, product["image"])).convert("RGBA")
    if product.get("knockout"):
        image = cutout_backdrop(image)
    else:
        image, _bg = pad_source(image, 48)
        image = image.convert("RGBA")
    bounds = image.getbbox()
    if bounds:
        x0, y0, x1, y1 = bounds
        pad = 18
        image = image.crop((
            max(0, x0 - pad),
            max(0, y0 - pad),
            min(image.width, x1 + pad),
            min(image.height, y1 + pad),
        ))
    # Contain-fit later. Keep a high-res sprite so the Ken Burns zoom stays sharp.
    max_w, max_h = 920, 980
    scale = min(max_w / max(image.width, 1), max_h / max(image.height, 1), 2.4)
    image = image.resize(
        (max(1, int(image.width * scale)), max(1, int(image.height * scale))),
        Image.Resampling.LANCZOS,
    )
    return image


def bottle_luma(bottle):
    arr = np.asarray(bottle)
    alpha = arr[:, :, 3] > 40
    if not np.any(alpha):
        return 80.0
    rgb = arr[:, :, :3][alpha].astype(np.float32)
    return float((0.2126 * rgb[:, 0] + 0.7152 * rgb[:, 1] + 0.0722 * rgb[:, 2]).mean())


def paste_bottle(canvas, bottle, cx, cy, scale):
    width = max(1, int(bottle.width * scale))
    height = max(1, int(bottle.height * scale))
    sprite = bottle.resize((width, height), Image.Resampling.LANCZOS)
    canvas.paste(sprite, (int(cx - width / 2), int(cy - height / 2)), sprite)
    return sprite


def text_size(draw, text, font, stroke=0):
    box = draw.textbbox((0, 0), text, font=font, stroke_width=stroke)
    return box[2] - box[0], box[3] - box[1], box


def draw_centered(draw, text, y, font, fill, stroke=5, max_width=None, overlays=None, name="text"):
    if max_width is None:
        max_width = CENTER_WIDTH
    # Shrink until the line fits the safe width.
    size = font.size
    path = font.path
    while size > 26:
        font = face(path, size)
        width, height, box = text_size(draw, text, font, stroke)
        if width <= max_width:
            break
        size -= 2
    width, height, box = text_size(draw, text, font, stroke)
    x = (W - width) / 2 - box[0]
    x = min(max(x, SAFE_LEFT - box[0]), SAFE_RIGHT - width - box[0])
    draw.text((x, y), text, font=font, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))
    ink = (x + box[0], y + box[1], x + box[2], y + box[3])
    note(overlays, name, ink)
    return height


def draw_hook(draw, product, y, overlays=None, alpha=1.0):
    if alpha <= 0:
        return
    if product["format"] == "v2-gap":
        draw_centered(draw, "SAME BOTTLE.", y, xbold(86), WHITE, stroke=6, overlays=overlays, name="hook")
        draw_centered(draw, f"{gap_label(product['gap'])} APART.", y + 92, xbold(100), GOLD, stroke=6, overlays=overlays, name="hook")
    elif product["format"] == "v2-twoprice":
        draw_centered(
            draw,
            f"{money(product['low']['price'])} OR {money(product['high']['price'])}?",
            y,
            xbold(78),
            GOLD,
            stroke=6,
            overlays=overlays,
            name="hook",
        )
        draw_centered(draw, "SAME BOTTLE.", y + 90, xbold(68), WHITE, stroke=5, overlays=overlays, name="hook")
    else:
        draw_centered(draw, "WHICH STORE HAS", y, xbold(70), WHITE, stroke=6, overlays=overlays, name="hook")
        draw_centered(draw, f"{product['short'].upper()} CHEAPEST?", y + 84, xbold(70), GOLD, stroke=6, overlays=overlays, name="hook")


def row_progress(t, appear):
    if t < appear:
        return 0.0
    return ease_out((t - appear) / 0.38)


def draw_row(canvas, draw, store, price, size_label, y, progress, gold=False, dim=False, overlays=None):
    if progress <= 0:
        return
    width = int(CENTER_WIDTH)
    height = 78
    rest_x = (W - width) / 2
    # Pop upward into place. A right-edge slide would leave the x=70..930 safe box.
    y_draw = y + int((1.0 - progress) * 18)
    fill = (36, 48, 28) if gold else NAVY_ROW
    outline = GOLD if gold else (70, 86, 120)
    box = (rest_x, y_draw, rest_x + width, y_draw + height)
    draw.rounded_rectangle(box, radius=18, fill=fill, outline=outline, width=3)
    label = f"{store}  ·  {size_label}"
    color = GOLD if gold else (CREAM if not dim else MUTED)
    draw.text((rest_x + 24, y_draw + 18), label, font=bold(36), fill=color)
    price_font = xbold(46)
    pw, ph, pbox = text_size(draw, price, price_font)
    draw.text((rest_x + width - pw - 24, y_draw + 14), price, font=price_font, fill=GOLD if gold else WHITE)
    note(overlays, f"price-card:{store}:{price}", box)
    note(overlays, "price-card-text", (rest_x + 24, y_draw + 14, rest_x + width - 20, y_draw + height - 10))


def draw_captions(draw, aligned, t, overlays=None):
    unit = caption_at(aligned, t)
    if not unit:
        return
    words = unit["show"].split()
    if not words:
        return
    font = xbold(50)
    active = None
    for word in unit.get("words") or []:
        if word["start"] <= t <= word["end"] + 0.05:
            active = word["say"]
            break
    pieces = []
    for word in words:
        gold = word.startswith("$") or (active and active.lower().strip(".,?") in word.lower())
        pieces.append((word, GOLD if gold else WHITE))
    gap = 12
    widths = [text_size(draw, word, font, 6)[0] for word, _ in pieces]
    total = sum(widths) + gap * (len(pieces) - 1)
    if total > CENTER_WIDTH - 36:
        font = xbold(40)
        widths = [text_size(draw, word, font, 6)[0] for word, _ in pieces]
        total = sum(widths) + gap * (len(pieces) - 1)
    pad_x, pad_y = 22, 12
    pill_w = min(CENTER_WIDTH, total + pad_x * 2)
    pill_h = 78
    pill_x = (W - pill_w) / 2
    pill_y = CAPTION_TOP
    # Soft pill shadow, then the caption plate.
    draw.rounded_rectangle(
        (pill_x + 3, pill_y + 5, pill_x + pill_w + 3, pill_y + pill_h + 5),
        radius=22,
        fill=(0, 0, 0, 90),
    )
    draw.rounded_rectangle(
        (pill_x, pill_y, pill_x + pill_w, pill_y + pill_h),
        radius=22,
        fill=(8, 10, 18, 210),
    )
    x = (W - total) / 2
    x = min(max(x, SAFE_LEFT + 8), SAFE_RIGHT - 8 - total)
    y = pill_y + 12
    for (word, fill), width in zip(pieces, widths):
        draw.text((x, y), word, font=font, fill=fill, stroke_width=6, stroke_fill=(0, 0, 0))
        x += width + gap
    note(overlays, "caption", (pill_x, pill_y, pill_x + pill_w, pill_y + pill_h))


def scene_times(duration):
    """Beat times that stay inside a 12-14 s clip and change at least every 2 s."""
    tail = 1.05
    cta = max(8.8, duration - tail - 1.85)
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


def fit_bottle(bottle, box, zoom, float_y):
    """Contain-fit the sprite inside box, then apply zoom and float without clipping."""
    left, top, right, bottom = box
    avail_w = max(1, right - left)
    avail_h = max(1, bottom - top)
    pad = 18
    scale = min((avail_w - pad * 2) / max(bottle.width, 1), (avail_h - pad * 2) / max(bottle.height, 1))
    scale *= zoom
    width = bottle.width * scale
    height = bottle.height * scale
    if width > avail_w - 8 or height > avail_h - 8:
        scale *= min((avail_w - 8) / max(width, 1), (avail_h - 8) / max(height, 1))
        width = bottle.width * scale
        height = bottle.height * scale
    cx = (left + right) / 2
    cy = (top + bottom) / 2 + float_y
    half_h = height / 2
    cy = min(max(cy, top + half_h + 4), bottom - half_h - 4)
    return cx, cy, scale


def product_pose(bottle, t, beats):
    """Return (cx, cy, scale). Continuous Ken Burns zoom plus a gentle float."""
    duration = beats["duration"]
    zoom = 1.0 + 0.08 * (t / max(duration, 0.01))
    float_y = 7.0 * math.sin(2 * math.pi * t / 3.4)
    if t < beats["hook_end"] or t >= beats["tail"]:
        box = (SAFE_LEFT + 20, 430, SAFE_RIGHT - 20, 1248)
    elif t < beats["cta"]:
        box = (SAFE_LEFT + 20, 368, SAFE_RIGHT - 20, 848)
    else:
        box = (SAFE_LEFT + 20, 368, SAFE_RIGHT - 20, 900)
    return fit_bottle(bottle, box, zoom, float_y)


_BACKDROP_CACHE = {}
_VIGNETTE = None
_PARTICLES = None


def vignette_overlay():
    global _VIGNETTE
    if _VIGNETTE is None:
        yy, xx = np.mgrid[0:H, 0:W]
        nx = (xx - W / 2) / (W / 2)
        ny = (yy - H / 2) / (H / 2)
        radius = np.sqrt(nx * nx * 0.72 + ny * ny)
        alpha = np.clip((radius - 0.42) / 0.78, 0, 1) ** 1.35
        overlay = np.zeros((H, W, 4), dtype=np.uint8)
        overlay[:, :, 3] = (alpha * 96).astype(np.uint8)
        _VIGNETTE = Image.fromarray(overlay, "RGBA")
    return _VIGNETTE


def particle_spec():
    global _PARTICLES
    if _PARTICLES is None:
        rng = random.Random(19)
        specs = []
        for _ in range(16):
            specs.append({
                "x": rng.uniform(80, W - 80),
                "y": rng.uniform(120, H - 160),
                "r": rng.uniform(6, 18),
                "speed": rng.uniform(8, 22),
                "drift": rng.uniform(-10, 10),
                "phase": rng.uniform(0, math.tau),
                "warm": rng.random() > 0.45,
            })
        _PARTICLES = specs
    return _PARTICLES


def studio_backdrop(t, duration):
    """Slow-shifting luxury gradient. Cached per tenth of a second."""
    key = int(t * 10)
    cached = _BACKDROP_CACHE.get(key)
    if cached is not None:
        return cached.copy()
    yy = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
    xx = np.linspace(0.0, 1.0, W, dtype=np.float32)[None, :]
    shift = 0.07 * math.sin(2 * math.pi * (key / 10) / max(duration, 0.01))
    glow = 0.5 + 0.5 * math.sin(2 * math.pi * (key / 10) / 7.5)
    base_r = 10 + 10 * yy + 6 * glow
    base_g = 16 + 14 * yy + 4 * (1 - glow)
    base_b = 34 + 22 * (1 - yy) + 8 * glow
    radial = np.exp(-((xx - 0.5 - shift) ** 2 * 3.4 + (yy - 0.38) ** 2 * 2.2))
    rgb = np.stack([
        np.clip(base_r + radial * 28, 0, 255),
        np.clip(base_g + radial * 18, 0, 255),
        np.clip(base_b + radial * 10, 0, 255),
    ], axis=2).astype(np.uint8)
    image = Image.fromarray(rgb, "RGB").convert("RGBA")
    draw = ImageDraw.Draw(image, "RGBA")
    for spec in particle_spec():
        y = (spec["y"] - spec["speed"] * (key / 10)) % (H + 80) - 40
        x = spec["x"] + spec["drift"] * math.sin((key / 10) * 0.7 + spec["phase"])
        r = spec["r"]
        color = (232, 196, 120, 22) if spec["warm"] else (170, 196, 230, 18)
        draw.ellipse((x - r, y - r, x + r, y + r), fill=color)
    image = Image.alpha_composite(image, vignette_overlay())
    _BACKDROP_CACHE[key] = image
    if len(_BACKDROP_CACHE) > 24:
        oldest = min(_BACKDROP_CACHE)
        if oldest != key:
            _BACKDROP_CACHE.pop(oldest, None)
    return image.copy()


def spotlight_layer(cx, cy, bottle_w, bottle_h, dark=False):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer, "RGBA")
    halo_w = int(bottle_w * 0.92)
    halo_h = int(bottle_h * 0.78)
    if dark:
        inner = (214, 226, 245, 118)
        mid = (120, 150, 196, 70)
        outer = (70, 92, 140, 0)
    else:
        inner = (236, 206, 140, 96)
        mid = (168, 132, 72, 54)
        outer = (80, 60, 30, 0)
    for scale, color in ((1.35, outer), (1.05, mid), (0.62, inner)):
        draw.ellipse(
            (cx - halo_w * scale, cy - halo_h * scale, cx + halo_w * scale, cy + halo_h * scale),
            fill=color,
        )
    return layer.filter(ImageFilter.GaussianBlur(28))


def paste_reflection(canvas, sprite, cx, cy, max_bottom):
    """Short pedestal reflection. Fade out before cards and captions."""
    flipped = ImageOps.flip(sprite)
    band = max(18, min(int(sprite.height * 0.16), int(max_bottom - (cy + sprite.height / 2) - 4)))
    if band < 12:
        return
    crop = flipped.crop((0, 0, flipped.width, band))
    alpha = np.asarray(crop.split()[-1]).astype(np.float32)
    ramp = (1.0 - np.linspace(0.0, 1.0, crop.height, dtype=np.float32)) ** 1.4
    faded = np.clip(alpha * (0.22 * ramp)[:, None], 0, 255).astype(np.uint8)
    crop.putalpha(Image.fromarray(faded))
    top = int(cy + sprite.height / 2 - 2)
    canvas.paste(crop, (int(cx - sprite.width / 2), top), crop)


def draw_podium(draw, cx, cy, bottle_w):
    width = max(140, int(bottle_w * 0.58))
    y = int(cy + 2)
    draw.ellipse((cx - width, y, cx + width, y + 28), fill=(28, 32, 46, 120))
    draw.ellipse((cx - width + 22, y + 5, cx + width - 22, y + 22), outline=(224, 177, 90, 90), width=2)


def draw_progress(draw, t, duration, overlays=None):
    x0, x1 = SAFE_LEFT + 20, SAFE_RIGHT - 20
    y0, y1 = SAFE_TOP + 6, SAFE_TOP + 12
    draw.rounded_rectangle((x0, y0, x1, y1), radius=3, fill=(40, 48, 68, 220))
    filled = x0 + (x1 - x0) * min(1.0, max(0.0, t / max(duration, 0.01)))
    if filled > x0 + 4:
        draw.rounded_rectangle((x0, y0, filled, y1), radius=3, fill=GOLD)
    note(overlays, "progress", (x0, y0, x1, y1))


def draw_date_badge(draw, product, overlays=None):
    if not product.get("checked"):
        return
    label = f"Checked {product['checked']}"
    font = bold(28)
    width, height, box = text_size(draw, label, font, 0)
    pad_x, pad_y = 16, 8
    pill_w = width + pad_x * 2
    pill_h = height + pad_y * 2
    x0 = (W - pill_w) / 2
    y0 = DATE_TOP
    x1, y1 = x0 + pill_w, y0 + pill_h
    draw.rounded_rectangle((x0, y0, x1, y1), radius=14, fill=(10, 14, 24, 220), outline=GOLD, width=2)
    draw.text((x0 + pad_x - box[0], y0 + pad_y - box[1]), label, font=font, fill=CREAM)
    note(overlays, "date", (x0, y0, x1, y1))


def render_frame(product, bottle, aligned, t, beats, overlays=None):
    duration = beats["duration"]
    image = studio_backdrop(t, duration)
    cx, cy, scale = product_pose(bottle, t, beats)
    bottle_w = bottle.width * scale
    bottle_h = bottle.height * scale
    dark = bottle_luma(bottle) < 78
    image = Image.alpha_composite(image, spotlight_layer(cx, cy, bottle_w, bottle_h, dark=dark))
    draw_rgba = ImageDraw.Draw(image, "RGBA")
    if t < beats["hook_end"] or t >= beats["tail"]:
        reflect_limit = 1248
    elif t < beats["cta"]:
        reflect_limit = 856
    else:
        reflect_limit = 960
    draw_podium(draw_rgba, cx, cy + bottle_h / 2 - 8, bottle_w)
    sprite = paste_bottle(image, bottle, cx, cy, scale)
    paste_reflection(image, sprite, cx, cy, reflect_limit)

    draw = ImageDraw.Draw(image, "RGBA")
    draw_progress(draw, t, duration, overlays)
    draw_centered(draw, "ScentDealsDaily", SAFE_TOP + 22, bold(30), GOLD, stroke=3, overlays=overlays, name="brand")

    hook_in = ease_out(min(1.0, t / 0.32))
    show_hook = t < beats["hook_end"] or t >= beats["tail"]
    if show_hook:
        hook_y = 268 + int((1.0 - hook_in) * 18)
        draw_hook(draw, product, hook_y, overlays=overlays)
    elif t < beats["cta"]:
        draw_centered(draw, product["title"].upper(), 262, xbold(54), CREAM, stroke=4, overlays=overlays, name="title")
        draw_centered(draw, product["size_label"], 318, bold(32), MUTED, stroke=3, overlays=overlays, name="size")

    offers = product["offers"]
    order = sorted(offers, key=lambda row: -row["price"]) if product["format"] == "v2-question" else list(offers)
    appear = [beats["row1"], beats["row2"], beats["row3"]]
    if beats["hook_end"] <= t < beats["payoff"]:
        base_y = 868
        for index, row in enumerate(order[:3]):
            progress = row_progress(t, appear[index])
            gold = t >= beats["gold"] and row["store"] == product["low"]["store"]
            dim = t >= beats["gold"] and row["store"] != product["low"]["store"]
            y = base_y + index * 86
            if product["format"] == "v2-question" and t < appear[index]:
                continue
            draw_row(
                image, draw, row["store"], money(row["price"]), product["size_label"],
                y, progress,
                gold=gold, dim=dim, overlays=overlays,
            )
        if t >= beats["gold"]:
            draw_centered(
                draw,
                f"LOWEST WE CHECKED   {gap_label(product['gap'])} LESS",
                1132,
                bold(34),
                GOLD,
                stroke=3,
                overlays=overlays,
                name="lowest",
            )

    if beats["payoff"] <= t < beats["cta"]:
        pop = ease_out(min(1.0, (t - beats["payoff"]) / 0.28))
        y = 980 + int((1.0 - pop) * 16)
        draw_centered(draw, f"{product['short']}  {product['size_label']}", y, xbold(48), WHITE, stroke=4, overlays=overlays, name="payoff")
        draw_centered(
            draw,
            f"{money(product['low']['price'])} at {product['low']['store']}",
            y + 62,
            xbold(54),
            GOLD,
            stroke=4,
            overlays=overlays,
            name="payoff",
        )
        draw_centered(
            draw,
            f"{gap_label(product['gap'])} less than {product['high']['store']}",
            y + 128,
            bold(38),
            CREAM,
            stroke=3,
            overlays=overlays,
            name="payoff",
        )

    if beats["cta"] <= t < beats["tail"]:
        pop = ease_out(min(1.0, (t - beats["cta"]) / 0.28))
        y = 980 + int((1.0 - pop) * 16)
        draw_centered(draw, "Compare every store at", y, bold(42), CREAM, stroke=4, overlays=overlays, name="cta")
        draw_centered(draw, "scentdealsdaily.com", y + 52, xbold(62), GOLD, stroke=5, overlays=overlays, name="cta")
        draw_centered(draw, "link in bio", y + 122, bold(34), CREAM, stroke=3, overlays=overlays, name="cta")
        draw_centered(draw, "#ad  ·  Affiliate links may earn a commission", y + 168, bold(28), GOLD, stroke=3, overlays=overlays, name="cta")

    if t >= beats["cta"]:
        draw_centered(draw, "#ad", 1236, bold(26), GOLD, stroke=3, overlays=overlays, name="ad")

    draw_captions(draw, aligned, t, overlays=overlays)
    draw_date_badge(draw, product, overlays=overlays)
    return image.convert("RGB")


def mix_audio(voice, bed, pop, whoosh, out_wav, duration, voice_start, pop_times, whoosh_times):
    delays = "".join(
        f"[3:a]adelay={int(moment * 1000)}|{int(moment * 1000)},volume=0.22,aformat=channel_layouts=stereo[p{i}];"
        for i, moment in enumerate(pop_times)
    )
    whoosh_delays = "".join(
        f"[4:a]adelay={int(moment * 1000)}|{int(moment * 1000)},volume=0.16,aformat=channel_layouts=stereo[w{i}];"
        for i, moment in enumerate(whoosh_times)
    )
    pop_labels = "".join(f"[p{i}]" for i in range(len(pop_times)))
    whoosh_labels = "".join(f"[w{i}]" for i in range(len(whoosh_times)))
    pop_mix = (
        f"{pop_labels}amix=inputs={len(pop_times)}:duration=longest:normalize=0[pops];"
        if pop_times else "anullsrc=r=44100:cl=stereo,atrim=0:0.1[pops];"
    )
    whoosh_mix = (
        f"{whoosh_labels}amix=inputs={len(whoosh_times)}:duration=longest:normalize=0[whooshes];"
        if whoosh_times else "anullsrc=r=44100:cl=stereo,atrim=0:0.1[whooshes];"
    )
    vs = int(voice_start * 1000)
    filt = (
        f"[1:a]aformat=channel_layouts=stereo,apad=whole_dur={duration:.3f},volume=0.42[bedraw];"
        f"[0:a]adelay={vs}|{vs},aformat=channel_layouts=stereo,apad=whole_dur={duration:.3f},asplit=2[voice][vkey];"
        f"[bedraw][vkey]sidechaincompress=threshold=0.02:ratio=7:attack=30:release=280[bed];"
        + delays + whoosh_delays + pop_mix + whoosh_mix +
        f"[bed][voice][pops][whooshes]amix=inputs=4:duration=first:normalize=0,"
        f"loudnorm=I=-14:TP=-1.5:LRA=7,aresample=44100,"
        f"afade=t=out:st={max(0.0, duration - 0.12):.3f}:d=0.12[a]"
    )
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error",
        "-i", voice, "-i", bed, "-i", pop, "-i", pop, "-i", whoosh,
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
    for y in range(480, 1200, 4):
        for x in range(220, 860, 4):
            r, g, b = pixels[x, y]
            if abs(r - NAVY[0]) + abs(g - NAVY[1]) + abs(b - NAVY[2]) > 36:
                changed += 1
    return changed > 800, image


def verify(path):
    info = probe(path)
    duration = float(info["format"]["duration"])
    video = next(stream for stream in info["streams"] if stream["codec_type"] == "video")
    audio = [stream for stream in info["streams"] if stream["codec_type"] == "audio"]
    problems = []
    if not (MIN_SECONDS - 0.05 <= duration <= MAX_SECONDS + 0.05):
        problems.append(f"duration {duration:.2f}s outside 12-14s")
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


def overlay_problems(overlays):
    problems = []
    for name, (x0, y0, x1, y1) in overlays:
        if y0 < SAFE_TOP - 0.5:
            problems.append(f"{name} top {y0:.1f} above {SAFE_TOP}")
        if y1 > SAFE_BOTTOM + 0.5:
            problems.append(f"{name} bottom {y1:.1f} below {SAFE_BOTTOM}")
        if x0 < SAFE_LEFT - 0.5:
            problems.append(f"{name} left {x0:.1f} outside {SAFE_LEFT}")
        if x1 > SAFE_RIGHT + 0.5:
            problems.append(f"{name} right {x1:.1f} outside {SAFE_RIGHT}")
        if name == "caption" and (y0 < CAPTION_TOP - 1 or y1 > CAPTION_BOTTOM + 8):
            problems.append(f"caption band {y0:.1f}-{y1:.1f} left the lower-middle safe zone")
    return problems


def dummy_aligned(product, duration=13.0):
    units = product["captions"]
    aligned = []
    span = max(0.4, (duration - 0.2) / max(len(units), 1))
    t = 0.08
    for unit in units:
        aligned.append({"show": unit["show"], "start": t, "end": t + span * 0.92, "words": []})
        t += span
    return aligned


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
    if voice_len > MAX_SECONDS - 0.06:
        raise SystemExit(
            f"{product['file']}: voice {voice_len:.2f}s leaves no room inside {MAX_SECONDS:.0f}s"
        )
    duration = min(MAX_SECONDS, max(MIN_SECONDS, voice_len + 0.10))
    beats = scene_times(duration)
    bottle = load_bottle(product)
    overlays = []
    render_frame(product, bottle, aligned, 0.5, beats, overlays)
    problems = overlay_problems(overlays)
    if problems:
        raise SystemExit(f"{product['file']}: " + "; ".join(problems[:6]))
    bed = os.path.join(work, stem + "-bed.wav")
    pop = os.path.join(work, stem + "-pop.wav")
    whoosh = os.path.join(work, stem + "-whoosh.wav")
    mix = os.path.join(work, stem + "-mix.wav")
    synth_beat(bed, duration)
    synth_pop(pop)
    synth_whoosh(whoosh)
    pops = [beats["row1"], beats["row2"], beats["gold"], beats["cta"]]
    if len(product["offers"]) > 2:
        pops.append(beats["row3"])
    whooshes = [beats["hook_end"], beats["payoff"]]
    mix_audio(voice, bed, pop, whoosh, mix, duration, 0.0, pops, whooshes)
    out = os.path.join(out_dir, product["file"])
    encode(product, bottle, aligned, beats, mix, out)
    report = verify(out)
    if report["problems"]:
        raise SystemExit(f"{product['file']}: " + "; ".join(report["problems"]))
    print(
        f"wrote {out} ({report['duration']:.2f}s, {report['width']}x{report['height']}, "
        f"audio {report['audio']}, voice {voice_name} {rate}, first word {first_word:.2f}s)"
    )
    report["voice"] = voice_name
    report["rate"] = rate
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
