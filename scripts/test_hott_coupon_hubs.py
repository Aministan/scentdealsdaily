#!/usr/bin/env python3
"""Hub pages that list HottPerfume deals must show the centralized reader-code callout.

Reads built HTML only. Does not request any URL, including affiliate click URLs.
Set HOTT_COUPON_SKIP_OFF=1 to skip the active=false rebuild.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
CONFIG = os.path.join(ROOT, "data", "config.json")
SCRIPTS = os.path.join(ROOT, "scripts")

sys.path.insert(0, SCRIPTS)
import hott_coupon  # noqa: E402

GA4 = "G-XKR2Q2MGNY"
REQUIRED_HUBS = (
    "giorgio-armani-stronger-with-you-deals/index.html",
    "yves-saint-laurent-black-opium-deals/index.html",
    "vs/index.html",
)
CONTROL_PAGES = (
    "brands/lancome/index.html",
    "gifts/perfume-gifts-for-her-under-50/index.html",
    "vs/sauvage-elixir-vs-le-male-elixir/index.html",
)
WINNER_HUBS = (
    "jean-paul-gaultier-le-male-deals/index.html",
    "carolina-herrera-good-girl-deals/index.html",
    "lancome-la-vie-est-belle-deals/index.html",
    "maison-margiela-replica-jazz-club-deals/index.html",
    "maison-margiela-replica-afternoon-delight-deals/index.html",
    "azzaro-the-most-wanted-deals/index.html",
    "paco-rabanne-1-million-lucky-deals/index.html",
    "versace-dylan-blue-pour-femme-deals/index.html",
    "montblanc-legend-deals/index.html",
    "paco-rabanne-invictus-deals/index.html",
    "valentino-born-in-roma-deals/index.html",
    "yves-saint-laurent-black-opium-deals/index.html",
    "giorgio-armani-acqua-di-gio-deals/index.html",
    "versace-eros-deals/index.html",
    "hugo-boss-bottled-deals/index.html",
    "giorgio-armani-stronger-with-you-deals/index.html",
)
NOTES_HUBS = (
    "notes/vanilla/index.html",
    "notes/lavender/index.html",
    "notes/cardamom/index.html",
    "notes/mint/index.html",
)
INFO_PAGES = (
    "about/index.html",
    "disclosure/index.html",
    "how-we-check-prices/index.html",
    "christmas-shipping-deadlines-2026/index.html",
)


def fail(message):
    raise SystemExit(message)


def read(rel):
    path = os.path.join(SITE, rel)
    if not os.path.isfile(path):
        fail(f"missing built page {rel}")
    return open(path, encoding="utf-8").read()


def main_html(text):
    if "<main>" in text:
        return text.split("<main>", 1)[1].split("</main>", 1)[0]
    return text


def _hott_dollar_prices(html):
    plain = re.sub(r"<[^>]+>", " ", html or "")
    plain = re.sub(r"\s+", " ", plain)
    prices = [float(p) for p in re.findall(r"HottPerfume.{0,36}?\$(\d+\.\d{2})", plain)]
    prices += [float(p) for p in re.findall(r"\$(\d+\.\d{2})\s+at HottPerfume", plain)]
    return prices


def hott_meets_minimum(html):
    """GIFT26 applies only when a listed HottPerfume price is at least $50."""
    return any(price + 1e-9 >= 50 for price in _hott_dollar_prices(html))


def lists_hott_deal(html):
    """Deal prices and sponsored HottPerfume buy links. Shipping-policy links do not count."""
    return (
        "Buy at HottPerfume" in html
        or "at HottPerfume" in html
        or bool(re.search(
            r"<a\b[^>]*rel=\"nofollow sponsored noopener\"[^>]*>[^<]*HottPerfume[^<]*</a>",
            html,
            flags=re.I,
        ))
    )


def assert_tracking(rel, text):
    if GA4 not in text:
        fail(f"{rel}: GA4 {GA4} is missing")
    main = main_html(text)
    if "Buy at " in main and 'rel="nofollow sponsored noopener"' not in text:
        fail(f"{rel}: sponsored rel missing")
    if "awin1.com/cread.php" in text and "clickref=nojs-" not in text:
        fail(f"{rel}: Awin link lost the nojs clickref fallback")
    if re.search(r"anrdoezrs\.net|jdoqocy\.com|tkqlhce\.com|dpbolvw\.net|kqzyfj\.com|emjcd\.com", text):
        if "sid=" not in text:
            fail(f"{rel}: CJ link lost sid attribution")


def live_code():
    coupon = hott_coupon.load()
    return (coupon or {}).get("code") or ""


def assert_callout_on(rel, text):
    main = main_html(text)
    code = live_code()
    if not code or code not in main or "class='hp-code'" not in main:
        fail(f"{rel}: missing the {code or 'HottPerfume'} callout")
    if "SCENTDEALS" in main:
        fail(f"{rel}: ended SCENTDEALS code is still on the page")
    chip = main.split("class='hp-code'", 1)[1].split("</p>", 1)[0]
    low = chip.lower()
    if "before this code" not in low and "before the code" not in low:
        fail(f"{rel}: callout does not say the price is before the code")
    if "stack" in low:
        fail(f"{rel}: callout claims the code stacks")
    if re.search(r"\$\d+\.\d{2}", chip):
        fail(f"{rel}: callout printed a price after the code")
    assert_tracking(rel, text)


def assert_callout_off(rel, text):
    main = main_html(text)
    if "SCENTDEALS" in main or "GIFT26" in main or "class='hp-code'" in main or "class='hp-banner'" in main:
        fail(f"{rel}: reader-code callout stayed after the coupon switch was turned off")
    if "before code" in main or "before this code" in main:
        fail(f"{rel}: before-code wording stayed after the coupon switch was turned off")
    assert_tracking(rel, text)


def affected_pages():
    found = []
    for dirpath, _, files in os.walk(SITE):
        if "index.html" not in files:
            continue
        path = os.path.join(dirpath, "index.html")
        rel = os.path.relpath(path, SITE).replace("\\", "/")
        text = open(path, encoding="utf-8").read()
        if lists_hott_deal(main_html(text)):
            found.append(rel)
    return sorted(found)


def check_on():
    coupon = hott_coupon.load()
    if not coupon or coupon.get("code") != "GIFT26":
        fail(f"config coupon is not active: {coupon}")
    pages = affected_pages()
    if not pages:
        fail("no built page lists a HottPerfume deal")
    for rel in REQUIRED_HUBS + CONTROL_PAGES:
        text = read(rel)
        if not lists_hott_deal(main_html(text)) and rel in REQUIRED_HUBS:
            fail(f"{rel}: expected a HottPerfume deal on this hub")
        if lists_hott_deal(main_html(text)) and hott_meets_minimum(main_html(text)):
            assert_callout_on(rel, text)
        else:
            assert_tracking(rel, text)
    for rel in WINNER_HUBS + NOTES_HUBS:
        text = read(rel)
        if lists_hott_deal(main_html(text)) and hott_meets_minimum(main_html(text)):
            assert_callout_on(rel, text)
        else:
            if lists_hott_deal(main_html(text)) and "class='hp-code'" in main_html(text):
                fail(f"{rel}: GIFT26 callout is on a HottPerfume price under $50")
            assert_tracking(rel, text)
    for rel in pages:
        text = read(rel)
        if hott_meets_minimum(main_html(text)):
            assert_callout_on(rel, text)
        elif "class='hp-code'" in main_html(text) and _hott_dollar_prices(main_html(text)):
            fail(f"{rel}: GIFT26 callout is on a HottPerfume price under $50")
        else:
            assert_tracking(rel, text)
    for rel in INFO_PAGES:
        main = main_html(read(rel))
        if lists_hott_deal(main):
            fail(f"{rel}: info page was treated as a HottPerfume deal listing")
        if "class='hp-code'" in main:
            fail(f"{rel}: info page rendered the deal callout")
    print(f"hott coupon hubs on: {len(pages)} pages list a HottPerfume deal")
    return pages


def rebuild():
    env = os.environ.copy()
    env.setdefault("SITE_URL", "https://scentdealsdaily.com")
    env.setdefault("PATH_PREFIX", "")
    subprocess.check_call([sys.executable, os.path.join(SCRIPTS, "build.py")], cwd=ROOT, env=env)


def check_off(pages):
    original = open(CONFIG, encoding="utf-8").read()
    backup = tempfile.mkdtemp(prefix="sdd-coupon-")
    try:
        shutil.copytree(SITE, os.path.join(backup, "site"))
        doc = json.loads(original)
        doc["stores"]["HottPerfume"]["coupon"]["active"] = False
        with open(CONFIG, "w", encoding="utf-8") as fh:
            json.dump(doc, fh, indent=1)
            fh.write("\n")
        if hott_coupon.coupon_from(doc) is not None:
            fail("active false did not turn the coupon off")
        rebuild()
        for rel in list(REQUIRED_HUBS) + list(CONTROL_PAGES) + list(pages):
            path = os.path.join(SITE, rel)
            if os.path.isfile(path):
                assert_callout_off(rel, open(path, encoding="utf-8").read())
        home = read("index.html")
        home_main = main_html(home)
        if "SCENTDEALS" in home_main or "GIFT26" in home_main or "hp-banner" in home_main or "class='hp-code'" in home_main:
            fail("homepage kept the HottPerfume coupon line after the switch was turned off")
        print("hott coupon hubs off: callout omitted")
    finally:
        with open(CONFIG, "w", encoding="utf-8") as fh:
            fh.write(original)
        if os.path.isdir(os.path.join(backup, "site")):
            if os.path.isdir(SITE):
                shutil.rmtree(SITE)
            shutil.copytree(os.path.join(backup, "site"), SITE)
        shutil.rmtree(backup, ignore_errors=True)
        restored = json.load(open(CONFIG, encoding="utf-8"))
        if restored.get("stores", {}).get("HottPerfume", {}).get("coupon", {}).get("active") is not True:
            fail("config.json was not restored to coupon.active true")


def check_ended():
    pages = affected_pages()
    for rel in list(REQUIRED_HUBS) + list(CONTROL_PAGES) + list(pages):
        path = os.path.join(SITE, rel)
        if os.path.isfile(path):
            assert_callout_off(rel, open(path, encoding="utf-8").read())
    home = read("index.html")
    home_main = main_html(home)
    if "SCENTDEALS" in home_main or "GIFT26" in home_main or "hp-banner" in home_main or "class='hp-code'" in home_main:
        fail("homepage kept the HottPerfume coupon line after the ends date")
    print("hott coupon hubs: ends date passed, callout omitted")


def main():
    coupon = hott_coupon.load()
    if not coupon:
        check_ended()
        return
    pages = check_on()
    if os.environ.get("HOTT_COUPON_SKIP_OFF") == "1":
        print("hott coupon hubs: skipped active=false rebuild")
        return
    check_off(pages)
    check_on()
    print("hott coupon hub tests ok")


if __name__ == "__main__":
    main()
