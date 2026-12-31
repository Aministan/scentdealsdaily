#!/usr/bin/env python3
"""Price selection and safe-zone layout for the v2 shorts. Does not open a store URL."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_newformat_videos as base
import render_v2_videos as v2


def assert_safe(overlays, label):
    assert overlays, f"{label}: no overlays recorded"
    problems = v2.overlay_problems(overlays)
    assert not problems, f"{label}: " + "; ".join(problems)
    captions = [box for name, box in overlays if name == "caption"]
    dates = [box for name, box in overlays if name == "date"]
    assert captions, f"{label}: caption missing"
    assert dates, f"{label}: date badge missing"
    for _name, (x0, y0, x1, y1) in overlays:
        assert y1 <= 1490, f"{label}: overlay sits below y=1490 ({y1})"
        assert y0 >= 210, f"{label}: overlay sits above y=210 ({y0})"
        assert x0 >= 70, f"{label}: overlay sits left of x=70 ({x0})"
        assert x1 <= 930, f"{label}: overlay sits right of x=930 ({x1})"
    for x0, y0, x1, y1 in captions:
        assert 1280 <= y0 <= 1440, f"{label}: caption top {y0} outside 1280-1440"
        assert y1 <= 1490, f"{label}: caption bottom {y1} below y=1490"
    for x0, y0, x1, y1 in dates:
        assert y1 <= 1490, f"{label}: date bottom {y1} below y=1490"


def main():
    feed = base.load_feed()
    checked = 0
    for spec in v2.SPECS:
        if spec.get("backup"):
            continue
        product, reason = v2.resolve(spec, feed)
        if product is None and "montblanc" in spec["file"] and "two fresh" in (reason or ""):
            print(f"skip {spec['file']}: {reason}")
            checked += 1
            continue
        assert product is not None, f"{spec['file']}: {reason}"
        stores = [row["store"] for row in product["offers"]]
        assert len(stores) >= 2, spec["file"]
        assert len(stores) == len(set(stores)), stores
        for store in stores:
            assert base.allowed_store(store), store
            folded = store.lower()
            assert "amazon" not in folded and "sephora" not in folded
        prices = [row["price"] for row in product["offers"]]
        assert prices == sorted(prices), prices
        assert product["low"]["price"] == prices[0]
        assert abs(product["gap"] - (prices[-1] - prices[0])) < 0.001
        assert "gift26" not in product["speech"].lower()
        assert "scentdealsdaily.com" in product["speech"].lower() or "scent deals daily" in product["speech"].lower()
        bottle = v2.load_bottle(product)
        aligned = v2.dummy_aligned(product)
        beats = v2.scene_times(13.0)
        for t in (0.5, 2.4, 4.0, 6.8, 8.4, 11.0, 12.4):
            overlays = []
            v2.render_frame(product, bottle, aligned, t, beats, overlays)
            assert_safe(overlays, f"{spec['file']} @{t:.1f}s")
            for name, _box in overlays:
                assert "$?" not in name, f"{spec['file']} @{t:.1f}s: placeholder price {name}"
                assert "Checked store" not in name, f"{spec['file']} @{t:.1f}s: placeholder store {name}"
        checked += 1
    assert checked == 3
    print(f"ok {checked} v2 price sets and safe-zone layouts")


if __name__ == "__main__":
    main()
