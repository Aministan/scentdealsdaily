#!/usr/bin/env python3
"""Comparison-rule checks for social deal graphics. Does not open any URL."""
from __future__ import annotations

import datetime
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import social_graphics as sg

NOW = datetime.datetime(2026, 12, 31, 18, 0, tzinfo=datetime.timezone.utc)
CHECKED = "2026-12-30T23:10:20Z"


def fail(message):
    print(message, file=sys.stderr)
    raise SystemExit(1)


def deal(**kwargs):
    row = {
        "id": "fs-sample",
        "sku": "FS1",
        "brand": "Versace",
        "name": "Eros Flame Cologne",
        "size": "3.4 oz.",
        "price": 80.00,
        "was": 200.00,
        "pct_off": 60,
        "retailer": "FragranceShop",
        "url": "https://www.fragranceshop.com/product/eros-flame/",
        "checked": CHECKED,
        "in_stock": True,
        "comps": [],
    }
    row.update(kwargs)
    return row


def offer_of(row):
    offer = sg.featured_offer(row, NOW)
    if not offer:
        fail("expected a current verified offer")
    return offer


def test_ignores_list_and_was_fields():
    row = deal(comps=[{
        "retailer": "Perfumania",
        "price": 80.00,
        "size": "3.4 oz.",
        "checked": CHECKED,
        "url": "https://www.perfumania.com/products/eros",
    }])
    comparison = sg.choose_comparison(row, offer_of(row), [], NOW)
    if comparison is not None:
        fail(f"list/was/compare-at leaked into the comparison: {comparison}")
    history = [{"sku": "FS1", "merchant": "FragranceShop", "price": 80.00, "date": "2026-12-20"}]
    comparison = sg.choose_comparison(row, offer_of(row), history, NOW)
    if comparison is not None:
        fail("an equal earlier price was treated as a drop")


def test_same_store_higher_earlier_price():
    row = deal()
    history = [
        {"sku": "FS1", "merchant": "FragranceShop", "price": 100.00, "date": "2026-12-24"},
        {"sku": "FS1", "merchant": "Perfumania", "price": 140.00, "date": "2026-12-24"},
        {"sku": "OTHER", "merchant": "FragranceShop", "price": 190.00, "date": "2026-12-24"},
        {"sku": "FS1", "merchant": "FragranceShop", "price": 80.00, "date": "2026-12-30"},
    ]
    comparison = sg.choose_comparison(row, offer_of(row), history, NOW)
    if not comparison or comparison.get("kind") != "was":
        fail(f"expected a same-store earlier price, got {comparison}")
    if comparison["price"] != 100.00 or comparison["store"] != "FragranceShop":
        fail(f"same-store comparison used the wrong price: {comparison}")
    if "FragranceShop" not in comparison["label"] or "Dec 24" not in comparison["label"]:
        fail(f"same-store label missing store or date: {comparison}")
    if comparison.get("badge") is not True or comparison.get("pct") < 10:
        fail(f"20% same-store drop should show a badge: {comparison}")


def test_badge_only_for_same_store_drop_of_at_least_10():
    row = deal(price=90.50)
    history = [{"sku": "FS1", "merchant": "FragranceShop", "price": 100.00, "date": "2026-12-24"}]
    small = sg.choose_comparison(row, offer_of(row), history, NOW)
    if not small or small.get("kind") != "was":
        fail(f"expected a same-store was price for a small drop, got {small}")
    if small.get("badge") or small.get("pct", 0) >= 10:
        fail(f"a drop under 10% must not get a badge: {small}")

    row = deal(price=90.00)
    exact = sg.choose_comparison(row, offer_of(row), history, NOW)
    if not exact or exact.get("badge") is not True or exact.get("pct") != 10:
        fail(f"a 10% same-store drop should show a badge: {exact}")

    row = deal(price=80.00, comps=[{
        "retailer": "Perfumania",
        "price": 140.00,
        "size": "3.4 oz.",
        "checked": CHECKED,
        "url": "https://www.perfumania.com/products/eros",
    }])
    elsewhere = sg.choose_comparison(row, offer_of(row), [], NOW)
    if not elsewhere or elsewhere.get("kind") != "elsewhere":
        fail(f"expected Elsewhere when history has no same-store drop, got {elsewhere}")
    if elsewhere.get("badge"):
        fail("Elsewhere comparisons must not show a percentage badge")
    if elsewhere.get("store") != "Perfumania" or elsewhere.get("price") != 140.00:
        fail(f"Elsewhere used the wrong live price: {elsewhere}")


