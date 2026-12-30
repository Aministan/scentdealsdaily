#!/usr/bin/env python3
"""Rebuild after ordinary price-check churn and require build.py to exit 0.

The daily refresh can mark the homepage hero unconfirmed, take a hub lead out
of stock, or drop a bottle. Those changes must not block publishing. This
script mutates a copy of data/deals.json, runs the build, then restores the
files the build writes. It does not request any URL.
"""
from __future__ import annotations

import copy
import datetime
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_FILES = (
    "data/deals.json",
    "data/published_fragrances.json",
    "data/bf_brand_pages.json",
    "docs/keywords.txt",
)


def fail(message):
    print(message, file=sys.stderr)
    raise SystemExit(1)


def load_json(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
        return json.load(fh)


def snapshot():
    saved = {}
    for rel in DATA_FILES:
        path = os.path.join(ROOT, rel)
        if os.path.isfile(path):
            with open(path, "rb") as fh:
                saved[rel] = fh.read()
    return saved


def restore(saved):
    for rel, blob in saved.items():
        path = os.path.join(ROOT, rel)
        with open(path, "wb") as fh:
            fh.write(blob)


def parse_checked(raw):
    text = str(raw or "")
    try:
        return datetime.datetime.strptime(text[:19], "%Y-%m-%dT%H:%M:%S")
    except ValueError:
        return None


def winner_orders():
    try:
        doc = load_json("data/winners.json")
    except (OSError, json.JSONDecodeError):
        return {}
    ranks = {}
    for row in doc.get("winners") or []:
        if not isinstance(row, dict):
            continue
        orders = row.get("orders")
        if not isinstance(orders, int):
            orders = row.get("orders_group_count") if isinstance(row.get("orders_group_count"), int) else 0
        for key in (row.get("sku"), row.get("slug")):
            if isinstance(key, str) and key:
                ranks[key] = max(ranks.get(key, 0), orders)
    return ranks


def deal_orders(deal, ranks):
    best = 0
    for key in (deal.get("sku"), deal.get("id")):
        if isinstance(key, str) and key:
            best = max(best, ranks.get(key, 0))
    return best


def verified_pct(deal):
    price = deal.get("price")
    if isinstance(price, bool) or not isinstance(price, (int, float)) or price <= 0:
        return 0
    best = 0
    for comp in deal.get("comps") or []:
        if not isinstance(comp, dict):
            continue
        other = comp.get("price")
        if isinstance(other, (int, float)) and not isinstance(other, bool) and other > price:
            best = max(best, int(round((1 - (price / other)) * 100)))
    was = deal.get("was")
    if best == 0 and isinstance(was, (int, float)) and not isinstance(was, bool) and was > price:
        best = int(round((1 - (price / was)) * 100))
    return best


def pick_hero(rows):
    scored = []
    for deal in rows:
        if not isinstance(deal, dict) or deal.get("in_stock") is False or not deal.get("url"):
            continue
        pct = verified_pct(deal)
        if pct <= 0:
            continue
        price = float(deal.get("price") or 0)
        scored.append((pct, -price, deal.get("id") or "", deal))
    if not scored:
        return None
    scored.sort(reverse=True)
    return scored[0][3]


def pick_hub_lead(rows, ranks, gender):
    pool = []
    for deal in rows:
        if not isinstance(deal, dict) or deal.get("in_stock") is False:
            continue
        if deal.get("retailer") != "FragranceShop" or deal.get("gender") != gender:
            continue
        if deal_orders(deal, ranks) <= 0:
            continue
        pool.append(deal)
    if not pool:
        return None
    pool.sort(key=lambda deal: (-deal_orders(deal, ranks), deal.get("price") or 0, deal.get("id") or ""))
    return pool[0]


def pick_drop(rows, reserved):
    prefer = (
        "fs-montblanc-legend-edt-6-7",
        "fs-mm-jazz-club-edt-3-4",
        "fs-ck-eternity-air-men-edt-3-4",
    )
    by_id = {deal.get("id"): deal for deal in rows if isinstance(deal, dict)}
    for deal_id in prefer:
        if deal_id in by_id and deal_id not in reserved:
            return by_id[deal_id]
    for deal in rows:
        if isinstance(deal, dict) and deal.get("id") and deal.get("id") not in reserved:
            return deal
    return None


def stale_stamp(feed):
    feed_dt = parse_checked(feed) or datetime.datetime(2026, 12, 29, 18, 49, 47)
    return (feed_dt - datetime.timedelta(hours=30)).strftime("%Y-%m-%dT%H:%M:%SZ")


def run_build():
    env = os.environ.copy()
    env["SITE_URL"] = env.get("SITE_URL") or "https://scentdealsdaily.com"
    env["PATH_PREFIX"] = env.get("PATH_PREFIX") or ""
    return subprocess.run(
        [sys.executable, os.path.join(ROOT, "scripts", "build.py")],
        cwd=ROOT,
        env=env,
    )


def main():
    saved = snapshot()
    try:
        doc = load_json("data/deals.json")
        rows = doc.get("deals")
        if not isinstance(rows, list) or not rows:
            fail("data/deals.json has no deals to mutate")
        ranks = winner_orders()
        hero = pick_hero(rows)
        hub = pick_hub_lead(rows, ranks, "men") or pick_hub_lead(rows, ranks, "women")
        reserved = {deal.get("id") for deal in (hero, hub) if isinstance(deal, dict)}
        dropped = pick_drop(rows, reserved)
        if not hero or not hub or not dropped:
            fail("could not find a homepage hero, a hub lead, and a bottle to drop")
        mutated = copy.deepcopy(doc)
        stamp = stale_stamp(doc.get("updated"))
        changed = []
        kept = []
        for deal in mutated["deals"]:
            if deal.get("id") == hero.get("id"):
                deal["checked"] = stamp
                changed.append(f"hero {deal['id']} not fresh")
            elif deal.get("id") == hub.get("id"):
                deal["in_stock"] = False
                changed.append(f"hub lead {deal['id']} out of stock")
            elif deal.get("id") != dropped.get("id"):
                kept.append(deal)
        mutated["deals"] = kept
        changed.append(f"dropped {dropped.get('id')}")
        with open(os.path.join(ROOT, "data", "deals.json"), "w", encoding="utf-8") as fh:
            json.dump(mutated, fh, indent=1)
            fh.write("\n")
        print("data churn:", "; ".join(changed))
        built = run_build()
        if built.returncode != 0:
            fail(f"build.py exited {built.returncode} after ordinary data churn")
        print("data churn: build.py exited 0")
    finally:
        restore(saved)
        rebuilt = run_build()
        if rebuilt.returncode != 0:
            fail(f"build.py exited {rebuilt.returncode} after restoring the original deals")
        print("data churn: original deals restored and rebuilt")
    return 0


if __name__ == "__main__":
    sys.exit(main())
