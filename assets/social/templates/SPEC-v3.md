# Social Media Fixer — Build v1 (Dec 31, 2026)
Decision locked: **S-A + M-A system** (one layout, two colorways).
Scent social dark base = **Navy #161A4A** (not the website ink), Gold #E7B75F, Cream #FAF8F5, Plum #6B2D5C accent, Deal Red #C0392B.
Makeup = M-A as drafted: Plum-Brown #2B1C22, Berry #9E1B4A, Blush #F0A8B8, Pale Blush #FFF6F4, Badge #C2185B, Muted #6D5960.
Disclosure ruling locked: **Makeup X = "Ad:" first, no hashtags. #ad everywhere else.**
Voice locked: **"I" everywhere** (bios, captions, pinned, video on-screen text). No "we".
Nothing in this spec invents a price or claim. Every price/was/%/shade/size/retailer field is filled from that day's verified site feed only.

Assets rendered and attached (folder: assets/):
- scent-avatar-800.png, makeup-avatar-800.png (800×800)
- scent-x-banner-1500x500.png (1500×500)
- scent-youtube-banner-2560x1440.png (2560×1440, content inside safe area)
- scent-pinterest-cover-1600x900.png, makeup-pinterest-cover-1600x900.png (1600×900)
- Templates: scent/makeup pin 1000×1500, X 1080×1350, video cover 1080×1920
- Makeup X banner: **KEEP the existing one.** It is the strongest profile asset in the audit (plum serif wordmark, domain, flat-lay, on-palette). No change.

---

## 1. Shared deal template spec
Base structure = the existing Makeup pin (product image top, sale vs was, % off, footer), re-skinned per colorway. One grid for both brands; only colors + footer domain change.

### Pin — 1000×1500
- Margins 60px. White product card, radius 28px, on Cream (Scent) / Pale Blush (Makeup).
- Badge: top-left, overlapping card edge, filled Deal Red #C0392B (Scent) / #C2185B (Makeup), white text `-[XX]%`, min **44px bold**.
- Brand line above image: min **30px bold**, all caps, letterspaced.
- Product image area: ~1000×630px inside card, white background, object-fit contain, no retailer watermark cropping.
- Product name: **52px bold**, max 2 lines. Size (Scent) / Size + Shade (Makeup): **40px**, muted. Shade is never dropped on Makeup; size is never dropped on Scent.
- Price: **84px extra-bold** in Plum (Scent) / Berry (Makeup). `was [Was]`: 42px, muted, strikethrough. Never render price below 72px on a pin.
- Retailer + date line: `at [Retailer] · Checked [date]`, **38px**.
- Footer strip: full-bleed, 110px tall, Ink #1D1B20 (Scent) / Plum-Brown #2B1C22 (Makeup), white bold **38px**: `scentdealsdaily.com · #ad` / `makeupdealsdaily.com · #ad`. Gold footer text is banned (audit: low contrast).
- Phone test rule: at 250px-wide display, price, %, retailer and footer must be legible without zoom. If a field doesn't fit at the minimum size, shorten the name — never shrink the type.

### X image — 1080×1350 (4:5, largest in-feed crop-safe)
Same grid, scaled: margins 65px; badge min 48px; name 56px; size/shade 43px; price 90px (min 78px); retailer/date 41px; footer 120px tall, 41px text.
Makeup X footer carries **no #ad** (disclosure is the "Ad:" caption prefix instead).

### Video cover / opening frame — 1080×1920
- First frame = the deal card, not a cinematic scene and not text-only. Same card grid centred vertically.
- Safe zones: keep all text inside x 120–960, y 260–1560 (TikTok/YouTube UI overlays cover top, bottom and right rail).
- Minimums are larger here: name **64px**, price **110px**, badge **56px**, retailer **48px**, footer domain **48px** on a solid strip (never over footage).
- Hold the cover frame ≥1.0s. Price appears on the cover, not only later in the video (audit: in-frame price text was too small — this spec replaces it, it does not layer on top of it).
- One opening style only, both platforms, both brands (colorway aside). The navy-text-card vs cinematic alternation ends.

