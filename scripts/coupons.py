#!/usr/bin/env python3
"""Coupon rows in data/coupons.json. Expired rows are omitted. Nothing is invented."""
from __future__ import annotations

import datetime
import json
import os

try:
    from zoneinfo import ZoneInfo
    ET = ZoneInfo("America/New_York")
except Exception:
    ET = datetime.timezone(datetime.timedelta(hours=-5))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "data", "coupons.json")


def load(path=PATH):
    try:
        doc = json.load(open(path, encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    rows = doc.get("coupons") if isinstance(doc, dict) else None
    if not isinstance(rows, list):
        return []
    return [row for row in rows if isinstance(row, dict)]


def _now(now=None):
    if now is None:
        return datetime.datetime.now(ET)
    if now.tzinfo is None:
        return now.replace(tzinfo=ET)
    return now.astimezone(ET)


def _expired(row, now):
    raw = str(row.get("expires") or "").strip()
    if not raw:
        return False
    try:
        if len(raw) == 10:
            end = datetime.datetime.fromisoformat(raw + "T23:59:59")
            end = end.replace(tzinfo=ET)
        else:
            end = datetime.datetime.fromisoformat(raw)
            if end.tzinfo is None:
                end = end.replace(tzinfo=ET)
    except ValueError:
        return False
    return _now(now) > end.astimezone(ET)


def _config_blocks(row):
    """The HottPerfume switch in data/config.json still turns this code off."""
    if row.get("merchant") != "HottPerfume":
        return False
    try:
        import hott_coupon
        coupon = hott_coupon.load()
    except Exception:
        return False
    return not coupon or coupon.get("code") != row.get("code")


def live(now=None, path=PATH):
    out = []
    for row in load(path):
        code = str(row.get("code") or "").strip()
        terms = str(row.get("terms") or "").strip()
        merchant = str(row.get("merchant") or "").strip()
        no_code = bool(row.get("no_code"))
        if not terms or not merchant:
            continue
        if not code and not no_code:
            continue
        if code and no_code:
            continue
        if _expired(row, now) or _config_blocks(row):
            continue
        out.append(row)
    return out


def checked_label(raw):
    text = str(raw or "").strip()
    if len(text) >= 10:
        try:
            day = datetime.date.fromisoformat(text[:10])
        except ValueError:
            return text
        return f"{day:%b} {day.day}, {day.year}"
    return text


if __name__ == "__main__":
    rows = live()
    import hott_coupon
    coupon = hott_coupon.load()
    hott = [row for row in rows if row.get("merchant") == "HottPerfume"]
    fragrance_net = [row for row in rows if row.get("merchant") == "FragranceNet"]
    if coupon:
        if len(hott) != 1 or hott[0].get("code") != coupon.get("code"):
            raise SystemExit(f"expected the HottPerfume code, got {rows}")
        if hott[0].get("terms") != "Extra 10% off orders of $50 or more":
            raise SystemExit("terms drifted")
        if hott[0].get("expires"):
            raise SystemExit("the seed code has no expiry; do not invent one")
    elif hott:
        raise SystemExit(f"ended HottPerfume coupon still listed: {hott}")
    live_fn = datetime.datetime(2027, 1, 13, 12, tzinfo=ET)
    hidden_fn = datetime.datetime(2027, 1, 14, 0, 0, tzinfo=ET)
    fn_live = [row for row in live(live_fn) if row.get("merchant") == "FragranceNet"]
    fn_hidden = [row for row in live(hidden_fn) if row.get("merchant") == "FragranceNet"]
    if len(fn_live) != 1 or fn_live[0].get("terms") != "$25 OFF your purchase of $100 or more":
        raise SystemExit(f"expected the FragranceNet $25 coupon through Jan 13, got {fn_live}")
    if fn_live[0].get("code"):
        raise SystemExit("FragranceNet coupon must not invent a code")
    if fn_live[0].get("expires") != "2027-01-13":
        raise SystemExit("FragranceNet coupon expiry drifted")
    if fn_hidden:
        raise SystemExit("FragranceNet coupon stayed up after Jan 13, 2027")
    if fragrance_net and fragrance_net[0].get("terms") != "$25 OFF your purchase of $100 or more":
        raise SystemExit("FragranceNet terms drifted")
    past = datetime.datetime(2026, 12, 31, 12, tzinfo=ET)
    sample = {"merchant": "HottPerfume", "code": "OLD", "terms": "A real code", "expires": "2026-12-01"}
    if not _expired(sample, past):
        raise SystemExit("an expired code was kept")
    sample["expires"] = ""
    if _expired(sample, past):
        raise SystemExit("a blank expiry was treated as expired")
    print("coupons: live rows only, expired rows hide")
