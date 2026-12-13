#!/usr/bin/env python3
"""Christmas shipping lines from data/shipping.json.

The file is a quote of each store's own page. This module does not invent a
date, and it does not request any URL. A missing merchant, a missing file, or
a deadline that has passed returns an empty line.
"""
from __future__ import annotations

import datetime
import html
import json
import os

try:
    from zoneinfo import ZoneInfo
    ET = ZoneInfo("America/New_York")
except Exception:
    ET = datetime.timezone(datetime.timedelta(hours=-5))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "data", "shipping.json")
_CHECKED = "%b %-d, %Y"


def load(path=PATH):
    try:
        doc = json.load(open(path, encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"merchants": []}
    if not isinstance(doc, dict):
        return {"merchants": []}
    merchants = doc.get("merchants")
    if not isinstance(merchants, list):
        doc["merchants"] = []
    return doc


def _now(now=None):
    if now is None:
        return datetime.datetime.now(ET)
    if now.tzinfo is None:
        return now.replace(tzinfo=ET)
    return now.astimezone(ET)


def _parse(raw):
    if not isinstance(raw, str) or not raw.strip():
        return None
    try:
        dt = datetime.datetime.fromisoformat(raw.strip())
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=ET)
    return dt.astimezone(ET)


def _checked_label(raw):
    text = str(raw or "").strip()
    if len(text) >= 10:
        try:
            day = datetime.date.fromisoformat(text[:10])
        except ValueError:
            day = None
        if day:
            return f"{day:%b} {day.day}, {day.year}"
    return text


def merchant_row(name, doc=None):
    if not name:
        return None
    doc = doc if isinstance(doc, dict) else load()
    for row in doc.get("merchants") or []:
        if isinstance(row, dict) and row.get("merchant") == name:
            return row
    return None


def _hide_after(doc):
    raw = (doc or {}).get("hide_after") or "2026-12-25T23:59:59-05:00"
    return _parse(raw) or datetime.datetime(2026, 12, 25, 23, 59, 59, tzinfo=ET)


def open_deadlines(name, now=None, doc=None):
    """Published deadlines that have not passed, earliest first. Empty when the season is over."""
    doc = doc if isinstance(doc, dict) else load()
    now = _now(now)
    if now > _hide_after(doc):
        return []
    row = merchant_row(name, doc)
    if not row:
        return []
    open_rows = []
    for item in row.get("deadlines") or []:
        if not isinstance(item, dict):
            continue
        when = _parse(item.get("order_by"))
        label = str(item.get("label") or "").strip()
        if when is None or not label or now > when:
            continue
        open_rows.append((when, item))
    open_rows.sort(key=lambda pair: (pair[0], pair[1].get("method") or ""))
    return [item for _when, item in open_rows]


def line_html(name, now=None, doc=None):
    """One sentence for the lead Buy button. Empty when this store published no open date."""
    try:
        import links
        doc = doc if isinstance(doc, dict) else load()
        row = merchant_row(name, doc)
        if not row:
            return ""
        source = str(row.get("source") or "").strip()
        if not source.startswith("https://") or links.is_tracking_url(source) or links.is_internal_redirect(source):
            return ""
        current = open_deadlines(name, now=now, doc=doc)
        if not current:
            return ""
        item = current[0]
        label = str(item.get("label") or "").strip()
        method = str(item.get("method") or "").strip()
        if method and method.lower() not in label.lower() and "deadline" not in method.lower():
            shown = f"{label} for {method}"
        else:
            shown = label
        checked = _checked_label(row.get("checked") or doc.get("checked"))
        if not shown or not checked:
            return ""
        merchant = html.escape(str(row.get("merchant") or name))
        return (
            "<p class='meta xmas-ship'>Christmas delivery: order by "
            f"{html.escape(shown)} (per <a href='{html.escape(source, quote=True)}' rel='noopener'>"
            f"{merchant} shipping page</a>, checked {html.escape(checked)}).</p>"
        )
    except Exception:
        return ""


def deadline_open(item, now=None, doc=None):
    when = _parse((item or {}).get("order_by"))
    if when is None:
        return False
    now = _now(now)
    doc = doc if isinstance(doc, dict) else load()
    return now <= when and now <= _hide_after(doc)


if __name__ == "__main__":
    doc = load()
    names = [row.get("merchant") for row in doc.get("merchants") or [] if isinstance(row, dict)]
    for required in ("FragranceShop", "FragranceNet", "Perfumania", "eCosmetics", "HottPerfume"):
        if required not in names:
            raise SystemExit(f"shipping.json is missing {required}")
    early = datetime.datetime(2026, 12, 13, 12, 0, tzinfo=ET)
    if "December 15" not in line_html("Perfumania", now=early):
        raise SystemExit("Perfumania line missing on Dec 13")
    if line_html("FragranceShop", now=early) or line_html("eCosmetics", now=early):
        raise SystemExit("a store with no holiday date produced a line")
    if line_html("", now=early) or line_html("Nobody", now=early):
        raise SystemExit("a missing merchant produced a line")
    after_pm = datetime.datetime(2026, 12, 15, 16, 0, tzinfo=ET)
    if line_html("Perfumania", now=after_pm):
        raise SystemExit("Perfumania line stayed up after 3 p.m. on Dec 15")
    christmas = datetime.datetime(2026, 12, 26, 0, 1, tzinfo=ET)
    if line_html("HottPerfume", now=christmas) or line_html("FragranceNet", now=christmas):
        raise SystemExit("a line stayed up after December 25")
    fn = line_html("FragranceNet", now=early)
    if "December 20" not in fn or "Express" not in fn:
        raise SystemExit(f"FragranceNet line should be the earlier Express date: {fn}")
    later = datetime.datetime(2026, 12, 20, 13, 0, tzinfo=ET)
    fn_later = line_html("FragranceNet", now=later)
    if "December 21" not in fn_later or "Overnight" not in fn_later:
        raise SystemExit(f"FragranceNet should move to Overnight after the Express cutoff: {fn_later}")
    hp = line_html("HottPerfume", now=early)
    if "December 19" not in hp or "Standard" not in hp:
        raise SystemExit(f"HottPerfume line should be the standard date: {hp}")
    print("shipping: 5 merchants, lines hide after each date and after Dec 25")
