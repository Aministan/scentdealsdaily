# RM-02 indexation hygiene (2026-11-29)

Google Search Console for the week of 2026-11-15 to 2026-11-21 showed indexed pages down from 138 to 73, 171 pages "crawled - currently not indexed", and impressions down from 186/week to 7/week. The extra URLs were templated `/gifts/` lists that repeat the same checked bottles under a new recipient or a new sale name.

This pass noindexes the thinnest of those lists. The pages stay on disk, the Buy buttons stay, and nothing is redirected or deleted. `scripts/build.py` reads `data/noindex_gifts.json` on every build, including the daily refresh.

## How a page was scored

Every generated `/gifts/<slug>/` page on the 2026-11-29 price check was scored from the built HTML:

- Unique copy length: visible text after the lead Buy, the cards, the chip nav, the "More gift guides" rail, and the email form are removed.
- Distinct priced bottles: the card names on that page.
- Overlap: Jaccard similarity of that bottle set with the closest other gift page.

130 gift subpages were on disk before this pass (129 indexable plus the alias `/gifts/fragrance-stocking-stuffers-under-25/`, which was already `noindex,follow` and canonicalized to `/gifts/stocking-stuffer-fragrances/`). 69 of them shared 60% or more of their bottles with another gift page. Several pairs were the same bottle list (Jaccard 1.00).

## Other families

These were inventoried and left indexable. They are not the thin recipient template.

- `/`, `/men/`, `/women/`, `/unisex/`, `/best-sellers/`, `/black-friday-fragrance-deals/`, `/cyber-monday-fragrance-deals/`, `/cyber-monday-cologne-deals/`, `/cyber-monday-perfume-deals/`
- Every `/fragrance/` deal page
- Every `/best/` page
- Every `/black-friday/<brand>/` page that already has 3 or more priced bottles. Four brand pages (Dolce & Gabbana, Maison Margiela, Montblanc, Prada) were already `noindex,follow` because this check has fewer than 3 bottles. That rule was already in the generator. Those pages stay live.
- Every `/vs/` comparison and every `/dupe/` and `/dupes/` page
- CJ shopper IDs in `docs/ceo_log.md` use the prefixes `deal-`, `best-`, and `bfcm-` for bottle pages, `/best/` pages, and the Black Friday / Cyber Monday landings. `data/winners.json` stores SKUs, not shopper IDs. None of those sale pages were noindexed. Gift pages use the `gifts-` prefix, which is not a sale SID.

## Indexed `/gifts/` URLs (60)

The hub plus 59 subpages. Three proven-bottle guides are not in this build because a required bottle left the price check (`paco-rabanne-christmas-gifts` needs 4 and has 3, `1-million-christmas-cologne-deals` needs 2 and has 1, `replica-christmas-gifts` needs 3 and has 2). They are not in the noindex list, so the daily refresh publishes them again when the bottles return.

