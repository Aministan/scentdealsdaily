#!/usr/bin/env python3
"""One stock/freshness rule for site and social rows.

A row is only ``in_stock`` when the latest feed actually checked it: its
checked time is within 24 hours of the feed time and no kept/blocked flag is
present. Rows copied forward after a blocked or failed fetch, and rows older
than that window, are ``unknown`` -- their last price may still be shown with
its real checked date, but they are not current deals, carry no InStock
schema, and are not social-eligible. ``out_of_stock`` is reserved for a row
the retailer check verified as out of stock (``in_stock`` is False or an
explicit out-of-stock state); a blocked fetch never becomes out of stock.
"""
from __future__ import annotations

import datetime
import re

IN_STOCK = "in_stock"
OUT_OF_STOCK = "out_of_stock"
UNKNOWN = "unknown"
# The daily refresh stamps fresh lead rows at the feed time; matched
# comparison checks the same cycle can be hours earlier. A row kept from a
# previous cycle is more than a day behind the feed.
FEED_WINDOW_H = 24
DISPLAY_HIDE_H = 72


def parse_checked(raw):
    m = re.match(r"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})Z", str(raw or ""))
    if not m:
        return None
    return datetime.datetime.strptime(m.group(1), "%Y-%m-%dT%H:%M:%S").replace(
        tzinfo=datetime.timezone.utc
    )


def state(row, feed_updated=None, now=None):
    """in_stock, out_of_stock, or unknown for one deal/offer row."""
    if not isinstance(row, dict):
        return UNKNOWN
    explicit = str(row.get("stock_state") or "").strip().lower()
    if row.get("in_stock") is False or explicit in (OUT_OF_STOCK, "oos", "missing", "404"):
        return OUT_OF_STOCK
    if explicit in (UNKNOWN, "blocked", "transient") or row.get("price_kept"):
        return UNKNOWN
    checked = parse_checked(row.get("checked"))
    if checked is None:
        return UNKNOWN
    now = now or datetime.datetime.now(datetime.timezone.utc)
    if (now - checked).total_seconds() / 3600.0 > DISPLAY_HIDE_H:
        return UNKNOWN
    feed = parse_checked(feed_updated) if isinstance(feed_updated, str) else feed_updated
    behind_feed = feed is not None and (feed - checked).total_seconds() / 3600.0 > FEED_WINDOW_H
    # A merchant check that recorded in_stock stays confirmed inside the 72-hour
    # display window. The 24-hour feed window still marks a copied-forward row
    # with no stock flag as unknown.
    if behind_feed and row.get("in_stock") is not True:
        return UNKNOWN
    if row.get("in_stock") is True:
        return IN_STOCK
    if behind_feed:
        return UNKNOWN
    return IN_STOCK


def is_fresh(row, feed_updated=None, now=None, max_age_h=None):
    """True only for a verified in-stock row, optionally within max_age_h of now."""
    if state(row, feed_updated, now) != IN_STOCK:
        return False
    if max_age_h is None:
        return True
    checked = parse_checked(row.get("checked"))
    now = now or datetime.datetime.now(datetime.timezone.utc)
    age = (now - checked).total_seconds() / 3600.0
    return 0 <= age <= max_age_h