def test_elsewhere_requires_same_size_and_live_check():
    row = deal(comps=[
        {"retailer": "Perfumania", "price": 140.00, "size": "6.7 oz.", "checked": CHECKED,
         "url": "https://www.perfumania.com/products/eros-67"},
        {"retailer": "FragranceNet", "price": 150.00, "size": "3.4 oz.",
         "checked": "2026-12-20T15:10:56Z",
         "url": "https://www.fragrancenet.com/cologne/versace/eros"},
        {"retailer": "HottPerfume", "price": 70.00, "size": "3.4 oz.", "checked": CHECKED,
         "url": "https://hottperfume.com/eros"},
        {"retailer": "Buckle", "price": 180.00, "size": "3.4 oz.", "checked": CHECKED,
         "url": "https://www.buckle.com/eros"},
    ])
    comparison = sg.choose_comparison(row, offer_of(row), [], NOW)
    if comparison is not None:
        fail(f"wrong-size, stale, cheaper, or untracked prices must not compare: {comparison}")


def test_same_store_beats_elsewhere_and_other_size_history():
    row = deal(comps=[{
        "retailer": "Perfumania",
        "price": 140.00,
        "size": "3.4 oz.",
        "checked": CHECKED,
        "url": "https://www.perfumania.com/products/eros",
    }])
    history = [
        {"sku": "FS1", "merchant": "FragranceShop", "price": 96.00, "date": "2026-12-22"},
        {"sku": "FS-OTHER-SIZE", "merchant": "FragranceShop", "price": 180.00, "date": "2026-12-22"},
    ]
    comparison = sg.choose_comparison(row, offer_of(row), history, NOW)
    if not comparison or comparison.get("kind") != "was" or comparison.get("price") != 96.00:
        fail(f"same-store history should win over Elsewhere: {comparison}")


def test_renderer_badge_and_no_list_labels():
    photo = ROOT_PHOTO()
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "badge.png"
        args = sg.render_args("pin", "versace-eros-flame-cologne", "Versace Eros Flame",
                              "3.4 oz", 80.00, "FragranceShop", "Dec 30, 2026", out,
                              {"kind": "was", "price": 100.00, "label": "FragranceShop, Dec 24"},
                              photo)
        im = sg.render(args, product=sg.load_product_image(photo))
        if im.size != (1000, 1500):
            fail(f"pin size {im.size}")
        # A 20% same-store drop paints the red badge in the header band.
        badge = im.getpixel((70, 70))
        if badge[0] < 150 or badge[1] > 90:
            fail(f"expected a red badge pixel, got {badge}")

        out = Path(tmp) / "nobadge.png"
        args = sg.render_args("pin", "versace-eros-flame-cologne", "Versace Eros Flame",
                              "3.4 oz", 90.50, "FragranceShop", "Dec 30, 2026", out,
                              {"kind": "was", "price": 100.00, "label": "FragranceShop, Dec 24"},
                              photo)
        im = sg.render(args, product=sg.load_product_image(photo))
        header = im.getpixel((70, 70))
        if header[0] > 150 and header[1] < 90:
            fail(f"under-10% drop painted a badge: {header}")

        out = Path(tmp) / "elsewhere.png"
        args = sg.render_args("x", "versace-eros-flame-cologne", "Versace Eros Flame",
                              "3.4 oz", 44.99, "HottPerfume", "Dec 30, 2026", out,
                              {"kind": "elsewhere", "price": 109.99, "label": "Perfumania"},
                              photo)
        im = sg.render(args, product=sg.load_product_image(photo))
        if im.size != (1080, 1350):
            fail(f"x size {im.size}")
        header = im.getpixel((70, 70))
        if header[0] > 150 and header[1] < 90:
            fail(f"Elsewhere comparison painted a badge: {header}")

        try:
            bad = sg.render_args("pin", "versace-eros-flame-cologne", "Versace Eros Flame",
                                 "3.4 oz", 80.00, "FragranceShop", "Dec 30, 2026",
                                 Path(tmp) / "list.png", None, photo)
            bad.was_price = "200.00"
            bad.was_label = "MSRP"
            sg.render(bad, product=sg.load_product_image(photo))
            fail("MSRP label was accepted")
        except ValueError:
            pass


def ROOT_PHOTO():
    path = Path(__file__).resolve().parent.parent / "site" / "media" / "products" / "versace-eros-flame-cologne.jpg"
    if not path.is_file():
        fail(f"missing local product photo {path}")
    return path


def main():
    test_ignores_list_and_was_fields()
    test_same_store_higher_earlier_price()
    test_badge_only_for_same_store_drop_of_at_least_10()
    test_elsewhere_requires_same_size_and_live_check()
    test_same_store_beats_elsewhere_and_other_size_history()
    test_renderer_badge_and_no_list_labels()
    print("social graphics comparison tests ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