| URL | Why it stays indexed |
| --- | --- |
| `/gifts/` | Gift hub |
| `/gifts/for-him/` | Structural men's hub |
| `/gifts/for-her/` | Structural women's hub |
| `/gifts/under-50/` | Structural budget hub |
| `/gifts/gift-sets/` | Structural gift-set hub |
| `/gifts/holiday-gift-sets/` | Search Console impressions (week of 2026-11-01) |
| `/gifts/luxury-fragrance-gifts/` | Search Console click and impressions |
| `/gifts/fragrance-gifts-for-teens/` | Search Console impressions |
| `/gifts/perfume-gifts-for-mother-in-law/` | Search Console impressions |
| `/gifts/veterans-day-cologne-gifts/` | Search Console click |
| `/gifts/stocking-stuffer-minis/` | Search Console impressions |
| `/gifts/christmas-cologne-gifts-for-him/` | Search Console impressions |
| `/gifts/le-male-christmas-gifts/` | Christmas list built on Le Male, a proven seller |
| `/gifts/la-vie-est-belle-christmas-gifts/` | Christmas list built on La Vie Est Belle |
| `/gifts/good-girl-perfume-gift-deals/` | Christmas / sale list built on Good Girl |
| `/gifts/good-girl-black-friday-deal/` | Good Girl and Very Good Girl, both sold |
| `/gifts/good-girl-vs-la-vie-est-belle/` | Two proven women's bottles |
| `/gifts/la-vie-est-belle-black-friday-deal/` | La Vie Est Belle sizes that sold |
| `/gifts/le-male-le-parfum-or-elixir/` | The two Le Male bottles that sold |
| `/gifts/afternoon-delight-good-girl-gift/` | Afternoon Delight and Good Girl |
| `/gifts/best-selling-colognes-2026/` | Named cologne list, not a recipient clone |
| `/gifts/best-selling-perfumes-2026/` | Named perfume list |
| `/gifts/best-selling-cologne-gifts-black-friday/` | Bottles shoppers bought |
| `/gifts/best-selling-mens-cologne-black-friday/` | Men's bottles shoppers bought |
| `/gifts/black-friday-best-selling-perfume-gifts/` | Women's bottles shoppers bought |
| `/gifts/best-selling-perfume-deals-black-friday/` | Distinct Black Friday perfume set |
| `/gifts/best-selling-womens-perfume-gifts-under-100/` | Proven women's bottles under $100 |
| `/gifts/best-selling-fragrance-deals-this-week/` | This week's proven bottles |
| `/gifts/famous-fragrance-gifts-under-100/` | Named bottles under $100 |
| `/gifts/christmas-cologne-gifts-under-100/` | Proven-bottle Christmas budget list |
| `/gifts/christmas-cologne-gifts-under-50/` | Separate men's budget from the $100 list |
| `/gifts/christmas-perfume-gifts-under-100/` | Women's Christmas budget list |
| `/gifts/christmas-perfume-gifts-under-50/` | Separate women's budget from the $100 list |
| `/gifts/christmas-perfume-gifts-for-her/` | Women's Christmas hub (6 or more bottles) |
| `/gifts/christmas-cologne-gifts-for-dad-under-100/` | Buying page with its own also-popular row |
| `/gifts/cologne-gifts-for-husband-under-100/` | Tight husband list under $100 |
| `/gifts/cologne-gifts-for-boyfriend-under-100/` | Tight boyfriend list, different bottles from the husband list |
| `/gifts/perfume-gifts-for-wife-under-100/` | Tight wife list under $100 |
| `/gifts/perfume-gifts-for-her-under-25/` | Floor price list, not a recipient clone |
| `/gifts/calvin-klein-christmas-fragrance-deals/` | One house, Christmas |
| `/gifts/black-friday-calvin-klein-under-30/` | Same house, under $30, different bottles |
| `/gifts/cyber-monday-famous-fragrance-deals/` | Cyber Monday named-bottle list |
| `/gifts/cyber-monday-luxury-fragrance-deals/` | Cyber Monday compare-at list |
| `/gifts/cyber-monday-womens-perfume-under-100/` | Cyber Monday women's buying page |
| `/gifts/black-friday-unisex-fragrance-deals/` | Unisex sale list with low overlap |
| `/gifts/black-friday-designer-cologne/` | Designer cologne sale list |
| `/gifts/black-friday-gift-sets/` | Homepage money row links this page |
| `/gifts/luxury-cologne-gifts-for-him/` | Compare-at men's list |
| `/gifts/luxury-perfume-gifts-for-her/` | Compare-at women's list |
| `/gifts/luxury-fragrance-gifts-under-100/` | Luxury bottles whose checked price is under $100 |
| `/gifts/classic-cologne-gifts/` | Classic names, low overlap with the recipient lists |
| `/gifts/his-and-hers-fragrance-gifts/` | House pairs, not a single-gender clone |
| `/gifts/fragrance-gifts-for-couples/` | Couples list, low overlap |
| `/gifts/hanukkah-fragrance-gifts/` | Separate occasion |
| `/gifts/christmas-vanilla-fragrance-gifts/` | Vanilla filter, not a recipient swap |
| `/gifts/winter-cologne-gifts/` | Season filter with its own bottle mix |
| `/gifts/stocking-stuffer-fragrances/` | Broader stocking list. The minis page is separate and has impressions |
| `/gifts/last-minute-christmas-fragrance-gifts/` | Late-December list |
| `/gifts/christmas-gift-sets-for-her-under-50/` | Women's sets under $50 |
| `/gifts/christmas-gift-sets-for-men-under-100/` | Men's sets under $100 |

## Noindexed URLs (70)

