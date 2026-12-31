#!/usr/bin/env python3
"""Local checks for stock state and social disclosure. No network."""
import datetime

import social_links
import stock_state

FEED = "2026-12-14T16:43:37Z"
NOW = datetime.datetime(2026, 12, 15, 0, 58, tzinfo=datetime.timezone.utc)
fresh = {"checked": FEED, "in_stock": True}
kept = {"checked": "2026-12-13T02:52:23Z", "in_stock": True}
kept_unknown = {"checked": "2026-12-13T02:52:23Z"}
comp = {"checked": "2026-12-14T00:36:49Z"}
blocked = {"checked": FEED, "in_stock": True, "stock_state": "unknown", "price_kept": "blocked"}
oos = {"checked": FEED, "in_stock": False}

assert stock_state.state(fresh, FEED, NOW) == "in_stock"
assert stock_state.state(comp, FEED, NOW) == "in_stock"
# A merchant check that recorded in stock stays confirmed inside 72 hours.
assert stock_state.state(kept, FEED, NOW) == "in_stock"
assert stock_state.state(kept_unknown, FEED, NOW) == "unknown"
assert stock_state.state(blocked, FEED, NOW) == "unknown"
assert stock_state.state(oos, FEED, NOW) == "out_of_stock"
assert stock_state.is_fresh(fresh, FEED, NOW, max_age_h=48)
assert stock_state.is_fresh(kept, FEED, NOW, max_age_h=48)
assert not stock_state.is_fresh(kept, FEED, NOW, max_age_h=24)
assert not stock_state.is_fresh(oos, FEED, NOW, max_age_h=48)
for text in (
    social_links.buffer_text("x", "Deal", "/men/"),
    social_links.video_caption("youtube", "Deal", "/men/"),
    social_links.pin_caption("Deal", "/men/"),
):
    assert text.startswith(social_links.DISCLOSURE), text
    assert text.count("#ad") == 1, text
print("stock state tests ok")
