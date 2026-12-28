#!/usr/bin/env python3
"""Flag new-format videos whose on-screen price no longer matches the feed.

Reads site/media/videos/manifest.json (SKU, store, and the price baked into
each file) and data/deals.json. Writes data/stale-videos.json. Posting should
skip every path in `stale`.

--rerender builds a fresh short when ffmpeg and edge-tts are available and the
feed has a price checked within 48 hours at an allowed store. A video with no
current price stays in the stale list. A render failure stays in the list too,
and does not stop the others.

The daily refresh runs this after scripts/refresh.py. The site deploy still
proceeds when re-render is unavailable: the stale list is the machine-readable
skip file.
"""
import argparse
import datetime
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_newformat_videos as videos
import render_v2_videos as v2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STALE_PATH = os.path.join(ROOT, "data", "stale-videos.json")


def now_stamp(moment):
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def baked_row(manifest, spec):
    for row in manifest.get("videos") or []:
        if row.get("file") == spec["file"]:
            return row
    return None


def seed_legacy(manifest, moment):
    """Record the price already on screen for a file the manifest does not list."""
    have = {row.get("file") for row in manifest.get("videos") or []}
    added = False
    for spec in videos.SPECS:
        if spec["file"] in have:
            continue
        if not os.path.isfile(os.path.join(videos.OUT_DIR, spec["file"])):
            continue
        entry = videos.legacy_entry(spec)
        if not entry:
            continue
        manifest["videos"].append(entry)
        added = True
    if added:
        videos.write_manifest(manifest["videos"], manifest.get("updated") or now_stamp(moment))
    return manifest


def classify(spec, feed, baked, moment):
    product, reason = videos.resolve(spec, feed, moment)
    exists = os.path.isfile(os.path.join(videos.OUT_DIR, spec["file"]))
    baked_price = None
    baked_store = None
    if baked and baked.get("price") is not None:
        baked_price = round(float(baked["price"]), 2)
        baked_store = baked.get("store")
    row = {
        "file": spec["file"],
        "path": f"site/media/videos/{spec['file']}",
        "sku": spec["sku"],
        "deal_id": spec["deal_id"],
        "store": baked_store,
        "baked_price": baked_price,
        "feed_price": product["price_value"] if product else None,
        "feed_store": product["store"] if product else None,
        "feed_checked": product["checked_iso"] if product else None,
    }
    reasons = []
    if not exists:
        reasons.append("video file missing")
    if product is None:
        reasons.append(reason or "no current feed price within 48h")
    else:
        if not exists or baked_price is None or videos.cents(baked_price) != videos.cents(product["price_value"]):
            reasons.append("baked price does not match the feed")
        if not exists or baked_store != product["store"]:
            reasons.append("baked store does not match the feed")
    if reasons:
        # A missing file is one problem. Don't also say the price mismatches itself.
        if not exists:
            reasons = [item for item in reasons if item not in (
                "baked price does not match the feed",
                "baked store does not match the feed",
            )] or ["video file missing"]
        row["reason"] = "; ".join(dict.fromkeys(reasons))
        row["stale"] = True
    else:
        row["stale"] = False
    row["can_render"] = product is not None
    return row


def classify_v2(spec, feed, baked, moment):
    """A v2 short is stale when any on-screen store price no longer matches."""
    product, reason = v2.resolve(spec, feed, moment)
    exists = os.path.isfile(os.path.join(videos.OUT_DIR, spec["file"]))
    baked_offers = {}
    if baked:
        for row in baked.get("offers") or []:
            if row.get("store") and row.get("price") is not None:
                baked_offers[row["store"]] = round(float(row["price"]), 2)
    row = {
        "file": spec["file"],
        "path": f"site/media/videos/{spec['file']}",
        "sku": spec["sku"],
        "deal_id": spec["deal_id"],
        "store": (baked or {}).get("store"),
        "baked_price": (baked or {}).get("price"),
        "feed_price": product["price_value"] if product else None,
        "feed_store": product["store"] if product else None,
        "feed_checked": product["checked_iso"] if product else None,
    }
    reasons = []
    if not exists:
        reasons.append("video file missing")
    if product is None:
        reasons.append(reason or "no current feed price within 48h")
    else:
        live = {item["store"]: item["price"] for item in product["offers"]}
        if not baked_offers:
            reasons.append("baked comparison prices missing")
        elif baked_offers != live:
            reasons.append("baked price does not match the feed")
        if baked and baked.get("store") and baked.get("store") != product["store"]:
            reasons.append("baked store does not match the feed")
    if reasons:
        if not exists:
            reasons = [item for item in reasons if item not in (
                "baked price does not match the feed",
                "baked store does not match the feed",
                "baked comparison prices missing",
            )] or ["video file missing"]
        row["reason"] = "; ".join(dict.fromkeys(reasons))
        row["stale"] = True
    else:
        row["stale"] = False
    row["can_render"] = product is not None
    return row


