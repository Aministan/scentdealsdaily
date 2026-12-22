#!/usr/bin/env python3
"""Read the traffic channel off a CJ commission sid / shopperId.

The site stamps sid as "<channel>-<page sid>". The page sid is the existing
pagetype-slug-placement value (scripts/build.py make_sid). winners.json still
rolls orders up by SKU. That rollup does not store a channel, because one SKU
can sell from more than one channel and the older exports have no sid.

record_action appends one commission onto doc["sales"] with the parsed channel.
A sid that does not start with a known channel stores channel null. This module
does not request the CJ API or any click URL, and it does not rewrite the
rolled-up winners rows.
"""
from __future__ import annotations

import json
import os

CHANNELS = (
    "x",
    "pinterest",
    "tiktok",
    "youtube",
    "google",
    "bing",
    "facebook",
    "instagram",
    "reddit",
    "newsletter",
    "direct",
    "other",
    "ddg",
    "yahoo",
    "brave",
    "ecosia",
    "ai",
)
_CHANNEL_SET = frozenset(CHANNELS)
SID_MAX = 64
PLACEMENTS = ("cta", "table", "grid", "also", "link", "src")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WINNERS_PATH = os.path.join(ROOT, "data", "winners.json")


def channel_from_sid(sid):
    """Channel prefix, or None when the sid has none. Never guesses a channel."""
    if not isinstance(sid, str) or not sid:
        return None
    head, sep, _rest = sid.partition("-")
    token = head if sep else sid
    if token in _CHANNEL_SET:
        return token
    return None


def page_sid(sid):
    """Page sid after the channel prefix. An unstamped sid is returned whole."""
    if not isinstance(sid, str) or not sid:
        return ""
    if channel_from_sid(sid) is None:
        return sid
    _head, sep, rest = sid.partition("-")
    return rest if sep else ""


def _sid_value(action):
    if not isinstance(action, dict):
        return ""
    for key in ("shopperId", "shopper_id", "sid"):
        value = action.get(key)
        if isinstance(value, str) and value:
            return value
    return ""


def attach_channel(action):
    """Set action['channel'] from shopperId or sid. None when the prefix is absent."""
    if not isinstance(action, dict):
        raise TypeError("action must be a dict")
    action["channel"] = channel_from_sid(_sid_value(action))
    return action


def sale_message(action):
    """One line for a commission note. Includes the channel only when the sid had one."""
    if not isinstance(action, dict):
        raise TypeError("action must be a dict")
    sku = action.get("sku") or "sale"
    posted = action.get("posted") or action.get("eventDate") or ""
    channel = action.get("channel") if "channel" in action else channel_from_sid(_sid_value(action))
    parts = [str(sku)]
    if posted:
        parts.append(f"posted {posted}")
    sale = action.get("sale")
    commission = action.get("commission")
    if isinstance(sale, (int, float)) and not isinstance(sale, bool):
        parts.append(f"sale ${sale}")
    if isinstance(commission, (int, float)) and not isinstance(commission, bool):
        parts.append(f"commission ${commission}")
    if channel:
        parts.append(f"from {channel}")
    else:
        parts.append("channel unknown")
    return ", ".join(parts) + "."


def _sale_row(action):
    row = {
        "sku": action.get("sku"),
        "posted": action.get("posted") or action.get("eventDate"),
        "sale": action.get("sale"),
        "commission": action.get("commission"),
        "sid": _sid_value(action) or None,
        "channel": action.get("channel"),
    }
    commission_id = action.get("commissionId")
    if commission_id is None:
        commission_id = action.get("commission_id")
    if commission_id is not None:
        row["commissionId"] = commission_id
    return row


def record_action(doc, action):
    """Append one sale with its parsed channel. Leave winners[] numbers alone.

    A repeated commissionId is not added twice. An action with no channel prefix
    is stored with channel null. Returns the sale row.
    """
    if not isinstance(doc, dict):
        raise TypeError("winners document must be a dict")
    action = attach_channel(dict(action))
    sales = doc.get("sales")
    if not isinstance(sales, list):
        sales = []
        doc["sales"] = sales
    commission_id = action.get("commissionId")
    if commission_id is None:
        commission_id = action.get("commission_id")
    if commission_id is not None:
        for old in sales:
            if isinstance(old, dict) and old.get("commissionId") == commission_id:
                return old
    row = _sale_row(action)
    sales.append(row)
    return row


def load(path=WINNERS_PATH):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def save(doc, path=WINNERS_PATH):
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(doc, handle, indent=2)
        handle.write("\n")