## 2. Avatars (rendered, attached)
- **Scent — scent-avatar-800.png:** established gold bottle on navy #161A4A, redrawn at ~2.5× the current stroke weight and ~65% of frame height so it survives the X/Pinterest circular crop and 32px rendering. No monogram, per your call. Export at 800×800; platforms downscale.
- **Makeup — makeup-avatar-800.png:** lipstick + price-tag icon only, **no "MDD"**, white/gold-tan icon on Berry #9E1B4A (the audit avatar's pale pink + thin serif MDD was unreadable small; berry also separates it from the pale Pinterest/X page backgrounds). Same 800×800.
- Note: these are clean flat PNG renders. If you want the bottle's curved-shoulder line-art exactly as the current avatar, say so and I'll do a vector-trace pass — the geometry in this v1 is a simplified bold bottle, deliberately, for small-size legibility.

## 3. Banners (rendered, attached)
- **Scent X — 1500×500:** navy, gold serif wordmark centre-right, rule, `Compare daily fragrance prices`, `scentdealsdaily.com` in gold bold, 3 gold bottle outlines far right. **Lower-left 375×250px kept completely clear** for the avatar overlap. No products/prices (evergreen).
- **Scent YouTube — 2560×1440:** all wordmark/tagline/URL content inside the **1546×423 safe area (x 507–2053, y 508–931)**; faint bottle row sits below the safe area as desktop-only decoration, so the TV crop shows bottles and the desktop/mobile crop can no longer cut bottles to caps/necks — there is nothing essential outside the safe area to cut.
- **Scent Pinterest cover — 1600×900:** navy, gold bottle left, gold serif wordmark, `Real fragrance price drops, checked daily`, URL.
- **Makeup Pinterest cover — 1600×900:** matches the kept Makeup X banner system: pale blush ground, plum serif wordmark, `Real makeup price drops, checked daily`, berry URL, lipstick-and-tag mark right.
- **Makeup X banner: keep existing.** No file attached for it because no change is proposed.

## 4. Final bios — parallel, "I" voice, https links
Parallel structure: [what I check] + [how often] + [trust line] + link.