Each of these is still generated. The head is `<meta name="robots" content="noindex,follow">`. The URL is omitted from `sitemap.xml`, `llms.txt`, and `feed.xml`. The Buy button still uses the existing CJ shopper-id format. A SKU that leaves the price check skips that card, or skips the page when it falls under its bottle minimum. It does not remove the slug from this list and it does not crash the build.

The reason column is the closest other gift page by shared bottles (Jaccard). "Same list" means Jaccard 1.00. Recipient pages are the same template with the audience name swapped.

| URL | Bottles | Overlap | Closest page | Why noindex |
| --- | --- | --- | --- | --- |
| `/gifts/best-mens-cologne-under-40/` | 7 | 1.00 | black-friday-cologne-under-40 | Same list as another under-$40 men's page |
| `/gifts/black-friday-cologne-under-40/` | 7 | 1.00 | best-mens-cologne-under-40 | Same list |
| `/gifts/cyber-monday-cologne-under-40/` | 7 | 1.00 | black-friday-cologne-under-40 | Same list as the Black Friday under-$40 page |
| `/gifts/black-friday-perfume-under-30/` | 7 | 1.00 | cyber-monday-perfume-under-30 | Same list |
| `/gifts/cyber-monday-perfume-under-30/` | 7 | 1.00 | black-friday-perfume-under-30 | Same list |
| `/gifts/black-friday-perfume-under-40/` | 10 | 1.00 | perfume-gifts-for-her-under-40 | Same list |
| `/gifts/perfume-gifts-for-her-under-40/` | 10 | 1.00 | black-friday-perfume-under-40 | Same list |
| `/gifts/perfume-gifts-for-her-under-30/` | 6 | 1.00 | christmas-perfume-gifts-for-sister | Same list |
| `/gifts/christmas-perfume-gifts-for-sister/` | 6 | 1.00 | perfume-gifts-for-her-under-30 | Same list, recipient template |
| `/gifts/cyber-monday-gift-sets/` | 16 | 1.00 | black-friday-gift-sets | Same set list. The Black Friday set page stays indexed because the homepage links it |
| `/gifts/black-friday-luxury-perfume/` | 19 | 0.86 | luxury-perfume-gifts-for-her | Near copy of the indexed luxury women's page |
| `/gifts/secret-santa-fragrances-under-30/` | 14 | 0.86 | under-50 | Mostly the under-$50 hub |
| `/gifts/christmas-gift-sets-under-50/` | 6 | 0.83 | christmas-gift-sets-for-her-under-50 | Near copy of the indexed her-under-$50 set page |
| `/gifts/cologne-gifts-for-dad/` | 29 | 0.83 | christmas-cologne-gifts-under-100 | Long clone of the indexed Christmas cologne list |
| `/gifts/christmas-cologne-gift-sets/` | 5 | 0.80 | christmas-gift-sets-for-men-under-100 | Near copy of the indexed men's set page |
| `/gifts/cologne-gifts-for-him-under-100/` | 5 | 0.80 | best-selling-mens-cologne-black-friday | Same band as the indexed best-selling men's list |
| `/gifts/thanksgiving-fragrance-gifts/` | 13 | 0.80 | perfume-gifts-for-girlfriend | Occasion name on a shared bottle list |
| `/gifts/christmas-perfume-gifts-for-mom/` | 24 | 0.79 | christmas-perfume-gifts-under-100 | Recipient template over the indexed under-$100 list |
| `/gifts/perfume-gifts-for-her-under-50/` | 13 | 0.77 | black-friday-perfume-under-40 | Budget clone |
| `/gifts/christmas-perfume-gift-sets/` | 16 | 0.75 | cyber-monday-perfume-gift-sets | Set list shared with the Cyber Monday set page |
| `/gifts/cyber-monday-perfume-gift-sets/` | 12 | 0.75 | christmas-perfume-gift-sets | Same set family |
| `/gifts/stocking-stuffers-for-men/` | 7 | 0.75 | black-friday-cologne-under-40 | Stocking name on the under-$40 men's list. Minis stay indexed |
| `/gifts/perfume-gifts-for-grandma/` | 9 | 0.73 | perfume-gifts-for-mother-in-law | Recipient template. Mother-in-law stays indexed (impressions) |
| `/gifts/cologne-gifts-for-him-under-50/` | 10 | 0.70 | black-friday-cologne-under-40 | Budget clone |
| `/gifts/stocking-stuffers-for-her/` | 10 | 0.70 | black-friday-perfume-under-30 | Stocking name on a cheap women's list |
| `/gifts/christmas-cologne-gifts-for-son/` | 6 | 0.67 | cologne-gifts-for-brother | Recipient template |
| `/gifts/cologne-gifts-for-brother/` | 9 | 0.67 | christmas-cologne-gifts-for-son | Recipient template |
| `/gifts/christmas-fragrance-gifts-under-30/` | 9 | 0.64 | secret-santa-fragrances-under-30 | Cheap mixed list |
| `/gifts/cologne-gifts-for-boyfriend/` | 12 | 0.62 | cologne-gifts-for-brother | Recipient template. The under-$100 boyfriend page stays indexed |
| `/gifts/perfume-gifts-for-wife/` | 11 | 0.62 | perfume-gifts-for-mother-in-law | Recipient template. The under-$100 wife page stays indexed |
| `/gifts/perfume-gifts-for-sister/` | 10 | 0.60 | perfume-gifts-for-girlfriend | Recipient template |
| `/gifts/christmas-minis-under-40/` | 7 | 0.58 | stocking-stuffer-minis | Near copy of the minis page that has impressions |
| `/gifts/perfume-gifts-for-aunt/` | 9 | 0.58 | perfume-gifts-for-mother-in-law | Recipient template |
| `/gifts/christmas-perfume-gifts-for-girlfriend/` | 5 | 0.25 | perfume-gifts-for-hostess | Recipient template |
| `/gifts/christmas-perfume-gifts-for-wife/` | 6 | 0.50 | perfume-gifts-for-daughter-in-law | Recipient template |
| `/gifts/christmas-cologne-gifts-for-boyfriend/` | 6 | 0.50 | christmas-cologne-gifts-under-50 | Recipient template |
| `/gifts/christmas-cologne-gifts-for-dad/` | 5 | 0.38 | christmas-cologne-gifts-for-husband | Recipient template. The under-$100 dad buying page stays indexed |
| `/gifts/christmas-cologne-gifts-for-husband/` | 6 | 0.50 | christmas-cologne-gifts-for-son | Recipient template. The under-$100 husband page stays indexed |
| `/gifts/cologne-gifts-for-brother-in-law/` | 6 | 0.33 | cologne-gifts-for-father-in-law | Recipient template |
| `/gifts/cologne-gifts-for-father-in-law/` | 6 | 0.50 | fragrance-gifts-for-boss | Recipient template |
| `/gifts/cologne-gifts-for-grandpa/` | 7 | 0.56 | cologne-gifts-for-uncle | Recipient template |
| `/gifts/cologne-gifts-for-grandson/` | 7 | 0.44 | christmas-cologne-gifts-for-boyfriend | Recipient template |
| `/gifts/cologne-gifts-for-husband/` | 11 | 0.38 | cologne-gifts-for-grandpa | Recipient template |
| `/gifts/cologne-gifts-for-nephew/` | 8 | 0.56 | christmas-cologne-gifts-for-son | Recipient template |
| `/gifts/cologne-gifts-for-new-dad/` | 6 | 0.50 | cologne-gifts-for-son-in-law | Recipient template |
| `/gifts/cologne-gifts-for-son/` | 9 | 0.46 | cologne-gifts-for-him-under-50 | Recipient template |
| `/gifts/cologne-gifts-for-son-in-law/` | 6 | 0.50 | cologne-gifts-for-teen-boys | Recipient template |
| `/gifts/cologne-gifts-for-stepdad/` | 6 | 0.50 | christmas-cologne-gifts-for-husband | Recipient template |
| `/gifts/cologne-gifts-for-teen-boys/` | 6 | 0.56 | fragrance-gifts-for-coworkers-under-40 | Recipient template |
| `/gifts/cologne-gifts-for-uncle/` | 7 | 0.56 | cologne-gifts-for-grandpa | Recipient template |
| `/gifts/early-black-friday-fragrance-deals/` | 24 | 0.48 | fragrance-gifts-for-teens | Early-sale name on a broad mixed list. Teens stays indexed |
| `/gifts/fragrance-gifts-for-boss/` | 6 | 0.50 | cologne-gifts-for-father-in-law | Recipient template |
| `/gifts/fragrance-gifts-for-college-students/` | 17 | 0.57 | fragrance-gifts-for-teens | Audience clone of the teens page, which has impressions |
| `/gifts/fragrance-gifts-for-coworkers-under-40/` | 8 | 0.57 | friendsgiving-fragrance-gifts | Office template |
| `/gifts/fragrance-gifts-for-him-under-25/` | 4 | 0.57 | stocking-stuffers-for-men | Short cheap men's clone |
| `/gifts/fragrance-gifts-for-new-mom/` | 8 | 0.47 | fragrance-gifts-for-college-students | Recipient template |
| `/gifts/fragrance-gifts-for-teachers-under-40/` | 5 | 0.57 | perfume-gifts-for-her-under-30 | Office template |
| `/gifts/friendsgiving-fragrance-gifts/` | 14 | 0.57 | fragrance-gifts-for-coworkers-under-40 | Occasion clone |
| `/gifts/perfume-gifts-for-best-friend/` | 10 | 0.54 | perfume-gifts-for-sister | Recipient template |
| `/gifts/perfume-gifts-for-daughter/` | 7 | 0.44 | christmas-perfume-gifts-for-wife | Recipient template |
| `/gifts/perfume-gifts-for-daughter-in-law/` | 6 | 0.50 | perfume-gifts-for-stepmom | Recipient template |
| `/gifts/perfume-gifts-for-girlfriend/` | 14 | 0.80 | thanksgiving-fragrance-gifts | Recipient template |
| `/gifts/perfume-gifts-for-granddaughter/` | 7 | 0.44 | perfume-gifts-for-daughter-in-law | Recipient template |
| `/gifts/perfume-gifts-for-hostess/` | 5 | 0.25 | christmas-perfume-gifts-for-girlfriend | Recipient template |
| `/gifts/perfume-gifts-for-mom-under-50/` | 6 | 0.50 | christmas-perfume-gifts-under-50 | Recipient template |
| `/gifts/perfume-gifts-for-niece/` | 8 | 0.56 | perfume-gifts-for-her-under-30 | Recipient template |
| `/gifts/perfume-gifts-for-sister-in-law/` | 5 | 0.38 | best-selling-perfumes-2026 | Recipient template |
| `/gifts/perfume-gifts-for-stepmom/` | 6 | 0.50 | perfume-gifts-for-daughter-in-law | Recipient template |
| `/gifts/perfume-gifts-for-teen-girls/` | 6 | 0.50 | best-selling-perfumes-2026 | Audience clone. The mixed teens page stays indexed |
| `/gifts/white-elephant-fragrances-under-25/` | 5 | 0.56 | christmas-fragrance-gifts-under-30 | Cheap-gift clone |

