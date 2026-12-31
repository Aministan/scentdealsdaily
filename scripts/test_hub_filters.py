#!/usr/bin/env python3
"""Click hub filters in a headless browser and check which cards stay visible.

Serves the built site locally. Does not open affiliate tracking URLs.
"""
from __future__ import annotations

import os
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")


def fail(message):
    print(message, file=sys.stderr)
    raise SystemExit(1)


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=SITE, **kwargs)

    def log_message(self, format, *args):
        return


def visible_cards(page):
    return page.locator("[data-filter-grid] article.card:visible, .grid article.card:visible")


def main():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        fail("playwright is required for the hub filter test")
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    port = server.server_address[1]
    base = f"http://127.0.0.1:{port}"
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page()
            page.goto(base + "/men/", wait_until="domcontentloaded")
            page.wait_for_selector("#hub-filters")
            before = visible_cards(page).count()
            if before < 3:
                fail(f"/men/ showed {before} cards before filtering")
            page.check("input[name='budget'][value='50']")
            store = page.locator("#hub-retailer option").nth(1).get_attribute("value") or ""
            if store:
                page.select_option("#hub-retailer", store)
            page.wait_for_timeout(100)
            cards = visible_cards(page)
            shown = cards.count()
            if shown == before:
                fail("/men/ filters did not hide any cards")
            for i in range(shown):
                card = cards.nth(i)
                price = float(card.locator(".sort-key").get_attribute("data-price") or card.get_attribute("data-price") or "0")
                retailer = card.locator(".sort-key").get_attribute("data-retailer") or card.get_attribute("data-retailer") or ""
                if price <= 0 or price >= 50:
                    fail(f"/men/ visible card price {price} is not under $50")
                if store and retailer != store:
                    fail(f"/men/ visible card store {retailer} is not {store}")
            if shown == 0 and page.locator("#hub-empty").is_hidden():
                fail("/men/ hid every card without the empty-state message")
            page.goto(base + "/search/?q=Versace", wait_until="domcontentloaded")
            page.wait_for_selector("#search-results")
            visible = page.locator("#search-results article.card:visible")
            if visible.count() < 1:
                fail("/search/?q=Versace showed no product cards")
            card = visible.first
            if card.locator(".price").count() < 1 or card.locator("a.btn").count() < 1:
                fail("/search/?q=Versace card is missing a price or buy button")
            browser.close()
    finally:
        server.shutdown()
    print("hub filters: /men/ hid non-matching cards; search rendered product cards")
    return 0


if __name__ == "__main__":
    sys.exit(main())
