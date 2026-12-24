# UTM naming standard — inbound links to scentdealsdaily.com

One standard for every link WE publish that points at scentdealsdaily.com
(social posts, video descriptions, email sends, partner mentions). All values
are lowercase, always. UTM values are case-sensitive in GA4: `Pinterest` and
`pinterest` report as two different sources, so the lowercase forms below are
the only allowed spellings.

| Parameter | Allowed values / rule |
| --- | --- |
| `utm_source` | The platform the click comes from: `x`, `pinterest`, `youtube`, `brevo`. One source name per platform, never a variant spelling. |
| `utm_medium` | The channel type, matched to GA4's Default Channel Grouping: `social` (X, Pinterest posts), `video` (YouTube), `email` (Brevo sends), `referral` (partner or directory links). Do not invent mediums; a value outside the default grouping falls into GA4's "Unassigned" bucket. |
| `utm_campaign` | The page slug, series name, or deal slug the link promotes, lowercase with hyphens, e.g. `hottperfume-scentdeals-dec22-24`, `le-male-elixir`. One campaign name per effort, reused on every platform that effort runs on. |
| `utm_content` | The creative ID: post date plus a short creative tag, e.g. `2026-12-22-le-parfum`. This is what separates two posts in the same campaign. |

Always send `utm_source`, `utm_medium`, and `utm_campaign` together; add
`utm_content` whenever more than one creative points at the same page.

## GA4 Default Channel Grouping check (verified Dec 22, 2026)

Checked against Google's official "Default channel group" rules
(https://support.google.com/analytics/answer/9756891). Every medium above
lands in its intended channel, none in "Unassigned":

| Our medium | GA4 channel | Rule |
| --- | --- | --- |
| `social` | Organic Social | Known social source, or medium in the social / social-network / social-media set |
| `video` | Organic Video | Known video source, or medium contains "video" |
| `email` | Email | Source or medium is email / e-mail / e_mail |
| `referral` | Referral | Medium is referral / app / link |

Honest status: **GA4 is installed on scentdealsdaily.com** with measurement
ID `G-XKR2Q2MGNY`. Page analytics also include Cloudflare Web Analytics.
GA4 records page views; Enhanced Measurement collects outbound retailer
clicks automatically (event `click` with link_url, link_domain,
outbound=true) with no extra code. `scripts/channel.js` still reads
`utm_source` only. One mapping matters there: Brevo sends use
`utm_source=brevo`, and channel.js maps `brevo` (and the old name
`sendinblue`) to the `newsletter` channel, so email clicks stamp
`newsletter` into CJ sid / Awin clickref instead of `other`.

## Full channel set (Dec 22, 2026 expansion)

Driven by live network data: every CJ sale since Dec 12 stamped `other-`,
and most Awin sales arrived with a blank clickref. channel.js now resolves
these referrers instead of `other`: Android app referrers
(`android-app://` package IDs for Google Search, Pinterest, X, Reddit,
Facebook, Instagram, TikTok, YouTube, Gmail), all international
`pinterest.*` domains, `ddg` (DuckDuckGo), `yahoo`, `brave`, `ecosia`,
`ai` (ChatGPT, Perplexity, Claude, Grok, Gemini, Copilot), and webmail
(Gmail, Outlook, Yahoo Mail, Brevo) as `newsletter`. A stale stored `other`
or `direct` no longer overrides a fresh known referrer on a later visit.
Awin links are baked at build time with a static `clickref=nojs-<product>`
fallback; at click time channel.js rewrites it to `<channel>-<product>`
(capped at 50 characters), so a blank clickref from now on can only come
from an off-site link.

## Hard rules

- **Never append UTMs to affiliate tracking URLs.** No Awin, CJ, or any other
  network tracking link ever gets a `utm_*` parameter added, edited, or
  stripped by us. UTMs live only on links to our own pages.
- **Channel tagging is live, not held.** The Dec 16, 2026 hold on channel
  tagging was lifted on Dec 21, 2026. `scripts/channel.js` already stamps the
  landing channel into CJ `sid` and Awin `clickref` on our own pages at click
  time, by string edit only; it never fetches a tracking URL. There are no
  `/go/` redirect pages in the current build; buy buttons link straight out.
- Links in posts point at our own site pages, never at raw affiliate URLs.

## Worked examples

- X posts for the Dec 24 SCENTDEALS last day (the code's final day; the
  site callouts hide automatically after Dec 24, 2026):
  `https://scentdealsdaily.com/after-christmas-fragrance-deals/?utm_source=x&utm_medium=social&utm_campaign=scentdeals-last-day&utm_content=2026-12-24-<bottle>`
  Build these with `scripts/social_links.py`:
  `publish_url(path, "x", campaign="scentdeals-last-day")` (the helper now
  accepts a campaign and replaces any existing utm_campaign).
- X post for the Dec 22-24 HottPerfume promo:
  `https://scentdealsdaily.com/fragrance/jean-paul-gaultier-le-male-le-parfum-cologne/?utm_source=x&utm_medium=social&utm_campaign=hottperfume-scentdeals-dec22-24&utm_content=2026-12-22-le-parfum`
- Brevo send:
  `https://scentdealsdaily.com/?utm_source=brevo&utm_medium=email&utm_campaign=friday-deals&utm_content=2026-12-18-send`
- YouTube Short description:
  `https://scentdealsdaily.com/valentino-born-in-roma-deals/?utm_source=youtube&utm_medium=video&utm_campaign=born-in-roma&utm_content=short-1`

Reference: Google Analytics Help, "URL builders: Collect campaign data with
custom URLs" (https://support.google.com/analytics/answer/10917952). Studied
in the DealsDaily College attribution block, Dec 21, 2026; this sheet is the
ScentDealsDaily application of that lesson.