def render_v2_one(spec, feed, moment):
    product, reason = v2.resolve(spec, feed, moment)
    if product is None:
        return False, reason or "no current feed price within 48h"
    try:
        with tempfile.TemporaryDirectory(prefix="sdd-v2-") as work:
            v2.render_product(product, work, v2.OUT_DIR)
        v2.record_render(product, now_stamp(moment))
    except (Exception, SystemExit) as exc:
        return False, f"rerender failed: {exc}"
    return True, None


def render_one(spec, feed, moment):
    product, reason = videos.resolve(spec, feed, moment)
    if product is None:
        return False, reason or "no current feed price within 48h"
    try:
        with tempfile.TemporaryDirectory(prefix="sdd-video-") as work:
            videos.render_product(product, work, videos.OUT_DIR)
        videos.record_render(product, now_stamp(moment))
    except (Exception, SystemExit) as exc:
        return False, f"rerender failed: {exc}"
    return True, None


def tools_ready():
    return bool(videos._tool("ffmpeg") and videos._tool("ffprobe") and videos._tool("edge-tts"))


def write_stale(payload):
    with open(STALE_PATH, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2)
        handle.write("\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rerender", action="store_true")
    args = parser.parse_args()
    moment = datetime.datetime.now(datetime.timezone.utc)
    feed = videos.load_feed()
    manifest = seed_legacy(videos.load_manifest(), moment)
    baked = {row.get("file"): row for row in manifest.get("videos") or []}
    rows = [classify(spec, feed, baked.get(spec["file"]), moment) for spec in videos.SPECS]
    rows.extend(
        classify_v2(spec, feed, baked.get(spec["file"]), moment)
        for spec in v2.SPECS
        if not spec.get("backup") or os.path.isfile(os.path.join(videos.OUT_DIR, spec["file"]))
    )
    known = {spec["file"] for spec in videos.SPECS} | {spec["file"] for spec in v2.SPECS}
    if os.path.isdir(videos.OUT_DIR):
        for name in sorted(os.listdir(videos.OUT_DIR)):
            if (name.endswith("-newformat.mp4") or name.endswith("-v2.mp4")) and name not in known:
                rows.append({
                    "file": name,
                    "path": f"site/media/videos/{name}",
                    "sku": None,
                    "deal_id": None,
                    "store": None,
                    "baked_price": None,
                    "feed_price": None,
                    "feed_store": None,
                    "feed_checked": None,
                    "reason": "video is not in the price manifest",
                    "stale": True,
                    "can_render": False,
                })
    rerender = "not requested"
    if args.rerender:
        if not tools_ready():
            rerender = "skipped: ffmpeg, ffprobe, or edge-tts is not installed"
        else:
            rerender = "ran"
            for spec in videos.SPECS:
                current = next(row for row in rows if row["file"] == spec["file"])
                if not current["stale"] or not current["can_render"]:
                    continue
                ok, err = render_one(spec, feed, moment)
                if not ok:
                    current["reason"] = err
                    print(f"keep stale {spec['file']}: {err}")
            for spec in v2.SPECS:
                current = next((row for row in rows if row["file"] == spec["file"]), None)
                if current is None or not current["stale"] or not current["can_render"]:
                    continue
                if spec.get("backup") and not os.path.isfile(os.path.join(videos.OUT_DIR, spec["file"])):
                    continue
                ok, err = render_v2_one(spec, feed, moment)
                if not ok:
                    current["reason"] = err
                    print(f"keep stale {spec['file']}: {err}")
            manifest = videos.load_manifest()
            baked = {row.get("file"): row for row in manifest.get("videos") or []}
            rows = [classify(spec, feed, baked.get(spec["file"]), moment) for spec in videos.SPECS]
            rows.extend(
                classify_v2(spec, feed, baked.get(spec["file"]), moment)
                for spec in v2.SPECS
                if not spec.get("backup") or os.path.isfile(os.path.join(videos.OUT_DIR, spec["file"]))
            )
            known_now = {row["file"] for row in rows}
            if os.path.isdir(videos.OUT_DIR):
                for name in sorted(os.listdir(videos.OUT_DIR)):
                    if (name.endswith("-newformat.mp4") or name.endswith("-v2.mp4")) and name not in known_now:
                        rows.append({
                            "file": name,
                            "path": f"site/media/videos/{name}",
                            "sku": None,
                            "deal_id": None,
                            "store": None,
                            "baked_price": None,
                            "feed_price": None,
                            "feed_store": None,
                            "feed_checked": None,
                            "reason": "video is not in the price manifest",
                            "stale": True,
                            "can_render": False,
                        })
    stale = []
    for row in rows:
        if not row["stale"]:
            continue
        item = {key: row[key] for key in (
            "file", "path", "sku", "deal_id", "store", "baked_price",
            "feed_price", "feed_store", "feed_checked", "reason",
        )}
        stale.append(item)
    payload = {
        "updated": now_stamp(moment),
        "feed_updated": feed.get("updated"),
        "max_age_hours": 48,
        "rerender": rerender,
        "stale": stale,
    }
    write_stale(payload)
    print(f"wrote {STALE_PATH} ({len(stale)} stale, rerender {rerender})")
    for item in stale:
        print(f"  {item['file']}: {item['reason']}")


if __name__ == "__main__":
    main()
