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

## Hard rules

- **Never append UTMs to affiliate tracking URLs.** No Awin, CJ, or any other
  network tracking link ever gets a `utm_*` parameter added, edited, or
  stripped by us. UTMs live only on links to our own pages.
- **The Dec 16, 2026 hold on `/go/` channel tagging stays in place.** Do not
  add channel tags to `/go/` redirect links until Mohammad lifts the hold.
- Links in posts point at our own site pages, never at raw affiliate URLs.

## Worked examples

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
