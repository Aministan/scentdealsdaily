#!/usr/bin/env python3
"""String checks for the channel stamp. Does not request any click URL."""
import json
import os
import subprocess
import sys

import social_links
import winners_log

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JS = os.path.join(ROOT, "scripts", "channel.js")

CJ = (
    "https://www.anrdoezrs.net/click-101905413-16941523"
    "?sid=women-calvin-klein-beauty-perfume-grid"
    "&url=https%3A%2F%2Fwww.fragranceshop.com%2Fproduct%2Fbeauty-for-women%2F"
    "%3Fattribute_pa_size%3Deau-de-parfum-spray-3-4-oz"
)
AWIN = (
    "https://www.awin1.com/cread.php?awinmid=87957&awinaffid=3128392"
    "&ued=https%3A%2F%2Fhottperfume.com%2Feternity-for-women"
)
AWIN_NOJS = (
    "https://www.awin1.com/cread.php?awinmid=87957&awinaffid=3128392"
    "&clickref=nojs-eternity-for-women"
    "&ued=https%3A%2F%2Fhottperfume.com%2Feternity-for-women"
)
RAKUTEN = (
    "https://click.linksynergy.com/deeplink?id=cED93qTW*cI&mid=216"
    "&murl=https%3A%2F%2Fwww.fragrancenet.com%2Fperfume%2Fcalvin-klein%2Feternity%2Feau-de-parfum"
)
LONG = "gifts-" + ("christmas-fragrance-gifts-" * 4) + "grid"

NODE = r"""
const api = require(process.argv[1]);
const CJ = process.argv[2];
const AWIN = process.argv[3];
const RAKUTEN = process.argv[4];
const LONG = process.argv[5];
const AWIN_NOJS = process.argv[6];
const pin = api.rewriteHref(CJ, "pinterest");
const again = api.rewriteHref(pin, "pinterest");
const swapped = api.rewriteHref(pin, "x");
const direct = api.rewriteHref(CJ, "");
const long = api.rewriteHref(
  "https://www.jdoqocy.com/click-101905413-14096339?sid=" + encodeURIComponent(LONG) + "&url=https%3A%2F%2Fwww.example.com%2Fkeep",
  "pinterest"
);
const awin = api.rewriteHref(AWIN, "tiktok");
const awinNojs = api.rewriteHref(AWIN_NOJS, "pinterest");
function clickrefOf(href) {
  const q = href.split("?")[1] || "";
  const part = q.split("&").find((p) => p.startsWith("clickref="));
  return part ? decodeURIComponent(part.slice(9)) : "";
}
const landing = {
  staleOther: api.resolveLandingChannel("", "other", "https://duckduckgo.com/?q=perfume").channel,
  staleDirect: api.resolveLandingChannel("", "direct", "https://chatgpt.com/").channel,
  storedKept: api.resolveLandingChannel("", "pinterest", "https://www.google.com/").channel,
  utmWins: api.resolveLandingChannel("brevo", "other", "https://duckduckgo.com/").channel,
  freshRef: api.resolveLandingChannel("", "", "https://search.brave.com/").channel,
};
const rakuten = api.rewriteHref(RAKUTEN, "google");
const plain = api.rewriteHref("https://www.fragranceshop.com/product/beauty-for-women/", "google");
function sidOf(href) {
  const q = href.split("?")[1] || "";
  const part = q.split("&").find((p) => p.startsWith("sid="));
  return part ? decodeURIComponent(part.slice(4)) : "";
}
const out = {
  pin, again, swapped, direct, long, awin, awinNojs, rakuten, plain, landing,
  awinNojsRef: clickrefOf(awinNojs),
  pinSid: sidOf(pin),
  longSid: sidOf(long),
  directSid: sidOf(direct),
  referrers: {
    google: api.channelFromReferrer("https://www.google.com/search?q=perfume"),
    bing: api.channelFromReferrer("https://www.bing.com/search?q=perfume"),
    x: api.channelFromReferrer("https://t.co/abc"),
    pinterest: api.channelFromReferrer("https://www.pinterest.com/pin/1"),
    pinterestCa: api.channelFromReferrer("https://www.pinterest.ca/pin/1"),
    tiktok: api.channelFromReferrer("https://www.tiktok.com/@x"),
    youtube: api.channelFromReferrer("https://youtu.be/abc"),
    facebook: api.channelFromReferrer("https://l.facebook.com/l.php"),
    instagram: api.channelFromReferrer("https://www.instagram.com/"),
    reddit: api.channelFromReferrer("https://old.reddit.com/r/fragrance"),
    ddg: api.channelFromReferrer("https://duckduckgo.com/?q=perfume"),
    yahoo: api.channelFromReferrer("https://search.yahoo.com/search?p=perfume"),
    brave: api.channelFromReferrer("https://search.brave.com/search?q=perfume"),
    ecosia: api.channelFromReferrer("https://www.ecosia.org/search?q=perfume"),
    aiChatgpt: api.channelFromReferrer("https://chatgpt.com/"),
    aiPerplexity: api.channelFromReferrer("https://www.perplexity.ai/search/x"),
    webmail: api.channelFromReferrer("https://mail.google.com/mail/u/0/"),
    appGoogle: api.channelFromReferrer("android-app://com.google.android.googlequicksearchbox/"),
    appPinterest: api.channelFromReferrer("android-app://com.pinterest/"),
    appX: api.channelFromReferrer("android-app://com.twitter.android/"),
    appTiktok: api.channelFromReferrer("android-app://com.zhiliaoapp.musically/"),
    appYoutube: api.channelFromReferrer("android-app://com.google.android.youtube/"),
    appReddit: api.channelFromReferrer("android-app://com.reddit.frontpage/"),
    direct: api.channelFromReferrer(""),
    self: api.channelFromReferrer("https://scentdealsdaily.com/men/"),
    other: api.channelFromReferrer("https://example.com/"),
  },
  utm: {
    x: api.normalizeChannel("twitter"),
    pin: api.normalizeChannel("Pinterest"),
    junk: api.normalizeChannel("email-blast!!"),
    brevo: api.normalizeChannel("brevo"),
    sendinblue: api.normalizeChannel("Sendinblue"),
    ddg: api.normalizeChannel("duckduckgo"),
    ai: api.normalizeChannel("chatgpt"),
  }
};
process.stdout.write(JSON.stringify(out));
"""


