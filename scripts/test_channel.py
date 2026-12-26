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

NODE_EVENTS = r"""
const api = require(process.argv[1]);
const CJ = process.argv[2];
const AWIN = process.argv[3];
const RAKUTEN = process.argv[4];

function makeAnchor(href, text, attrs) {
  const store = Object.assign({ href: href }, attrs || {});
  const anchor = {
    textContent: text || "",
    getAttribute(name) { return store[name] == null ? null : String(store[name]); },
    setAttribute(name, value) { store[name] = String(value); },
    closest(sel) { return sel === "a" ? anchor : null; },
  };
  return anchor;
}

function makeForm(attrs, extras) {
  const store = Object.assign({}, attrs || {});
  const form = {
    tagName: "FORM",
    id: store.id || "",
    className: store.class || "",
    action: store.action || "",
    getAttribute(name) {
      if (name === "id") return store.id || null;
      if (name === "class") return store.class || null;
      if (name === "action") return store.action || null;
      return store[name] == null ? null : String(store[name]);
    },
    closest(sel) {
      const host = (extras && extras.host) || "";
      if (!host) return null;
      if (sel.split(",").map((s) => s.trim()).some((bit) => host.indexOf(bit.replace(/^[.#]/, "")) >= 0 || host === bit)) return form;
      return extras && extras.closest ? extras.closest(sel) : null;
    },
    querySelector(sel) {
      return extras && extras.fields && extras.fields[sel] ? extras.fields[sel] : null;
    },
  };
  return form;
}

function mockDoc(anchors) {
  const listeners = {};
  return {
    listeners,
    querySelectorAll() { return anchors; },
    addEventListener(type, fn) {
      listeners[type] = listeners[type] || [];
      listeners[type].push(fn);
    },
    dispatch(type, target) {
      const ev = { type, target };
      (listeners[type] || []).forEach((fn) => fn(ev));
    },
  };
}

const events = [];
global.gtag = function () { events.push(Array.from(arguments)); };
global.location = { search: "?utm_source=pinterest", pathname: "/fragrance/carolina-herrera-good-girl-perfume/" };
global.sessionStorage = { getItem() { return ""; }, setItem() {} };
global.localStorage = { getItem() { return ""; }, setItem() {} };
global.document = { referrer: "" };

const cj = makeAnchor(CJ, "Buy at FragranceShop →");
const awin = makeAnchor(AWIN, "Buy at HottPerfume");
const rakuten = makeAnchor(RAKUTEN, "FragranceNet");
const plain = makeAnchor("https://www.fragranceshop.com/product/beauty-for-women/", "FragranceShop");
const placed = makeAnchor(CJ, "Buy at FragranceShop", { "data-placement": "cta", "data-merchant": "FragranceShop" });
const doc = mockDoc([cj, awin, rakuten, plain, placed]);
api.install(doc);

function lastEvent() { return events.length ? events[events.length - 1] : null; }
function fire(type, anchor) {
  const before = events.length;
  doc.dispatch(type, anchor);
  return { fired: events.length > before, event: lastEvent(), href: anchor.getAttribute("href") };
}

const cjClick = fire("click", cj);
const awinClick = fire("click", awin);
const rakutenClick = fire("auxclick", rakuten);
const plainClick = fire("click", plain);
const mouse = fire("mousedown", cj);
const menu = fire("contextmenu", awin);
const placedClick = fire("click", placed);

const alertForm = makeForm(
  { id: "price-alert-form", action: "https://dc62f1d4.sibforms.com/serve/ALERT" },
  { fields: { "[name='ALERT_BOTTLE'], #price-alert-bottle, #price-alert-target": {} } }
);
const newsForm = makeForm(
  { id: "sib-form", action: "https://dc62f1d4.sibforms.com/serve/NEWS" },
  { host: "#newsletter" }
);
const otherForm = makeForm({ id: "search", action: "/search" });
const beforeSubmit = events.length;
doc.dispatch("submit", alertForm);
const alertEvent = lastEvent();
global.location.pathname = "/";
doc.dispatch("submit", newsForm);
const newsEvent = lastEvent();
const beforeOther = events.length;
doc.dispatch("submit", otherForm);
const otherFired = events.length > beforeOther;

const payloads = {
  cj: api.affiliateClickPayload(makeAnchor(CJ, "Buy at FragranceShop →"), "pinterest"),
  awin: api.affiliateClickPayload(makeAnchor(AWIN, "HottPerfume"), "tiktok"),
  rakuten: api.affiliateClickPayload(makeAnchor(RAKUTEN, "Buy at FragranceNet"), "google"),
  plain: api.affiliateClickPayload(makeAnchor("https://scentdealsdaily.com/men/", "Men"), "google"),
  unknown: api.affiliateClickPayload(makeAnchor("https://www.jdoqocy.com/click-101905413-1?sid=deal-foo-cta", "Buy now"), "direct"),
};

process.stdout.write(JSON.stringify({
  cjClick, awinClick, rakutenClick, plainClick, mouse, menu, placedClick,
  alertEvent, newsEvent, otherFired, payloads,
  alertKind: api.signupFormKind(alertForm, "/fragrance/x/"),
  newsKind: api.signupFormKind(newsForm, "/"),
  pathKind: api.signupFormKind(makeForm({ action: "https://sibforms.com/serve/x" }), "/fragrance/foo/"),
  homeKind: api.signupFormKind(makeForm({ action: "https://sibforms.com/serve/x" }), "/"),
  isAlert: api.isSignupForm(alertForm),
  isNews: api.isSignupForm(newsForm),
  isOther: api.isSignupForm(otherForm),
  cjNetwork: api.affiliateNetwork(CJ),
  awinNetwork: api.affiliateNetwork(AWIN),
  rakutenNetwork: api.affiliateNetwork(RAKUTEN),
  stampedCj: cj.getAttribute("href"),
}));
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
    camp_url = social_links.publish_url("/after-christmas-fragrance-deals/", "x", campaign="scentdeals-last-day")
    if camp_url != "https://scentdealsdaily.com/after-christmas-fragrance-deals/?utm_source=x&utm_medium=social&utm_campaign=scentdeals-last-day":
        fail(f"campaign url: {camp_url}")
    camp_swap = social_links.publish_url("/men/?utm_campaign=old-drive", "x", campaign="scentdeals-last-day")
    if "utm_campaign=old-drive" in camp_swap or "utm_campaign=scentdeals-last-day" not in camp_swap:
        fail(f"campaign swap: {camp_swap}")
    for channel in ("tiktok", "youtube", "x"):
        link = social_links.bio_link(channel)
        if f"utm_source={channel}&utm_medium=social" not in link:
            fail(f"bio {channel}: {link}")
    caption = social_links.video_caption("youtube", "Le Male Le Parfum", "/fragrance/jean-paul-gaultier-le-male-le-parfum-cologne/")
    if "utm_source=youtube&utm_medium=social" not in caption:
        fail(caption)
    import hott_coupon
    live_code = (hott_coupon.load() or {}).get("code") or ""
    stale_codes = [code for code in ("SCENTDEALS", "GIFT26") if code != live_code]
    if live_code and live_code in caption:
        fail("a caption with no HottPerfume store printed the code")
    if any(code in caption for code in stale_codes):
        fail("a caption with no HottPerfume store printed a stale code")
    fs_caption = social_links.video_caption("tiktok", "Le Male Elixir", "/fragrance/jean-paul-gaultier-le-male-elixir-cologne/", retailer="FragranceShop")
    if (live_code and live_code in fs_caption) or any(code in fs_caption for code in stale_codes) or "10%" in fs_caption:
        fail(fs_caption)
    hp_caption = social_links.video_caption("tiktok", "Good Girl", "/fragrance/carolina-herrera-good-girl-perfume/", retailer="HottPerfume")
    if live_code:
        if live_code not in hp_caption or "orders of $50 or more" not in hp_caption or "before the code" not in hp_caption:
            fail(hp_caption)
        if "stack" in hp_caption.lower() or "utm_source=tiktok&utm_medium=social" not in hp_caption:
            fail(hp_caption)
        if any(code in hp_caption for code in stale_codes):
            fail(hp_caption)
    else:
        if any(code in hp_caption for code in ("SCENTDEALS", "GIFT26")):
            fail("an ended HottPerfume coupon stayed in the caption")
        if "utm_source=tiktok&utm_medium=social" not in hp_caption:
            fail(hp_caption)
    hp_pin = social_links.pin_caption("Good Girl", "/fragrance/carolina-herrera-good-girl-perfume/", retailer="HottPerfume")
    if live_code:
        if live_code not in hp_pin or "utm_source=pinterest&utm_medium=social" not in hp_pin:
            fail(hp_pin)
        if any(code in hp_pin for code in stale_codes):
            fail(hp_pin)
    else:
        if any(code in hp_pin for code in ("SCENTDEALS", "GIFT26")):
            fail("an ended HottPerfume coupon stayed in the pin caption")
        if "utm_source=pinterest&utm_medium=social" not in hp_pin:
            fail(hp_pin)
    fs_pin = social_links.pin_caption("Jazz Club", "/fragrance/maison-margiela-replica-jazz-club/", retailer="FragranceShop")
    if (live_code and live_code in fs_pin) or any(code in fs_pin for code in stale_codes):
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
    events = subprocess.run(
        ["node", "-e", NODE_EVENTS, JS, CJ, AWIN, RAKUTEN],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if events.returncode != 0:
        fail(events.stderr or events.stdout or "node events failed")
    ev = json.loads(events.stdout)
    def payload_of(click, network, merchant, placement):
        if not click.get("fired") or not click.get("event"):
            fail(f"{network} click did not fire: {click}")
        name, kind, data = click["event"][0], click["event"][1], click["event"][2]
        if name != "event" or kind != "affiliate_click":
            fail(f"{network} event name: {click['event']}")
        if data.get("network") != network:
            fail(f"{network} network: {data}")
        if data.get("merchant") != merchant:
            fail(f"{network} merchant: {data}")
        if data.get("placement") != placement:
            fail(f"{network} placement: {data}")
        if data.get("channel") != "pinterest":
            fail(f"{network} channel: {data}")
        if data.get("transport_type") != "beacon":
            fail(f"{network} transport: {data}")
        if data.get("page_path") != "/fragrance/carolina-herrera-good-girl-perfume/":
            fail(f"{network} path: {data}")
        if not data.get("link_text"):
            fail(f"{network} missing link_text: {data}")
    payload_of(ev["cjClick"], "cj", "FragranceShop", "grid")
    payload_of(ev["awinClick"], "awin", "HottPerfume", "link")
    payload_of(ev["rakutenClick"], "rakuten", "FragranceNet", "link")
    if ev["plainClick"].get("fired"):
        fail(f"plain retailer click fired: {ev['plainClick']}")
    if ev["mouse"].get("fired"):
        fail(f"mousedown fired affiliate_click: {ev['mouse']}")
    if ev["menu"].get("fired"):
        fail(f"contextmenu fired affiliate_click: {ev['menu']}")
    if "sid=pinterest-" not in (ev["cjClick"].get("href") or ""):
        fail(f"cj click href was not stamped: {ev['cjClick'].get('href')}")
    if "clickref=pinterest" not in (ev["awinClick"].get("href") or ""):
        fail(f"awin click href was not stamped: {ev['awinClick'].get('href')}")
    if ev["rakutenClick"].get("href") != RAKUTEN:
        fail("rakuten click href was rewritten")
    placed = ev["placedClick"]["event"][2]
    if placed.get("placement") != "cta" or placed.get("merchant") != "FragranceShop":
        fail(f"data attributes ignored: {placed}")
    if ev["payloads"]["plain"] is not None:
        fail("non-affiliate payload was built")
    if ev["payloads"]["unknown"]["merchant"] != "unknown" or ev["payloads"]["unknown"]["placement"] != "cta":
        fail(f"unknown merchant payload: {ev['payloads']['unknown']}")
    if ev["cjNetwork"] != "cj" or ev["awinNetwork"] != "awin" or ev["rakutenNetwork"] != "rakuten":
        fail("network helpers missed a tracker")
    if not ev["isAlert"] or not ev["isNews"] or ev["isOther"]:
        fail(f"signup form detection: alert={ev['isAlert']} news={ev['isNews']} other={ev['isOther']}")
    if ev["alertKind"] != "price_alert" or ev["newsKind"] != "newsletter":
        fail(f"form kind: {ev['alertKind']} {ev['newsKind']}")
    if ev["pathKind"] != "price_alert" or ev["homeKind"] != "newsletter":
        fail(f"path form kind: {ev['pathKind']} {ev['homeKind']}")
    alert = ev["alertEvent"]
    if not alert or alert[1] != "price_alert_signup" or alert[2].get("form_kind") != "price_alert":
        fail(f"price alert submit: {alert}")
    if alert[2].get("channel") != "pinterest" or alert[2].get("transport_type") != "beacon":
        fail(f"price alert payload: {alert}")
    if alert[2].get("page_path") != "/fragrance/carolina-herrera-good-girl-perfume/":
        fail(f"price alert path: {alert}")
    news = ev["newsEvent"]
    if not news or news[1] != "price_alert_signup" or news[2].get("form_kind") != "newsletter":
        fail(f"newsletter submit: {news}")
    if news[2].get("page_path") != "/":
        fail(f"newsletter path: {news}")
    if ev["otherFired"]:
        fail("unrelated form submit fired price_alert_signup")
    print("channel tests ok")
    print(got["pin"])
    print(got["awin"])


if __name__ == "__main__":
    main()
