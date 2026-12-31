"""Shipping notes from data/stores.json. Values come from each store's own page."""
from __future__ import annotations

import html
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "data", "stores.json")


def load(path=PATH):
    try:
        doc = json.load(open(path, encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"stores": []}
    if not isinstance(doc, dict):
        return {"stores": []}
    stores = doc.get("stores")
    if not isinstance(stores, list):
        doc["stores"] = []
    return doc


def row(name, doc=None):
    doc = doc if isinstance(doc, dict) else load()
    for item in doc.get("stores") or []:
        if isinstance(item, dict) and item.get("merchant") == name:
            return item
    return None


def note_html(name, price=None, doc=None):
    item = row(name, doc)
    if not item:
        return ""
    note = str(item.get("note") or "").strip()
    if not note:
        threshold = item.get("free_shipping_over")
        if isinstance(threshold, (int, float)) and not isinstance(threshold, bool):
            note = f"Free shipping on orders over ${threshold:g}"
    if not note:
        return ""
    return f"<p class='meta ship-note'>{html.escape(note)}</p>"