def fail(msg):
    print(msg, file=sys.stderr)
    raise SystemExit(1)


def main():
    proc = subprocess.run(
        ["node", "-e", NODE, JS, CJ, AWIN, RAKUTEN, LONG, AWIN_NOJS],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        fail(proc.stderr or proc.stdout or "node failed")
    got = json.loads(proc.stdout)
    url_tail = "&url=https%3A%2F%2Fwww.fragranceshop.com%2Fproduct%2Fbeauty-for-women%2F%3Fattribute_pa_size%3Deau-de-parfum-spray-3-4-oz"
    if not got["pin"].startswith("https://www.anrdoezrs.net/click-101905413-16941523?sid=pinterest-women-calvin-klein-beauty-perfume-grid"):
        fail(f"pin sid: {got['pin']}")
    if url_tail not in got["pin"] or got["pin"].count("url=") != 1:
        fail("CJ url= was rewritten")
    if got["again"] != got["pin"]:
        fail("stamping twice changed the sid")
    if "sid=x-women-calvin-klein-beauty-perfume-grid" not in got["swapped"] or "pinterest-pinterest" in got["swapped"]:
        fail(f"channel replace: {got['swapped']}")
    if got["directSid"] != "direct-women-calvin-klein-beauty-perfume-grid":
        fail(f"direct sid: {got['directSid']}")
    if len(got["longSid"]) > 64 or not got["longSid"].startswith("pinterest-") or not got["longSid"].endswith("-grid"):
        fail(f"long sid: {got['longSid']} ({len(got['longSid'])})")
    if "url=https%3A%2F%2Fwww.example.com%2Fkeep" not in got["long"]:
        fail("long link dropped url=")
    if not got["awin"].startswith("https://www.awin1.com/cread.php?clickref=tiktok&"):
        fail(f"awin: {got['awin']}")
    for bit in ("awinmid=87957", "awinaffid=3128392", "ued=https%3A%2F%2Fhottperfume.com%2Feternity-for-women"):
        if bit not in got["awin"]:
            fail(f"awin lost {bit}")
    if got["rakuten"] != RAKUTEN:
        fail("rakuten link was rewritten")
    if got["plain"] != "https://www.fragranceshop.com/product/beauty-for-women/":
        fail("plain retailer link was rewritten")
    expect_ref = {
        "google": "google", "bing": "bing", "x": "x", "pinterest": "pinterest",
        "pinterestCa": "pinterest",
        "tiktok": "tiktok", "youtube": "youtube", "facebook": "facebook",
        "instagram": "instagram", "reddit": "reddit", "direct": "direct",
        "self": "direct", "other": "other",
        "ddg": "ddg", "yahoo": "yahoo", "brave": "brave", "ecosia": "ecosia",
        "aiChatgpt": "ai", "aiPerplexity": "ai", "webmail": "newsletter",
        "appGoogle": "google", "appPinterest": "pinterest", "appX": "x",
        "appTiktok": "tiktok", "appYoutube": "youtube", "appReddit": "reddit",
    }
    if got["referrers"] != expect_ref:
        fail(f"referrers: {got['referrers']}")
    if got["utm"] != {"x": "x", "pin": "pinterest", "junk": "other", "brevo": "newsletter", "sendinblue": "newsletter", "ddg": "ddg", "ai": "ai"}:
        fail(f"utm: {got['utm']}")
    if got["awinNojsRef"] != "pinterest-eternity-for-women" or len(got["awinNojsRef"]) > 50:
        fail(f"awin nojs rewrite: {got['awinNojsRef']}")
    if "clickref=nojs-" in got["awinNojs"] or "ued=https%3A%2F%2Fhottperfume.com%2Feternity-for-women" not in got["awinNojs"]:
        fail(f"awin nojs href: {got['awinNojs']}")
    expect_landing = {
        "staleOther": "ddg", "staleDirect": "ai", "storedKept": "pinterest",
        "utmWins": "newsletter", "freshRef": "brave",
    }
    if got["landing"] != expect_landing:
        fail(f"landing: {got['landing']}")
    if winners_log.channel_from_sid("ai-women-calvin-klein-beauty-perfume-grid") != "ai":
        fail("parser missed ai")
    if winners_log.channel_from_sid("ddg-men-foo-cta") != "ddg":
        fail("parser missed ddg")
    if winners_log.channel_from_sid(got["pinSid"]) != "pinterest":
        fail("parser missed pinterest")
    if winners_log.page_sid(got["pinSid"]) != "women-calvin-klein-beauty-perfume-grid":
        fail("parser dropped the page sid")
    if winners_log.channel_from_sid("women-calvin-klein-beauty-perfume-grid") is not None:
        fail("old sid was given a channel")
    if winners_log.channel_from_sid("") is not None or winners_log.channel_from_sid(None) is not None:
        fail("empty sid was given a channel")
    old = {"sku": "FS191154", "shopperId": "deal-jean-paul-gaultier-le-male-le-parfum-cologne-cta"}
    winners_log.attach_channel(old)
    if old["channel"] is not None:
        fail("old shopper id was labeled")
    fresh = {
        "sku": "FS191154",
        "shopperId": got["pinSid"],
        "posted": "2026-12-11T18:00:00Z",
        "sale": 93.95,
        "commission": 4.697,
        "commissionId": "test-1",
    }
    doc = {"winners": [{"sku": "FS191154", "orders": 9}], "orders": 9, "commission": 329.382}
    row = winners_log.record_action(doc, fresh)
    if row["channel"] != "pinterest" or doc["winners"][0].get("channel") is not None:
        fail("sale channel leaked onto the SKU rollup")
    if doc["orders"] != 9:
        fail("order total changed")
    again_row = winners_log.record_action(doc, fresh)
    if again_row is not row or len(doc["sales"]) != 1:
        fail("commission id was stored twice")
    blank = winners_log.record_action(doc, {"sku": "FS1", "sid": "deal-foo-cta", "commissionId": "test-2"})
    if blank["channel"] is not None:
        fail("unstamped sale got a channel")
    message = winners_log.sale_message(fresh)
    if "from pinterest" not in message or "FS191154" not in message:
        fail(f"sale message: {message}")
    unknown = winners_log.sale_message({"sku": "FS1", "sid": "deal-foo-cta", "sale": 10})
    if "channel unknown" not in unknown or "from " in unknown.replace("channel unknown", ""):
        fail(f"unknown message: {unknown}")
    pin_url = social_links.publish_url("/fragrance/jean-paul-gaultier-le-male-le-parfum-cologne/", "pinterest")
    if pin_url != "https://scentdealsdaily.com/fragrance/jean-paul-gaultier-le-male-le-parfum-cologne/?utm_source=pinterest&utm_medium=social":
        fail(f"pin url: {pin_url}")
    for channel in ("tiktok", "youtube", "x"):
        link = social_links.bio_link(channel)
        if f"utm_source={channel}&utm_medium=social" not in link:
            fail(f"bio {channel}: {link}")
    caption = social_links.video_caption("youtube", "Le Male Le Parfum", "/fragrance/jean-paul-gaultier-le-male-le-parfum-cologne/")
    if "utm_source=youtube&utm_medium=social" not in caption:
        fail(caption)
    if "SCENTDEALS" in caption:
        fail("a caption with no HottPerfume store printed the code")
    fs_caption = social_links.video_caption("tiktok", "Le Male Elixir", "/fragrance/jean-paul-gaultier-le-male-elixir-cologne/", retailer="FragranceShop")
    if "SCENTDEALS" in fs_caption or "10%" in fs_caption:
        fail(fs_caption)
    hp_caption = social_links.video_caption("tiktok", "Good Girl", "/fragrance/carolina-herrera-good-girl-perfume/", retailer="HottPerfume")
    if "SCENTDEALS" not in hp_caption or "orders of $50 or more" not in hp_caption or "before the code" not in hp_caption:
        fail(hp_caption)
    if "stack" in hp_caption.lower() or "utm_source=tiktok&utm_medium=social" not in hp_caption:
        fail(hp_caption)
    hp_pin = social_links.pin_caption("Good Girl", "/fragrance/carolina-herrera-good-girl-perfume/", retailer="HottPerfume")
    if "SCENTDEALS" not in hp_pin or "utm_source=pinterest&utm_medium=social" not in hp_pin:
        fail(hp_pin)
    fs_pin = social_links.pin_caption("Jazz Club", "/fragrance/maison-margiela-replica-jazz-club/", retailer="FragranceShop")
    if "SCENTDEALS" in fs_pin:
        fail(fs_pin)
    templates = social_links.buffer_templates("/men/")
    channels = [item["channel"] for item in templates]
    if channels != ["pinterest", "tiktok", "youtube", "x"]:
        fail(f"buffer channels: {channels}")
    for item in templates:
        if f"utm_source={item['channel']}&utm_medium=social" not in item["text"]:
            fail(item["text"])
        if "awin1.com" in item["text"] or "anrdoezrs" in item["text"]:
            fail("buffer template contains a click URL")
    x_plan = open(os.path.join(ROOT, "docs", "x-posting-plan.md"), encoding="utf-8").read()
    if "utm_source=x&utm_medium=social" not in x_plan or "[link]" in x_plan:
        fail("x posting plan is missing utm links")
    print("channel tests ok")
    print(got["pin"])
    print(got["awin"])


if __name__ == "__main__":
    main()