**ScentDealsDaily**
- X (link field: https://scentdealsdaily.com): `I compare designer fragrance prices across 5 stores every day and post the real drops. No marketplace sellers, no fake sales.`
- Pinterest (link: https://scentdealsdaily.com): `I check designer fragrance prices daily across 5 stores and pin the real price drops — with the was price, every time. Full comparisons: scentdealsdaily.com`
- TikTok (80-char bio; link in bio field: https://scentdealsdaily.com): `I post real fragrance price drops daily. Full prices 👇`
- YouTube (About; link: https://scentdealsdaily.com): `I compare designer fragrance prices across 5 authorised stores every day and post the drops that are actually worth it. Every video shows the price I checked that day. Full price history for every bottle: https://scentdealsdaily.com · I may earn a commission on links, at no cost to you.`

**MakeupDealsDaily**
- X (link field: https://makeupdealsdaily.com): `I compare makeup prices every morning and post the real drops — sale price, was price, and % off, side by side.`
- Pinterest (link: https://makeupdealsdaily.com): `I check makeup prices every morning and pin the real price drops — with shade, was price, and % off on every pin. Full deals: makeupdealsdaily.com`
- TikTok (if/when opened — no signup made): `I post real makeup price drops daily. Full prices 👇`
- YouTube (if/when opened — no signup made): `I compare makeup prices every morning and post the drops that are actually worth it, with the shade and was price shown. Full deals: https://makeupdealsdaily.com · I may earn a commission on links, at no cost to you.`

## 5. Evergreen pinned posts (X) — copy + intro image spec
Evergreen = no price, no dated deal (replaces Scent's dated Dec 29 Montblanc pin).

**Scent — pinned copy:**
`I check designer fragrance prices every day across FragranceShop, Perfumania, FragranceNet, eCosmetics and HottPerfume — and I only post a deal when the drop is real. Start with today's checked deals 👇 https://scentdealsdaily.com #ad`
Intro image spec: 1080×1350 template grid, navy ground, gold bottle centre, headline `Real fragrance price drops, checked daily` 64px serif gold, subline `Compared across 5 stores` 44px white, footer strip as §1. No product, no price.

**Makeup — pinned copy (first pinned post on the account):**
`Ad: I compare makeup prices every morning and post the real drops here — sale price, was price, and % off, side by side, with the shade named. Start with today's checked deals 👇 https://makeupdealsdaily.com`
Intro image spec: same 1080×1350 grid, pale blush ground, lipstick-and-tag mark centre, headline `Real makeup price drops, checked daily` 64px serif plum-brown, subline `Checked every morning` 44px berry, footer strip as §1 (no #ad in image; "Ad:" leads the copy).

## 6. Pinterest board covers
One cover system per brand. Cover = a dedicated 1000×1500 cover pin (same grid as §1) whose **title zone is the top 40%**, because Pinterest crops board covers from the pin — title, icon and ground colour must all sit in that top zone, nothing essential below 600px.
- Layout (both): brand ground (Navy / Pale Blush), board icon centred at 300px from top, board title **72px bold serif** (Gold / Plum-Brown), small footer domain 36px at 560px. No product photo, no price — covers are evergreen.
- **Scent covers:** Men's Cologne Deals (bottle icon) · Women's Perfume Deals (bottle icon) · Fragrance Deals Under $30 (price-tag icon) · Luxury Fragrance Deals (bottle + gold rule) · Fragrance Gift Sets (gift-box icon) · Fragrance Comparisons (two-bottle icon). **"Products To Buy": NO cover — removal pending Amin, do not dress it.**
- **Makeup covers:** Makeup Deals (lipstick+tag) · Lip Deals (lipstick) · Face Makeup Deals (compact) · Eye Makeup Deals (mascara wand) · Makeup Gift Sets on Sale (gift box) · Concealer Deals (concealer tube) · Mented Cosmetics Bundles (bundle/stack icon). Empty boards get covers only when their first pin posts — a cover on an empty board advertises the emptiness.

## 7. Caption patterns
### Scent X (fixes the dense-paragraph feed) — max 3 short lines, never a paragraph:
```
[Brand] [Name] ([size]) — $[price] (was $[was]) at [Retailer]
I checked this on [date]. [link]
#ad
```
One deal per post. No thread, no extra commentary line, no emoji except none. If it doesn't fit in 3 lines, the name gets shortened, not the font of the deal.

### TikTok / YouTube Shorts (same video, same text, both platforms)
- Title: `[Brand] [Name] — $[price] (was $[was]) #ad`
- On-screen: cover frame per §1 (≥1.0s) → bottle/product shot → price card returns for the final 2s with `Full comparison: scentdealsdaily.com`.
- Description (2 lines max):
```
I checked this price on [date] at [Retailer]. Price can change — the site shows the latest check.
Full comparison: https://scentdealsdaily.com #ad
```
- Voice: "I" in every line. No "we check" anywhere, including older scheduled copy — flag any queued "we" captions to me and I'll rewrite them in this pattern before they post.

---
**Open items I did not touch:** "Products To Buy" board removal (Amin's call) · Scent site favicon/OG and footer social links (Website Fixer's lane / site side, not social profiles) · TikTok bio link and YouTube featured video (profile edits for you to apply with this spec; no account changes made by me).

---
## V2 changelog (Dec 31, per Fixer verdicts)
- APPROVED unchanged: Scent X banner 1500x500, Scent YouTube banner 2560x1440.
- Avatars redone: Scent = trace of the current curved-shoulder bottle (source 400px), stroke thickened ~2.5x, bottle 65% of frame, navy #161A4A. Note: at source resolution, thickening merges the fine double-line detail into a single bold line - deliberate, it is what survives 48px. Makeup = original lipstick+tag illustration cut out, "MDD" removed, on berry #9E1B4A with a white outline.
- Templates v2: product area enlarged (to 60% of height), name 56px+, price 96px+, was 44px with strikethrough through the number, brand kicker 34px+ left-aligned beside the badge, dead card space removed.
- Scent colorway corrected: footer strip navy #161A4A, price in navy, gold only on navy. Makeup colorway unchanged.
- Wordmark on templates + covers: bold sans, "Deals" in accent (gold on navy / blush / berry). Serif wordmark remains banner-only.
- Files: *-v2-*.png in assets/ (avatars, both pins, both X templates, both video covers, both Pinterest covers).

---
## V3 changelog (Dec 31, per Fixer verdicts)
- LOCKED from v2: both pin templates, both X templates, Makeup video cover, both Pinterest covers.
- Scent video cover v3 (scent-video-cover-v3-1080x1920.png): rebuilt on a navy canvas with the whole card inside the safe area - all text out of the bottom 420px (card ends at y=1500 of 1920, footer strip inside the card, plain navy buffer below) and out of the right 140px (card ends at x=940 of 1080).
- Avatars v3 = true vector redraws, SVG sources in assets/ (scent-avatar.svg, makeup-avatar.svg) + 800px PNG renders (scent-avatar-v3-800.png, makeup-avatar-v3-800.png). Scent: curved-shoulder bottle, smooth gold stroke 24 units on navy #161A4A, bottle 65% of frame, circle-crop centred. Makeup: flat-vector lipstick + filled price tag (cream fill, dark outline, berry hole) on berry #9E1B4A, no text. Both checked by Muse at 48px in a circle crop before delivery: bottle and lipstick+tag both read clearly. Current live avatars stay live until the Fixer applies v3 - no account changes made by Muse.

## Final bios and pinned-post copy (locked text, from Sec. 4-5)
SCENT X bio: I compare designer fragrance prices across 5 stores every day and post the real drops. No marketplace sellers, no fake sales. | Link: https://scentdealsdaily.com
SCENT Pinterest bio: I check designer fragrance prices daily across 5 stores and pin the real price drops - with the was price, every time. Full comparisons: scentdealsdaily.com
SCENT TikTok bio: I post real fragrance price drops daily. Full prices (link in bio: https://scentdealsdaily.com)
SCENT YouTube about: I compare designer fragrance prices across 5 authorised stores every day and post the drops that are actually worth it. Every video shows the price I checked that day. Full price history for every bottle: https://scentdealsdaily.com - I may earn a commission on links, at no cost to you.
MAKEUP X bio: I compare makeup prices every morning and post the real drops - sale price, was price, and % off, side by side. | Link: https://makeupdealsdaily.com
MAKEUP Pinterest bio: I check makeup prices every morning and pin the real price drops - with shade, was price, and % off on every pin. Full deals: makeupdealsdaily.com
MAKEUP TikTok bio (if/when opened): I post real makeup price drops daily. Full prices (link in bio)
MAKEUP YouTube about (if/when opened): I compare makeup prices every morning and post the drops that are actually worth it, with the shade and was price shown. Full deals: https://makeupdealsdaily.com - I may earn a commission on links, at no cost to you.
SCENT pinned post: I check designer fragrance prices every day across FragranceShop, Perfumania, FragranceNet, eCosmetics and HottPerfume - and I only post a deal when the drop is real. Start with today's checked deals https://scentdealsdaily.com #ad
MAKEUP pinned post: Ad: I compare makeup prices every morning and post the real drops here - sale price, was price, and % off, side by side, with the shade named. Start with today's checked deals https://makeupdealsdaily.com
