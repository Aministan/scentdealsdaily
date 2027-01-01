#!/usr/bin/env python3
"""Site URLs we publish on social. Each link carries that channel's utm_source.

Pinterest pin destinations, TikTok and YouTube descriptions and bios, X posts,
and Buffer text all go through publish_url. The page path stays a normal site
path. Nothing here builds or requests an affiliate click URL. An Awin link a
caller puts in a caption body is stamped with that channel's clickref
(x-/pin-/yt-/tt-<page slug>), never requested.
"""
from __future__ import annotations

import re

import links

SITE = "https://scentdealsdaily.com"
PUBLISH_CHANNELS = ("pinterest", "tiktok", "youtube", "x")
# First line of every social caption, before the deal or the link.
DISCLOSURE = "#ad Affiliate links: we may earn a commission if you buy through links on our site. Confirm price and stock at the store."


def _with_disclosure(body):
    body = (body or "").strip()
    if body.lower().startswith("#ad"):
        return body
    return DISCLOSURE + ("\n" + body if body else "")


def publish_url(path, source, campaign=None):
    """Absolute page URL with ?utm_source=<channel>&utm_medium=social.

    path is a site path (/fragrance/example/) or an absolute scentdealsdaily.com
    URL. A fragment after # is kept. An existing utm_source or utm_medium is
    replaced so the published channel is the one this call names. campaign,
    when given, is set as utm_campaign (an existing one is replaced); when
    omitted, no utm_campaign is added.
    """
    source = (source or "").strip().lower()
    if source not in PUBLISH_CHANNELS:
        raise ValueError(f"publish channel must be one of {PUBLISH_CHANNELS}")
    campaign = (campaign or "").strip()
    path = path or "/"
    frag = ""
    if "#" in path:
        path, frag = path.split("#", 1)
        frag = "#" + frag
    if path.startswith("http://") or path.startswith("https://"):
        url = path
    else:
        if not path.startswith("/"):
            path = "/" + path
        url = SITE + path
    base, _, query = url.partition("?")
    kept = [
        part for part in query.split("&")
        if part and not part.startswith("utm_source=") and not part.startswith("utm_medium=")
        and not (campaign and part.startswith("utm_campaign="))
    ]
    kept.append("utm_source=" + source)
    kept.append("utm_medium=social")
    if campaign:
        kept.append("utm_campaign=" + campaign)
    return base + "?" + "&".join(kept) + frag


_CHANNEL_PREFIX = {"x": "x", "pinterest": "pin", "youtube": "yt", "tiktok": "tt"}
_AWIN_IN_TEXT = re.compile(r"https?://[^\s\"'<>)\]]*awin1\.com[^\s\"'<>)\]]*")


def _stamp_awin(body, channel, path):
    """Awin links in a caption body carry this channel's clickref."""
    bits = [bit for bit in (path or "").split("/") if bit]
    slug = bits[-1] if bits else "home"
    prefix = _CHANNEL_PREFIX[channel]
    return _AWIN_IN_TEXT.sub(
        lambda match: links.with_clickref(match.group(0), prefix, slug), body or ""
    )


def buffer_text(channel, body, path, campaign=None):
    """One Buffer post for a single channel. The link matches that channel."""
    return _with_disclosure(_stamp_awin(body, channel, path)) + "\n" + publish_url(path, channel, campaign=campaign)


def _coupon_line(retailer):
    """HottPerfume reader code, and only when that store is the one named."""
    if retailer != "HottPerfume":
        return ""
    import hott_coupon
    return hott_coupon.caption_line(retailer)


def video_caption(channel, title, path, retailer="", campaign=None):
    """TikTok or YouTube description. The link is that channel's utm_source.

    retailer adds the HottPerfume reader code only when the bottle's store is
    HottPerfume. Another store keeps the title and the link.
    """
    if channel not in ("tiktok", "youtube"):
        raise ValueError("video caption channel is tiktok or youtube")
    body = (title or "").strip()
    extra = _coupon_line(retailer)
    if extra:
        body = body + "\n" + extra
    return _with_disclosure(_stamp_awin(body, channel, path)) + "\n" + publish_url(path, channel, campaign=campaign)


def pin_caption(title, path, retailer="", campaign=None):
    """Pinterest description. The code is added only for a HottPerfume bottle."""
    body = (title or "").strip()
    extra = _coupon_line(retailer)
    if extra:
        body = body + "\n" + extra
    return _with_disclosure(_stamp_awin(body, "pinterest", path)) + "\n" + publish_url(path, "pinterest", campaign=campaign)


def bio_link(channel):
    """Profile link for TikTok, YouTube, X, or Pinterest."""
    return publish_url("/", channel)


def buffer_templates(path="/", body="Checked fragrance deals at authorized retailers.", campaign=None):
    """Buffer text for each network we post to. One link, one utm_source."""
    return [
        {"channel": channel, "text": buffer_text(channel, body, path, campaign=campaign)}
        for channel in PUBLISH_CHANNELS
    ]