`/gifts/fragrance-stocking-stuffers-under-25/` was already noindexed before this pass. It canonicalizes to `/gifts/stocking-stuffer-fragrances/` and is not in the sitemap.

## Links

The "More gift guides" rail on every `/gifts/` page is 8 to 12 indexed pages, starting with for-him, for-her, the Le Male and La Vie Est Belle Christmas pages, Good Girl, best-selling colognes 2026, the Christmas under-$100 lists, luxury, stocking minis, veterans, holiday sets, teens, mother-in-law, and Black Friday gift sets. A noindexed slug is not in that rail, not in the gift chip nav, not in the `/gifts/` hub list, not on the homepage fold, and not in the header nav.

Brand, fragrance, and comparison pages link a gift guide only when that guide is still indexed and actually lists the bottle.

## Expired sale archives (2026-12-25)

After Black Friday (November 27, 2026) and Cyber Monday (November 30, 2026), the dated sale URLs stay on disk so existing Buy buttons and internal links keep working. From December 2, 2026 they render `<meta name="robots" content="noindex,follow">` and stay out of `sitemap.xml`, `llms.txt`, and `feed.xml`. That set is `/black-friday/`, each `/black-friday/<brand>/` page, the Black Friday and Cyber Monday fragrance, cologne, perfume, and under-$30 landings, `/best/cyber-monday-cologne-deal/`, and the `/gifts/` guides whose slug still names Black Friday or Cyber Monday.

`/sponsor/`, `/privacy/`, and `/disclosure/` stay live and linked from the footer. They are omitted from `sitemap.xml`. The homepage Gift sets chip points at `/fragrance-gift-sets/`.
