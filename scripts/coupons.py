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
    if row.get("merchant") != "HottPerfume" or row.get("code") != "SCENTDEALS":
        return False
    try:
        import hott_coupon
        coupon = hott_coupon.load()
    except Exception:
        return False
    return not coupon or coupon.get("code") != "SCENTDEALS"


def live(now=None, path=PATH):
    out = []
    for row in load(path):
        code = str(row.get("code") or "").strip()
        terms = str(row.get("terms") or "").strip()
        merchant = str(row.get("merchant") or "").strip()
        if not code or not terms or not merchant:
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
    if coupon:
        if len(rows) != 1 or rows[0].get("code") != "SCENTDEALS":
            raise SystemExit(f"expected the HottPerfume code, got {rows}")
        if rows[0].get("terms") != "Extra 10% off orders of $50 or more":
            raise SystemExit("terms drifted")
        if rows[0].get("expires"):
            raise SystemExit("the seed code has no expiry; do not invent one")
    elif rows:
        raise SystemExit(f"ended HottPerfume coupon still listed: {rows}")
    past = datetime.datetime(2026, 12, 31, 12, tzinfo=ET)
    sample = {"merchant": "HottPerfume", "code": "OLD", "terms": "A real code", "expires": "2026-12-01"}
    if not _expired(sample, past):
        raise SystemExit("an expired code was kept")
    sample["expires"] = ""
    if _expired(sample, past):
        raise SystemExit("a blank expiry was treated as expired")
    print("coupons: live rows only, expired rows hide")
