#!/usr/bin/env python3
"""Price selection for the v2 shorts. Does not render or open a store URL."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_newformat_videos as base
import render_v2_videos as v2


def main():
    feed = base.load_feed()
    checked = 0
    for spec in v2.SPECS:
        if spec.get("backup"):
            continue
        product, reason = v2.resolve(spec, feed)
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
        checked += 1
    assert checked == 3
    print(f"ok {checked} v2 price sets")


if __name__ == "__main__":
    main()
