# ScentDealsDaily CEO log

## 2026-12-24 (Thu) optimizer — Boxing Day hub + demand comparisons

**Refresh status:** origin/main at the start of this pass was e7e5e773 "Track GA4 affiliate clicks and add the After-Christmas deals hub (#64)". data/deals.json is stamped 2026-12-22T17:58:00Z. No Dec 24 daily-refresh commit was on origin/main. This pass did not edit live deal prices. data/deals.json and muse_deals.json were left unchanged.

**Muse result:** No deal merge. The uploaded muse_deals.json is 56 rows, sha1 26cbc2509317eb00083be99cb218afc8c4359a31, the same Oct 15 file already in the repo. Retailers are eBay, Nordstrom Rack, Sephora, and other excluded merchants. demand.json was checked 2026-12-24T08:29:21 ET and was not merged. No prices, ratings, reviews, scent notes, or codes were invented.

**Five new pages.** Each indexed page shows the checked price, $/oz, a Buy button above the fold, Product/Offer and FAQPage JSON-LD, and no aggregateRating. A missing SKU is skipped. A comparison with one missing bottle stays up as noindex,follow and leaves the sitemap.
- /boxing-day-fragrance-deals/ lists live FragranceShop, HottPerfume, Perfumania, and FragranceNet bottles. Title "Boxing Day Fragrance Deals 2026: From $14.95". Featured proven and high-demand bottles include Le Male Elixir, Le Male Le Parfum, Ultra Male, The Most Wanted Parfum, La Vie Est Belle, Good Girl, Good Girl Blush, Prada Paradoxe, Lancôme Idôle, and Versace Eros Flame. Value picks under $50 include Calvin Klein Eternity, Burberry Weekend, and Lattafa Yara. The HottPerfume SCENTDEALS callout is shown while that reader offer is active. Linked from /, /after-christmas-fragrance-deals/, /men/, /women/, /best-sellers/, and /coupons/.
- /vs/lancome-idole-vs-la-vie-est-belle/ compares Idôle 3.4 oz at $97.95 and La Vie Est Belle 3.4 oz at $93.95. Notes cite Lancôme.
- /vs/lancome-idole-vs-good-girl/ compares Idôle 3.4 oz at $97.95 and Good Girl 2.7 oz at $89.99. Notes cite Lancôme and Carolina Herrera. If the 2.7 oz leaves the check, the 5.1 oz is used when it is still priced.
- /vs/good-girl-blush-vs-la-vie-est-belle/ compares Good Girl Blush 2.7 oz at $99.99 and La Vie Est Belle 3.4 oz at $93.95. Notes cite Carolina Herrera and Lancôme.
- /vs/azzaro-most-wanted-vs-versace-eros-flame/ compares The Most Wanted Parfum 3.4 oz at $68.95 and Eros Flame 3.4 oz at $44.99. Notes cite Azzaro and Versace.
The comparison pages link from both product pages, /vs/, and the Boxing Day hub.

**Conversion.** Homepage, /gifts/christmas-cologne-gift-sets/, and /gifts/holiday-gift-sets/ keep the lead price and Buy button directly under the heading. Each of those three pages now has a short gift-card line linking /boxing-day-fragrance-deals/ and /after-christmas-fragrance-deals/. Close prices still use the higher-commission approved merchant as the buy button. No buy button moved on this file.

**SKU-drop test:** A rebuild with fs-lancome-idole-edp-3-4 removed exited 0. The two Idôle comparison URLs stayed up as noindex,follow and left the sitemap. /boxing-day-fragrance-deals/ stayed indexed and dropped the missing bottle. data/deals.json was restored unchanged and the full build was run again.

**Checks:** SITE_URL=https://scentdealsdaily.com python3 scripts/build.py exited 0. scripts/validate_jsonld.py, scripts/check_links.py, scripts/test_channel.py, scripts/test_stock_state.py, scripts/price_history.py, scripts/hott_coupon.py, scripts/test_hott_coupon_hubs.py, and scripts/test_hub_spoke_links.py exited 0. Sitemap and llms.txt include the five new URLs. CNAME is scentdealsdaily.com. Both Google site-verification meta tags stay. Canonicals use https://scentdealsdaily.com. Affiliate hrefs were checked as strings only. No request was made to a CJ, Awin, Rakuten, or /go URL.

**Deploy:** this push goes straight to main and triggers deploy.

## 2026-12-23 (Wed) optimizer — After-Christmas perfume + demand comparisons

**Refresh status:** origin/main at the start of this pass was b8b22c39 "Show the HottPerfume SCENTDEALS callout on table hubs (#61)". data/deals.json is stamped 2026-12-22T17:58:00Z. No Dec 23 daily-refresh commit was on origin/main. This pass did not edit live deal prices. A local build can rewrite buy-button merchant order and write that file back. The rewrite was discarded, and data/deals.json was restored to the committed file.

**Muse result:** No deal merge. The uploaded muse_deals.json is 56 rows, sha1 26cbc2509317eb00083be99cb218afc8c4359a31, the same Oct 15 file already in the repo. Retailers are Ulta 32, eBay 13, Nordstrom Rack 9, Sephora 1, and Walmart 1. No row is an approved buy merchant, and no row is a verified 15% discount at FragranceShop, Perfumania, FragranceNet, HottPerfume, or eCosmetics. demand.json was checked 2026-12-23T08:38:15 ET and was not merged. No prices, ratings, reviews, scent notes, or codes were invented.

**Five new pages.** Each indexed page shows the checked price, $/oz and $/ml, a Buy button above the fold, Product/Offer and FAQPage JSON-LD, and no aggregateRating. A missing SKU is skipped. A comparison with one missing bottle stays up as noindex,follow and leaves the sitemap.
- /best/after-christmas-perfume-deals/ lists the priced women's bottles: La Vie Est Belle 3.4 oz and 1.0 oz, Good Girl 2.7 oz and 5.1 oz, Good Girl Blush, Very Good Girl, Black Opium 1.6 oz and 3.0 oz, Libre 3.0 oz, Prada Paradoxe 3.0 oz, and Donna Born In Roma 1.7 oz. Title "Buy After-Christmas Perfume: From $61.95". Linked from /, /women/, /best-sellers/, and /best/after-christmas-cologne-deals/.
- /vs/prada-paradoxe-vs-ysl-libre/ compares Prada Paradoxe 3.0 oz at $107.95 and YSL Libre 3.0 oz at $94.99. Notes cite Prada and YSL Beauty.
- /vs/prada-paradoxe-vs-la-vie-est-belle/ compares Prada Paradoxe 3.0 oz at $107.95 and La Vie Est Belle 3.4 oz at $93.95. Notes cite Prada and Lancôme.
- /vs/le-beau-vs-le-male-elixir/ compares Le Beau 4.2 oz at $75.95 and Le Male Elixir 4.2 oz at $100.95. Notes cite Jean Paul Gaultier.
- /vs/le-beau-vs-le-male-le-parfum/ compares Le Beau 4.2 oz at $75.95 and Le Male Le Parfum 4.2 oz at $91.95. Notes cite Jean Paul Gaultier.
The comparison pages link from both product pages, the matching deal hubs, and /vs/.

**Conversion.** Prada Paradoxe is "Buy Prada Paradoxe Sale 3.0 oz: $107.95" and the meta names the 3.0 oz / 90ml sale. Le Beau is "Buy Jean Paul Gaultier Le Beau Sale: $75.95" and the meta names the 4.2 oz sale. Both product pages keep the checked price, $/oz, and Buy button above the fold. /best/after-christmas-cologne-deals/ now lists Le Beau with Le Male Elixir, Le Male Le Parfum, and The Most Wanted Parfum, and it links the perfume list. Gift titles for late December: perfume under $30 and under $40, stocking stuffers, and cologne gift sets. Those gift pages already had the lead price and Buy button above the fold. Under-$30 and under-$40 stay noindex,follow. Gucci, Versace Bright Crystal, and the Sauvage hub were not changed.

**SKU-drop test:** A rebuild with fs-prada-paradoxe-edp-3 removed exited 0. The two Prada comparison URLs stayed up as noindex,follow and left the sitemap. A rebuild with le-beau-eau-de-toilette-spray-for-men-by-jean-paul-gaultier removed exited 0. The two Le Beau comparison URLs stayed up as noindex,follow and left the sitemap. The husband-under-$100 audit now ignores a twin that is already noindex,follow, which is what cologne-gifts-for-him-under-100 is. data/deals.json was restored unchanged after each test.

**Checks:** SITE_URL=https://scentdealsdaily.com python3 scripts/build.py exited 0. scripts/validate_jsonld.py, scripts/check_links.py, scripts/test_channel.py, scripts/test_stock_state.py, scripts/price_history.py, scripts/hott_coupon.py, and scripts/test_hott_coupon_hubs.py exited 0. Sitemap and llms.txt include the five new URLs. CNAME is scentdealsdaily.com. Both Google site-verification meta tags stay. Canonicals use https://scentdealsdaily.com. Affiliate hrefs were checked as strings only. No request was made to a CJ, Awin, Rakuten, or /go URL.

**Deploy:** this push goes straight to main and triggers deploy.

## 2026-12-22 (Tue) optimizer — RM-19 Dupe Expansion + Holiday Conversion

**Refresh status:** origin/main at the start of this pass was 121d18af "Add Stronger With You deals hub (from $75.95); hold Sauvage hub per Dec 21 Option B ruling". data/deals.json is stamped 2026-12-21T20:13:48Z. This pass did not edit live deal prices in that file. A local build rewrote 21 buy buttons when a second store was cheaper, then wrote that file back. That rewrite was discarded. The deploy build applies the same merchant order when it renders.

**Muse result:** No deal merge. The uploaded muse_deals.json is 56 rows, sha1 26cbc2509317eb00083be99cb218afc8c4359a31, the same Oct 15 file already in the repo. Retailers are Ulta 32, eBay 13, Nordstrom Rack 9, Sephora 1, and Walmart/PerfumesAmerica 1. No row is an approved buy merchant, and no row is a verified 15% discount at FragranceShop, Perfumania, FragranceNet, HottPerfume, or eCosmetics. demand.json was not merged. No prices, ratings, reviews, scent notes, or codes were invented.

**RM-19.** Ten new original/clone pairs, each with a verified in-stock approved-merchant SKU checked Dec 22, 2026 on a plain retailer URL. No CJ, Awin, Rakuten, or /go URL was requested. Every inspiration claim is labeled community view. None of the seller pages checked today stated the designer inspiration. Asad Bourbon's Perfumania copy says inspired by bourbon tones, which is not a Most Wanted claim.
- Indexed (5): Barakkat Rouge 540 for MFK Baccarat Rouge 540 ($14.95 at FragranceShop; Baccarat now has 2+ priced clones), Lattafa The Kingdom Cologne for Le Male Elixir ($27.99 at Perfumania), Lattafa Asad Bourbon for The Most Wanted Parfum ($39.99), Lattafa Fakhar Extrait for 1 Million ($26.99), Lattafa Hayaati Florence for Very Good Girl ($20.99).
- Noindex,follow and left out of the sitemap (5): Afnan Supremacy Collector's Edition for Creed Absolu Aventus ($49.99), Maison Alhambra Delilah for Delina ($25.99), Al Haramain Amber Oud Gold Edition for Erba Pura ($39.95 for 2.0 oz), Lattafa Badee Al Oud Oud for Glory for Initio Oud for Greatness ($39.99 for 3.4 oz), Lattafa Fakhar Rose for Givenchy L'Interdit ($39.99). Each has one priced clone and no live original in today's deal check.
Each new page shows the checked price, $/100ml, a Buy button above the fold, Product/Offer and FAQPage JSON-LD, and no aggregateRating. Matching bottle pages link the indexed comparisons. A rebuild with the Kingdom price removed exited 0, kept the URL as noindex,follow, and left it out of the sitemap. The price file was restored and the full build was run again.

**Holiday conversion.** Homepage title is "Buy Christmas Fragrance Sale December 2026: From $14.95" and the h1 is "Late December Christmas fragrance sale 2026". The homepage lead price and Buy button now sit directly under the h1, ahead of the gift chips and the shipping note, so that offer stays above the fold. /gifts/christmas-cologne-gift-sets/ is "Buy Cologne Gift Sets Christmas 2026 Sale: From $31.95". /gifts/holiday-gift-sets/ is "Buy Holiday Gift Sets Christmas 2026 Sale: From $31.95". Both keep the lead price and Buy button above the fold. Demand bottle titles now use the Dec 22 rising sale wording: Lattafa Yara sale $22.95, Le Male Elixir 125ml sale $100.95, Le Male Le Parfum 125ml sale $91.95, La Vie Est Belle 100ml sale $93.95, Good Girl 80ml sale $89.99, Most Wanted Parfum 100ml sale $68.95, Versace Eros sale $52.95, Lancome Idole 100ml sale $97.95, Prada Paradoxe 90ml sale $106.95. Burberry Her has no full-bottle deal in data/deals.json; only the gift sets are priced, so no Her bottle title was changed. Checked stamps stay the Dec 21, 2026 price check. Versace Bright Crystal was not added. No Dior Sauvage hub was built.

**Checks:** SITE_URL=https://scentdealsdaily.com python3 scripts/build.py exited 0. scripts/validate_jsonld.py, scripts/check_links.py, scripts/test_channel.py, scripts/test_stock_state.py, scripts/price_history.py, and scripts/hott_coupon.py exited 0. Sitemap and llms.txt include the five indexed dupe URLs. CNAME is scentdealsdaily.com. Both Google site-verification meta tags stay. Canonicals use https://scentdealsdaily.com. Affiliate hrefs were checked as strings only.

**Deploy:** this push goes straight to main and triggers deploy.

## 2026-12-21 (Mon) optimizer — RM-17 Notes Hubs + Demand Polish

**Refresh status:** origin/main at the start of this pass was af746f3a "Add four vs comparison pages". data/deals.json is stamped 2026-12-20T16:08:29Z. No daily-refresh commit landed on origin/main during this pass. This pass did not edit prices in that file. A local build rewrote the buy button when a second store is cheaper, then wrote that file back. That rewrite was discarded.

**Muse result:** No deal merge. The uploaded muse_deals.json is 56 rows, sha1 26cbc2509317eb00083be99cb218afc8c4359a31, the same file as earlier this month. Every date_checked is 2026-10-15. Retailers are Ulta 32, eBay 13, Nordstrom Rack 9, Sephora 1, and Walmart 1. No row is an approved buy merchant. demand.json was not merged. No prices, ratings, reviews, scent notes, or codes were invented.

**RM-17.** Four indexable notes hubs. A bottle is listed only when it is priced and in stock and a brand or retailer page names that note. A missing SKU is skipped. If a hub has no priced bottle, the URL stays up as noindex,follow and leaves the sitemap.
- /notes/vanilla/: 19 bottles, from $45.95. Cited sources: Jean Paul Gaultier, Carolina Herrera, Lancôme, Maison Margiela, Azzaro, FragranceShop, Versace, YSL Beauty, Valentino, Billie Eilish, and Rabanne.
- /notes/lavender/: 4 bottles, from $75.95. Le Male Le Parfum, Le Male Elixir, Ultra Male, and Uomo Born In Roma Intense. Sources: Jean Paul Gaultier and Valentino.
- /notes/cardamom/: 4 bottles, from $24.95. Le Male Le Parfum, The Most Wanted Intense, and both CK One sizes. Sources: Jean Paul Gaultier, Azzaro, and Calvin Klein.
- /notes/mint/: 1 bottle, Versace Eros 1.7 oz at $52.95. Source: Versace. The original Le Male eau de toilette is not in this price check, so it is not listed.
Each hub leads with the lowest checked price, $/oz and $/ml, the checked stamp, and a Buy button. The table links each bottle's deal page and quotes the official note line. Homepage, /men/, /women/, /best-sellers/, and matching bottle pages link the priced hubs.

**Titles.** 1 Million Lucky 3.4 oz is "Buy 1 Million Lucky Sale: $75.95". The 6.7 oz page is "Buy 1 Million Lucky 6.7 oz Sale: $122.95". Ultra Male is "Buy Ultra Male Sale: $75.95". /gifts/holiday-gift-sets/ is "Buy Holiday Gift Sets Late Dec 2026: From $31.95". /gifts/christmas-cologne-gift-sets/ is "Buy Cologne Gift Sets Late Dec 2026: From $31.95" and is indexed. Both gift-set pages keep the lead price and Buy button above the fold. Neither page quotes a December 20 shipping cutoff.

**Checks:** SITE_URL=https://scentdealsdaily.com python3 scripts/build.py exited 0. scripts/validate_jsonld.py, scripts/check_links.py, scripts/test_channel.py, scripts/test_stock_state.py, and scripts/price_history.py exited 0. Sitemap and llms.txt include the four /notes/ URLs. CNAME is scentdealsdaily.com. Both Google site-verification meta tags are on the new pages. Canonicals use https://scentdealsdaily.com. Affiliate hrefs were checked as strings only. No request was made to a CJ, Awin, Rakuten, or /go URL.

**Commit:** a21fcce3. A follow-up commit records this SHA.

**Deploy:** this push goes straight to main and triggers deploy.

## 2026-12-20 (Sun) optimizer — RM-14 YouTube Shorts + Demand Hubs

**Refresh status:** origin/main at the start of this pass was 36817ec7 "daily refresh". data/deals.json is stamped 2026-12-20T16:08:29Z. This pass did not edit prices in that file. A local build still rewrites the buy button when a second store is cheaper, then writes that file back. That rewrite was discarded. The deploy build applies the same merchant order when it renders.

**Muse result:** No deal merge. muse_deals.json still has the old Oct 15 eBay rows only. demand.json was not merged. No prices, ratings, reviews, scent notes, or codes were invented.

**RM-14.** data/youtube-shorts.json lists 10 verified Buffer Shorts. A product page whose path matches a row, and whose SKU is still priced and in stock, gets a "Short video price check" section below the price table. The section is a click-to-play facade: lazy thumbnail, play control, and a YouTube link. The youtube-nocookie iframe loads only after a click. A noscript link opens the Short. Each matched page also emits VideoObject JSON-LD with name, description, thumbnailUrl, uploadDate, duration, contentUrl, and embedUrl. scripts/validate_jsonld.py checks those fields. A missing page or a dropped SKU skips the embed and does not stop the build.

**Demand hubs.** Three indexable pages, each with a lead price and Buy button, Product/Offer or AggregateOffer, FAQPage, and BreadcrumbList:
- /montblanc-legend-deals/ lists the priced Legend, Legend Blue, and Legend Spirit bottles. Title "Buy Montblanc Legend Sale: From $20.95".
- /paco-rabanne-invictus-deals/ lists the priced Invictus bottle. Title "Buy Paco Rabanne Invictus Sale: From $54.99".
- /best/after-christmas-cologne-deals/ lists the proven bottles still priced: La Vie Est Belle, The Most Wanted Parfum 3.4 oz, Ultra Male, Good Girl, Le Male Le Parfum, and Le Male Elixir. Title "Buy After-Christmas Fragrance: From $61.95".
A bottle that leaves the check is dropped from the table. If a hub has no priced bottle, the URL stays up as noindex and leaves the sitemap.

**Titles.** Montblanc Legend, Legend Blue, Legend Spirit, and Invictus product pages use Sale wording from the Dec 20 rising queries. Brand pages use "Buy Montblanc Cologne Sale" and "Buy Paco Rabanne Cologne Sale" so those titles stay unique. /gifts/holiday-gift-sets/ is "Buy Holiday Gift Sets Dec 2026: From $31.95". /gifts/christmas-cologne-gift-sets/ stays noindex,follow, with a December 2026 title and no December 20 cutoff line. Both gift-set pages keep the lead price and Buy button above the fold.

**Winners.** data/winners.json now ends 2026-12-17. FS191156 Ultra Male adds the Dec 17 sale of $75.95 and commission $3.797. Orders are 74 and commission is $357.962.

**Dropped roundups.** Five /best/ URLs whose lead bottle left the check stay on disk as noindex redirects to the matching bottle or hub. Redirect pages now carry both Google site-verification tags.

**Checks:** SITE_URL=https://scentdealsdaily.com python3 scripts/build.py exited 0. scripts/validate_jsonld.py, scripts/check_links.py, scripts/test_channel.py, and scripts/test_stock_state.py exited 0. Sitemap and llms.txt include the three new URLs. CNAME is scentdealsdaily.com. Both Google site-verification meta tags are on every HTML page. Canonicals use https://scentdealsdaily.com. Affiliate hrefs were checked as strings only. No request was made to a CJ, Awin, Rakuten, or /go URL.

**IndexNow:** this pass pings the new and updated URLs after the push. The deploy workflow also runs scripts/indexnow.py against the sitemap.

**Deploy:** this push goes straight to main and triggers deploy.

## 2026-12-14 (Mon) — refresh host circuit

**Hang:** Scheduled daily-refresh [49198621817](https://github.com/Aministan/scentdealsdaily/actions/runs/49198621817) started 2026-12-14T02:28:10Z on 61f897c1 and was cancelled at 08:28Z. `python3 scripts/refresh.py` ran until the 6-hour job limit. FragranceShop's store API returned 403 to the runner on every SKU (`! fs reader 401`, then `~ fs 403 retry in 4s/8s/16s/32s/60s`). data/deals.json stayed at 2026-12-13T02:52:23Z. Nothing deployed.

**Fix:** dceddfdf. A per-host circuit in scripts/refresh.py opens after 3 consecutive 401/403 responses, 4 minutes failing that host, or 60 seconds of backoff. It logs one line and does not call that host again this run. FragranceShop uses the same circuit. A merchant that was not fetched keeps its last rows from data/deals.json, including the original checked time. A kept row older than 72 hours still follows the build's existing stale handling. The daily-refresh job and the refresh step stop after 45 minutes.

**Local run:** `python3 scripts/refresh.py` exited 0 (16:43:37Z–16:59:35Z). FragranceShop priced the deal pass (0/108 failures), then returned 403 during the catalog. The circuit opened after the 4s and 8s retries: `host circuit open www.fragranceshop.com: 3 consecutive 403`. 46 FragranceShop rows stayed at their 2026-12-13T02:52:23Z check. 24 FragranceShop rows fetched before the circuit opened are stamped 2026-12-14T16:43:37Z. No prices were invented. `SITE_URL=https://scentdealsdaily.com python3 scripts/build.py` exited 0. No request was made to a CJ, Awin, Rakuten, or /go URL.

**Deploy:** push 60e06578 started deploy [49343255483](https://github.com/Aministan/scentdealsdaily/actions/runs/49343255483), which succeeded, and https://scentdealsdaily.com/ returned 200. workflow_dispatch of daily-refresh was refused (HTTP 403; this token cannot start Actions). The next scheduled run uses the circuit.

## 2026-12-13 (Sun) optimizer

**Refresh status:** origin/main at the start of this pass was 68ad721b. data/deals.json is the 2026-12-13T02:52:23Z check. This pass did not edit prices in that file. A local build still rewrites the buy button when a second store is cheaper, then writes that file back. That rewrite was discarded. The deploy build applies the same merchant order when it renders.

**Muse result:** No deal merge. muse_deals.json is 56 rows, sha1 26cbc2509317eb00083be99cb218afc8c4359a31, the same file as earlier this month. No verified 15% discount was merged. demand.json was not merged. No prices, ratings, reviews, scent notes, dates, or codes were invented.

**Christmas shipping.** data/shipping.json quotes each linked store's own page, checked 2026-12-13. A buy-button line uses the earliest published order-by time that has not passed, and it is empty after that time or after December 25. A store with no published date gets no order-by line. A missing merchant or a missing bottle does not stop the build.
- Perfumania, https://www.perfumania.com/pages/shipping-policy : banner "Holiday Shipping Deadline: Order by December 15 at 3 pm EST." The same page's table says standard ground is 4-8 business days at $6.95. https://www.perfumania.com/policies/shipping-policy says standard is 3-5 business days, free over $59 or $7.50 under $59. Both are quoted. This page does not choose between them.
- FragranceNet, https://www.fragrancenet.com/help/shippinginfo : Express by December 20 at 12 p.m. EST, or Overnight by December 21 at 12 p.m. EST, for delivery by December 24. Express is not guaranteed. Overnight is. A direct request from this host returned HTTP 403. The same plain URL was read through a document fetch. No affiliate URL was requested.
- HottPerfume, https://hottperfume.com/shipping-returns/ : standard December 19, priority December 21, express December 22 at 5 p.m. The page says it cannot guarantee arrival. The "most likely" lines are not recorded as deadlines.
- FragranceShop, https://www.fragranceshop.com/shipping-information/ : no holiday order-by date. Standard delivery in the lower 48 states is 5-10 business days. A direct request returned HTTP 403. The same plain URL was read through a document fetch.
- eCosmetics, https://www.ecosmetics.com/shipping/ : no holiday order-by date. Standard is 2-8 business days. Expedited is 2-4 business days.

The page is /christmas-shipping-deadlines-2026/. Title "Christmas Shipping Deadlines 2026" (33). Meta is 136 characters. FAQPage and BreadcrumbList. It links the six bottles that have sold when they still have a current price: Le Male Le Parfum, La Vie Est Belle, Good Girl, Le Male Elixir, Afternoon Delight, and CK Free. The lead Buy line is "Christmas delivery: order by <date> (per <merchant> shipping page, checked Dec 13, 2026)." Good Girl's button is HottPerfume, so that page says order by December 19 for standard shipping. Le Male Elixir, Le Male Le Parfum, and La Vie Est Belle lead with FragranceShop, which published no order-by date, so those lead buttons do not get a date. /christmas-shipping-deadlines-2026/ and /coupons/ are in the footer.

**Titles.** A bottle page title price is the current row after the merchant rule. Acqua di Gio eau de toilette 3.4 oz is $59.99 at HottPerfume and $66.95 at FragranceShop. HottPerfume is lower, so the title is "Buy Giorgio Armani Acqua Di Gio 3.4 oz: $59.99" and the meta also names the FragranceShop price. A missing or stale row has no price in the title. The build fails if a fragrance title price is not that page's current row. A comparison price older than 72 hours cannot take the buy button. Casamorati Mefisto stays $229.99 at Perfumania, checked Dec 13. The eCosmetics $206.27 row was checked Dec 10 and is not shown.

**Coupons.** data/coupons.json has one code: HottPerfume SCENTDEALS, extra 10% off orders of $50 or more, sent via Awin on Dec 12, 2026, last verified that day, no expiry was included. /coupons/ lists it and does not subtract it from a bottle price. An expired row is left off. If none are current, the page stays up and is noindex.

**Thin guide.** /gifts/christmas-gift-sets-for-her-under-50/ has 3 women's sets under $50 today. The guide asks for 4. The URL stays, noindex,follow, and it is left out of the sitemap.

**Missing SKU.** A second build with Le Male Elixir removed from data/deals.json exited 0. The shipping page omitted that bottle and kept the other links. The coupons page stayed. The file was restored and the full build was run again.

**Checks:** local build exited 0. Sitemap and llms.txt include the shipping page and /coupons/. The feed includes both. CNAME is scentdealsdaily.com. Both Google site-verification meta tags stay. Canonicals are https://scentdealsdaily.com. Affiliate hrefs were checked as strings only. No request was made to a CJ, Awin, Rakuten, or /go URL.

**IndexNow:** the deploy workflow runs scripts/indexnow.py after the build, against the sitemap. This pass pings the new URLs after those pages return 200.

**Deploy:** this push goes straight to main and triggers deploy (build + IndexNow + Pages). Live 200s are checked after that run.

## 2026-12-12 (Sat) — RM-16 comparison template v2

**Refresh status:** origin/main at the start of this pass was c3d2b253 "daily refresh". data/deals.json is stamped 2026-12-12T04:10:44Z. This pass did not edit prices and did not edit data/deals.json. A local build rewrites the buy button when a second store is cheaper, then writes that file back. That rewrite was discarded. The deploy build applies the same merchant order when it renders.

**Muse result:** No deal merge. The uploaded file is 56 rows, sha1 26cbc2509317eb00083be99cb218afc8c4359a31, the same file as Dec 4, Dec 6, Dec 7, Dec 10, and Dec 11. Every date_checked is 2026-10-15, older than 72 hours. No row has a compare-at price, so none is a verified 15% discount. No row is an approved buy merchant. No request was made to those URLs. No prices, ratings, reviews, scent notes, or codes were invented.

**RM-16.** The /vs/ generator now builds each page from today's price. It shows the price, the size, the price per ounce, and the per-ounce difference. Concentration is read from the product name or the stored type (Eau de Toilette, Eau de Parfum, Eau de Parfum Intense, or Parfum). Official notes are rendered only when both sides have a note and an https source on a brand or retailer host. None of the stored comparisons have that source, so the notes row is omitted. The "Choose A if / Choose B if" block uses only the price, the price per ounce, the concentration, the size, the store, and a recorded-low badge when price history qualifies. Both deal pages are linked. The best price and its Buy button sit above the comparison table. When the two prices are within $2 and the higher one is FragranceShop, FragranceShop is listed first. A wider gap keeps the lower price first. Product, Offer, and FAQ schema are on each priced pair. Titles start with the "X vs Y" query and stay within 60 characters. Metas are 70 to 160 characters.

A bottle that leaves the price check still gets a page. That page is noindex,follow, it is left out of the sitemap, and it does not show a price or a Buy button for the missing bottle. The build does not stop. The wording audit skips a noindex comparison instead of failing the daily refresh. Nine existing pairs are noindex on this file because one bottle is gone: Born in Roma Intense, Eternity Air for women, Stronger With You Intensely's partner, Green Tea, Legend Spirit, CK Defy, Clinique Happy vs Green Tea, H24, and Jazz Club vs Bubble Bath.

**New pairs.** Ten pairs where both bottles have a price today. Le Male Le Parfum vs Elixir was already a page and now uses the same template.
- /vs/le-male-le-parfum-vs-ultra-male/ — $75.95 vs $98.95, both 4.2 oz at FragranceShop
- /vs/1-million-lucky-vs-invictus/ — $54.99 at HottPerfume vs $75.95 at FragranceShop, both 3.4 oz
- /vs/jazz-club-vs-afternoon-delight/ — $78.95 vs $84.95, both 3.4 oz at FragranceShop
- /vs/la-vie-est-belle-vs-good-girl/ — $89.99 at HottPerfume vs $93.95 at FragranceShop
- /vs/good-girl-vs-libre/ — $89.99 vs $94.99, both at HottPerfume
- /vs/le-male-elixir-vs-ultra-male/ — $75.95 vs $96.95, both 4.2 oz at FragranceShop
- /vs/most-wanted-parfum-vs-intense/ — $66.95 vs $67.95, both 3.4 oz at FragranceShop, within $2
- /vs/black-opium-vs-libre/ — $94.99 at HottPerfume vs $102.95 at FragranceShop
- /vs/good-girl-vs-very-good-girl/ — $80.95 at FragranceShop vs $89.99 at HottPerfume
- /vs/1-million-vs-1-million-lucky/ — $85.95 vs $122.95, both 6.7 oz at FragranceShop

The hub is /vs/. Each priced bottle's deal page links the new pairs with the word Compare. The hub, the new pairs, and the pairs that still have two prices are in the sitemap and llms.txt. Canonicals use https://scentdealsdaily.com. CNAME stays scentdealsdaily.com. Both Google site-verification meta tags stay.

**Holiday.** Search Console, Nov 1 through Dec 11, shows Christmas-query impressions on /gifts/ (9), /gifts/holiday-gift-sets/ (6), /gifts/christmas-cologne-gifts-for-him/ (3), /gifts/winter-cologne-gifts/ (1), /gifts/christmas-cologne-gift-sets/ (1), /gifts/christmas-gift-sets-under-50/ (1), and /gifts/christmas-cologne-gifts-for-son/ (1). The son page is already 404 live. The generator still skips it: 5 priced bottles, and that guide requires 6. It was not rebuilt. The other six pages keep a checked price and a Buy button above the cards. Prices are the 2026-12-12T04:10:44Z check.

Perfumania's shipping policy page, read Dec 12, 2026, states "Holiday Shipping Deadline: Order by December 15 at 3 pm EST." That sentence is on a Christmas gift page only when the lead Buy button is Perfumania, with a link to https://www.perfumania.com/pages/shipping-policy. It is on /gifts/christmas-cologne-gift-sets/, /gifts/christmas-gift-sets-under-50/, and /gifts/holiday-gift-sets/. FragranceNet and FragranceShop shipping pages returned HTTP 403 today, so no cutoff is quoted for them. /gifts/, /gifts/christmas-cologne-gifts-for-him/, and /gifts/winter-cologne-gifts/ lead with FragranceShop, so they do not get the Perfumania line.

**Checks:** local build exited 0. JSON-LD on the new pairs includes Product, AggregateOffer, Offer, and FAQPage. Affiliate hrefs were checked as strings only. No request was made to a CJ, Awin, Rakuten, or /go URL. HottPerfume and FragranceShop prices used on the new pairs are the ones already in data/deals.json.

**IndexNow:** the deploy workflow runs scripts/indexnow.py after the build, against the sitemap. This pass pings the new /vs/ URLs after those pages return 200.

**Deploy:** this push goes straight to main and triggers deploy (build + IndexNow + Pages). Live 200s are checked after that run.


## 2026-12-11 (Fri) — traffic channel on affiliate clicks

**Format.** `scripts/channel.js` (copied to `/channel.js` on each build) stamps the visitor's channel onto CJ and Awin hrefs in the browser. It does not request those URLs. Channel is the landing `utm_source`, saved in sessionStorage and localStorage, otherwise the referrer, otherwise `direct`. Tokens: `x`, `pinterest`, `tiktok`, `youtube`, `google`, `bing`, `facebook`, `instagram`, `reddit`, `newsletter`, `direct`, `other`.

CJ sid stays the page sid from `make_sid` (`<pagetype>-<slug>-<placement>`, the value `audit_product_sids` checks) with the channel in front: `sid=<channel>-<page sid>`. The whole value is at most 64 characters. A longer value keeps the channel and the placement suffix (`cta`, `table`, `grid`, `also`, `link`, `src`) and cuts the middle of the page sid. `data/winners.json` still maps orders by SKU, not by sid. Awin links set `clickref=<channel>` and leave `awinmid`, `awinaffid`, and `ued` as they are.

`scripts/winners_log.py` parses `shopperId` or `sid`. A known prefix is the channel. Anything else, including every sale already in the file, stays `channel` null. `record_action` appends that sale under `sales[]` and does not change the SKU rollup. The sale line includes `from <channel>` when the prefix was there, and `channel unknown` when it was not.

Published links from `scripts/social_links.py`: Pinterest pin `url` fields, TikTok and YouTube captions and bios, the X drafts in `docs/x-posting-plan.md`, and Buffer text all use `?utm_source=<channel>&utm_medium=social`.

## 2026-12-11 (Fri) — optimizer: RM-20 price-history badges

**Refresh status:** data/deals.json in this commit is still the 2026-12-11T13:44:58Z check. Prices were not edited. A rebuild was calling `hottperfume.attach` with the catalog stamp (2026-12-10T18:28:00Z) and writing that older time over a newer HottPerfume check. The attach now keeps the newer of the two stamps, so a rebuild does not roll a Dec 11 check back to Dec 10. The price is still the catalog price.

**RM-20.** scripts/price_history.py reads data/price-history.json (15 days, 2026-11-27 through 2026-12-11). The build renders the badges. A missing SKU or a missing history file returns nothing and does not stop the build. `python3 scripts/price_history.py` checks the rules, including a SKU removed from a deals list and from the history rows. A second full build with Calvin Klein Eternity Air (`fs-ck-eternity-air-men-edt-3-4`, SKU FS190120) removed from data/deals.json and from data/price-history.json exited 0. The page stayed up. Today's drops went from 3 to 2. The files were restored and the full build was run again.

**Recorded low.** Shown only when today's price at that store is at or under every stored price for the same SKU and store, and that store has at least 7 recorded days. The line is "Lowest price we've recorded at {store} since {first day}". On this file, 76 buy-button stores qualify. Many of those prices have not moved, so today is tied with the stored minimum. Six are strictly under every earlier day at that store: Eternity Air 3.4 oz $19.95 at FragranceShop (was $23.95), Montblanc Legend 6.7 oz $52.95 (was $54.95), Le Beau 4.2 oz $75.95 (was $77.95), Donna Born In Roma 1.7 oz $88.95 (was $94.95), Y Intense 3.3 oz $104.95 (was $109.95), and Libre 3.0 oz $121.95 (was $122.95).

**Today's drops.** A price under that bottle's own median for the previous recorded days, by at least 5% and $3, and also under the previous stored day. A drop over 60%, or a history whose high and low look like two sizes, is left off. The homepage row is in-stock rows checked in the last 48 hours, at most 6. Three qualify:
- Calvin Klein Eternity Air Cologne 3.4 oz, $19.95 at FragranceShop, $4.00 under its $23.95 median (12 days).
- Paco Rabanne 1 Million Royal Cologne 3.4 oz, $81.95 at FragranceShop, $9.00 under its $90.95 median (3 days).
- Valentino Donna Born In Roma Perfume 1.7 oz, $88.95 at FragranceShop, $6.00 under its $94.95 median (12 days).

Bottle pages add the recorded low, recorded high, and day count per store, with an inline SVG of the stored prices. The existing store-comparison table is unchanged. No priceValidUntil field was added.

**Rising names.** Jean Paul Gaultier Le Male Elixir and Azzaro The Most Wanted Parfum are the two names with a mention spike in the Dec 11 demand file. Both were already pins in the homepage FragranceShop row, and their titles already use the deals wording. Neither price fell today, so neither is in Today's drops. Donna Born In Roma is in that row because its FragranceShop price fell.

**Top SIDs.** Price and Buy sit above the product photo, with the checked time, on Acqua di Gio Profondo 6.7 oz ($128.95, FragranceShop, Dec 11, 2026 9:44 AM ET), Acqua di Gio 3.4 oz ($59.99, HottPerfume, Dec 11, 2026 10:36 AM ET), Good Girl 2.7 oz ($89.99, HottPerfume), Le Male Elixir ($96.95, FragranceShop), Donna Born In Roma ($88.95, FragranceShop), and Good Girl Blush ($99.99, HottPerfume, catalog checked 2026-12-10T18:28:00Z). Each of those pages links the other proven sellers that still have a checked price. HottPerfume is the button when its price is equal or lower: Acqua di Gio $59.99 versus FragranceShop $66.95, and Good Girl 2.7 oz $89.99 versus FragranceShop $93.95. Donna Born In Roma is $89.99 at HottPerfume and $88.95 at FragranceShop, $1.04 apart, so the button stays FragranceShop and HottPerfume is the first also-at row. Le Male Elixir is $109.99 at HottPerfume and $96.95 at FragranceShop, so HottPerfume stays an also-at row. Profondo 6.7 oz has no HottPerfume row. Good Girl 5.1 oz was last checked Dec 7, 2026 and is not in the HottPerfume catalog, so that page does not list a price. It links the other proven sellers and the plain FragranceShop URL. /best/good-girl-blush-deal/ stays unpublished while Blush is absent from deals.json. The fragrance page has the catalog price. No new hub was added. Acqua di Gio, Profondo, Donna Born In Roma, and Good Girl already have pages. No page states a Christmas delivery cutoff.

**Muse result:** No deal merge. The uploaded file is 56 rows, sha1 26cbc2509317eb00083be99cb218afc8c4359a31, the same file as Dec 4, Dec 6, Dec 7, and Dec 10. Every date_checked is 2026-10-15, older than 72 hours. No row has a compare-at price, so none is a verified 15% discount. No row is an approved buy merchant. Skipped: 32 Ulta, 13 eBay, 9 Nordstrom Rack, 1 Sephora, 1 Walmart. No request was made to those URLs. No prices, ratings, reviews, scent notes, or codes were invented.

**Checks:** local build on the 2026-12-11T13:44:58Z deals file exited 0. Sitemap 342 URLs. JSON-LD parsed. CNAME is scentdealsdaily.com. Both Google site-verification meta tags stay. Canonicals are https://scentdealsdaily.com. Affiliate hrefs were checked as strings only. No request was made to a CJ, Awin, Rakuten, or /go URL.

**IndexNow:** daily-refresh runs scripts/indexnow.py after the build, against the sitemap. This pass does not send a separate ping before that run.

**Deploy:** this push goes straight to main and triggers daily-refresh (refresh + build + IndexNow + Pages). Live 200s are checked after that run.

## 2026-12-10 (Thu) — HottPerfume

**Refresh status:** data/deals.json in this commit still carries the 2026-12-10T16:57:06Z check, with HottPerfume rows attached on top. The catalog is data/hottperfume.json, checked 2026-12-10T18:28:00Z (pulled about 1:16–1:28 PM ET). Video rendering was not touched. The push triggers daily-refresh, which rebuilds prices, pings IndexNow from the sitemap, and deploys Pages.

**Store.** HottPerfume, Awin advertiser 87957, publisher 3128392, commission 12.5%. The buy button moves there when that price is equal to or lower than every other live store price on the same sealed bottle and size. A higher price is only an "also at" row. The suggested retail price in the file is not shown as a was price. Open-box rows and Versace Bright Crystal, including Absolu, are skipped. A catalog older than three days is not attached. A missing row leaves the page on the other store, or on the no-price page if that was the only price.

**Matches.** 31 bottles matched on brand, name, concentration, and size. 17 of those are now the buy button. La Vie Est Belle eau de toilette did not match the eau de parfum. Le Male Elixir ($109.99 vs FragranceShop $96.95) and Ultra Male ($84.99 vs FragranceShop $75.95) matched and stayed as comparison rows.

**Buy button moved to HottPerfume:**
- Cool Water 4.2 oz, $39.99, was FragranceNet $39.99
- Happy 3.4 oz, $48.99, was FragranceNet $57.99
- Dylan Blue Pour Femme 3.4 oz, $49.99, was FragranceShop $65.95
- CK One 6.7 oz, $49.99, was FragranceNet $50.99
- L'Homme 3.3 oz, $59.99, was FragranceShop $89.95
- Light Blue 3.3 oz, $49.95, was FragranceNet $91.99
- Touch for men 3.3 oz, $49.99, was FragranceNet $64.99
- Donna Born In Roma 1.7 oz, $89.99, was FragranceShop $94.95
- Poeme 3.4 oz, $69.99, was Perfumania $83.95
- Armani Code 4.2 oz, $59.99, was FragranceShop $70.95
- Acqua di Gio eau de toilette 3.4 oz, $59.99, was FragranceShop $67.95
- Libre 3.0 oz, $94.99, was FragranceShop $122.95
- Invictus 3.4 oz, $54.99, was FragranceShop $63.95
- Black Opium 1.6 oz, $79.99, was FragranceShop $84.95
- Good Girl 2.7 oz, $89.99, was FragranceShop $93.95
- J'adore 3.4 oz, $79.99, was FragranceShop $128.95
- Sauvage Elixir 2.0 oz, $129.99, was FragranceShop $162.95

**Pages that had no price:** Sauvage eau de parfum 3.4 oz $124.99, Good Girl Blush 2.7 oz $99.99, Uomo Born In Roma Intense 3.4 oz $109.99, and Peace Love & Juicy Couture 3.4 oz $52.99 now have a HottPerfume price and Buy button. Prada Luna Rossa 3.4 oz $114.99 was the same kind of page and was priced too. The Carbon bottle was not used for that page.

**Checks:** local build exited 0. Affiliate hrefs were checked as strings only. No request was made to an Awin, CJ, Rakuten, or /go URL. HottPerfume public pages were read only while writing the refresh parser (sitemap, one product page, one size-price request).

**IndexNow:** daily-refresh runs scripts/indexnow.py after the build, against the sitemap. This pass does not send a separate ping before that run.

**Deploy:** this push goes straight to main and triggers daily-refresh (refresh + build + IndexNow + Pages). Live 200s are checked after that run.

## 2026-12-10 (Thu) — five occasion cologne lists, seller titles

**Refresh status:** data/deals.json is stamped 2026-12-10T14:50:27Z. This pass did not edit prices and did not edit data/deals.json. eCosmetics matching and video rendering were left alone. The push triggers daily-refresh, which owns the next price check and the IndexNow ping of the sitemap.

**Muse result:** No deal merge. muse_deals.json is 56 rows, sha1 26cbc2509317eb00083be99cb218afc8c4359a31, the same file as Dec 4, Dec 6, and Dec 7. Every date_checked is 2026-10-15, older than 72 hours. No row has a compare-at price, so none is a verified 15% discount. No row is an approved buy merchant (FragranceShop, Perfumania, FragranceNet, eCosmetics). Skipped: 32 Ulta, 13 eBay, 9 Nordstrom Rack, 1 Sephora, 1 Walmart. No request was made to those URLs. No prices, ratings, reviews, scent notes, or codes were invented.

**RM-12.** Five /best/ pages, same roundup template as the other guides. A missing id is skipped. If the lead bottle is gone, the next bottle still on the list leads and the page still builds. Fewer than three priced bottles skips that page instead of failing the build. Each page states the selection rule, has a lead price and Buy button above the fold, ItemList with Product and Offer, and FAQPage. Notes are lines already stored in the repo. Canonicals are https://scentdealsdaily.com. Linked from the homepage, /men/, the budget-and-scent chip row, and the deal pages of the bottles on the list.
- /best/winter-colognes-under-100/: 11 men's bottles, $20.95–$96.95. Vanilla, tonka, toffee, cedar, sandalwood, amber, or wood in the stored notes, which the vanilla and woody pages already treat as cooler-weather scents. Lead is Le Male Elixir at $96.95, FragranceShop. Le Male Le Parfum is not in this check, so it is not priced. Title: "Winter Cologne Deals Christmas 2026: 11 Picks From $20.95" (57).
- /best/office-colognes-under-100/: 10 men's bottles, $23.95–$95.95. Citrus, aquatic, green, or marine notes, the office rule already on the fresh-citrus page. Lead is Acqua di Gio Profondo 3.3 oz at $95.95. The 6.7 oz is $128.95, so the $100 cap leaves it off. CK Free stays off because the stored copy calls it an evening scent. Title: "Office Cologne Deals Christmas 2026: 10 Picks From $23.95" (57).
- /best/date-night-colognes-under-100/: 10 men's bottles, $20.95–$96.95. A stored "evening" line, or vanilla, tonka, or toffee, which the vanilla page already calls date-night notes. Lead is Le Male Elixir at $96.95. Intense is off this page because the stored copy does not give it a note line. Title: "Date-Night Cologne Deals 2026: 10 Picks From $20.95" (51).
- /best/long-lasting-colognes-under-100/: 8 men's eaux de parfum and parfums, $45.95–$96.95. Concentration only. No wear time is stored. Lead is Le Male Elixir at $96.95. Ultra Male is eau de toilette and stays off. Wanted by Night and Bottled No. 6 stay off for the same listing conflicts as the older long-lasting page. Sauvage Elixir is $162.95, so the cap leaves it off. Title: "Long-Lasting Cologne Deals 2026: 8 Picks From $45.95" (52).
- /best/compliment-getting-colognes-under-100/: 9 men's bottles with orders in winners.json, $54.95–$96.95. The order file is the only signal. The page does not claim a compliment count, a rating, or a review. Le Male Le Parfum has the most orders and is not in this check, so the lead is Le Male Elixir at $96.95. Profondo 6.7 oz has orders and is over $100, so it is off. Title: "Compliment Cologne Deals 2026: 9 Picks From $54.95" (50).

**Conversion.** On a 390px-wide viewport the checked price and Buy button sit above the large product photo, and the button is on screen without scrolling, for Most Wanted Parfum 3.4 oz, Le Male Elixir, Most Wanted Intense, Black Opium 3.0 oz, and Ultra Male. Good Girl Blush is not in this price check (last checked Dec 7, 2026), so that page does not invent a price or a Buy button. The plain FragranceShop product URL is the "Check today's price" link. Titles now use the rising "deals" and "sale" wording and no longer repeat the size: "Buy Most Wanted Parfum 3.4 oz Deals: $67.95", "Buy Le Male Elixir Deals: $96.95", "Buy Most Wanted Intense Deals: $66.95", "Buy Black Opium 3.0 oz Deals: $102.95", "Buy Ultra Male Deals: $75.95". Blush's title, with no price, is "Good Girl Blush Sale: Check Today's Price".

**Missing SKU.** A second build with Le Male Elixir, Most Wanted Parfum 3.4 oz, Most Wanted Intense, and Profondo 3.3 oz removed from deals.json exited 0. All five occasion pages stayed up and led with another bottle still on the list. The file was restored and the full build was run again.

**Checks:** local build on the 2026-12-10T14:50:27Z deals file exited 0. Sitemap 341 URLs. The five new URLs are in sitemap.xml and llms.txt. JSON-LD parsed. CNAME is scentdealsdaily.com. Both Google site-verification meta tags stay. data/deals.json was not edited. Affiliate hrefs were checked as strings only. No request was made to a CJ, Awin, Rakuten, or /go URL.

**IndexNow:** daily-refresh runs scripts/indexnow.py after the build, against the sitemap. This pass does not send a separate ping before that run.

**Deploy:** this push goes straight to main and triggers daily-refresh (refresh + build + IndexNow + Pages). Live 200s are checked after that run.

## 2026-12-07 (Mon) — Most Wanted, 1 Million Lucky, Dylan Blue Pour Femme, store comparison

**Refresh status:** origin/main at the start of this pass was f8014db9 "daily refresh". data/deals.json is stamped 2026-12-07T01:19:18Z. This pass did not edit prices and did not edit data/deals.json. The push triggers daily-refresh, which owns the next price check and the IndexNow ping of the sitemap.

**Muse result:** No deal merge. The uploaded file is 56 rows, sha1 26cbc2509317eb00083be99cb218afc8c4359a31, the same file as Dec 4 and Dec 6. Every date_checked is 2026-10-15, older than 72 hours. No row has a compare-at price. No row is FragranceShop, Perfumania, or FragranceNet. Skipped: 32 Ulta, 13 eBay, 9 Nordstrom Rack, 1 Sephora, 1 Walmart. No request was made to those URLs. No prices, ratings, reviews, scent notes, or codes were invented.

**Hubs.** Same chooser as the Good Girl hub. A missing bottle is skipped. The URL is still written. If none of the line is priced, the page is noindex and lists no price.
- /azzaro-the-most-wanted-deals/: Parfum 3.4 oz $67.95 leads. Also Parfum 1.7 oz $54.95 and Intense 3.4 oz $66.95, all FragranceShop. The Most Wanted Eau de Toilette is not in this check, so the table does not price it. Intense notes (cardamom, caramel, bourbon vanilla and vetiver) are quoted from https://www.azzaro.com/en/fragrances/azzaro-the-most-wanted. The Parfum page on azzaro.com does not list a note pyramid, so that row has no scent note. Title: "Buy Most Wanted Christmas Gifts: From $54.95" (44).
- /paco-rabanne-1-million-lucky-deals/: 3.4 oz eau de toilette $75.95 leads. Also 6.7 oz $122.95. No Rabanne note page was available, so the table does not add a scent note. Title: "Buy 1 Million Lucky Gifts December 2026: From $75.95" (52).
- /versace-dylan-blue-pour-femme-deals/: 3.4 oz eau de parfum $65.95 leads. Notes are quoted from Versace's 100 ml Dylan Blue Pour Femme page. Men's Dylan Blue is a different bottle and is not on this page. Title: "Buy Dylan Blue Pour Femme Gifts: From $65.95" (44).
Each priced page has a lead price and Buy button above the photo, a $/oz column, Product AggregateOffer, ItemList, FAQPage, and BreadcrumbList. No aggregateRating. Most Wanted is linked from the homepage reader favorites and the men's fold, /men/, the Azzaro brand page, the Most Wanted deal pages, and /gifts/best-selling-colognes-2026/.

**Store comparison.** /guides/fragranceshop-vs-fragrancenet-vs-perfumania/ quotes shipping, returns, and authenticity from the stores' own pages, checked Dec 7, 2026. FragranceShop: shipping https://www.fragranceshop.com/shipping-information/, returns https://www.fragranceshop.com/returns/, authenticity https://www.fragranceshop.com/customer-service/. FragranceNet: shipping https://www.fragrancenet.com/help/shippinginfo, returns https://www.fragrancenet.com/help/returns_cancellations, authenticity https://www.fragrancenet.com/help/aboutus. Perfumania's shipping-and-returns page and shipping-policy page list different standard rates, and this page says so without picking one. Returns: https://www.perfumania.com/pages/return-policy. Authenticity: the homepage FAQ "Is Perfumania authentic?". None of those shipping pages states a December 25 delivery cutoff. This check: 94 tracked bottles. FragranceShop is the only lowest price on 71, Perfumania on 15, FragranceNet on 8. Title: "FragranceShop vs FragranceNet vs Perfumania" (43). Article and FAQPage. Linked from the footer, /how-we-check-prices/, and /about/.

**Holiday wording.** Good Girl hub title "Carolina Herrera Good Girl Sale: From $80.95" (44), H1 and H2 "Good Girl perfume sale", lead Good Girl Blush $105.95. La Vie Est Belle hub title "Buy La Vie Est Belle Sale: From $61.95" (38), H2 "La Vie Est Belle sale, 3.4 oz", lead the 3.4 oz at $92.95. Deal titles: Good Girl 2.7 oz "Buy Good Girl Perfume Sale 2.7 oz Deal: $93.95", Good Girl 5.1 oz "Buy Good Girl Perfume Sale 5.1 oz Deal: $118.95", Blush "Buy Good Girl Blush Sale Deal: $105.95", Very Good Girl "Buy Very Good Girl Sale Deal: $80.95", La Vie Est Belle 3.4 oz "Buy La Vie Est Belle Sale 3.4 oz Deal: $92.95", 1.0 oz "Buy La Vie Est Belle Sale 1.0 oz Deal: $61.95". /gifts/good-girl-perfume-gift-deals/ title stays "Buy Good Girl Perfume Sale: From $80.95" and adds H2s "Good Girl perfume sale" and "Good Girl Blush sale". No page calls a gift set the bottle on that page. The Good Girl 4-piece mini set and the La Vie Est Belle gift set stay on the gift-set list.

**Missing SKU.** A second build with The Most Wanted Intense and 1 Million Lucky 6.7 oz removed from deals.json exited 0. Both hubs stayed up. Intense $66.95 and Lucky 6.7 oz $122.95 were not on those hubs. Parfum $67.95 and Lucky 3.4 oz $75.95 stayed. The file was restored and the full build was run again.

**Checks:** local build on the 2026-12-07T01:19:18Z deals file exited 0. Sitemap 343 URLs. JSON-LD parsed. CNAME is scentdealsdaily.com. Both Google site-verification meta tags stay. Canonicals are https://scentdealsdaily.com. data/deals.json was not edited. Affiliate hrefs were checked as strings only. Plain retailer policy pages and the Azzaro and Versace product pages were read. No request was made to a CJ, Awin, Rakuten, or /go URL.

**IndexNow:** daily-refresh runs scripts/indexnow.py after the build, against the sitemap, at the plain IndexNow endpoints. This pass does not send a separate ping before that run.

**Deploy:** this push goes straight to main and triggers daily-refresh (refresh + build + IndexNow + Pages). Live 200s are checked after that run.

## 2026-12-06 (Sun) — schedule build failed when Le Male Le Parfum returned

**Refresh status:** Scheduled run [47690353612](https://github.com/Aministan/scentdealsdaily/actions/runs/47690353612) started 2026-12-06T19:15:57Z and failed at 19:36:39Z. `scripts/refresh.py` exited 0 after about 20 minutes. `scripts/build.py` exited 1 about 24 seconds later, so the Pages deploy did not run. The last green run is the 16:58 UTC push, commit e6e48aea, prices checked 2026-12-06T16:58:24Z. This change does not type in a price.

**Cause:** The catalog in that run priced Jean Paul Gaultier Le Male Le Parfum Cologne 4.2 oz at $98.95 (was $142.00) at FragranceShop. The failed build log shows that bottle as the homepage lead. `audit_published_fragrance_pages` still required the kept-page sentence ("did not list a price" or "more than 72 hours old") and exited. The wording audits and the 72-hour card rules had already passed on that same build, including Christmas and December titles. The new `comps`, `also`, `fs`, and `fn` fields were already in the 16:58 file, and a rebuild of that file still exits 0 while the bottle is absent.

**Fix:** If that slug has a current price, the audit requires the checked price, the Buy button, `product:price:amount`, and an Offer. If the row is absent or older than 72 hours, it still requires the no-price sentence and rejects a published price. `comps`, `also`, `fs`, and `fn` are read only as an object or a list of objects. A price that is not a number is skipped.

**Multi-retailer time:** Each request in `scripts/multi_retailer.py` times out after 10 seconds. The FragranceNet reader fallback is not used on this pass. The pass stops after 3 minutes. A timeout or a miss leaves the single FragranceShop row. A local refresh on Dec 6 finished that pass inside the budget (13 of 30 top bottles gained another approved price) and recorded Le Male Le Parfum at $98.95. The build after it exited 0. JSON-LD parsed. The homepage meta says "Prices checked Dec 6, 2026."

**Checks:** Local `python3 scripts/refresh.py` then `python3 scripts/build.py` with `SITE_URL=https://scentdealsdaily.com`. Plain retailer product URLs were fetched by the refresh. No request was made to a CJ, Awin, Rakuten, or /go URL.

**Deploy:** This push to main triggers daily-refresh. The homepage 200 and the Dec 6 price line are checked after that run.

## 2026-12-06 (Sun) — Dec 6 refresh, multi-retailer rows, Jazz Club and Afternoon Delight hubs

**Refresh status:** No daily-refresh run exists for 2026-12-06. The cron is `17 11 * * *` (11:17 UTC). The last schedule run is [47558430847](https://github.com/Aministan/scentdealsdaily/actions/runs/47558430847), started 2026-12-05T19:14:29Z, success at 2026-12-05T19:25:39Z, commit on that run's checkout. Schedule starts for the prior days were 2026-12-05T19:14Z (7h57m after 11:17), 2026-12-04T19:42Z (8h25m), and 2026-12-03T13:22Z (2h5m). Nothing failed, was cancelled, or was queued for Dec 6. GitHub is starting the schedule hours late, the same delay the Nov 26–Dec 5 log already recorded. That is not a workflow error. This push to main triggers the same job (refresh, build, IndexNow, Pages). data/deals.json in this commit is still the 2026-12-05T19:14:37Z file. Prices are not edited here.

A Dec 6 build would also have failed while Le Male Le Parfum stays out of the check. The kept page's last check is Dec 3, which is now older than 72 hours, so the page says the price is too old to list. The audit still required the "did not list a price" sentence from the under-72-hour wording. The audit now accepts either sentence. A missing Elixir row no longer requires the Elixir link on that kept page. A house with no priced bottle, a FragranceShop fold with fewer than three bottles, and a best-sellers lead whose Jazz Club row has left the check no longer stop the build.

**Muse result:** No deal merge. The uploaded file is 56 rows, sha1 26cbc2509317eb00083be99cb218afc8c4359a31, the same file as Dec 4. Every date_checked is 2026-10-15, older than 72 hours. No row has a compare-at price. No row is FragranceShop, Perfumania, or FragranceNet. Skipped: 32 Ulta, 13 eBay, 9 Nordstrom Rack, 1 Sephora, 1 Walmart. No request was made to those URLs. No prices, ratings, reviews, scent notes, or codes were invented.

**RM-10.** scripts/multi_retailer.py runs at the end of refresh, on the top 30 priced rows, winners.json first. It matches Perfumania's public product JSON and FragranceNet's public product pages by normalized brand, name, size, and concentration. A miss leaves the single row. A price older than 72 hours, a tester, a set, or a different flanker is not shown. Where two approved prices are within 5%, the higher-commission store stays the buy button (FragranceShop, then Perfumania, then FragranceNet). A wider gap keeps the lower price only when that price is still at least 15% under the store's own compare-at. The price table and the "also at" line read those rows. Ulta stays compare-at only. Probes on plain retailer URLs, not written into deals.json: Good Girl 2.7 oz is $136.95 at Perfumania and $189.99 at FragranceNet beside the FragranceShop row. La Vie Est Belle 3.4 oz is $136.95 at Perfumania. Jazz Club and Afternoon Delight had no Perfumania title match. Le Male Elixir is filed as parfum here and eau de parfum at Perfumania, so it was not matched. The live count of product pages with a second retailer is whatever this refresh writes.

**RM-13.** Two choosers, same shape as the Good Girl hub. A missing bottle is skipped. The URL is still written. If none of the line is priced, the page is noindex and lists no price.
- /maison-margiela-replica-jazz-club-deals/: Jazz Club 3.4 oz eau de toilette $84.95 leads. Notes are quoted from Maison Margiela's Jazz Club page (pink pepper, lemon, neroli; rum, clary sage, vetiver; styrax, tobacco leaf, vanilla bean). Title: "Buy Jazz Club Christmas Gifts December 2026: From $84.95" (56).
- /maison-margiela-replica-afternoon-delight-deals/: Afternoon Delight 3.4 oz eau de toilette $78.95 leads. The note is Maison Margiela's own line: warm madeleines, sandalwood, and Madagascan vanilla pod. Title: "Buy Afternoon Delight Gifts December 2026: From $78.95" (54).
Each page has a lead price and Buy button, a $/oz column, Product AggregateOffer, ItemList, FAQPage, and BreadcrumbList. No aggregateRating. Linked from the bottle pages, /best-sellers/, the also-popular row, and the brand page.

**Holiday.** No retailer page we checked states a Christmas delivery cutoff, so none of these pages promises arrival by December 25.
- /gifts/best-selling-cologne-gifts-under-100-december-2026/: men's bottles with recorded orders, under $100. Leaves off Invictus, 1 Million Lucky, the 1.7 oz Most Wanted, and Armani Code, which stay on the longer for-him page when priced. Lead is Le Male Elixir at $95.95 while Le Male Le Parfum is out of the check. Title: "Buy Best-Selling Cologne Under $100: From $20.95" (48).
- /gifts/best-selling-perfume-gifts-under-100-december-2026/: adds Idôle and Poeme and leaves off Peace Love. Lead is La Vie Est Belle 3.4 oz at $92.95. Title: "Buy Best-Selling Perfume Under $100: From $61.95" (48).
- /gifts/replica-gifts-december-2026/: Jazz Club and Afternoon Delight. Bubble Bath is included only when it is priced. The three-bottle Replica Christmas page stays unpublished until Bubble Bath returns. Title: "Buy Replica Gifts December 2026: From $78.95" (44).
Each has the checked price and a Buy button above the fold, ItemList with Product and Offer, and FAQPage.

**Missing SKU.** A second build with Jazz Club, Afternoon Delight, the Good Girl bottles, both La Vie Est Belle sizes, and the cologne and perfume list rows removed from deals.json exited 0. The four winner hubs stayed on disk, noindex, with no price. The three new gift pages were not generated. The file was restored and the full build was run again.

**Checks:** local build on the 2026-12-05T19:14:37Z deals file exited 0. Sitemap 332 URLs. The five new URLs are the two Replica hubs and the three gift pages. JSON-LD parsed on those pages. CNAME is scentdealsdaily.com. Both Google site-verification meta tags stay. Affiliate hrefs were checked as strings only. Plain Perfumania and FragranceNet product URLs were fetched while writing the matcher. No request was made to a CJ, Awin, Rakuten, or /go URL.

**IndexNow:** daily-refresh runs scripts/indexnow.py after the build, against the sitemap. This pass does not send a separate ping before that run.

**Deploy:** this push goes straight to main and triggers daily-refresh (refresh + build + IndexNow + Pages). Live 200s are checked after that run.

## 2026-12-05 (Sat) — how we check prices, Good Girl hub, La Vie Est Belle hub

**Refresh status:** data/deals.json is stamped 2026-12-05T01:26:56Z. This pass did not edit prices and did not re-fetch prices. FS191154 (Le Male Le Parfum) is not in this check, so no page prices it. The push triggers daily-refresh, which owns the next price check and the IndexNow ping of the sitemap.

**Muse result:** No deal merge. muse_deals.json was not edited. No prices, ratings, reviews, or codes were invented.

**RM-08.** /how-we-check-prices/ describes the daily-refresh workflow as it is in the repo. The cron is 11:17 UTC. The refresh reads Perfumania's public Shopify JSON, FragranceShop's public store API, and FragranceNet's public product pages. It does not request an affiliate click URL. Buy buttons are FragranceShop (5%), Perfumania (4%), and FragranceNet (0.10%). When two approved prices are within 5%, rounded to the cent, the higher-commission store is the button. A wider gap keeps the lower price. Ulta is compare-at only. Amazon, eBay, Walmart, PerfumesAmerica, Nordstrom Rack, and Sephora are excluded by host. Bestseller lists also skip Versace Bright Crystal by name. The compare-at price is the store's own listed price (Perfumania compare_at_price, FragranceShop regular price, FragranceNet "retail price") when it is higher than the selling price. A row older than 48 hours shows the date. A row older than 72 hours is hidden and the page links the plain store URL. A published /fragrance/ URL stays up without a price when its row leaves the check. Title: "How We Check Fragrance Prices" (29). Meta 131. FAQPage. Linked from the footer on every page and from /about/.

**RM-13.** Two choosers, same shape as the Le Male hub. A missing bottle is skipped. The URL is still written. If none of the line is priced, the page is noindex and lists no price.
- /carolina-herrera-good-girl-deals/: Good Girl Blush 2.7 oz $105.95 leads (most orders in this check). Also Good Girl 5.1 oz $118.95, Very Good Girl 1.7 oz $80.95, Good Girl 2.7 oz $93.95. All FragranceShop, eau de parfum. Notes are quoted from the Carolina Herrera product pages. Title: "Buy Good Girl Christmas Gifts December 2026: From $80.95" (56). Meta 132.
- /lancome-la-vie-est-belle-deals/: La Vie Est Belle 3.4 oz $92.95 leads. Also the 1.0 oz at $61.95. Notes are iris, patchouli, vanilla, and spun sugar, quoted from the Lancôme eau de parfum page. Title: "Buy La Vie Est Belle Gifts December 2026: From $61.95" (53). Meta 130.
Each page has a lead price and Buy button, a $/oz column, Product AggregateOffer, ItemList, FAQPage, and BreadcrumbList. Canonical is https://scentdealsdaily.com. No aggregateRating. Linked from the homepage, /women/, /best-sellers/, the matching brand pages, the bottles' deal pages, and the Christmas gift-for-her pages. A 390px-wide screenshot shows the price and Buy button without scrolling.

**Conversion.** /fragrance/carolina-herrera-good-girl-perfume/ and /fragrance/lanc-me-la-vie-est-belle-perfume-3-4-oz/ still put the checked price and Buy button above the product photo, with the also-popular row between them. Christmas wording is on through the existing window, Dec 2, 2026 through Jan 6, 2027, which covers Dec 25. Homepage, /women/, /best-sellers/, and the two new hubs use Christmas / December 2026 titles.

**Missing SKU.** A second build with the four Good Girl rows and both La Vie Est Belle rows removed from deals.json exited 0. Both hubs stayed on disk, noindex, with no price. The kept product pages did not share a description. The file was restored and the full build was run again.

**Checks:** local build on the 2026-12-05T01:26:56Z deals file exited 0. Sitemap 327 URLs, up from 319. The three new URLs are /how-we-check-prices/, /carolina-herrera-good-girl-deals/, and /lancome-la-vie-est-belle-deals/. Five other URLs returned because this build used the current deals file and the committed HTML had not been rebuilt from it: /best/most-wanted-parfum-deal/, /gifts/best-selling-cologne-gifts-black-friday/, /gifts/cologne-gifts-for-husband-under-100/, /vs/most-wanted-vs-stronger-with-you/, and /vs/stronger-with-you-intensely-vs-born-in-roma-intense/. JSON-LD parsed. CNAME is scentdealsdaily.com. Both Google site-verification meta tags stay. data/deals.json was not edited. Affiliate hrefs were checked as strings only. No request was made to a CJ, Awin, Rakuten, or /go URL.

**IndexNow:** daily-refresh runs scripts/indexnow.py after the build. This pass does not send a separate ping before that run.

**Deploy:** this push goes straight to main and triggers daily-refresh (refresh + build + IndexNow + Pages). Live 200s are checked after that run.

## 2026-12-04 (Fri) — product share images, freshness guard, three Christmas pages

**Refresh status:** origin/main at the start of this pass was d5c64402 "daily refresh". data/deals.json is stamped 2026-12-04T01:40:51Z. This pass did not edit prices and did not re-fetch prices. The push triggers daily-refresh, which owns the next price check and the IndexNow ping of the sitemap.

**Muse result:** No deal merge. muse_deals.json is unchanged (56 rows, sha1 26cbc2509317eb00083be99cb218afc8c4359a31). Every date_checked is 2026-10-15, which is older than 72 hours on Dec 4. No row is an approved retailer (FragranceShop, Perfumania, FragranceNet), and no row has a compare-at price, so none is a verified 15% discount. Skipped: 13 eBay, 9 Nordstrom Rack, 1 Sephora reference, 1 Walmart (PerfumesAmerica), 32 Ulta. Versace Bright Crystal Absolu is in the Ulta rows and was not added. No request was made to those URLs. No prices, ratings, reviews, scent notes, shipping cutoffs, or codes were invented.

**RM-07.** /fragrance/ and /best/ pages use `/media/products/<slug>.jpg` for og:image and twitter:image when that file is already in the build. Hubs /, /men/, /women/, /best-sellers/, and /jean-paul-gaultier-le-male-deals/ use the lead winner bottle. Le Male Le Parfum is the image on /, /men/, /best-sellers/, and the Le Male hub. Good Girl Blush is the image on /women/. A missing jpg keeps the default share image. Each page has og:image:alt. product:price:amount and product:price:currency USD are added from the current deal price and left off when that price is older than 72 hours. Gift pages keep their own pins. Sample: /fragrance/jean-paul-gaultier-le-male-le-parfum-cologne/ og:image is https://scentdealsdaily.com/media/products/jean-paul-gaultier-le-male-le-parfum-cologne.jpg and product:price:amount is 98.95.

**RM-09.** A row older than 48 hours shows "last checked <date>". A row older than 72 hours is left off cards and out of Product/Offer JSON-LD. The page then links "Check today's price" to the plain retailer product URL. This build: 0 rows in the 48–72 hour window, 32 rows hidden. The 32 are 20 best-seller rows still dated Nov 15, 2026 9:48 PM ET, and 12 gift-set rows with that same stamp. Eight best-seller rows that are the same bottle as a Dec 3 or Dec 4 deal now show that deal's price and check time: Barakkat Rouge 540, Acqua di Gio, Light Blue, Burberry Touch, CK One, Cool Water, Happy, and Obsession. /best-sellers/ no longer prints Nov 15. The 20 unmatched bottles keep their pages and do not show the old price.

**New pages.** A missing id is skipped. Fewer than 4 priced bottles skips the page. Peace Love & Juicy Couture is not in this price check, so the perfume page does not price it. Good Girl Blush is $105.95, so the under-$100 perfume page leaves it off.
- /gifts/christmas-cologne-gifts-for-him-under-100/: 12 bottles, $20.95–$98.95. Lead buy is Le Male Le Parfum at $98.95, FragranceShop. Title: "Buy Christmas Cologne Under $100: From $20.95".
- /gifts/christmas-perfume-gifts-for-her-under-100/: 5 bottles, $61.95–$93.95. Lead buy is La Vie Est Belle 3.4 oz at $92.95, FragranceShop. Title: "Buy Christmas Perfume Under $100: From $61.95".
- /gifts/best-selling-fragrance-gifts-december-2026/: 12 bottles, $55.95–$105.95. Lead buy is Le Male Le Parfum at $98.95. Good Girl Blush stays because this page has no $100 cap. Title: "Buy December 2026 Fragrance Gifts: From $55.95".
Each page has the checked price and a Buy button above the fold, ItemList with Product and Offer, and FAQPage. They are linked from /, /men/ or /women/, the related deal pages, sitemap.xml, and llms.txt. No shipping cutoff was stated. No scent note was added.

**Checks:** local build on the 2026-12-04T01:40:51Z deals file exited 0. 320 pages. JSON-LD parsed. CNAME is scentdealsdaily.com. Both Google site-verification meta tags stay. data/deals.json was not edited. Affiliate hrefs were checked as strings only. No request was made to a CJ, Awin, Rakuten, or /go URL.

**IndexNow:** daily-refresh runs scripts/indexnow.py after the build. This pass pings the new and changed URLs after the Pages deploy.

**Deploy:** this push goes straight to main and triggers daily-refresh (refresh + build + IndexNow + Pages). Live 200s are checked after that run.

## 2026-12-04 (Fri) — a dropped brand does not break gift links

The Dec 3 refresh left Juicy Couture out of the price check, so `/brands/juicy-couture/` was not built. Christmas perfume gifts under $50 still linked that page, and the build exited 1. Guide and roundup chips now skip a `/brands/` link when that house is not in the check. The guide stays up. No price was invented.

## 2026-12-03 (Thu) — Christmas rollover and three winner gift pages

**Refresh status:** origin/main at the start of this pass was d16e09b3 "daily refresh". data/deals.json is stamped 2026-12-03T13:22:16Z. This pass did not edit prices and did not re-fetch prices. The push triggers daily-refresh, which owns the next price check and the IndexNow ping.

**Muse result:** No deal merge. The Muse file has no new entries since Nov 25. No prices, ratings, reviews, scent notes, shipping cutoffs, or codes were invented.

**RM-01.** Cyber Monday titles ended Dec 1, 2026, 11:59:59 PM ET, and the fallback was still "Black Friday 2026". From Dec 2, 2026 through Jan 6, 2027, Eastern Time, the generator uses Christmas and December 2026 wording. After Jan 6 those titles stay evergreen and do not say Black Friday. The daily refresh reads the clock.
- / title: "Buy Christmas Fragrance Deals December 2026: From $15.95". H1: "Christmas fragrance gifts for December 2026". Meta names the $98.95 lead and the Dec 3 check.
- /men/ title: "Buy Men's Cologne Christmas 2026: From $17.95 (77% Off)". H1: "Christmas cologne gifts for December 2026".
- /women/ title: "Buy Women's Perfume Christmas 2026: From $16.95 (76% Off)". H1: "Christmas perfume gifts for December 2026".
- /best-sellers/ title: "Buy Christmas Best Sellers December 2026: From $75.95". H1: "Christmas best sellers for December 2026".
- /jean-paul-gaultier-le-male-deals/ title: "Buy Le Male Christmas Gifts December 2026: From $77.95". H1: "Jean Paul Gaultier Le Male Christmas gifts". Le Male bottle titles say "Christmas 2026 Deal" and the H1 says "Christmas Gift".
- /black-friday-fragrance-deals/ and /cyber-monday-fragrance-deals/ keep their URLs. The visible banner says the event has ended (Black Friday November 27, Cyber Monday November 30). Titles and H1s use Christmas / December 2026. rel=canonical is https://scentdealsdaily.com/. The cologne and perfume sale URLs canonical to /men/ and /women/. The /black-friday/ hub canonicals to /. Checked stamps stay. Nothing was deleted. CNAME and both Google site-verification tags stay.

**Merchant order.** When two approved prices are within 5% (rounded to the cent), the higher-commission store is the buy button. FragranceShop stays ahead of Perfumania on a $1 gap at about $20. A wider gap keeps the lower price. No price was invented.

**New pages.** The broad Christmas lists already existed, so these three are the short winner lists. A missing id is skipped. Fewer than 4 priced bottles skips the page.
- /gifts/christmas-fragrance-gifts-for-her/: La Vie Est Belle 3.4 oz leads at $92.95. Good Girl, Very Good Girl, Good Girl Blush, Black Opium 1.6 oz, Peace Love & Juicy Couture, and the 1.0 oz La Vie Est Belle stay when priced.
- /gifts/christmas-fragrance-gifts-for-him/: Le Male Le Parfum leads at $98.95. Elixir, both Most Wanted sizes, Intense, Ultra Male, Acqua di Gio, Legend, Invictus, and 1 Million Lucky stay when priced.
- /gifts/best-fragrance-gifts-under-100/: the same winners whose checked price is under $100. Le Male Le Parfum leads at $98.95. Good Girl Blush at $105.95 is left off by the cap.
Each page has the checked price and a Buy button above the fold, ItemList with Product and Offer, and FAQPage. They are linked from the homepage, /men/ or /women/, the gifts hub, sitemap.xml, and llms.txt. No scent note was added.

**Missing SKU.** A second build with FS191154, FS191152, and FS1191490 removed from deals.json exited 0. The him gift page still built and did not price Le Male Le Parfum. /best/le-male-elixir-deal/ was not generated. The file was restored and the full build was run again.

**Checks:** local build on the 2026-12-03T13:22:16Z deals file exited 0. CNAME is scentdealsdaily.com. Both Google site-verification meta tags stay. data/deals.json was not edited. Affiliate hrefs were checked as strings only. No request was made to a CJ, Awin, Rakuten, or /go URL.

**IndexNow:** daily-refresh runs scripts/indexnow.py after the build. This pass pings the changed and new URLs after the Pages deploy.

**Deploy:** this push goes straight to main and triggers daily-refresh (refresh + build + IndexNow + Pages). Live 200s are checked after that run.

## 2026-12-03 (Thu) — daily refresh can build after Cyber Monday

The homepage hero only links Cyber Monday fragrance deals through Dec 1, 2026, 11:59:59 PM ET. The from-price check was still requiring that link on Dec 2 and Dec 3, so both daily-refresh runs exited 1 before Pages deployed. The check now requires the Cyber Monday hero link only while `cm_title_on()` is true. Black Friday fragrance deals and fragrance gifts stay in the hero. The sold-bottle audit still requires the checked price and the FragranceShop Buy button above the photo. It requires the "Black Friday week price" line only while `bf_week_on()` is true. /women/ leads with the women's bottle that has the most orders still in the check, and that lead price is in the meta. The gifts hub meta names its lead price too. No prices were edited. A local build on the Dec 3 deals file exited 0.

## 2026-12-01 (Tue) — optimizer: RM-06 unit prices + conversion polish

**Refresh status:** origin/main at the start of this pass was 1cea8575 "daily refresh". data/deals.json is stamped 2026-12-01T14:54:37Z. This pass did not edit prices and did not re-fetch prices. FS191154 (Le Male Le Parfum) is not in this check. The build skips that bottle. The push triggers daily-refresh, which owns the next price check and the IndexNow ping.

**RM-06.** Deal cards and product pages show price per ounce and per milliliter when the size field parses as one volume. A blank size, a set, or two amounts omits the line. One ounce is converted with the US fluid ounce, 29.5735295625 ml. A size that already states both units keeps both numbers. Nothing is guessed. The product page and the sort control say the retailer's checkout price governs.

/men/, /women/, and /best-sellers/ have a sort control: Featured, Price, % off, and $/oz. The script is vanilla, deferred, and does not request a URL. A card with no parseable size stays at the end of a $/oz sort. The default order is the order the page was built in.

**Conversion.** A winners.json bottle that is still in the price check uses the sticky price and Buy button above the photo. That includes Sauvage Elixir, Code, Acqua di Gio, Legend, Fierce, and the other sold bottles that were not already on that fold. This build kept 31 of those pages. Prices are the Dec 1 check. The comparison table lists the higher-commission approved merchant first when the two prices are within $2. CK Free lists FragranceShop at $20.95 ahead of Perfumania at $19.95. The build logged no buy-button move because the checked file already had that order. Ulta is not a buy row.

**Missing SKU.** A second build with FS191152 (Le Male Elixir) removed from deals.json exited 0. /best/le-male-elixir-deal/ was not generated. The Le Male or Elixir gift guide skipped instead of failing. The file was restored and the full build was run again. Le Male Le Parfum was already absent, and that build exited 0 as well. Guides that require a missing SKU are not generated. They are not given an old price.

**Checks:** local build on the 2026-12-01T14:54:37Z deals file. Sitemap 303 URLs. 94 product pages show $/oz and $/ml. JSON-LD parsed. CNAME is scentdealsdaily.com. Both Google site-verification meta tags stay. data/deals.json was not edited. Affiliate hrefs were checked as strings only. No request was made to a CJ, Awin, Rakuten, or /go URL.

**IndexNow:** daily-refresh runs scripts/indexnow.py after the build, against the sitemap. This pass sends that ping after the Pages deploy when the workflow has finished.

**Deploy:** this push goes straight to main and triggers daily-refresh (refresh + build + IndexNow + Pages). Live pages are checked after that run.

## 2026-11-30 (Mon) — Cyber Monday winners, hot-seller fold, Le Male hub v2

**Refresh status:** The last daily-refresh on origin/main before this pass was schedule run [46299692049](https://github.com/Aministan/scentdealsdaily/actions/runs/46299692049). It started 2026-11-29T19:13:36Z, finished success at 2026-11-29T19:23:07Z, and produced commit 6cae5bea "daily refresh" (2026-11-29 19:22:44 UTC). data/deals.json is stamped 2026-11-29T19:13:44Z. No workflow run existed for 2026-11-30 when this pass started. The cron is 11:17 UTC. The Nov 26–29 schedule events have been landing about eight hours later, so today's schedule had not started. This pass did not edit prices in data/deals.json and did not re-fetch prices. The push triggers daily-refresh, which owns the next price check and the IndexNow ping.

**Muse result:** The attached file is byte-identical to muse_deals.json (56 rows, sha1 26cbc2509317eb00083be99cb218afc8c4359a31, every date_checked 2026-10-15). Nothing merged. No row is an approved retailer, and no row has a compare-at price, so none is a verified 15% discount. Skipped: 13 eBay, 1 Walmart (PerfumesAmerica), 1 Sephora reference, 9 Nordstrom Rack, 32 Ulta. No request was made to those URLs. No prices, ratings, reviews, scent notes, or codes were invented.

**Winners:** data/winners.json is now Oct 15 through Nov 30, 2026: 56 orders, $274.771 commission. The three actions through 2026-11-29T00:03:15Z were already in the file and were not added again. Six actions were new.
- FS1191386 Good Girl Blush is now 2 orders, sale $209.90, commission $10.494. Exact SKU. Slug carolina-herrera-good-girl-blush-perfume.
- FS191156 Ultra Male is now 2 solo orders, sale $155.90, commission $7.794. Exact SKU. Slug jean-paul-gaultier-ultra-male-cologne. The 2026-11-29T19:30:27Z order that also contains this SKU is not on this row.
- FS1609853|FS191156 is that one order, sale $190.90, commission $9.544. Not split. FS1609853 is not an exact deals.json SKU. Slug null.
- FL3247|FL3248|FL3040|FS192864|FSH33|FS1059|FS917 is one order, sale $141.65, commission $7.079. Not split. None of those SKUs is an exact deals.json SKU. Slug null.
- FS1191490 The Most Wanted Parfum 3.4 oz is now 4 orders, sale $271.80, commission $13.588. Exact SKU. Slug azzaro-the-most-wanted-parfum-cologne-3-4-oz.
- FS190074 The Most Wanted Intense is now 2 orders, sale $200.85, commission $10.042. Exact SKU. Slug azzaro-the-most-wanted-intense-cologne.

**Merchant order:** scripts/merchants.py was not changed. The build logged no buy-button move. No two approved prices were within $2.

**Conversion (generator, so the daily refresh keeps it).** A missing SKU is skipped.
- Homepage fold, in order when each SKU is still priced: Most Wanted Parfum 3.4 oz $67.95, Most Wanted Intense $66.95, Ultra Male $77.95, Le Male Elixir $94.95, Le Male Le Parfum $98.95, 1 Million Lucky, Good Girl $91.95, Good Girl Blush $104.95, Black Opium 3.0 oz $101.95, La Vie Est Belle 3.4 oz $92.95, Afternoon Delight, CK Free. The lead Buy stays Le Male Le Parfum $98.95.
- /men/ fold: Elixir, Le Parfum, 1 Million Lucky, then Ultra Male, Most Wanted Parfum 3.4 oz, and Intense.
- /women/ fold: La Vie Est Belle 3.4 oz, Good Girl, Good Girl Blush, Black Opium 3.0 oz, Very Good Girl. The lead Buy stays La Vie Est Belle $92.95.
- /cyber-monday-fragrance-deals/ leads with Le Parfum, Elixir, Ultra Male, Most Wanted Parfum 3.4 oz, Intense, Good Girl, Good Girl Blush, Black Opium 3.0 oz, and La Vie Est Belle 3.4 oz, then the older sold SKUs. A SKU that is not an exact deals.json sku is skipped.
- Also-popular rows add Most Wanted Parfum 3.4 oz, Intense, Good Girl Blush, and Black Opium 3.0 oz. Those deal pages use the Le Male price-and-Buy block above the photo. Smell lines are the brand copy already stored in this repo. Intense has no stored note line, and the page says so.

**Search Console.** The homepage hero now links Cyber Monday fragrance deals from $12.95, Black Friday fragrance deals from $12.95, the Black Friday hub, and fragrance gifts from $13.95. Titles and metas on those hubs name the checked lowest price and drop the "Now" / "Shop now" line. Gift hub title: "Buy Fragrance Gifts Cyber Monday 2026: From $13.95" (50). Meta 125. Black Friday fragrance title: "Buy Black Friday Perfume Deals 2026: From $12.95" (48). Meta 131. Cyber Monday title: "Buy Cyber Monday Fragrance Deals 2026: From $12.95" (50). Meta 142. Cologne and perfume Cyber Monday titles are 48 characters and name the from-price. Indexed pages were 73 then 63 for the week of Nov 22–28, before the Nov 29 noindex. The remaining indexable gift lists still overlap 0.60–0.86 with another kept list. RM-02 kept each of them for a distinct reason. This pass did not noindex those pages and did not delete any URL.

**RM-05.** /jean-paul-gaultier-le-male-deals/ is a chooser. This check prices four rows: Le Male Le Parfum, eau de parfum intense, 4.2 oz, $98.95; Le Male Elixir, parfum, 4.2 oz, $94.95; Ultra Male, eau de toilette intense, 4.2 oz, $77.95; Le Beau, eau de toilette, 4.2 oz, $78.95. Le Male eau de toilette is not in the price check, so it has no row and no price. Concentration and the note line are the headings on the linked Jean Paul Gaultier product page. The price and size are this price check. The page has a Product AggregateOffer, an ItemList, an FAQ, and a BreadcrumbList. Canonical is https://scentdealsdaily.com/jean-paul-gaultier-le-male-deals/. Title: "Buy Le Male Deals Cyber Monday: From $77.95" (43). Meta 95. Linked from the homepage, /men/, the Jean Paul Gaultier brand page, and the Le Male deal pages. It is in the sitemap, llms.txt, and the feed.

**Checks:** local build on the 2026-11-29T19:13:44Z deals file. Sitemap 324 URLs, the same count as origin/main before this pass. Feed items 155, up from 154, the new item being the Le Male hub. JSON-LD parsed. CNAME is scentdealsdaily.com. Both Google site-verification meta tags stay. data/deals.json was not edited. A second build with FS191154 (Le Male Le Parfum) removed from deals.json exited 0. The hub table kept Elixir, Ultra Male, and Le Beau and did not price Le Parfum. The file was restored and the full build was run again. Affiliate hrefs were checked as strings only. No request was made to a CJ, Awin, Rakuten, or /go URL.

**IndexNow:** daily-refresh runs scripts/indexnow.py after the build, against the sitemap. This pass did not send a separate ping.

**Deploy:** this push goes straight to main and triggers daily-refresh (refresh + build + IndexNow + Pages). Live 200s are checked after that run.

## 2026-11-29 (Sun) — RM-02 indexation hygiene + Cyber Monday sold-bottle rows

**Refresh status:** origin/main at the start of this pass was the daily refresh (deals stamped 2026-11-29T06:07:17Z). This pass did not edit data/deals.json prices and did not re-fetch prices. The push triggers daily-refresh, which owns the next price check and the IndexNow ping.

**Muse result:** muse_deals.json is unchanged since Nov 25 (sha1 26cbc2509317eb00083be99cb218afc8c4359a31). Nothing was merged. No prices, ratings, reviews, scent notes, or codes were invented.

**Indexation:** Search Console for the week of Nov 15–21 showed indexed pages 73, down from 138 on Nov 9, with 171 "crawled - currently not indexed", and impressions 7/week, down from 186. The thin pages are templated `/gifts/` lists. Scored every generated gift page on unique copy, distinct priced bottles, and bottle-list overlap. 69 pages shared 60% or more of their bottles with another gift page. Several pairs were the same list.

Sitemap URLs before this pass: 374, of which 130 were `/gifts/` (the hub plus 129 indexable subpages; the stocking-stuffers-under-25 alias was already noindex). After: 304 sitemap URLs, of which 60 are `/gifts/` (the hub plus 59 subpages). 70 gift URLs are now `noindex,follow`, still live, still with a Buy button, and absent from sitemap.xml, llms.txt, and feed.xml. The full list and the keep reasons are in docs/rm02-noindex.md. `/`, `/men/`, `/women/`, `/unisex/`, `/gifts/`, `/best-sellers/`, `/black-friday-fragrance-deals/`, `/cyber-monday-fragrance-deals/`, every `/fragrance/` page, every `/best/` page, every `/black-friday/` brand page that has 3 or more bottles, and every Search Console or proven-seller page named in the task stay indexed. The "More gift guides" rail is 8–12 indexed links. The homepage fold and the header nav do not link a noindexed gift page.

Three proven guides are not in this build because a required bottle is already out of the check (Paco Rabanne Christmas needs 4 and has 3, 1 Million Christmas needs 2 and has 1, Replica Christmas needs 3 and has 2). They are not in the noindex list. The daily refresh publishes them again when the bottles return.

**Cyber Monday:** `/cyber-monday-fragrance-deals/` still leads with Le Male Elixir, Le Male Le Parfum, Good Girl, La Vie Est Belle, Acqua di Gio, and Montblanc Legend. The Nov 28–29 orders were mapped by exact `sku` in data/deals.json. FS36327 Invictus, FS16013 Armani Code, and FS191812 Very Good Girl are the next three cards. FS42082 (Black Opium) is not in deals.json. The Black Opium row is FS42081, so it was not pinned. FS1191490 (The Most Wanted Parfum orders) is not in deals.json. The Most Wanted deal has no sku field, so it was not pinned. A missing sku is skipped. The page still builds.

**Checks:** local build on the 2026-11-29T06:07:17Z deals file. Sitemap 304 URLs, down from 374. JSON-LD parsed (1220 blocks). Noindexed gift URLs are absent from the sitemap, llms.txt, and the feed. Kept-page titles are the same templates. CNAME is scentdealsdaily.com. Both Google site-verification meta tags stay. A second build with FS191152 (Le Male Elixir) removed from deals.json exited 0. `/best/le-male-elixir-deal/` was not generated. The Cyber Monday list led with Le Male Le Parfum. The file was restored and the full build was run again. Affiliate hrefs were checked as strings only. No request was made to a CJ, Awin, Rakuten, or /go URL.

**IndexNow:** daily-refresh runs scripts/indexnow.py after the build, against the sitemap. The noindexed URLs are not in that sitemap. This pass did not send a separate ping.

**Deploy:** this push goes straight to main and triggers daily-refresh (refresh + build + IndexNow + Pages). Live 200s are checked after that run.

## 2026-11-29 (Sun) — Cyber Monday titles start today

The Cyber Monday title and banner window now opens Sunday, November 29, 2026, 12:00 AM America/New_York, and still runs through December 1, 2026, 11:59:59 PM ET. Nov 28 stays Black Friday in those titles. The Dec 2 rebuild drops the Cyber Monday title. The clock is still read at build time.

During that window the site banner says "Cyber Monday fragrance deals" and links /cyber-monday-fragrance-deals/. The homepage hero and the nav do too. The same link is in the sub line on /men/, /women/, /unisex/, /gifts/, and /best-sellers/. Perfumania code dates in data/promos.json are unchanged. Those codes keep the merchant windows already stored. No price or code was added.

## 2026-11-28 (Sat) — Le Male Elixir fold, three sold-bottle pages, reader favorites

**Refresh status:** origin/main at the start of this pass was 2c5a3d3f "daily refresh", after 477236a0 recorded the later Nov 27 orders. data/deals.json is stamped 2026-11-28T01:29:44Z. The built pages print that check as Nov 28, 2026. This pass did not edit data/deals.json and did not re-fetch prices. The push triggers daily-refresh, which owns the next price check and the IndexNow ping.

**Muse result:** muse_deals.json is unchanged (sha1 26cbc2509317eb00083be99cb218afc8c4359a31). Nothing merged. No prices were invented.

**Merchant order:** scripts/merchants.py was not changed. Higher commission still wins only when the higher price is within $2 of the cheapest. The build logged no buy-button move. On the new pages, no two bottles are within $2 of each other.

**Winners:** data/winners.json is now Oct 15 through Nov 28, 2026: 47 orders, $230.569 commission. The Nov 27 orders already in the file were not added again. Nine orders were new.
- FS191152 Le Male Elixir gained the three Nov 28 orders at $94.95, commission $4.747 each. The row is now 7 orders, sale $664.65, commission $33.229. Slug stays jean-paul-gaultier-le-male-elixir-cologne.
- FS254|FS9668|FS90159 is one Nov 27 23:47Z order, sale $227.85, commission $11.391. It is not the earlier solo FS254 order. Not in deals.json. Slug null.
- FS16013 is Armani Code, sale $70.95, commission $3.547. Exact SKU. Slug giorgio-armani-code-cologne.
- FS191812 is Very Good Girl, sale $76.95, commission $3.847. Exact SKU. Slug carolina-herrera-very-good-girl-perfume.
- FS88837, FS1191403, and FS190082 are not in deals.json. Slug null. Sale and commission are stored on the row. No bottle name was assigned.

**Ranking:** the lead Buy is still the proven FragranceShop bottle with the most lifetime orders still in the price check. Le Male Le Parfum is 9. Elixir is 7, and those 7 are the Nov 27–28 window, so Elixir is the recent bottle. The sort does not replace lifetime count with that window. Elixir is pinned beside Le Parfum instead.
- / fold: La Vie Est Belle, Good Girl, Le Male Elixir, Le Male Le Parfum, 1 Million Lucky, Afternoon Delight, CK Free. The lead Buy stays Le Male Le Parfum 4.2 oz $98.95.
- /men/ fold: Le Male Elixir, Le Male Le Parfum, 1 Million Lucky. The lead Buy stays Le Male Le Parfum $98.95.
- /women/ fold: La Vie Est Belle 3.4 oz $92.95, Good Girl $91.95, Very Good Girl $76.95, Good Girl Blush $104.95. The lead Buy stays La Vie Est Belle $92.95.

**Cyber Monday:** /cyber-monday-fragrance-deals/ is the buying page. The card order starts with Le Male Elixir, Le Male Le Parfum, Good Girl, La Vie Est Belle, Acqua di Gio, and Montblanc Legend when each is still in the check. The lead Buy is Elixir $94.95. The from-price in the title is the lowest price on the page, $17.95. Title: "Buy Cyber Monday Fragrance Deals 2026: From $17.95" (50). Meta 107, and it names the lead price. ItemList with Offer, FAQPage, and BreadcrumbList. Linked from /, /men/, /women/, and /black-friday-fragrance-deals/. Titles on /, /men/, /women/, /gifts/, and /best-sellers/ say Cyber Monday on Nov 30 through Dec 1, 2026, 11:59:59 PM ET, and Black Friday before that. Nov 28 keeps Black Friday in those titles. The Dec 2 rebuild drops the Cyber Monday title. The clock is read at build time, so the daily refresh keeps it.

**New pages (3). Prices are the Nov 28 deals.json prices. Each leads with a checked price and a Buy button above the photo, then an also-popular row. ItemList with Offer, FAQPage, and BreadcrumbList. Canonicals are on https://scentdealsdaily.com. A missing lead SKU skips that page.**
- /best/le-male-elixir-deal/: Elixir 4.2 oz $94.95 leads. Le Male Le Parfum $98.95, Ultra Male $77.95, Acqua di Gio $66.95, and Code $70.95 are the other four. The also-popular row is Le Parfum, Ultra Male, Acqua di Gio, and Code. All FragranceShop. The smell line is the stored brand copy: mint and vanilla, with Elixir called a stronger Le Male. Title: "Buy the Le Male Elixir Deal: 5 Picks From $66.95" (48). Meta 130.
- /best/montblanc-legend-deal/: Legend 6.7 oz $54.95 leads. Legend Blue 1.0 oz $23.95 and Acqua di Gio $66.95 are the other two. Legend Spirit is in the dropped list, so it is not priced. Notes are the stored brand copy. Title: "Buy the Montblanc Legend Deal: 3 Picks From $23.95" (50). Meta 137.
- /best/good-girl-blush-deal/: Good Girl Blush 2.7 oz $104.95 leads. Very Good Girl $76.95 and Good Girl $91.95 are the other two. Notes are the stored Good Girl copy. Title: "Buy the Good Girl Blush Deal: 3 Picks From $76.95" (49). Meta 146.

Elixir is also on the also-popular row of the other proven bottle pages. Sauvage Elixir is $159.95, which is at or under $160, and it stays in reader favorites. It did not get a fourth page.

**RM-04:** Reader favorites is on /, /men/, and /best-sellers/. It ranks mapped winners.json bottles that are still in the price check. The order is the rank. The module does not print order counts, sale amounts, or times. The label is "Based on orders through ScentDealsDaily since Oct 2026." /men/ keeps women's bottles off that list. A SKU that leaves the check is skipped. Le Parfum is first (9). Elixir is second (7).

**Checks:** local build on the 2026-11-28T01:29:44Z deals file. Sitemap 374 URLs. JSON-LD parsed. CNAME is scentdealsdaily.com. Both Google site-verification meta tags stay. data/deals.json was not edited. A second build with FS191152 removed from deals.json exited 0. /best/le-male-elixir-deal/ was not generated. Reader favorites omitted Elixir. The file was restored and the full build was run again. Affiliate hrefs were checked as strings only. No request was made to a CJ, Awin, Rakuten, or /go URL. Bubble Bath, CK Defy, and 1 Million Royal are already out of this price check, so the build does not emit the pages that require them. No source template was removed.

**IndexNow:** daily-refresh runs scripts/indexnow.py after the build, against the sitemap. That ping includes the new URLs. This pass did not send a separate ping.

**Deploy:** this push goes straight to main and triggers daily-refresh (refresh + build + IndexNow + Pages). Live 200s are checked after that run.

## 2026-11-27 (Fri) — price history, Black Friday lead Buy, four bottle deal pages

**Refresh status:** origin/main at the start of this pass was the latest daily refresh. data/deals.json is stamped 2026-11-27T15:24:37Z. The built pages print that check as Nov 27, 2026. This pass did not edit data/deals.json and did not re-fetch prices. The push triggers daily-refresh, which owns the next price check and the IndexNow ping.

**Muse result:** muse_deals.json is unchanged (sha1 26cbc2509317eb00083be99cb218afc8c4359a31, 56 rows). Nothing merged. No prices were invented. No row is an approved retailer, and no row has a compare-at price, so none is a verified 15% discount. Skipped without copying a price: 13 eBay, 1 Walmart, 1 Sephora, 9 Nordstrom Rack, 32 Ulta. No request was made to those URLs on this pass.

**RM-03 price history:** scripts/price_history.py appends one `{sku, merchant, price, date}` row per approved merchant per day to data/price-history.json. A second run the same day replaces that day's price. Rows older than 400 days drop off. A missing or unreadable file starts empty. A SKU that leaves the check keeps its older rows. Ulta is not stored. Seeded from the current deals file: 117 rows, 82 SKUs, date 2026-11-27. The daily-refresh commit now includes data/price-history.json. Bottle pages add one line, "Price tracking since Nov 27, 2026." There is no chart and no lowest badge.

**Merchant order:** scripts/merchants.py was not changed. Higher commission still wins only when the higher price is within $2 of the cheapest. The build logged no buy-button move.

**Conversion (generator, so the daily refresh keeps it)**
Cyber Monday is in the meta from Nov 27, 2026, 12:00 AM ET, through Dec 1, 11:59:59 PM ET. The lead Buy is the proven FragranceShop bottle with the most orders still in the price check. The from-price in the title stays the lowest price on the page. The meta also names the lead price.
- / : "Buy Fragrance Deals Black Friday 2026: From $17.95" (50). Meta 113. Lead Jean Paul Gaultier Le Male Le Parfum 4.2 oz $98.95 at FragranceShop.
- /men/ : "Buy Men's Cologne Black Friday 2026: From $17.95 (70% Off)" (58). Meta 132. Same Le Male lead. The fold still starts with Le Male, then 1 Million Lucky.
- /women/ : "Buy Women's Perfume Black Friday 2026: From $20.95 (76% Off)" (60). Meta 134. Lead Lancôme La Vie Est Belle 3.4 oz $92.95 at FragranceShop.
- /black-friday-fragrance-deals/ : "Buy Black Friday Perfume Deals 2026 Now: From $17.95" (52). Meta 114. Lead Le Male Le Parfum $98.95. The meta still says Cyber Monday cologne deals.
- /gifts/ : "Buy Fragrance Gifts Black Friday 2026: From $20.95" (50). Meta 136. Lead Le Male Le Parfum $98.95.
- /best-sellers/ : "Buy Best Sellers Black Friday 2026: From $75.95" (47). Meta 97. Lead Le Male Le Parfum $98.95. The from-price is the lowest of Le Male, Jazz Club, and 1 Million Lucky.

**New pages (4). Prices are the Nov 27 deals.json prices. Each leads with a checked price and a Buy button above the photo, then an also-popular row. ItemList with Offer, FAQPage, and BreadcrumbList. Canonicals are on https://scentdealsdaily.com. A missing SKU skips that page.**
- /best/stronger-with-you-intensely-deal/: Stronger With You Intensely 1.7 oz $74.95 leads. Code 4.2 oz $70.95 and Acqua di Gio 3.4 oz $66.95 are the other two. All FragranceShop. Title: "Buy the SWY Intensely Deal: 3 Picks From $66.95" (47). Meta 147.
- /best/gucci-bloom-deal/: Gucci Bloom 3.3 oz $75.95 leads. Flora Gorgeous Jasmine 3.4 oz $80.95 and Black Opium 1.6 oz $84.95 are the other two. All FragranceShop. Bloom's note line is the stored brand copy: gardenia, jasmine, and honeysuckle. Title: "Buy the Gucci Bloom Deal: 3 Picks From $75.95" (45). Meta 132.
- /best/uomo-born-in-roma-deal/: Uomo Born in Roma 1.7 oz $91.95 at Perfumania leads. Uomo Intense 3.4 oz $117.95 at FragranceShop and Acqua di Gio 3.4 oz $66.95 at FragranceShop are the other two. The Donna deal still leads with Donna. Title: "Buy the Uomo Born in Roma Deal: 3 Picks From $66.95" (51). Meta 145.
- /best/bad-boy-deal/: Bad Boy 3.4 oz $78.95 leads. The Most Wanted Parfum 1.7 oz $55.95 and Ultra Male 4.2 oz $77.95 are the other two. All FragranceShop. Title: "Buy the Bad Boy Deal: 3 Picks From $55.95" (41). Meta 145.

The homepage, /men/ or /women/, the matching brand page, and the matching bottle pages link them.

**Skipped.** Not a new page. Dylan Blue Pour Femme is $64.95, under $70. Men's Dylan Blue in this check is a 1.0 oz mini at $49.99. Bleu de Chanel is not priced at an approved merchant. The original YSL Y is not in the check. Y Intense is $109.95 and Libre is $122.95, both over $100. Invictus Victory and Armani My Way are not in the check. Prada Paradoxe is $106.95, over $100. Replica Bubble Bath is already absent, so /best/jazz-club-deal/, /best/afternoon-delight-deal/, and /gifts/replica-christmas-gifts/ are not in this build. CK Defy is not in this check, so /best/ck-free-deal/ is not in this build. No file was deleted.

**Checks:** local build on the 2026-11-27T15:24:37Z deals file. Sitemap 370 URLs. JSON-LD parsed. CNAME is scentdealsdaily.com. Both Google site-verification meta tags stay. data/deals.json was not edited. A second build with Gucci Bloom and Stronger With You Intensely removed from deals.json exited 0 and skipped those two deal pages. The file was restored. Affiliate hrefs were checked as strings only. No request was made to a CJ, Awin, Rakuten, or /go URL.

**IndexNow:** daily-refresh runs scripts/indexnow.py after the build, against the sitemap. That ping includes the new URLs. This pass did not send a separate ping.

**Deploy:** this push goes straight to main and triggers daily-refresh (refresh + build + IndexNow + Pages). Live 200s are checked after that run.

## 2026-11-26 (Thu) — Black Friday Buy line on every sold bottle, five buying pages

**Refresh status:** origin/main at the start of this pass was the latest daily refresh. data/deals.json is stamped 2026-11-26T14:30:47Z. The built pages print that check as Nov 26, 2026. This pass did not edit data/deals.json and did not re-fetch prices. The push triggers daily-refresh, which owns the next price check and the IndexNow ping.

**Muse result:** muse_deals.json is unchanged (sha1 26cbc2509317eb00083be99cb218afc8c4359a31, 56 rows). Nothing merged. No prices were invented. Skipped, same reasons as the earlier passes, checked again against the file:
- 13 eBay rows. Marketplace sellers. Not an approved retailer.
- Walmart (PerfumesAmerica). Marketplace seller.
- Sephora Phantom row. It is marked reference, not a discount, and Sephora is not a buy button.
- 9 Nordstrom Rack rows. Nordstrom Rack is not a buy merchant the site already uses. The file has one price and no compare-at, so none is a verified 15% discount. The Calvin Klein Obsession women URL returned HTTP 200. The price in the file was not copied onto a deal.
- 32 Ulta rows. Ulta stays compare-only. Each row is one shelf price, with no list price beside it, so none is a verified 15% discount versus Ulta's own compare-at. The Cloud and La Vie Est Belle 1.0 oz URLs returned HTTP 200. The HTML was a shell with no price, so no compare-at was read from the page.

**Merchant order:** scripts/merchants.py was not changed. Higher commission still wins only when the higher price is within $2 of the cheapest. The build logged no buy-button move.

**Winners:** data/winners.json is the FragranceShop commission file through Nov 25, 2026: 20 orders. A slug is set only when that SKU is in deals.json. FS190011 (Fierce), FS90184, FS42082, FS1719, and FS190120 have no deal, so no price was added. CK Defy is not in this price check, so /best/ck-free-deal/ and /vs/ck-defy-vs-ck-free/ are not in this build. CK Free stays on its bottle page.

**Conversion (generator, so the daily refresh keeps it)**
Every winners.json bottle that is still a FragranceShop deal now uses the seller lead: checked price, Black Friday week price, and the Buy button above the photo, plus an also-popular row of the other sold bottles at the deals.json prices. Titles keep Black Friday and the checked price. Both hooks do not fit in 60 characters on the longest names, so the title stays Black Friday. Cyber Monday is a valid hook from Nov 27, 2026, 12:00 AM ET, through Dec 1, 11:59:59 PM ET. In that window the meta adds "Cyber Monday" and the line next to the price says "Cyber Monday is November 30." Nov 26 does not. Dec 2 drops the Black Friday week line and the Cyber Monday line together. There is no countdown and no second price.
- Le Male Le Parfum 4.2 oz $93.95. "Buy Le Male Le Parfum Cologne Black Friday 2026 Deal: $93.95" (60). Meta 117.
- La Vie Est Belle 3.4 oz $93.95. "Buy La Vie Est Belle Perfume Black Friday 2026 Deal: $93.95" (59). Meta 116.
- Jazz Club 3.4 oz $81.95. "Buy Replica Jazz Club Black Friday 2026 Deal: $81.95" (52). Meta 109.
- Afternoon Delight 3.4 oz $78.95. "Buy Replica Afternoon Delight Black Friday 2026 Deal: $78.95" (60). Meta 117.
- 1 Million Lucky 3.4 oz $77.95. "Buy 1 Million Lucky Cologne Black Friday 2026 Deal: $77.95" (58). Meta 115.
- Ultra Male 4.2 oz $77.95. "Buy Ultra Male Black Friday 2026 Deal: $77.95" (45). Meta 102. New to this row. Sold Nov 24.
- The Most Wanted Parfum 1.7 oz $55.95. "Buy Most Wanted Parfum Black Friday 2026 Deal: $55.95" (53). Meta 110.
- CK Beauty 3.4 oz $23.95. "Buy CK Beauty Perfume Black Friday 2026 Deal: $23.95" (52). Meta 109.
- Burberry London 1.0 oz $21.95. "Buy Burberry London Black Friday 2026 Deal: $21.95" (50). Meta 107. The export named a larger London bottle. This page keeps the 1.0 oz price in deals.json.
- Peace Love & Juicy Couture 3.4 oz $20.95. "Buy Peace Love Perfume Black Friday 2026 Deal: $20.95" (53). Meta 110.
- CK Free 3.4 oz $20.95. "Buy CK Free Cologne Black Friday 2026 Deal: $20.95" (50). Meta 107.
Bubble Bath stays on the also-popular row. It was already a proven bottle.

**New pages (5). Prices are the Nov 26 deals.json prices. Each leads with a checked price and a Buy button above the photo, then an also-popular row. ItemList with Offer, FAQPage, and BreadcrumbList. Canonicals are on https://scentdealsdaily.com. /cyber-monday-fragrance-deals/ stays the wide list. /best/cyber-monday-cologne-deal/ stays the four-bottle cologne list. /gifts/cyber-monday-womens-perfume-under-100/ stays the women's list.**
- /best/ultra-male-deal/: Ultra Male 4.2 oz $77.95 leads. Le Beau 4.2 oz $78.95 and Le Male Le Parfum 4.2 oz $93.95 are the other two. All FragranceShop. The Le Male deal lists Elixir instead of Le Beau. Title: "Buy the Ultra Male Deal: 3 Picks From $77.95" (44). Meta 140. 47 inbound links.
- /best/most-wanted-parfum-deal/: The Most Wanted Parfum 1.7 oz $55.95 leads. Wanted by Night 3.4 oz $60.95 and Stronger With You Intensely 1.7 oz $70.95 are the other two. All FragranceShop. Title: "Buy the Most Wanted Deal: 3 Picks From $55.95" (45). Meta 140. 48 inbound links.
- /best/black-opium-deal/: Black Opium 1.6 oz $84.95 leads. Good Girl 2.7 oz $91.95 and La Vie Est Belle 3.4 oz $93.95 are the other two. All FragranceShop. Title: "Buy the Black Opium Deal: 3 Picks From $84.95" (45). Meta 150. 50 inbound links.
- /gifts/cyber-monday-famous-fragrance-deals/: Stronger With You Intensely $70.95, Ultra Male $77.95, Le Beau $78.95, Black Opium $84.95, Good Girl $91.95, Le Male Le Parfum $93.95. All FragranceShop. The lead Buy is Stronger With You Intensely. Cyber Monday 2026 is November 30. Title: "Buy Cyber Monday Fragrance: From $70.95" (39). Meta 113. 321 inbound links.
- /gifts/best-selling-perfume-deals-black-friday/: Gucci Bloom $74.95, Black Opium $84.95, Good Girl $91.95, La Vie Est Belle 3.4 oz $93.95, Donna Born in Roma $94.95. Donna is FragranceShop. The lead Buy is Bloom. Bloom has no stored note line, so the page does not describe the smell. This is not a national sales chart. Title: "Buy Black Friday Perfume Deals: From $74.95" (43). Meta 153. 310 inbound links.

The homepage, /men/ or /women/, the matching brand page, and the matching bottle pages link them.

**Checks:** local build on the 2026-11-26T14:30:47Z deals file. Sitemap 375 URLs. JSON-LD parsed. 0 github.io links on the new pages. Every new canonical is on https://scentdealsdaily.com. CNAME is scentdealsdaily.com. Both Google site-verification meta tags stay on every page. data/deals.json was not edited. Affiliate hrefs were checked as strings only. No request was made to a CJ, Awin, Rakuten, or /go URL. Plain retailer URLs were checked only for the Muse skip notes above.

**Deploy:** the first push, 2c8e5ef3, ran daily-refresh 45860568020. Refresh dropped Replica Bubble Bath. Two gift pages still linked its deal page, so the build exited before Pages. 4f224741 stopped those links. The same refresh then failed 45862542192 because the Replica seller count was still fixed at 3 and the Cyber Monday grid still required Bubble Bath as the fifth card. Both checks now follow the bottles still in the price check. A third push follows.

## 2026-11-24 (Tue) — bottle thumbnail on the top price card and the compact deal cards

The generator now puts an 88px local bottle photo to the left of the name and price on every lead price card and every compact deal card, including the homepage, best sellers, Black Friday, and the Le Male page. The first card loads eager and the rest lazy. A deal with no safe image omits the thumbnail. Prices in data/deals.json were not edited. The rebuilt pages match that file, checked Nov 23, 2026 9:28 PM ET.

## 2026-11-23 (Mon) — Black Friday week line on the bottles that sold, five buy pages

**Refresh status:** origin/main at the start of this pass was ac195fa0 "daily refresh". data/deals.json is stamped 2026-11-22T18:29:40Z. The built pages print that check as Nov 22, 2026 2:29 PM ET. This pass did not edit data/deals.json and did not re-fetch prices. The push triggers daily-refresh, which owns the next price check and the IndexNow ping.

**Muse result:** muse_deals.json is unchanged (sha1 26cbc2509317eb00083be99cb218afc8c4359a31). Nothing merged. No prices were invented.

**Merchant order:** scripts/merchants.py was not changed. Higher commission still wins only when the higher price is within $2 of the cheapest. CK Free stays at FragranceShop $20.95. Perfumania is $19.95, inside $2, so the 5% store stays the button. The build logged no buy-button move.

**Conversion (generator, so the daily refresh keeps it)**
On the five bottles that have sold at FragranceShop, and on the /best/ page that leads with each one, the line above the price is now "Black Friday week price, checked Nov 22, 2026 2:29 PM ET". The checked price and the FragranceShop Buy button stay above the photo. On a 390px-wide render the photo sits under that button. The same window as before applies: Nov 21 through Dec 1, 2026, Eastern Time, through 11:59:59 PM on Dec 1. The Dec 2 rebuild drops the line. There is no countdown and no second price.
- Le Male Le Parfum 4.2 oz $93.95. Title stays "Buy Le Male Le Parfum Cologne Black Friday 2026 Deal: $93.95" (60).
- La Vie Est Belle 3.4 oz $93.95. Title stays "Buy La Vie Est Belle Perfume Black Friday 2026 Deal: $93.95" (59).
- Good Girl 2.7 oz $91.95. Title stays "Buy Good Girl Perfume Black Friday 2026 Deal: $91.95" (52).
- Afternoon Delight 3.4 oz $78.95. Title stays "Buy Replica Afternoon Delight Black Friday 2026 Deal: $78.95" (60).
- CK Free 3.4 oz $20.95. Title stays "Buy CK Free Cologne Black Friday 2026 Deal: $20.95" (50).
The matching /best/ pages use the same line on the lead Buy: /best/le-male-le-parfum-deal/, /best/la-vie-est-belle-deal/, /best/good-girl-deal/, /best/afternoon-delight-deal/, /best/ck-free-deal/.

The homepage and /black-friday/ put those five bottles, at the deals.json prices, in a Deal pages row under the lead Buy and above the first photo. Each name links to the bottle page. Each "deal" link goes to that bottle's /best/ page. The hub fold Buy buttons are Le Male Le Parfum, La Vie Est Belle 3.4 oz, Good Girl, Afternoon Delight, and CK Free, in that order.

**Skipped.** /vs/le-male-le-parfum-vs-elixir/ already exists, so it was not added again. /gifts/good-girl-black-friday-deal/ already exists. /cyber-monday-perfume-deals/ is the under-$50 list, so it was not replaced. CK Free is $20.95, under $60, so it is not on a new list. It stays on its deal page because it has sold.

**New pages (5). Prices are the Nov 22 deals.json prices. Each leads with the lowest checked price on that page and a Buy button above the photo. ItemList with AggregateOffer, FAQPage, and BreadcrumbList. Canonicals are on https://scentdealsdaily.com.**
- /gifts/la-vie-est-belle-black-friday-deal/: La Vie Est Belle 1.0 oz $61.95 and the 3.4 oz $93.95, both FragranceShop. Title: "Buy La Vie Est Belle Black Friday: From $61.95" (46). Meta 156. 297 inbound links.
- /gifts/good-girl-vs-la-vie-est-belle/: Good Girl 2.7 oz $91.95 and La Vie Est Belle 3.4 oz $93.95, both FragranceShop. Title: "Buy Good Girl vs La Vie Est Belle: From $91.95" (46). Meta 158. 296 inbound links.
- /gifts/cyber-monday-womens-perfume-under-100/: La Vie Est Belle 1.0 oz $61.95, Very Good Girl 1.7 oz $76.95, Good Girl 2.7 oz $91.95, La Vie Est Belle 3.4 oz $93.95, Idôle 3.4 oz $97.95. All FragranceShop. Cyber Monday 2026 is November 30. This is not the under-$50 perfume list. Title: "Buy Cyber Monday Womens Perfume: From $61.95" (44). Meta 117. 302 inbound links.
- /gifts/le-male-le-parfum-or-elixir/: Le Male Le Parfum 4.2 oz $93.95 and Le Male Elixir 4.2 oz $94.95, both FragranceShop. The two prices are within $2 and the merchant is the same, so the lower price leads. The versus page stays the concentration table. Title: "Buy Le Male Le Parfum or Elixir: From $93.95" (44). Meta 105. 293 inbound links.
- /gifts/afternoon-delight-good-girl-gift/: Afternoon Delight 3.4 oz $78.95, Good Girl 2.7 oz $91.95, La Vie Est Belle 3.4 oz $93.95. All FragranceShop. Title: "Buy Afternoon Delight Gift Picks: From $78.95" (45). Meta 128. 299 inbound links.

The homepage, /women/ or /men/ or /unisex/, the matching brand page, the Black Friday brand page, and the matching bottle and /best/ pages link them.

**Checks:** local build on the 2026-11-22T18:29:40Z deals file. Sitemap 371 URLs. 0 broken internal links. JSON-LD parsed (376 pages, 373 breadcrumbs, 296 item lists, 2,211 product offers, 360 FAQ pages). 0 github.io links. Every new canonical is on https://scentdealsdaily.com/gifts/. CNAME is scentdealsdaily.com. Both Google site-verification meta tags stay on every page. data/deals.json was not edited. Affiliate hrefs were checked as strings only. Affiliate hosts were mapped to localhost for the local phone-width render. No request was made to a CJ, Awin, Rakuten, or /go URL.

**Deploy:** this push goes straight to main and triggers daily-refresh (refresh + build + IndexNow + Pages). Live 200s are checked after that run.

## 2026-11-22 (Sun) — five bottle deal pages before Black Friday

**Refresh status:** origin/main at the start of this pass was 0044b834 "daily refresh". data/deals.json is stamped 2026-11-22T14:34:58Z. The built pages print that check as Nov 22, 2026 10:34 AM ET. This pass did not edit data/deals.json and did not re-fetch prices. The push triggers daily-refresh, which owns the next price check and the IndexNow ping.

**Muse result:** muse_deals.json is unchanged (sha1 26cbc2509317eb00083be99cb218afc8c4359a31). Nothing merged. No prices were invented.

**Merchant order:** scripts/merchants.py was not changed. Higher commission still wins only when the higher price is within $2 of the cheapest. The build logged no buy-button move.

**Skipped.** These were named and are not a new page. Dior Sauvage eau de parfum is not in the price check. Sauvage Elixir is $162.95, over $100. Eau Sauvage is $101.95 and is the classic citrus, not Sauvage. YSL Libre is $113.95 and Y Intense is $109.95, both over $100. My Way is not in the check. Versace Eros is $52.95 and Eros Flame is $45.95, both under $60. Burberry Her is not in the check. CK Free is $20.95, under $60, and is included because it is a proven seller.

**New pages (5). Prices are the Nov 22 deals.json prices. Each leads with that bottle's checked price and a Buy button above the photo, then two related picks. ItemList with AggregateOffer, FAQPage, and BreadcrumbList. Canonicals are on https://scentdealsdaily.com.**
- /best/ck-free-deal/: CK Free 3.4 oz $20.95 at FragranceShop, 70% off, leads. Defy 3.4 oz $39.99 at Perfumania and Eternity for men 3.3 oz $51.99 at FragranceNet are the other two. Title: "Buy the CK Free Deal: 3 Picks From $20.95" (41). Meta 119. 44 inbound links.
- /best/jazz-club-deal/: Jazz Club 3.4 oz $81.95 at FragranceShop, 52% off, leads. Bubble Bath $81.95 and Le Male Le Parfum $93.95 are the other two. All FragranceShop. This is not the Afternoon Delight page, which leads with Afternoon Delight. Title: "Buy the Jazz Club Deal: 3 Picks From $81.95" (43). Meta 139. 50 inbound links.
- /best/acqua-di-gio-deal/: Acqua di Gio 3.4 oz $66.95 at FragranceShop, 32% off, leads. Profondo 3.3 oz $95.95 and Code 4.2 oz $70.95 are the other two. All FragranceShop. My Way is not priced. Title: "Buy the Acqua di Gio Deal: 3 Picks From $66.95" (46). Meta 128. 45 inbound links.
- /best/donna-born-in-roma-deal/: Donna Born in Roma 1.7 oz $94.95 at FragranceShop, 35% off, leads. Uomo 1.7 oz $91.95 at Perfumania and Uomo Intense 3.4 oz $117.95 at FragranceShop are the other two. Voce Viva is not priced. Title: "Buy the Donna Born in Roma Deal: 3 Picks From $91.95" (52). Meta 138. 44 inbound links.
- /best/invictus-deal/: Invictus 3.4 oz $63.95 at FragranceShop, 24% off, leads. Olympéa 1.7 oz $59.95 at Perfumania and 1 Million Lucky $77.95 at FragranceShop are the other two. The 1 Million Lucky page still leads with Lucky and leaves Olympéa off. Title: "Buy the Invictus Deal: 3 Picks From $59.95" (42). Meta 127. 43 inbound links.

The homepage section that lists deal pages, /men/, /women/, /unisex/, the matching brand page, the Black Friday brand page, and each lead bottle's /fragrance/ page link them. Jazz Club is also linked from the Jean Paul Gaultier brand page and its Black Friday page, because Le Male Le Parfum is the third pick.

**Checks:** local build on the 2026-11-22T14:34:58Z deals file. Sitemap 366 URLs. 0 broken internal links. JSON-LD parsed (371 pages, 368 breadcrumbs, 291 item lists, 2,197 product offers, 355 FAQ pages). 0 github.io links. Every new canonical is on https://scentdealsdaily.com/best/. CNAME is scentdealsdaily.com. Both Google site-verification meta tags stay on every page. data/deals.json was not edited. Affiliate hrefs were checked as strings only. Affiliate hosts were mapped to localhost for the local render. No request was made to a CJ, Awin, Rakuten, or /go URL.

**Deploy:** this push goes straight to main and triggers daily-refresh (refresh + build + IndexNow + Pages). Live 200s are checked after that run.

## 2026-11-21 (Sat) — Black Friday week label and five buying pages

**Refresh status:** origin/main at the start of this pass was d4b9f8c9 "daily refresh". data/deals.json is stamped 2026-11-21T05:35:26Z. The built pages print that check as Nov 21, 2026 1:35 AM ET. This pass did not edit data/deals.json and did not re-fetch prices. The push triggers daily-refresh, which owns the next price check and the IndexNow ping.

**Muse result:** muse_deals.json is unchanged (sha1 26cbc2509317eb00083be99cb218afc8c4359a31). Nothing merged. No prices were invented.

**Merchant order:** scripts/merchants.py was not changed. Higher commission still wins only when the higher price is within $2 of the cheapest. The build logged no buy-button move.

**Conversion (generator, so the daily refresh keeps it)**
For Nov 21 through Dec 1, 2026, Eastern Time, inclusive through 11:59:59 PM on Dec 1, the eight proven FragranceShop bottle pages add the words "Black Friday week price" next to the checked price, above the photo and next to the Buy button. The check time stays on that block. There is no countdown and no second price. The Dec 2 rebuild drops the label. The same window puts "Black Friday 2026 Deal" into those eight titles when it fits in 60 characters with the checked price. After Dec 1 those title and meta lines are not generated, and the title falls back to Buy, the size, Deal, and the checked price.
- CK Free: "Buy CK Free Cologne Black Friday 2026 Deal: $20.95" (50). Meta 107. Price $20.95 at FragranceShop, 70% off.
- Jazz Club: "Buy Replica Jazz Club Black Friday 2026 Deal: $81.95" (52). Meta 109. $81.95, 52% off.
- Afternoon Delight: "Buy Replica Afternoon Delight Black Friday 2026 Deal: $78.95" (60). Meta 117. $78.95, 52% off.
- Bubble Bath: "Buy Replica Bubble Bath Black Friday 2026 Deal: $81.95" (54). Meta 111. $81.95, 50% off.
- Le Male Le Parfum: "Buy Le Male Le Parfum Cologne Black Friday 2026 Deal: $93.95" (60). Meta 117. $93.95, 34% off. The title string was already this shape. The meta now says Black Friday week.
- La Vie Est Belle 3.4 oz: "Buy La Vie Est Belle Perfume Black Friday 2026 Deal: $93.95" (59). Meta 116. $93.95, 24% off.
- Good Girl: "Buy Good Girl Perfume Black Friday 2026 Deal: $91.95" (52). Meta 109. $91.95, 23% off.
- 1 Million Lucky: "Buy 1 Million Lucky Cologne Black Friday 2026 Deal: $77.95" (58). Meta 115. $77.95, 15% off. The title string was already this shape. The meta now says Black Friday week.
Jazz Club's title was already "Black Friday 2026 Deal" as well. The five pages that did not have Black Friday in the title now do, until Dec 2.

**New pages (5). Prices are the Nov 21 deals.json prices. Good Girl Blush is not in the check, so it is not priced. /cyber-monday-cologne-deals/ and /cyber-monday-perfume-deals/ already exist as the under-$50 lists, so they were not added again. /gifts/christmas-cologne-gifts-for-dad/ already exists and is a different $50-and-up list, so it was not replaced.**
- /best/good-girl-deal/: Good Girl 2.7 oz $91.95 leads. Very Good Girl 1.7 oz $76.95 and La Vie Est Belle 3.4 oz $93.95 are the other two. All FragranceShop. Title: "Buy the Good Girl Deal: 3 Picks From $76.95" (43). Meta 154. 39 inbound links.
- /best/1-million-lucky-deal/: 1 Million Lucky 3.4 oz $77.95 leads. Invictus 3.4 oz $63.95 and 1 Million Royal 3.4 oz $90.95 are the other two. All FragranceShop. Olympéa stays off. Title: "Buy the 1 Million Lucky Deal: 3 Picks From $63.95" (49). Meta 136. 38 inbound links.
- /best/afternoon-delight-deal/: Afternoon Delight 3.4 oz $78.95 leads. Bubble Bath $81.95 and Jazz Club $81.95 are the other two. All FragranceShop. The Replica scents page still sorts the same three by price per ounce. Title: "Buy the Afternoon Delight Deal: 3 Picks From $78.95" (51). Meta 147. 39 inbound links.
- /best/cyber-monday-cologne-deal/: Le Male Le Parfum $93.95 leads. Lucky $77.95, Jazz Club $81.95, and CK Free $20.95 follow. Cyber Monday 2026 is November 30. This is not the under-$50 cologne list. Title: "Buy Cyber Monday Cologne: 4 Picks From $20.95" (45). Meta 160. 51 inbound links.
- /gifts/christmas-cologne-gifts-for-dad-under-100/: CK Free $20.95, The Most Wanted Parfum 1.7 oz $55.95, Ultra Male 4.2 oz $77.95, 1 Million Lucky $77.95, Le Male Le Parfum $93.95. All FragranceShop. The lead Buy is CK Free. Title: "Buy Dad Cologne Under $100: From $20.95" (39). Meta 157. 303 inbound links.

Each new page has a lead price and a Buy button before the photo, an also-popular row of the proven bottles at the deals.json prices, and ItemList with Offer, FAQPage, and BreadcrumbList JSON-LD. Canonicals are on https://scentdealsdaily.com. The homepage, /men/, /women/, /unisex/, the brand pages, and the bottle pages link them.

**Checks:** local build on the 2026-11-21T05:35:26Z deals file. Sitemap 361 URLs. 0 broken internal links. JSON-LD parsed (1,178 blocks). 0 github.io links. Every canonical is on https://scentdealsdaily.com. CNAME is scentdealsdaily.com. Both Google site-verification meta tags stay on every page. The Black Friday week window test accepts Nov 21 noon and Dec 1 11:59:59 PM ET, and rejects Nov 20 and Dec 2. data/deals.json was not edited. Affiliate hrefs were checked as strings only. Affiliate hosts were mapped to localhost for the local render. No request was made to a CJ, Awin, Rakuten, or /go URL.

**Deploy:** commit ce3cfad5 was pushed to main. daily-refresh run 44925360337 finished success (build and Pages deploy). The job's price check committed 0435156b "daily refresh" and restamped data/deals.json to 2026-11-21T16:35:04Z. The eight proven prices and the five new-page prices listed above did not change. Live HTTP, with no redirect followed: /best/good-girl-deal/ 200, /best/1-million-lucky-deal/ 200, /best/afternoon-delight-deal/ 200, /best/cyber-monday-cologne-deal/ 200, /gifts/christmas-cologne-gifts-for-dad-under-100/ 200. Le Male Le Parfum, Good Girl, and CK Free also returned 200 and show the Black Friday week price label.

## 2026-11-20 (Fri) — winners file and six pages around the bottles that sold

**Refresh status:** origin/main at the start of this pass was ca053cbe "daily refresh". data/deals.json was not edited. Prices on the new pages come from that file. The push triggers daily-refresh, which owns the next price check and the IndexNow ping.

**Winners:** data/winners.json is the FragranceShop commission export for Oct 15 to Nov 20, 2026: 15 orders, $62.95 commission. A slug is set only when that exact SKU is in deals.json. FS191154 is Le Male Le Parfum. FS36521 is La Vie Est Belle 3.4 oz. FS1609839 is Jazz Club. FS1609727 is Afternoon Delight, even though the export grouped it with Jazz Club. FS88558 is Good Girl. FS89601, FS190011, FS192762, FS21361, FS9237, FS22172, and FS1191489 have no sku in deals.json, so their slug is null. Per-SKU commission was not in the export. docs/WHAT_WORKS.md says future builds should read this file first.

The homepage and /best-sellers/ proven-picks row sorts by that order count: Le Male Le Parfum, then Jazz Club, then 1 Million Lucky. Lucky has no mapped SKU, so it stays last.

**New pages**
- /best/le-male-le-parfum-deal/
- /best/la-vie-est-belle-deal/
- /vs/jazz-club-vs-bubble-bath/ (both are $81.95 in the price check)
- /gifts/cologne-gifts-for-him-under-100/
- /gifts/best-selling-mens-cologne-black-friday/
- /gifts/good-girl-black-friday-deal/

Each has a price-led title, a Buy button before the photo, an also-popular row, and Product/Offer plus FAQ JSON-LD. Sitemap and llms.txt include them. CNAME and the Google verification tags are unchanged. No request was made to a CJ, Awin, Rakuten, or /go URL.

**Deploy:** this push goes straight to main. Live 200s are checked after the Pages run.

## 2026-11-20 (Fri) — proven houses get a Buy button, four under-$100 gift pages

**Refresh status:** origin/main at the start of this pass was 82f73202 "daily refresh". data/deals.json is stamped 2026-11-20T14:32:26Z (Nov 20, 2026 9:32 AM ET): 83 live deals. This pass did not edit data/deals.json and did not re-fetch prices. The push triggers daily-refresh, which owns the next price check and the IndexNow ping.

**Muse result:** muse_deals.json is unchanged (sha1 26cbc2509317eb00083be99cb218afc8c4359a31). Nothing merged. No prices were invented.

**Merchant order:** scripts/merchants.py was not changed. Higher commission still wins only when the higher price is within $2 of the cheapest. The build logged no buy-button move.

**Conversion (generator, so the daily refresh keeps it)**
The eight proven FragranceShop bottles already had a Buy button above the photo, an also-popular row, and a price in the title. Those deal pages were left as they were.
- Jean Paul Gaultier, Lancôme, Carolina Herrera, Maison Margiela, and Paco Rabanne brand pages now use the same lead as Calvin Klein: one Buy button for the lowest checked bottle, above the house essay and above the photos. An also-popular row under that button links the eight bottles that have sold, at the prices in deals.json. Titles: "Buy Jean Paul Gaultier Cologne: From $77.95" (43) / meta 152, "Buy Lancôme Perfume: From $61.95" (32) / meta 130, "Buy Carolina Herrera Perfume & Cologne: From $76.95" (51) / meta 160, "Buy Maison Margiela Fragrance: From $78.95" (42) / meta 156, "Buy Paco Rabanne Perfume & Cologne: From $59.95" (47) / meta 157.
- /men/, /women/, and /unisex/ already led with Buy and a from-price. The same also-popular row now sits under that button. /men/ keeps its Proven picks row.

**New pages (4, config `gift_guides`, so they survive the rebuild). Prices are the Nov 20 deals.json prices. Black Friday brand pages for Lancôme, Carolina Herrera, Jean Paul Gaultier, and Maison Margiela already exist, so they were not added again.**
- /gifts/perfume-gifts-for-wife-under-100/: Very Good Girl 1.7 oz $76.95, Poeme 3.4 oz $83.95 at Perfumania, Black Opium 1.6 oz $84.95, Good Girl 2.7 oz $91.95, La Vie Est Belle 3.4 oz $93.95, Idôle 3.4 oz $97.95. The rest are FragranceShop. Title: "Buy Wife Perfume Under $100: From $76.95" (40). Meta 111. 283 inbound links.
- /gifts/cologne-gifts-for-husband-under-100/: Stronger With You Intensely 1.7 oz $70.95, Ultra Male 4.2 oz $77.95, 1 Million Lucky 3.4 oz $77.95, Le Beau 4.2 oz $78.95, 1 Million Royal 3.4 oz $90.95, Le Male Le Parfum 4.2 oz $93.95. All FragranceShop. Title: "Buy Husband Cologne Under $100: From $70.95" (43). Meta 114. 289 inbound links.
- /gifts/cologne-gifts-for-boyfriend-under-100/: Ultra Male $77.95, 1 Million Lucky $77.95, Bad Boy 3.4 oz $78.95, Le Beau $78.95, Jazz Club 3.4 oz $81.95, 1 Million Royal $90.95. All FragranceShop. Title: "Buy Boyfriend Cologne Under $100: From $77.95" (45). Meta 116. 289 inbound links.
- /gifts/best-selling-fragrance-deals-this-week/: 1 Million Lucky $77.95, Afternoon Delight $78.95, Bubble Bath $81.95, Jazz Club $81.95, Good Girl $91.95, Le Male Le Parfum $93.95, La Vie Est Belle 3.4 oz $93.95. All FragranceShop. These are bottles shoppers have bought here, not a unit-sales chart. CK Free stays on the Calvin Klein page because it is under this band. Title: "Buy Fragrance Deals This Week: From $77.95" (42). Meta 116. 307 inbound links.

Each new page has ItemList (Product with AggregateOffer), FAQPage, and BreadcrumbList JSON-LD, a canonical on https://scentdealsdaily.com/gifts/<slug>/, a lead price plus Buy button before the cards, and links from the homepage, /gifts/, the matching gender page, the brand pages, and the bottle pages. Good Girl Blush and the original Prada Luna Rossa are not in this price check. /gifts/good-girl-perfume-gift-deals/ needs three bottles and only two remain, so it is not built. /black-friday/prada/ stays up and noindex at two bottles.

**Checks:** local build on the 2026-11-20T14:32:26Z deals file. 0 broken internal links. JSON-LD parsed. Sitemap and llms.txt include the four URLs. Every canonical is on https://scentdealsdaily.com. CNAME is scentdealsdaily.com. Both Google site-verification meta tags stay on every page. data/deals.json was not edited. Affiliate hrefs were checked as strings only. No request was made to a CJ, Awin, Rakuten, or /go URL.

**Deploy:** this push goes straight to main and triggers daily-refresh (refresh + build + IndexNow + Pages). Live 200s are checked after that run.

## 2026-11-19 (Thu evening) — buy button first on the pages Google already shows

**Refresh status:** origin/main at the start of this pass was b9a1a5cf "daily refresh", which includes 1434f66e and d5027206. data/deals.json is stamped 2026-11-19T19:28:37Z (Nov 19, 2026 2:28 PM ET): 85 live deals. This pass did not edit data/deals.json and did not re-fetch prices. The push triggers daily-refresh, which owns the next price check and the IndexNow ping.

**Search Console:** docs/ has no impressions export. The pages treated as already shown are the ones named in the Nov 17 entry of this log, plus the homepage, the Black Friday fragrance list, best sellers, and the three bottles shoppers have bought.

**Conversion (generator, so the daily refresh keeps it)**
The price and the Buy button sit above the long grids. A Proven picks row follows that button. The prices are the ones in deals.json: Le Male Le Parfum $93.95, Replica Jazz Club $81.95, and 1 Million Lucky $77.95, all at FragranceShop. The row links each bottle page and /black-friday-fragrance-deals/.
- Homepage title: "Buy Fragrance Deals Black Friday 2026: From $17.95" (50). Meta 108. The Buy button is the lowest checked price, then the Proven picks row, then the FragranceShop fold. The long picks grid is below that.
- /black-friday-fragrance-deals/: same order. Title stays "Buy Black Friday Perfume Deals 2026 Now: From $17.95" (52). Meta 157.
- /best-sellers/: a Proven pick Buy button for the lowest of those three, then the row, then the Jazz Club fold. Title: "Buy Best Sellers Black Friday 2026: From $77.95" (47). Meta 80.
- /men/: the existing lowest-price Buy button stays first. The Proven picks row is under it. Title is unchanged: Buy, Black Friday 2026, from-price, and percent off.
- /gifts/stocking-stuffer-minis/, /gifts/perfume-gifts-for-mother-in-law/, and /fragrance/giorgio-armani-stronger-with-you-intensely-cologne/: the existing Buy button stays first, with the Proven picks row under it. Their Black Friday 2026 titles are unchanged.
- Bottle pages for Le Male Le Parfum, Jazz Club, and 1 Million Lucky: the bottle's own Buy button stays first, then the row. Titles: "Buy Le Male Le Parfum Cologne Black Friday 2026 Deal: $93.95" (60), "Buy Replica Jazz Club Black Friday 2026 Deal: $81.95" (52), "Buy 1 Million Lucky Cologne Black Friday 2026 Deal: $77.95" (58).

**Veterans Day URL**
/gifts/veterans-day-cologne-gifts/ keeps its address. Veterans Day 2026 was November 11, and the banner still says that. The H1 is now "Holiday cologne gifts, 3 oz and up". Title: "Buy Holiday Cologne Black Friday 2026: From $17.95" (50). Meta 134 names Black Friday 2026, the from-price, and the check date. The list is still the 3 oz-and-up men's colognes we checked. It is not a new sale price.

**Sitemap:** lastmod is 2026-11-19, the later of the deals date and today's Eastern Time date. IndexNow runs in daily-refresh after the build, the same step as before. No request was made to a CJ, Awin, Rakuten, or /go URL.

**Checks:** local build on the 2026-11-19T19:28:37Z deals file, then the same build from a clean clone. Affiliate hrefs were checked as strings only.

**Deploy:** this push goes straight to main and triggers daily-refresh (refresh + build + IndexNow + Pages). Live 200s are checked after that run.

## 2026-11-19 (Thu) — 1 Million Lucky joins the bottles that sold

**Refresh status:** origin/main at the start of this pass was 7603b6ce "daily refresh". data/deals.json is stamped 2026-11-19T02:58:54Z (Nov 18, 2026 9:58 PM ET): 85 live deals. This pass did not edit data/deals.json and did not re-fetch prices. The push triggers daily-refresh, which owns the next price check.

**Muse result:** the attached muse_deals.json is the same file already in the repo (sha1 26cbc2509317eb00083be99cb218afc8c4359a31). Nothing merged. No prices were invented.

**Merchant order:** scripts/merchants.py was not changed. Higher commission still wins only when the higher price is within $2 of the cheapest (FragranceShop 5%, then Perfumania 4%, then FragranceNet). The build logged no buy-button move. Olympéa stays at Perfumania $59.95 because that is the only checked price. 1 Million Lucky, 1 Million Royal, and Invictus stay at FragranceShop.

**Conversion (generator, so the daily refresh keeps it)**
Shoppers bought Paco Rabanne 1 Million Lucky 3.4 oz on Nov 18 (the $197.90 two-item FragranceShop order, with 1 Million Lucky in it). Jazz Club was already pinned and is now on the same also-popular row.
- Also-popular, on every proven deal page: Le Male Le Parfum $93.95, La Vie Est Belle 3.4 oz $93.95, Good Girl $91.95, Afternoon Delight $78.95, Bubble Bath $81.95, CK Free, plus 1 Million Lucky $77.95 and Jazz Club $81.95. All FragranceShop. Each of those pages links the others at the prices in deals.json.
- Homepage fold, after Good Girl and next to Le Male Le Parfum: 1 Million Lucky $77.95. The order is La Vie Est Belle 3.4 oz, Good Girl, Le Male Le Parfum, 1 Million Lucky, Afternoon Delight, CK Free.
- /men/ fold: Le Male Le Parfum, then 1 Million Lucky, then the next FragranceShop bottle. The cards under that stay lowest price first. The lead Buy is still the lowest men's price.
- Every Paco Rabanne deal page leads with the checked price and one Buy button above the photo, plus links to the other bottles. 1 Million Lucky $77.95 at FragranceShop, 1 Million Royal $89.95 at FragranceShop, Invictus $63.95 at FragranceShop, Olympéa $59.95 at Perfumania. Titles start with Buy and include the checked price. Lucky's title says Deal. The 4-piece mini set is in the gift catalog, not a deal page, so it stays on the gift-set guides.
- /black-friday-cologne-deals/ leads with Le Male Le Parfum, then 1 Million Lucky. The rest of that grid stays largest discount first. Cyber Monday and the $50 to $100 band on /black-friday/ are unchanged.

**New pages (4, config `gift_guides`, so they survive the rebuild). Prices are the Nov 19 deals.json prices.**
- /gifts/paco-rabanne-christmas-gifts/: Olympéa 1.7 oz $59.95 at Perfumania, Invictus 3.4 oz $63.95 at FragranceShop, 1 Million Lucky 3.4 oz $77.95 at FragranceShop, 1 Million Royal 3.4 oz $89.95 at FragranceShop. Title: "Buy Paco Rabanne Christmas Gifts: From $59.95" (45). Meta 158.
- /gifts/1-million-christmas-cologne-deals/: 1 Million Lucky $77.95 and 1 Million Royal $89.95, both 3.4 oz at FragranceShop. Title: "Buy 1 Million Cologne Deals: From $77.95" (40). Meta 159.
- /gifts/best-selling-cologne-gifts-black-friday/: Stronger With You Intensely 1.7 oz $70.95, 1 Million Lucky $77.95, Afternoon Delight $78.95, Jazz Club $81.95, Le Male Le Parfum $93.95. Title: "Buy Best-Selling Cologne Gifts: From $70.95" (43). Meta 121. The copy says these are bottles shoppers have bought here, not a unit-sales chart.
- /gifts/black-friday-best-selling-perfume-gifts/: Afternoon Delight $78.95, Bubble Bath $81.95, Jazz Club $81.95, Good Girl $91.95, La Vie Est Belle 3.4 oz $93.95. Title: "Buy Black Friday Perfume Gifts: From $78.95" (43). Meta 120. Women's perfume and the unisex Replica bottles. Le Male stays on the cologne list.

Each new page has ItemList (Product with AggregateOffer), FAQPage, and BreadcrumbList JSON-LD, a canonical on https://scentdealsdaily.com/gifts/<slug>/, a 1000×1500 pin, and a lead price plus Buy button before the cards. The homepage, /gifts/, /men/ or /women/ or /unisex/, /black-friday/, and the matching brand pages and deal pages link them. Sitemap is 348 URLs. llms.txt and feed.xml include the four URLs.

**Titles/meta**
The four new titles are 45, 40, 43, and 43. Their metas are 158, 159, 121, and 120. The Paco Rabanne deal-page titles are 44–52 and the metas are 103–137. Jazz Club is "Buy Replica Jazz Club 3.4 oz Deal: $81.95" (41) / meta 131. All titles are ≤60. All metas are 70–160. No duplicate titles or descriptions.

**Checks:** local build on the 2026-11-19T02:58:54Z deals file. Sitemap 348 URLs. 0 broken internal links. JSON-LD parsed (1,135 blocks). 0 github.io links. Every canonical is on https://scentdealsdaily.com. CNAME is scentdealsdaily.com. Both Google site-verification meta tags stay on every page. data/deals.json was not edited. Affiliate hrefs were checked as strings only. No request was made to a CJ, Awin, Rakuten, or /go tracking URL.

**Deploy:** this push goes straight to main and triggers daily-refresh (refresh + build + IndexNow + Pages). Live 200s are checked after that run.

## 2026-11-17 (Tue) — Black Friday titles on the pages that already get impressions

**Refresh status:** origin/main at the start of this pass was a7b4e38 "daily refresh". data/deals.json is stamped 2026-11-16T21:01:22Z (Nov 16, 2026 5:01 PM ET): 86 live deals. This pass did not edit data/deals.json and did not re-fetch prices. The push triggers daily-refresh, which owns the next price check.

**Merchant order:** scripts/merchants.py was not changed. Higher commission still wins only when the higher price is within $2 of the cheapest (FragranceShop 5%, then Perfumania 4%, then FragranceNet). A wider gap keeps the lower price. The build logged no buy-button move. The disclosure now says $2, matching that rule. Stronger With You Intensely stays at FragranceShop $70.95; Perfumania is $86.95, so the cheaper store stays first.

**Conversion (generator, so the daily refresh keeps it)**
- /men/: title leads with Buy, Black Friday 2026, the lowest checked price, and the max percent off. The lead Buy is Calvin Klein Free 3.4 oz at $17.95 at FragranceShop. The cards under it are lowest price first. Prices checked Nov 16, 2026. Links to /black-friday-fragrance-deals/ and /best-sellers/ sit in that line, above the Buy button.
- /gifts/stocking-stuffer-minis/: same links, then Britney Spears Fantasy 1.0 oz at $14.95 at Perfumania, then the rest lowest price first.
- /gifts/perfume-gifts-for-mother-in-law/: same links, then Burberry London 1.0 oz at $21.95 at FragranceShop. The percent off is in the meta because the title already holds Buy, Black Friday 2026, and the from-price.
- /fragrance/giorgio-armani-stronger-with-you-intensely-cologne/: lead Buy is $70.95 at FragranceShop, 25% off the $94.00 compare-at, with the bottle's checked time. Perfumania $86.95 is the next row. Same two links sit above the button. The slug is unchanged.
- /gifts/veterans-day-cologne-gifts/: slug unchanged. A banner above the Buy button says Veterans Day has passed and links Black Friday cologne deals, Christmas cologne gifts for him, Christmas cologne under $50, Christmas cologne under $100, Black Friday fragrance deals, and best sellers. The intro now shops the same 3 oz-and-up list for November 27 and Christmas. The lead is still Calvin Klein Free 3.4 oz at $17.95 at FragranceShop.

**Checks:** local build on the 2026-11-16T21:01:22Z deals file. 0 broken internal links. JSON-LD parsed. Sitemap URLs are unique and include the five pages plus /black-friday-fragrance-deals/ and /best-sellers/. No request was made to a CJ, Rakuten, or other tracking URL.

**Deploy:** this push goes straight to main and triggers daily-refresh (refresh + build + IndexNow + Pages).

## 2026-11-13 (Fri) — women's sellers in the fold, four holiday lists

**Refresh status:** origin/main at the start of this pass was 270cafe0 "daily refresh". data/deals.json is stamped 2026-11-12T18:54:27Z (Nov 12, 2026 2:54 PM ET): 89 live deals. This pass did not edit data/deals.json and did not re-fetch prices. The push triggers daily-refresh, which owns the next price check.

**Muse result:** the attached muse_deals.json is the same 56-row file already in the repo (sha1 26cbc2509317eb00083be99cb218afc8c4359a31). Nothing merged. Still skipped: every eBay row, Walmart/PerfumesAmerica, Nordstrom Rack, Amazon, marketplace sellers, and the Sephora reference row. Ulta stays compare-only. No prices were invented.

**Merchant order:** scripts/merchants.py was not changed. The build logged no buy-button move. When two approved stores are within $2, the higher-commission store stays the button (FragranceShop 5%, then Perfumania 4%, then FragranceNet).

**Conversion (generator, so the daily refresh keeps it)**
Shoppers have bought Lancôme La Vie Est Belle 3.4 oz ($93.95 at FragranceShop), Carolina Herrera Good Girl 2.7 oz ($91.95 at FragranceShop), and Maison Margiela Replica Bubble Bath 3.4 oz ($81.95 at FragranceShop). Those three now sit on the also-popular row with Le Male Le Parfum, Afternoon Delight, and CK Free. Each of those six deal pages links the other five at the prices in deals.json.
- Homepage fold, in order: La Vie Est Belle 3.4 oz $93.95, Good Girl $91.95, Le Male Le Parfum $93.95, Afternoon Delight $78.95, CK Free $17.95. All FragranceShop. The price and the Buy button are above the product grid.
- /women/ fold: La Vie Est Belle 3.4 oz and Good Girl, then the steepest remaining women's FragranceShop bottle.
- Every Lancôme deal page and every Carolina Herrera deal page now leads with the checked price and one Buy button above the photo, plus links to the other bottles in that house. That is La Vie Est Belle 3.4 oz and 1.0 oz, Idôle, Poeme, Good Girl, Very Good Girl, Good Girl Blush, and Bad Boy. Titles start with Buy and include the checked price.
- Bubble Bath already had the Replica price-and-Buy fold. It is now on the also-popular row and named on /gifts/replica-christmas-gifts/ as a bottle shoppers have bought, with a link to its deal page.
- /black-friday-cologne-deals/ (the grid whose shopper id sold Le Male) leads with Le Male Le Parfum. /black-friday-perfume-deals/ leads with La Vie Est Belle 3.4 oz, then Good Girl. /cyber-monday-fragrance-deals/ and the $50 to $100 band on /black-friday/ lead with Le Male Le Parfum, La Vie Est Belle 3.4 oz, Good Girl, Afternoon Delight, and Bubble Bath. The /black-friday/ fold is those first three. The rest of each grid stays largest discount first.

**New pages (4, config `gift_guides`, so they survive the rebuild). Prices are the Nov 12 deals.json prices.**
- /gifts/la-vie-est-belle-christmas-gifts/: La Vie Est Belle 1.0 oz $70.95 at FragranceShop, Poeme 3.4 oz $83.95 at Perfumania, La Vie Est Belle 3.4 oz $93.95 at FragranceShop, Idôle 3.4 oz $104.95 at FragranceShop. Title: "Buy La Vie Est Belle Christmas Gifts: From $70.95" (49). Meta 154.
- /gifts/good-girl-perfume-gift-deals/: Very Good Girl 1.7 oz $80.95, Good Girl 2.7 oz $91.95, Good Girl Blush 2.7 oz $100.95, all at FragranceShop. Title: "Buy Good Girl Perfume Gift Deals: From $80.95" (45). Meta 157.
- /gifts/best-selling-womens-perfume-gifts-under-100/: Very Good Girl $80.95, Black Opium 1.6 oz $84.95, Good Girl $91.95, La Vie Est Belle 3.4 oz $93.95, Donna Born in Roma 1.7 oz $94.95. Title: "Buy Best-Selling Perfume Under $100: From $80.95" (48). Meta 123.
- /gifts/famous-fragrance-gifts-under-100/: Afternoon Delight $78.95, Bubble Bath $81.95, Good Girl $91.95, Le Male Le Parfum $93.95, La Vie Est Belle 3.4 oz $93.95. Title: "Buy Famous Fragrance Gifts Under $100: From $78.95" (50). Meta 111.

Each new page has ItemList (Product with AggregateOffer) and FAQPage JSON-LD, a BreadcrumbList, a canonical on https://scentdealsdaily.com/gifts/<slug>/, a 1000×1500 pin, and a lead price plus Buy button before the cards. The homepage, /gifts/, /women/ or /men/ or /unisex/, /black-friday/, and the matching brand pages link them. Sitemap (322 URLs, was 318), llms.txt, and feed.xml include the four URLs.

**Titles/meta**
The four new titles are 49, 45, 48, and 50. Their metas are 154, 157, 123, and 111. The new seller-page titles are 42–53 and the metas are 96–119. All titles are ≤60. All metas are 70–160. No duplicate titles or descriptions.

**Checks:** local build on the 2026-11-12T18:54:27Z deals file. Sitemap 322 URLs (was 318). 0 broken internal links. JSON-LD parsed (325 pages, 322 breadcrumbs, 251 item lists, 2,153 product offers, 313 FAQ pages). 0 github.io links. Every canonical is on https://scentdealsdaily.com. CNAME is scentdealsdaily.com. Both Google site-verification meta tags stay on every page. data/deals.json was not edited. No request was made to a CJ, Awin, Rakuten, or /go tracking URL.

**Deploy:** this push goes straight to main and triggers daily-refresh (refresh + build + IndexNow + Pages). Live 200s are checked after that run.

## 2026-10-16 (Fri) — daily optimization pass (Grok Bot)

**Refresh status:** today's scheduled `daily-refresh` run (run 38923372351, started 11:22 AM ET, ~4h after the 7:17 AM cron because GitHub delayed it) finished "success" and deployed, but it was degraded: Perfumania answered **HTTP 429 Too Many Requests** halfway through, so 13 compare-deals and 13/15 dupe prices were silently dropped (site went from ~37 to 28 deals, 2/15 dupes priced). IndexNow step also failed (403).

**Fixes**
- `scripts/refresh.py`: retries 429/5xx with Retry-After / exponential backoff, 1.2 s pause between products (`REFRESH_PAUSE`), and a degraded-run guard (if >20% of fetches still fail, keep the last verified deals.json if it's <48h old instead of publishing a half-empty site). Gender detection now also reads the product handle (CK One is tagged GENDER_Women but is unisex).
- `scripts/indexnow.py`: pings api.indexnow.org and Yandex separately, prints each response, never fails the build. Bing/api.indexnow.org return `403 UserForbiddedToAccessSite` for aministan.github.io (they want ownership of the bare github.io host, which a project page can't prove). Yandex accepts (202).
- Local refresh with the fix: 42 live deals, 12/15 dupes priced, 0/120 fetch failures.

**Deals added (5, all live-verified Oct 16 at Perfumania; 15%+ off)**
- Giorgio Armani Stronger With You Intensely 1.7 oz: $86.95 vs Ulta $105.00 (Muse.ai find; Ulta price re-verified live) = 17% below Ulta.
- Elizabeth Arden Green Tea Scent 3.4 oz: $31.95 vs $51.00 listed (-37%); Muse.ai's Ulta comp $52.00 for 3.3 oz re-verified live.
- Juicy Couture Peace Love & Juicy Couture 3.4 oz: $28.95 vs $96.00 (-70%).
- Calvin Klein CK One 1.7 oz: $24.95 vs $59.00 (-58%), unisex.
- Hugo Boss Boss In Motion 3.0 oz: $44.95 vs $76.00 (-41%).
- 13 previously tracked compare-deals that the 429s dropped are back (Versace Eros, Eros Flame, Bright Crystal Absolu, Dylan Blue Pour Femme; Valentino Born in Roma x3; JPG Le Beau; Lancôme La Vie Est Belle; etc.).

**Dropped / skipped**
- Dropped by refresh (no longer 15%+ off, or unavailable): Hermès H24, Ariana Grande Sweet Like Candy, Montblanc Legend Spirit, Ralph Lauren Romance, Gucci Bloom (<15% below Ulta), Lancôme Idôle (<15% below Ulta).
- Muse.ai items skipped: all eBay listings (marketplace sellers), Walmart/PerfumesAmerica (counterfeit-review flag), Nordstrom Rack items (no Perfumania match, or Rack is cheaper than Perfumania so a Perfumania "deal" would mislead: CK Obsession women 3.4 Rack $49.97 vs Perfumania $79.95; D&G The One 2.5 Rack $99.97 vs $136.95; Polo Red 4.2 Rack $84.97 vs $96.95), Ari 1.0 oz (Perfumania doesn't stock that size), Viva La Juicy original, Sol de Janeiro Cheirosa 62 EDP, gift and mini sets (not on Perfumania).

**New pages (data-driven in build.py + config `hubs`, so they survive the daily rebuild)**
- https://aministan.github.io/scentdealsdaily/best/cologne-deals-under-50/
- https://aministan.github.io/scentdealsdaily/best/perfume-deals-under-50/
- https://aministan.github.io/scentdealsdaily/dupes/creed-dupes/
- https://aministan.github.io/scentdealsdaily/dupes/baccarat-rouge-540-dupes/
- https://aministan.github.io/scentdealsdaily/dupes/kilian-angels-share-dupes/
Each has ItemList (Product/Offer) and FAQPage JSON-LD, a price-per-ounce table, quick picks computed from deals.json, and links in from the homepage, men/women/unisex, dupes index, dupe pages and fragrance pages (9–13 inbound links each).

**Titles/meta improved**
- Fragrance pages: no more doubled brand ("Azzaro Azzaro Cologne" -> "Azzaro Cologne", same for Coach, Versace Pour Homme, Bvlgari Man). URLs unchanged. The FAQ "save per ounce" now gives a real per-ounce price.
- Men/Women/Unisex: title shows max % off; description shows count, lowest price and brands.
- Brand pages: "{Brand} Perfume & Cologne Deals: Up to N% Off Today", with count, lowest price and products in the description.
- Brands index and disclosure: real descriptions instead of a single generic line.
- Dupe pages: description now carries the scent profile and today's verified price.

**Checks:** 89 pages, all JSON-LD parses, 0 broken internal links out of 1,546, no duplicate titles, sitemap.xml and llms.txt regenerated (llms.txt has a new "Buying guides & dupe comparisons" section).

**Open issues**
- Bing IndexNow refuses github.io project sites. A custom domain (e.g. scentdealsdaily.com) would fix it; verifying the site in Bing Webmaster Tools (it can import from Google Search Console) may also help. Yandex accepts the pings already.
- No affiliate click or sale data source is connected to the box (CJ isn't checked by design). The hits.sh visitor badge is the only traffic signal.
- 3 dupes have no Perfumania listing (Club de Nuit Iconic, Club de Nuit Woman, Al Nashama Caprice), so they stay unpriced.
- There are two Lancôme brand pages (/brands/lanc-me/ and /brands/lancome/) because Perfumania uses both vendor spellings.

**Deploy (added after push, not yet committed):** commit 747efb6 was pushed to main at 11:43 AM ET. The push-triggered daily-refresh run 38926299149 passed both build and deploy by 11:46 AM ET. CI refresh with the 429 fix: 42 live deals, 12/15 dupes priced. It hit 4 rate-limit retries, and all of them recovered. The bot then committed 4169616 "daily refresh". All 5 new pages and 5 new deal pages return 200 live. IndexNow: a manual ping of 16 new/changed URLs got Yandex 200 and api.indexnow.org/Bing 403. Inside CI the Yandex ping returned 422 "Invalid key location", while the same key worked from the box. That needs a look.
Box note: /workspace/scentdeals was a stale local repo with no git remote and different history from GitHub (it lacked the CJ link wrapping and Google verification commits). It's been moved to /workspace/scentdeals.stale-local-20261016 and replaced with a fresh clone of GitHub main.

## 2026-10-17 (Sat) — daily optimization pass (Grok Bot)

**Refresh status:** site live (200). Today's daily-refresh committed a76acd6 at 10:18 AM ET (data stamped 10:12 AM ET): 42 live deals, 12/15 dupes priced, 26 deals now pointing at FragranceShop where it's cheaper.

**Bug fixed (15% floor):** when FragranceShop won the price, `fragranceshop._apply` recomputed % off against FragranceShop's own compare-at only, so Lancôme La Vie Est Belle 1.0 oz went live at **13% off** (below our 15% rule). Now: if the store's own compare-at gives <15%, it falls back to the highest authorized third-party price for the same bottle (Ulta via Muse.ai, labeled), and `refresh.py` drops anything still under 15% (both after the store merge and right before writing deals.json). La Vie Est Belle becomes $70.95 vs Ulta $95 (-25%), labeled "below the Ulta price".

**Muse.ai deals:** muse_deals.json unchanged since Oct 15 (56 rows). All usable Ulta comps are already wired as compare-deals; the rest stay skipped for the same reasons as yesterday (eBay/marketplace sellers, Walmart PerfumesAmerica flag, sets/minis not stocked, Nordstrom Rack cheaper than our affiliate stores). No new deals merged, no prices invented.

**New pages (5, data-driven so they survive the rebuild)**
- /best/fragrance-deals-under-30/ (13 picks today)
- /best/luxury-fragrance-deals/ ($120+ list price, 10 picks)
- /vs/versace-eros-vs-eros-flame/
- /vs/valentino-uomo-born-in-roma-vs-intense/
- /vs/ck-one-vs-ck-everyone/
Roundups reuse the ItemList(Product/Offer)+FAQPage template (now parameterized by scope). Vs pages (config `vs`) have two Product/Offer blocks + FAQPage, side-by-side price/size/per-oz/concentration/key-notes table, computed "which to buy" bullets, and only render while both bottles are live deals. Linked from homepage, gender pages, both fragrance pages and each other.

**Titles/meta/UX**
- Fragrance pages: size tidied in title/H1/meta ("3.4 oz." / "3.3  oz." -> "3.4 oz"); meta names the comparison store when the "was" price is another retailer's; body says "N% below the Ulta price" instead of "off the listed price" for those.
- One Lancôme brand page (/brands/lancome/) instead of two; /brands/lanc-me/ is gone. Fragrance/dupe URLs unchanged.
- Core Web Vitals: first two homepage card images load eagerly with fetchpriority=high (LCP); the rest stay lazy, all decode async.

**Checks (local build on today's data):** 93 pages, all JSON-LD parses, 0 broken internal links of 1,734, no duplicate titles; sitemap.xml and llms.txt include the new pages.

**Deploy:** the box has no GitHub push login, so the patch was handed to a Cursor cloud agent to commit to main; the push triggers daily-refresh (refresh + build + IndexNow + Pages deploy). Verify next run.

**Open:** FragranceShop's store API returns 403/401 to the box (works in CI). Bing IndexNow still refuses github.io project pages (custom domain would fix). No affiliate click/sale data on the box.

## 2026-10-18 (Sun) — daily optimization pass (Grok Bot)

**Refresh status:** site live (200). Today's scheduled daily-refresh (run 39136544946, started 10:33 AM ET, about 3h after the 7:17 AM cron because GitHub delayed it) passed build and deploy and committed afe9e6e "daily refresh" at 10:44 AM ET. Data is stamped 10:33 AM ET: 42 live deals (26 at FragranceShop, 16 at Perfumania), 12/15 dupes priced, 0/120 fetch failures, same 6 drops as yesterday. Yesterday's 5 pages (/best/fragrance-deals-under-30/, /best/luxury-fragrance-deals/, 3 /vs/ pages) all return 200 live. Yesterday's patch (a43847a) and the Impact verification tag (4cb48e5) are on main.

**Muse.ai deals:** muse_deals.json hasn't changed since Oct 15 (56 rows, last commit b4d3e5b). Nothing new to merge, and no prices were invented. Rows stay skipped for the same reasons: eBay/marketplace sellers, the Walmart PerfumesAmerica flag, sets/minis our stores don't stock, and Nordstrom Rack prices that beat our affiliate stores. The Ulta comps are already wired.

**New pages (5, data-driven via config `vs` + new config `roundups`, so they survive the rebuild)**
- /best/fresh-citrus-cologne-deals/: 11 men's/unisex citrus, aquatic and green picks from $22.95 (Acqua di Gio, Versace Pour Homme, Burberry Weekend, Bvlgari Man Wood Neroli, CK One, CK Everyone, Chrome Legend, Mefisto, Born in Roma EDT, Coach, Defy).
- /best/vanilla-sweet-fragrance-deals/: 11 vanilla/tonka/toffee/praline picks from $45.95 (La Vie Est Belle, Eilish, Donna Born in Roma, Olympea, Poême, Stronger With You Intensely, Born in Roma Intense, The Most Wanted Parfum, Le Beau, Eros, Eros Flame).
- /vs/ck-eternity-vs-eternity-air/ ($29.95 vs $20.95, both 3.4 oz EDP)
- /vs/acqua-di-gio-vs-versace-pour-homme/ ($66.95 for 3.4 oz vs $45.95 for 1.0 oz)
- /vs/stronger-with-you-intensely-vs-born-in-roma-intense/ ($70.95 for 1.7 oz vs $118.95 for 3.4 oz)
Scent-family roundups are ID lists in config with a key-notes line per bottle. Notes come from Perfumania's product descriptions; Versace Pour Homme's were cross-checked on Fragrantica because Perfumania's copy doesn't list them. Bottles that stop being live deals drop off automatically, and a roundup only renders with 3+ live picks. Each page has ItemList(Product/Offer) or 2× Product/Offer + FAQPage JSON-LD and 11–23 inbound internal links: homepage/gender chips, every member fragrance page (now links to *all* roundups that include it, not just the first), and the vs pages link to the roundups their bottles are in.

**Titles/meta**
- 88 of 93 titles were over 60 characters (Google truncates around there). A `fit()` helper now tries shorter templates until one fits, keeping the price and % hooks. Fragrance pages drop the "– Cheapest Price Oct 2026" tail ("Calvin Klein Free Cologne 3.4 oz Sale: $17.95 (74% Off)"). Brand, gender, hub and roundup pages drop "| ScentDealsDaily" when it doesn't fit. Roundups now read "… : N Picks From $X". Homepage is "Fragrance Deals Today: Up to 76% Off | ScentDealsDaily" with a lowest-price meta. Result: 96 of 98 under 60; the 2 left are long dupe names.
- 11 descriptions were over 160 characters (vs pages, roundups, hubs, 2 dupes). Shorter fallbacks plus a word-boundary `clip()` bring all 98 into the 70–160 range.
- **Canonical host bug:** CI passes SITE_URL=https://Aministan.github.io (capital A from repository_owner), so every canonical, og:url, sitemap `<loc>` and llms.txt URL was mixed-case. build.py now lowercases the host. indexnow.py lowercases URLs too, which is the likely cause of CI's Yandex 422 "Invalid key location" (the same key works from the box with the lowercase host).

**Core Web Vitals:** the 2.3 KB stylesheet is now inlined in `<head>`, which removes the only render-blocking request. Added a preconnect to cdn.shopify.com (all product images). The fragrance-page hero image gets fetchpriority=high + decoding=async. Card images stay lazy and no new assets were added.

**Checks (local build on today's data, CI env):** 98 pages, all JSON-LD parses, 0 broken internal links of 1,884, no duplicate titles or descriptions. sitemap.xml and llms.txt include all 5 new pages. Every Offer price on the new pages matches deals.json. Other $ figures on the site are derived: per-ounce prices and savings.

**Deploy:** the box has no GitHub push login, so the patch was handed to a Cursor cloud agent to commit to main. The push triggers daily-refresh (refresh + build + IndexNow + Pages deploy). Verify next run, including whether CI's Yandex ping now returns 200/202.

**Open:** Bing IndexNow still refuses github.io project pages (a custom domain would fix it). No affiliate click/sale data on the box. Impact (Ulta) is waiting on support ticket 898438. 3 dupes are still unpriced, and FragranceShop misses several dupes ("no size or concentration"). Vs and roundup pages disappear if a bottle stops being a deal (by design), which can briefly leave 404s in search results.

## Oct 18, 2026: moved to custom domain scentdealsdaily.com

**Change:** the site now builds for https://scentdealsdaily.com at the root path. build.py defaults to SITE_URL=https://scentdealsdaily.com and PATH_PREFIX="", and it writes site/CNAME (scentdealsdaily.com) on every rebuild. daily.yml passes those values explicitly. Canonicals, og:url, sitemap.xml, robots.txt, llms.txt, JSON-LD and internal links all use the new host with no /scentdealsdaily prefix. Affiliate links and the verification meta tags are unchanged. Local build: 98 sitemap URLs, the same set as before with only the host changed.

**DNS:** Cloudflare, DNS-only. A @ points to 185.199.108-111.153 and CNAME www points to aministan.github.io. GitHub Pages custom domain: scentdealsdaily.com, with Enforce HTTPS on once the cert is issued.

**Next:** resubmit https://scentdealsdaily.com/sitemap.xml in Google Search Console (new property) and Bing Webmaster. IndexNow to Bing should now work on the custom domain.

## 2026-10-19 (Mon) — daily optimization pass (Grok Bot)

**Refresh status:** site live on the custom domain. https://scentdealsdaily.com/ and every deep page checked return 200 (the 2 roundups and 3 vs pages from Oct 18, /best/fragrance-deals-under-30/, /subscribed/, sitemap.xml, llms.txt, feed.xml). The old aministan.github.io/scentdealsdaily/ address 301s to the new domain. Today's refresh came from the push-triggered daily-refresh run 39275271367 (commit c69bcfa, started 11:08 AM ET, build and deploy passed by 11:16 AM ET). The bot committed d0b8937 "daily refresh". Data is stamped 11:08 AM ET: 42 live deals (26 at FragranceShop), 12/15 dupes priced, 0/121 fetch failures, the same 6 drops. As of 11:53 AM ET today's 7:17 AM scheduled cron hadn't started yet (GitHub delays it; yesterday's started at 10:33 AM).

**IndexNow fixed by the domain move:** in CI, api.indexnow.org (Bing) answered **200** for all 98 URLs, and so did Yandex (**200**). That's the first Bing success. Both the github.io 403 and the Yandex 422 are gone.

**Muse.ai deals:** muse_deals.json is unchanged since Oct 15 (56 rows, last commit b4d3e5b). Nothing new to merge. No prices were invented and Amazon was skipped.

**New pages (5, data-driven through config `roundups` and `vs`, so they survive the rebuild)**
- /best/floral-perfume-deals/: 13 women's floral picks from $20.95 (Eternity, Eternity Air, CK Beauty, Boss Woman, Burberry London, Dylan Blue Pour Femme, Bright Crystal Absolu, Clinique Happy, Peace Love & Juicy Couture, Tom Ford Café Rose, Poême, Donna Born in Roma, La Vie Est Belle).
- /best/long-lasting-cologne-deals/: 7 men's eau de parfum and parfum picks from $45.95 (Bvlgari Man Wood Neroli, The Most Wanted Parfum, Eros Flame, Mefisto, Stronger With You Intensely, Born in Roma Intense, Azzaro Wanted EDP).
- /vs/billie-eilish-eilish-vs-eilish-no-2/ ($68.95 vs $34.95, both 3.4 oz EDP)
- /vs/la-vie-est-belle-vs-donna-born-in-roma/ ($70.95 for 1.0 oz vs $94.95 for 1.7 oz)
- /vs/eros-flame-vs-the-most-wanted-parfum/ ($45.95 vs $53.95, both 1.7 oz, EDP vs Parfum)
Key notes come from Perfumania's product descriptions (fetched today). Two bottles were left out because their listing data conflicts: Burberry Touch's copy doesn't match its usual notes, and Bottled No. 6 is typed EDP but described as EDT. Each new page has ItemList(Product/AggregateOffer) or 2× Product + FAQPage JSON-LD and 15–27 inbound internal links.

**Titles/meta**
- Display names use the canonical brand and drop a doubled sub-brand: "Hugo Boss Boss Bottled Unlimited" -> "Hugo Boss Bottled Unlimited", "Lancome Poeme" -> "Lancôme Poeme", brand-page lists "Lancome Poeme Perfume" -> "Poeme Perfume". URLs are unchanged.
- Fragrance titles drop a trailing "Spray" ("Calvin Klein Defy Spray 3.4 oz Sale" -> "Calvin Klein Defy 3.4 oz Sale").
- The 2 dupe titles over 60 characters now fit, using the name without the house prefix ("MFK Baccarat Rouge 540 Extrait Dupe: Club de Nuit Untold"). **All 103 titles are now ≤60.**
- `clip()` no longer leaves "..": it was producing "which to buy.." on long vs metas. Vs pages also get a shorter meta fallback.
- Vs "which is stronger" FAQ: correct article ("a Parfum", not "an Parfum") and real concentration ranking (EDT < EDP < Parfum), so an EDP vs Parfum pair is described correctly.
- Sponsor page: real title and meta ("Advertise on ScentDealsDaily: Featured Fragrance Deals"). The newsletter slot says "Friday deals email" instead of "daily email".

**Checks (local build on today's data, CI env):** 104 HTML pages (103 indexable + noindex /subscribed/), all 184 JSON-LD blocks parse, 0 broken internal links of 2,144, 0 github.io links, no duplicate titles or descriptions, all metas 70–160 characters, every canonical and og:url on https://scentdealsdaily.com. Every Offer price on the 5 new pages matches that bottle's deals.json price and comps, and every Offer sitewide is a deals.json price. CNAME, both Google verification tags, the Pinterest and Impact tags, the Cloudflare beacon, CJ sids (best-/cmp- on the new pages), the Brevo form, /subscribed/ and feed.xml are all intact. weekly-email.yml and send_weekly_email.py weren't touched.

**Search Console (Gmail, 4:07 AM ET today, before c69bcfa deployed):** non-critical Merchant listings warnings (validFrom, description, shippingDetails, hasMerchantReturnPolicy) and Product snippets warnings (aggregateRating, review). c69bcfa added validFrom and description. Shipping, returns and ratings stay off on purpose: we aren't the seller and have no review data. Revalidate in GSC after Google recrawls.

**Deploy:** the box still has no GitHub push login, so the patch was handed to a Cursor cloud agent to commit directly to main. The push triggers daily-refresh (refresh + build + IndexNow + Pages).

**Open:** no affiliate click or sale data is on the box. Awin approved ScentDealsDaily today (publisher 3128392); the next step is applying to fragrance advertisers. Impact (Ulta) ticket 898438 is still open. 3 dupes are still unpriced.

## 2026-10-20 (Tue) — daily optimization pass

**Refresh status:** site live on the custom domain. https://scentdealsdaily.com/ returns 200, and the old aministan.github.io/scentdealsdaily address 301s there. Today's push-triggered daily-refresh run 39428368704 (the Elizabeth Arden Green Tea media commit, started 13:12Z) passed build and deploy by 13:18Z. The bot committed cff2892 "daily refresh". Data is stamped 2026-10-20T13:12Z: 42 live deals (26 at FragranceShop, 16 at Perfumania), 12/15 dupes priced, 6 dropped.

**Muse.ai deals:** muse_deals.json is unchanged since Oct 15 (last commit b4d3e5b). Nothing new to merge. No prices were invented and Amazon was skipped.

**New pages (5, data-driven through config `roundups` and `vs`, so they survive the rebuild)**
- /best/woody-amber-cologne-deals/: 6 men's woody and amber picks from $17.95 (CK Free $17.95, Boss In Motion $44.95, Bvlgari Man Wood Neroli $46.95, The Most Wanted Parfum $53.95, Coach for Men $68.95, Casamorati Mefisto $189.95).
- /best/fresh-perfume-deals-under-50/: 4 women's citrus, tea and ozonic picks, all under $50 (Eternity Air $20.95, Boss Woman $25.95, Green Tea $31.95, Clinique Happy $49.95).
- /vs/dylan-blue-vs-bright-crystal-absolu/ ($64.95 for 3.4 oz vs $69.95 for 3.0 oz, both EDP)
- /vs/green-tea-vs-eternity-air/ ($31.95 vs $20.95, both 3.4 oz EDP)
- /vs/boss-unlimited-vs-boss-in-motion/ ($31.95 for 3.3 oz vs $44.95 for 3.0 oz, both EDT)
Boss Bottled Unlimited was also added to the existing fresh-citrus cologne roundup (now 12 picks from $22.95). Its published notes lead with mint and grapefruit. Key notes come from today's Perfumania product descriptions, checked against the brand or the published pyramid where the retailer copy is long. Four bottles were left out because the listing conflicts or names no notes: Azzaro Cologne's copy describes mate leaf and agarwood, not the lavender-anise-oakmoss Pour Homme pyramid; Wanted by Night's copy lists the original Wanted EDT notes (lemon, ginger, mint, apple, cardamom, tonka, amberwood), not Wanted by Night; Bottled No. 6 is still typed EDP and described as EDT; Burberry Hero's copy never names a note. Each new page has ItemList(Product/AggregateOffer) or 2× Product + FAQPage JSON-LD and 17–21 inbound internal links.

**Titles/meta**
- Gift guides now lead with the lowest checked price ("Holiday fragrance gifts: From $17.95 | ScentDealsDaily", and the same for him, her, and under $50). Metas name that bottle and the max % off. Gift sets stay empty: no boxed set is in today's deals, and the meta says so.
- Four vs titles that had lost their price to fit 60 characters now keep a price: "Eros Flame vs Most Wanted Parfum: Which to Buy? From $45.95", "La Vie Est Belle vs Donna Born in Roma Compared: From $70.95", "Stronger With You vs Roma Intense: Which to Buy? From $70.95", "Born in Roma Uomo vs Intense: Which to Buy? From $91.95". Full bottle names stay in the table and the intro.
- Priced dupe titles that had dropped the price to fit 60 characters now keep it ("Creed Millésime Impérial Dupe: Club de Nuit Milestone $27.95", "Silver Mountain Water Dupe: Club de Nuit Sillage $34.95", "Kilian Angels' Share Dupe: Khamrah Qahwa $25.95", "MFK Baccarat Rouge 540 Dupe: Amber Oud Rouge $38.95"). Unpriced dupes stay without a price. **All titles are ≤60.**
- The feed used to keep only the first 10 comparison pages, so a new vs page never made the file. It now includes every roundup and vs page, then the dupe hubs, then the 8 steepest deals (33 items today).

**Checks (local build on today's data, CI env):** 114 HTML pages (113 indexable + noindex /subscribed/), all 201 JSON-LD blocks parse, 0 broken internal links of 2,622, 0 github.io links, no duplicate titles or descriptions, all titles ≤60, all metas 70–160 characters, every canonical and og:url on https://scentdealsdaily.com. Every Offer price on the 5 new pages matches that bottle's deals.json price and comps, and every Offer sitewide is a deals.json price. sitemap.xml, llms.txt and feed.xml include the 5 new pages. CNAME, both Google verification tags, the Pinterest and Impact tags, the Cloudflare beacon, CJ sids (best-/cmp- on the new pages), the Brevo form, /subscribed/ and feed.xml are all intact. weekly-email.yml and send_weekly_email.py weren't touched. IndexNow is still the daily.yml step that runs on every push to main.

**Deploy:** committed directly to main. The push triggers daily-refresh (refresh + build + IndexNow + Pages).

**Open:** no affiliate click or sale data is in the repo. 3 dupes are still unpriced (Club de Nuit Iconic, Club de Nuit Woman, Al Nashama Caprice). No boxed gift set is in today's deals. Vs and roundup pages disappear if a bottle stops being a deal, which can briefly leave a 404 in search.

## 2026-10-21 (Wed) — daily optimization pass

**Refresh status:** site live on the custom domain. https://scentdealsdaily.com/ returns 200, and the old aministan.github.io/scentdealsdaily address 301s there. As of 11:45 AM ET, today's 7:17 AM scheduled daily-refresh run hadn't started yet (GitHub delays it; yesterday's started at 11:38 AM ET). The latest run is yesterday's push-triggered run 39450720860 (563f08d), which passed by 11:48 AM ET on Oct 20; the live data was stamped 2026-10-20T15:41Z. This pass's push triggers today's refresh. Local refresh on the box (stamped 2026-10-21T15:34Z, 11:34 AM ET): 44 live deals, 12/15 dupes priced, 0/120 fetch failures, 4 dropped (Sweet Like Candy and Ralph Lauren Romance are gone; Gucci Bloom and Lancôme Idôle are less than 15% below Ulta). Two new deals: Montblanc Legend Spirit 1.7 oz EDT $61.95 at Perfumania (30% below Ulta's $89.00) and Hermès H24 1.7 oz EDT $64.95 at Perfumania (41% off $110.00).

**Muse.ai deals:** muse_deals.json is unchanged since Oct 15 (56 rows, last commit b4d3e5b). Nothing new to merge. No prices were invented and Amazon was skipped.

**New pages (5, data-driven through config `roundups` and `vs`, so they survive the rebuild)**
- /best/cologne-deals-under-30/: 5 men's and unisex picks from $17.95 (CK Free $17.95, Azzaro Chrome Legend $22.95, Burberry Weekend $23.95, CK One $24.95, CK Everyone $29.95).
- /best/perfume-deals-under-30/: 6 women's picks from $20.95 (Peace Love & Juicy Couture $20.95, Eternity Air $20.95, Burberry London $21.95, CK Beauty $23.95, Boss Woman $25.95, Eternity $29.95).
- /vs/legend-spirit-vs-acqua-di-gio/ ($61.95 for 1.7 oz vs $66.95 for 3.4 oz, both EDT)
- /vs/ck-defy-vs-ck-free/ ($39.99 vs $17.95, both 3.4 oz EDT)
- /vs/le-beau-vs-versace-eros/ ($75.95 for 4.2 oz vs $51.95 for 1.7 oz, both EDT)
Montblanc Legend Spirit also joined the fresh-citrus cologne roundup (now 13 picks from $22.95). Key notes come from today's Perfumania product descriptions, except Legend Spirit: Perfumania's copy names no notes, so its pyramid comes from Montblanc's own product page (pink peppercorn, grapefruit, bergamot; lavender, cardamom, aquatic accord; white woods, oak moss, white musks). Bottles left out: Azzaro Pour Homme (under $30, but its copy still describes a different scent) and Burberry Touch (under $30, copy still conflicts), plus Hermès H24, which had no good pairing today. Each new page has ItemList(Product/AggregateOffer) or 2× Product + FAQPage JSON-LD and 20–23 inbound internal links.
- Configured roundups can now set `max_price`. A bottle that climbs past it drops off the page on the next rebuild, so an "under $30" or "under $50" page never lists a pricier bottle. It's set on both new under-$30 pages and on fresh-perfume-deals-under-50.

**Titles/meta**
- Brand names now follow the brand's own spelling: "Mont Blanc" -> "Montblanc" and "Hermes" -> "Hermès" in titles, metas, JSON-LD brand and the brand pages (/brands/montblanc/, /brands/hermes/). Both pages are new today. Fragrance URLs are unchanged.
- Single-deal brand pages (Bvlgari, Clinique, Coach, Elizabeth Arden, Hermès, Jean Paul Gaultier, Juicy Couture, Montblanc, Paco Rabanne, Tom Ford, Xerjoff) had thin metas like "1 verified Coach fragrance deal from $68.95 (Cologne)". They now name the bottle, size, price, store and discount ("Coach Cologne 2.0 oz for $68.95 at Perfumania, 27% off the Ulta price. Our only verified Coach deal today, checked Oct 21, 2026.").
- Multi-deal brand metas no longer show a bare "Perfume" or "Cologne" for the bottle name (Billie Eilish now reads "No.2 Perfume, Eilish Perfume").
- Display names drop a stray "Spray" before Cologne/Perfume ("Calvin Klein Defy Spray Cologne" -> "Calvin Klein Defy Cologne"). URLs are unchanged. **All titles are ≤60.**

**Checks (local build on today's data, CI env):** 123 HTML pages (122 indexable + noindex /subscribed/), all 220 JSON-LD blocks parse, 0 broken internal links of 2,958, 0 github.io links, no duplicate titles or descriptions, all titles ≤60, all metas 70–160 characters, every canonical and og:url on https://scentdealsdaily.com. Every Offer price on the 5 new pages matches that bottle's deals.json price and comps, and every Offer sitewide is a deals.json price. sitemap.xml, llms.txt and feed.xml (38 items) include the 5 new pages, and the feed and sitemap parse as XML. CNAME, both Google verification tags, the Pinterest and Impact tags, the Cloudflare beacon, CJ sids (best-/cmp- on the new pages), the Brevo form, /subscribed/ (noindex) and feed.xml are all intact. weekly-email.yml and send_weekly_email.py weren't touched. IndexNow is still the daily.yml step that runs on every push to main.

**Affiliate data (Gmail, read-only, since Oct 20):** no CJ, Rakuten or Awin approval, decline or sale email. Awin sent its welcome email at 4:16 AM ET Oct 20. Impact answered ticket 898438 at 12:43 PM ET Oct 20: the Marketplace decline stands and the requirements aren't disclosed. Their advice is to apply to brands' Impact programs directly through each brand's own "affiliate program" page. No click or sale data is in the repo.

**Open:** no affiliate click or sale data yet. All 8 CJ and 4 Rakuten applications are still pending, and so is Escentric Molecules on Awin. Impact path: apply brand by brand (Ulta and others) from each brand's partner page. 3 dupes are still unpriced (Club de Nuit Iconic, Club de Nuit Woman, Al Nashama Caprice). Hermès H24 has no notes-backed roundup or vs page yet.

## 2026-10-22 (Thu) — daily optimization pass

**Refresh status:** site live on the custom domain. The latest daily-refresh before this pass is run 39799785584 (the Oct 21 optimizer push, started 14:54Z), which passed build and deploy. The bot committed f46202e "daily refresh". Data is stamped 2026-10-22T14:54:13Z: 43 live deals (26 at FragranceShop, 17 at Perfumania), 12/15 dupes priced, 5 dropped (CK Defy has no 15% variant, so /vs/ck-defy-vs-ck-free/ does not render; Sweet Like Candy and Ralph Lauren Romance are gone; Gucci Bloom and Lancôme Idôle are under 15% below Ulta). This pass did not re-fetch prices. The push triggers today's refresh.

**Muse.ai deals:** muse_deals.json is byte-identical to the Oct 15 file (56 rows, last commit b4d3e5b). Nothing new to merge. No prices were invented and Amazon was skipped (the file has no Amazon rows). Still skipped: every eBay seller, Walmart (PerfumesAmerica), Nordstrom Rack (gift sets, or not a 15%+ discount we can sell at Perfumania or FragranceShop), and Ulta rows that are already compare prices or that belong to bottles our stores do not have at 15% off (Bloom, Idôle, Cheirosa 62, Viva La Juicy, Ari, and the Ulta gift sets and minis). No boxed set and no mini is in today's deals.

**New pages (5, data-driven through config `gift_guides`, so they survive the rebuild)**
- /gifts/cologne-gifts-for-him-under-50/: 9 men's colognes under $50, from $17.95 (CK Free $17.95, Chrome Legend $22.95, Burberry Weekend $23.95, Azzaro Cologne $25.95, Bottled Unlimited $31.95, Boss In Motion $44.95, Eros Flame $45.95, Versace Pour Homme $45.95, Bvlgari Man Wood Neroli $46.95). `max_price` 50.
- /gifts/perfume-gifts-for-her-under-40/: 9 women's perfumes under $40, from $20.95 (Peace Love & Juicy Couture $20.95, Eternity Air $20.95, Burberry London $21.95, CK Beauty $23.95, Boss Woman $25.95, Burberry Touch $27.95, Eternity $29.95, Green Tea $31.95, Eilish No. 2 $34.95). `max_price` 40. The under-$50 her guide still holds bottles from $40 up.
- /gifts/fragrance-gifts-for-teens/: 16 checked bottles under $40, men's, women's, and unisex, from $17.95. The page is a budget list. It does not call a scent a teen fragrance, because none of these listings do. `max_price` 40.
- /gifts/stocking-stuffer-fragrances/: 8 regular bottles under $25, from $17.95 (CK Free, Peace Love & Juicy Couture, Eternity Air, Burberry London, Chrome Legend, Burberry Weekend, CK Beauty, CK One $24.95). These are not minis. The minis page stays empty. `max_price` 25.
- /gifts/luxury-fragrance-gifts/: 10 single bottles whose checked compare-at is $120 or more, from $53.95 (Most Wanted Parfum $53.95/$120, Dylan Blue Pour Femme $64.95/$120, Le Beau $75.95/$130, Poême $83.95/$126, Donna Born in Roma $94.95/$145, Bottled No. 6 $95.95/$139, Burberry Hero $99.95/$137, Born in Roma Intense $118.95/$160, Mefisto $189.95/$330, Café Rose $196.95/$300).
A bottle that climbs past its cap drops off on the next rebuild. Note lines are the ones already stored from retailer descriptions. Azzaro Cologne, Burberry Touch, Burberry Hero, and Bottled No. 6 stay on a price list where they qualify, with no note line, because the retailer copy conflicts or names no notes. Each new page has ItemList (Product/AggregateOffer) and FAQPage JSON-LD, and 29–42 inbound internal links (homepage, gift nav, gender pages, roundups that share a bottle, and the bottle pages). Holiday copy runs through December 20, 2026.

**Titles/meta**
- Single-category brand titles no longer say "Perfume & Cologne" when the page is only one of those. Cologne: Azzaro, Bvlgari, Giorgio Armani, Jean Paul Gaultier, Coach, Xerjoff, Montblanc. Perfume: Juicy Couture, Tom Ford, Billie Eilish, Elizabeth Arden, Lancôme, Paco Rabanne, Clinique. Hermès, which is unisex only, is "Hermès Fragrance Deals: Up to 41% Off Today". Mixed brands stay "Perfume & Cologne".
- "Billie Eilish Eilish vs Eilish No. 2 Compared" is now "Eilish vs Eilish No. 2: Which to Buy? From $34.95". The full names stay in the table and the intro.
- Fragrance metas now carry the discount and the dollar savings ("Coach Cologne 2.0 oz is $68.95 at Perfumania, 27% below the $94.00 Ulta price (save $25.05). Sealed bottle, checked Oct 22, 2026.").
- Dupe-hub metas name the dupes ("3 Creed dupes: Club de Nuit Intense Man, Club de Nuit Sillage, Club de Nuit Milestone. Prices from $27.95.").
- The three unpriced dupe metas now say no live retailer price is verified yet. **All titles are ≤60. All metas are 70–160.**

**Checks (local build on today's data, CI env):** 130 HTML pages (129 indexable + noindex /subscribed/), all 231 JSON-LD blocks parse, 0 broken internal links of 3,350, 0 github.io links, no duplicate titles or descriptions, all titles ≤60, all metas 70–160 characters, every canonical and og:url on https://scentdealsdaily.com. Every Offer price on the 5 new pages matches that bottle's deals.json price and comps, and all 914 Offer prices sitewide are a deals.json price or comp. sitemap.xml (129 URLs), llms.txt and feed.xml (48 items) include the 5 new pages. CNAME, both Google verification tags, the Pinterest and Impact tags, the Cloudflare beacon, CJ sids (gifts- on the new pages), the Brevo form, /subscribed/ (noindex) and feed.xml are all intact. weekly-email.yml and send_weekly_email.py weren't touched. No script fetched a CJ or other affiliate tracking URL; the build only string-checks those links. IndexNow is still the daily.yml step that runs on every push to main.

**Deploy:** committed directly to main. The push triggers daily-refresh (refresh + build + IndexNow + Pages).

**Open:** no affiliate click or sale data is in the repo. 3 dupes are still unpriced (Club de Nuit Iconic, Club de Nuit Woman, Al Nashama Caprice). No boxed gift set and no mini or travel size is in today's deals. CK Defy is not a live deal, so its vs page stays off. Hermès H24 still has no notes-backed roundup. Vs and gift-guide pages drop a bottle that stops being a deal, which can briefly leave a thin page; the URL stays so it does not 404. Owner-only: resubmit sitemap if Search Console has not picked up the new gift URLs, and the affiliate applications (CJ, Rakuten, Awin, and brand-by-brand Impact) still have to be finished in those dashboards.

## 2026-10-23 (Fri) — daily optimization pass

**Refresh status:** site live on the custom domain. https://scentdealsdaily.com/ returns 200 (42 deals, checked Oct 23), and the old aministan.github.io/scentdealsdaily address 301s there. Today's push-triggered daily-refresh is run 39958311389 (the Billie Eilish media commit, started 13:05Z), which passed build and deploy. The bot committed 0624e31 "daily refresh" at 13:14Z. Data is stamped 2026-10-23T13:05:16Z: 42 live deals (26 at FragranceShop, 16 at Perfumania), 12/15 dupes priced, 6 dropped (CK Defy still has no 15% variant, so /vs/ck-defy-vs-ck-free/ stays off; Hermès H24 is no longer a live deal; Sweet Like Candy and Ralph Lauren Romance are gone; Gucci Bloom and Lancôme Idôle are under 15% below Ulta). This pass did not re-fetch prices. The push triggers another refresh.

**Muse.ai deals:** muse_deals.json is byte-identical to the Oct 15 file and to the file attached for this run (56 rows, sha256 9fbb4705b29545a5…). Nothing new to merge. The file has no FragranceShop or Perfumania rows, and no Amazon rows. Still skipped: every eBay seller, Walmart (PerfumesAmerica), Nordstrom Rack, and the Sephora reference row. Ulta rows stay compare prices already on the bottles we sell. No prices were invented.

**New pages (5, data-driven through config `gift_guides`, `roundups`, and `vs`, so they survive the rebuild)**
- /gifts/secret-santa-fragrances-under-30/: 13 regular bottles under $30, men's, women's, and unisex, from $17.95. The $25 stocking page is the tighter cap. This one adds Boss Woman $25.95, Azzaro Cologne $25.95, Burberry Touch $27.95, CK Everyone $29.95, and Eternity $29.95. It does not call a scent a Secret Santa fragrance. `max_price` 30. Minis stay off.
- /gifts/christmas-perfume-gifts-for-mom/: 8 women's perfumes at $50 and up, from $59.95 (Olympea $59.95, Dylan Blue Pour Femme $64.95, Eilish $68.95, Bright Crystal Absolu $69.95, La Vie Est Belle $70.95, Poême $83.95, Donna Born in Roma $94.95, Café Rose $196.95). For a mom or a wife. No overlap with the under-$50 her guide. `min_price` 50, new on gift guides so a bottle that falls under the floor drops off on the next rebuild. The page does not call a scent a mom perfume.
- /gifts/cologne-gifts-for-dad/: 13 men's colognes at $50 and up, from $51.95 (Eros $51.95 through Mefisto $189.95). For a dad or a husband. No overlap with cologne gifts for him under $50. `min_price` 50. The page does not call a scent a dad cologne.
- /best/warm-spicy-cologne-deals/: 4 men's picks whose stored retailer notes name cinnamon, cardamom, black pepper, or ginger, from $44.95 (Boss In Motion $44.95, Eros Flame $45.95, The Most Wanted Parfum $53.95, Stronger With You Intensely $70.95). Vanilla-only bottles stay on the vanilla roundup. A fresh citrus that only mentions pink pepper stays on the fresh page.
- /vs/most-wanted-vs-stronger-with-you/: The Most Wanted Parfum $53.95 vs Stronger With You Intensely $70.95, both 1.7 oz (Parfum vs eau de parfum). Notes are the ones already stored from retailer copy (ginger, woods, bourbon vanilla; pink pepper, toffee, cinnamon, vanilla).
Azzaro Cologne and Burberry Touch stay on the Secret Santa price list with no note line, because the retailer copy conflicts. Wanted by Night, Burberry Hero, and Bottled No. 6 can sit on the dad list the same way. Wanted by Night also left the long-lasting roundup (now 6 picks from $45.95): its stored note line was the original Wanted pyramid, not this bottle. Hermès H24 is not a live deal today, so it still has no notes-backed page. Holiday copy runs through December 20, 2026. Each new page has ItemList (Product/AggregateOffer) or 2× Product/Offer and FAQPage JSON-LD, and 20–42 inbound internal links (homepage, gift nav, gender pages, related roundups, and the bottle pages).

**Titles/meta**
- Homepage guide chips were rendering as the literal text `{bestchips()}`. They now render the budget, scent, dupe, and vs links.
- Minis title "Stocking stuffer fragrance minis & travel sizes: From $14.95" (60 characters) is now "Fragrance minis and travel sizes: From $14.95". The meta names Fantasy at $14.95 and the max discount (up to 65% off).
- "Fragrance gift sets: From $76.95 | ScentDealsDaily" is now "Designer fragrance gift sets: From $76.95 | ScentDealsDaily", and the meta includes up to 29% off.
- "Fragrance gift sets for the holidays: From $31.95" is now "Holiday fragrance gift sets: From $31.95 | ScentDealsDaily", and the meta includes up to 53% off.
- Gift-guide metas include the biggest discount on the page when that still fits 160 characters.
- Unisex meta now names the two bottles: "CK One $24.95, CK Everyone Unisex Fragrance $29.95" (H24 is gone, so Hermès is not on this page).
- Multi-deal brand metas name the price span and the max discount ("4 verified Hugo Boss perfume & cologne deals from $25.95 to $95.95 … up to 57% off").
- The brands index meta is a full sentence again (it had been clipped to "checked.").
- The Kilian dupe-hub meta now carries the scent notes (Khamrah boozy cinnamon-vanilla, Khamrah Qahwa coffee). **All titles are ≤60. All metas are 70–160.**

**Checks (local build on today's data, CI env):** 133 HTML pages (132 indexable + noindex /subscribed/), all 243 JSON-LD blocks parse, 0 broken internal links of 4,193, 0 github.io links, no duplicate titles or descriptions, all titles ≤60, all metas 70–160 characters, every canonical and og:url on https://scentdealsdaily.com. Every Offer price on the 5 new pages matches that bottle's deals.json price and comps, and all 1,030 Offer prices sitewide are a deals.json price or comp. sitemap.xml (132 URLs), llms.txt and feed.xml (56 items) include the 5 new pages, and the feed and sitemap parse as XML. CNAME, both Google verification tags, the Pinterest and Impact tags, the Cloudflare beacon, CJ sids (gifts-, best-, and cmp- on the new pages), the Brevo form, /subscribed/ (noindex) and feed.xml are all intact. weekly-email.yml and send_weekly_email.py weren't touched. No script fetched a CJ or other affiliate tracking URL; the build only string-checks those links. IndexNow is still the daily.yml step that runs on every push to main.

**Deploy:** optimizer commit 7be2835 is on main. Push-triggered daily-refresh run 39981135939 (head 7be2835) passed build and deploy. That job refreshed prices and the bot committed c9ecc19 "daily refresh" (data stamped 2026-10-23T15:46:28Z: 43 deals, no price changes on the bottles already live; Ralph Lauren Romance is a deal again at FragranceShop, $28.95, was $53). The five new URLs returned 200 on https://scentdealsdaily.com right after that deploy. Scheduled run 39980859076 had already checked out 0624e31 (before 7be2835) and its later Pages deploy replaced the site, so those five URLs then 404'd. Its git push did not move main (`git push || true`). This follow-up commit is only the log; the push retriggers daily-refresh from current main so Pages serves the new pages again. workflow_dispatch is not available to this token.

**Open:** no affiliate click or sale data is in the repo. 3 dupes are still unpriced (Club de Nuit Iconic, Club de Nuit Woman, Al Nashama Caprice). CK Defy is not a live deal, so its vs page stays off. Hermès H24 dropped on today's refresh, so it still has no notes-backed page; /brands/hermes/ and /fragrance/hermes-h24-eau-de-toilette/ leave the sitemap with this build. A unisex gift page was skipped: only CK One and CK Everyone are unisex deals today, and both are already on Secret Santa and on CK One vs CK Everyone. Romance at $28.95 joins Secret Santa and the under-$40 her and teen guides on the next rebuild; it stays off the mom page (`min_price` 50). Vs and gift-guide pages drop a bottle that stops being a deal. A roundup URL can 404 if it falls under 3 live picks. A scheduled daily-refresh that starts before a content push can deploy the older checkout over the new pages, because daily.yml has no concurrency group. Owner-only: resubmit the sitemap if Search Console has not picked up the new URLs, and the affiliate applications (CJ, Rakuten, Awin, and brand-by-brand Impact) still have to be finished in those dashboards.

## 2026-10-24 (Sat) — daily optimization pass

**Refresh status:** site live on the custom domain. https://scentdealsdaily.com/ returns 200. https://scentdealsdaily.com/gifts/perfume-gifts-for-grandma/ and /gifts/cologne-gifts-for-grandpa/ return 200 after today's grandma/grandpa deploy. Wife and husband guides from earlier today also return 200. The scheduled daily-refresh run 40102890899 (started 14:31Z) passed build and deploy. The bot's later push-triggered run 40106849101 (PR #20, started 15:24Z) passed and committed 0c7b2bf "daily refresh". Data is stamped 2026-10-24T15:24:51Z: 44 live deals (27 at FragranceShop, 17 at Perfumania), 11/15 dupes priced, 4 dropped (CK Defy still has no 15% variant, so /vs/ck-defy-vs-ck-free/ stays off; Sweet Like Candy is gone; Gucci Bloom and Lancôme Idôle are under 15% below Ulta). Prices on the bottles already live did not change between the 14:31Z file and 15:24Z. Hermès H24 is a live deal again ($64.95 at Perfumania, 41% off). This pass did not re-fetch prices. The push triggers another refresh.

**Muse.ai deals:** muse_deals.json is byte-identical to the Oct 15 file and to the file attached for this run (56 rows, sha256 9fbb4705b29545a5…). Nothing new to merge. The file has no FragranceShop or Perfumania rows, and no Amazon rows. Still skipped: every eBay seller, Walmart (PerfumesAmerica), Nordstrom Rack, and the Sephora reference row. Ulta rows stay compare prices already on the bottles we sell. No prices were invented.

**New pages (5, data-driven through config `gift_guides`, `roundups`, and `vs`, so they survive the rebuild)**
- /gifts/fragrance-gifts-for-coworkers-under-40/: 8 fresh bottles under $40, from $20.95 (Eternity Air $20.95, Chrome Legend $22.95, Burberry Weekend $23.95, CK One $24.95, Boss Woman $25.95, CK Everyone $29.95, Bottled Unlimited $31.95, Green Tea $31.95). A bottle is listed only when it is already on the fresh-citrus cologne roundup or the fresh perfume roundup. Secret Santa is every regular bottle under $30. The teen page is every bottle under $40. This one is the fresh subset, and it stops below $40. It does not call a scent a coworker fragrance. `max_price` 40.
- /gifts/fragrance-gifts-for-college-students/: 18 noted bottles under $50, from $17.95 (CK Free $17.95 through Clinique Happy $49.95). A bottle is listed only when it is already on a scent roundup, so the retailer notes exist. That adds florals, Boss In Motion $44.95, Eros Flame $45.95, Versace Pour Homme $45.95, Wood Neroli $46.95, and Happy $49.95 on top of the fresh under-$40 set. Azzaro Cologne, Burberry Touch, and Romance stay off: their listing copy conflicts or the deal data stores no note line. It does not call a scent a college fragrance. `max_price` 50. Boyfriend, girlfriend, wife, husband, grandma, grandpa, mom, and dad pages were already in config and were not duplicated.
- /best/long-lasting-perfume-deals-under-50/: 6 women's eaux de parfum of at least 3 oz, under $50, from $20.95 (Peace Love & Juicy Couture $20.95, Eternity Air $20.95, CK Beauty $23.95, Boss Woman $25.95, Eternity $29.95, Green Tea $31.95). Same concentration idea as the men's long-lasting cologne page, plus a 3 oz floor so a 1 oz bottle is not listed as the long-wearing gift. This is not a wear-time test. Eilish No. 2 is a 3.4 oz eau de parfum under $50 and is left off: it is not on a notes roundup. `max_price` 50.
- /best/woody-perfume-deals-under-50/: 4 women's perfumes under $50 whose stored retailer notes name sandalwood or cedar, from $21.95 (Burberry London $21.95, CK Beauty $23.95, Boss Woman $25.95, Eternity $29.95). The flower or fruit can still lead. The men's woody-amber page is a different list. Green Tea's oakmoss does not qualify. Olympea names sandalwood and is $59.95, so it stays off. `max_price` 50.
- /vs/clinique-happy-vs-green-tea/: Clinique Happy $49.95 for 1.0 oz vs Elizabeth Arden Green Tea $31.95 for 3.4 oz, both eau de parfum at Perfumania. Happy's notes are today's Perfumania product copy (orange, blood grapefruit, mandarin, bergamot, apple, plum; lily of the valley, freesia, orchid, rose; mimosa, musk, amber). Green Tea's note line matches the product-page prose already used on Green Tea vs Eternity Air (lemon, bergamot, orange zest, rhubarb; green tea, jasmine, celery; musk, amber, oakmoss). Those two Perfumania product pages were fetched as plain retailer URLs. No affiliate tracking URL was requested.
Holiday copy runs through December 20, 2026. Each new page has ItemList (Product/AggregateOffer) or 2× Product/Offer and FAQPage JSON-LD. Inbound internal links: coworkers 59, college 80, long-lasting perfumes 29, woody perfumes 25, Happy vs Green Tea 21 (homepage, gift nav, related guides, and the bottle pages). Clinique Happy's shorter note lines on the floral and fresh roundups now include apple, lily of the valley, and rose from that same Perfumania copy.

**Titles/meta**
- "Black Friday Perfume Deals 2026 | ScentDealsDaily" is now "Black Friday Perfume Deals 2026: From $17.95". The meta names 64 checked picks, from $17.95, up to 76% off, and still contains "black friday perfume deals 2026" and "cyber monday cologne deals" (130 characters).
- "Fragrance Deals by Brand: 21 Designer Brands on Sale Today" is now "Fragrance Deals by Brand: Up to 76% Off Today". The meta starts at $17.95 and names the max discount.
- "Best Fragrance Dupes 2026: 15 Clones With Live Prices" is now "Best Fragrance Dupes 2026: 15 Clones From $20.95". The meta says 11 of 15 have a checked price from $20.95. The four unpriced dupes stay without a price. **All titles are ≤60. All metas are 70–160.**

**Checks (local build on the 15:24Z data, CI env):** 151 HTML pages (149 indexable + noindex /subscribed/ + noindex 404), all 427 JSON-LD blocks parse, 0 broken internal links, 0 github.io links, no duplicate titles or descriptions, all titles ≤60, all metas 70–160 characters, every canonical and og:url on https://scentdealsdaily.com. Every Offer price on the 5 new pages matches that bottle's deals.json price. sitemap.xml (149 URLs), llms.txt and feed.xml (69 items) include the 5 new pages, and the feed and sitemap parse as XML. CNAME, both Google verification tags, the Pinterest and Impact tags, the Cloudflare beacon, CJ sids (gifts-, best-, and cmp- on the new pages), the Brevo form, /subscribed/ (noindex) and feed.xml are all intact. weekly-email.yml and send_weekly_email.py weren't touched. No script fetched a CJ or other affiliate tracking URL; the build only string-checks those links. IndexNow is still the daily.yml step that runs on every push to main.

**Deploy:** optimizer commit bdaed41 is on main. Push-triggered daily-refresh run 40108004384 (head bdaed41) passed build and deploy. That job refreshed prices and the bot committed 468a36c "daily refresh" (data stamped 2026-10-24T15:40:02Z: still 44 deals, same ids, no price changes; only compare-price rows moved). The five new URLs returned 200 on https://scentdealsdaily.com right after that deploy, and the live sitemap, llms.txt, and feed.xml include them. No older checkout overwrote them. daily.yml now has a concurrency group `daily-refresh` with `cancel-in-progress: true`, so a newer push or schedule cancels an older in-flight run instead of letting the older checkout deploy over the new pages. A run that already started from the previous workflow file is not in that group. This follow-up commit is only the log.

**Open:** no affiliate click or sale data is in the repo. 4 dupes are unpriced (Afnan 9PM, Club de Nuit Iconic, Club de Nuit Woman, Al Nashama Caprice). CK Defy is not a live deal, so its vs page stays off. Hermès H24 is live again at $64.95 and still has no stored note line, so it is not on a notes roundup. Eilish No. 2 is left off the long-lasting perfume page for the same reason. Vs and gift-guide pages drop a bottle that stops being a deal. A roundup URL can 404 if it falls under 3 live picks. Owner-only: resubmit the sitemap if Search Console has not picked up the new URLs, and the affiliate applications (CJ, Rakuten, Awin, and brand-by-brand Impact) still have to be finished in those dashboards.

## 2026-10-25 (Sun) — daily optimization pass

**Refresh status:** site live on the custom domain. https://scentdealsdaily.com/ and https://scentdealsdaily.com/sitemap.xml return 200. https://aministan.github.io/scentdealsdaily/ returns 301 to https://scentdealsdaily.com/ (HEAD only, not followed). The scheduled daily-refresh run 40204596236 (started 14:56Z, head 9f1cbbc) passed build and deploy. The bot committed d55b20f "daily refresh". Live and local data/deals.json are stamped 2026-10-25T14:56:50Z: 44 live deals (27 at FragranceShop, 17 at Perfumania), 11/15 dupes priced, 4 dropped. This pass did not re-fetch prices. The push triggers another refresh.

**Muse.ai deals:** muse_deals.json is byte-identical to the Oct 15 file and to the file attached for this run (56 rows, sha256 9fbb4705b29545a5209f1bc75ccce9a1aa4fe9bdc55a5c987e07957bc88c03a7). Nothing new to merge. The file has no FragranceShop or Perfumania rows, and no Amazon rows. Still skipped: every eBay seller, Walmart (PerfumesAmerica), Nordstrom Rack, and the Sephora reference row. Ulta rows stay compare prices already on the bottles we sell. No prices were invented.

**New pages (5, data-driven through config `gift_guides` and `vs`, so they survive the rebuild)**
- /gifts/cologne-gifts-for-father-in-law/: 8 men's and unisex colognes, from $44.95 (Hugo Boss In Motion $44.95, Versace Pour Homme $45.95, Bvlgari Man Wood Neroli $46.95, Legend Spirit $61.95, Hermès H24 $64.95, Acqua di Gio $66.95, Coach $68.95, Valentino Uomo Born in Roma $91.95). Curated ids. It shares Pour Homme, Wood Neroli, Legend Spirit, and Acqua di Gio with the grandpa page, and it drops Weekend, CK One, Bottled Unlimited, and Mefisto. It is not every men's bottle at $50 or more (the dad page) and it drops Eros, Le Beau, and Stronger With You Intensely from the husband page. It pairs with the mother-in-law page. It does not call a scent a father-in-law cologne.
- /gifts/cologne-gifts-for-son/: 9 men's colognes under $80, from $22.95 (Chrome Legend $22.95, Burberry Weekend $23.95, Bottled Unlimited $31.95, In Motion $44.95, Eros Flame $45.95, Pour Homme $45.95, Eros $51.95, Coach $68.95, Le Beau $75.95). `max_price` 80. The brother page keeps Most Wanted, Acqua di Gio, Stronger With You Intensely, and Born in Roma. This page keeps Chrome Legend, Weekend, Bottled Unlimited, and Pour Homme. Shared: In Motion, Eros Flame, Eros, Coach, and Le Beau. It does not call a scent a son's cologne.
- /gifts/perfume-gifts-for-daughter/: 7 women's perfumes, from $34.95 (Eilish No. 2 $34.95, Olympea $59.95, Dylan Blue Pour Femme $64.95, Eilish $68.95, Bright Crystal Absolu $69.95, La Vie Est Belle $70.95, Donna Born in Roma $94.95). The sister page keeps Peace Love & Juicy Couture, Eternity Air, Boss Woman, Green Tea, and Happy. This page adds Eilish No. 2 and La Vie Est Belle. Shared: Olympea, Dylan Blue, Eilish, Bright Crystal Absolu, and Donna Born in Roma. It does not call a scent a daughter's perfume.
- /gifts/fragrance-gifts-for-teachers-under-40/: 5 bottles under $40, from $17.95 (CK Free $17.95, Peace Love & Juicy Couture $20.95, Burberry London $21.95, CK Beauty $23.95, Eternity $29.95). Explicit ids, `max_price` 40, minis excluded. The coworker page is the fresh citrus, tea, and aquatic set. These two pages share no bottle. It does not call a scent a teacher fragrance or a classroom scent.
- /vs/h24-vs-legend-spirit/: Hermès H24 $64.95 for 1.7 oz vs Montblanc Legend Spirit $61.95 for 1.7 oz, both eau de toilette at Perfumania. Legend Spirit's crossed-out price is Ulta $89. H24's notes are today's Perfumania product page (clary sage; narcissus, rosewood; sclarene): https://perfumania.com/products/h24-eau-de-toilette?variant=41173414412421. Eilish No. 2's notes are the same kind of plain Perfumania product page (bergamot, apple blossom; black pepper, papyrus, poppy; palo santo, ebony, vanilla). Legend Spirit's notes stay the Montblanc pyramid stored on Oct 21. Those fetches were plain retailer URLs. No affiliate tracking URL was requested. The page says neither comparison is a wear-time test. H24 is $64.95, so it is not an under-$50 roundup.
Holiday copy runs through December 20, 2026. Each new page has ItemList (Product/AggregateOffer) or 2× Product/Offer and FAQPage JSON-LD. Inbound internal links: father-in-law 64, son 66, daughter 58, teachers 56, H24 vs Legend Spirit 22 (homepage chips, gift nav, related guides, and the bottle pages). Gift-guide config does not hardcode a /vs/ URL. H24 is now on the woody-amber cologne roundup (rule widened to rosewood; 7 bottles). College stays under $50, so H24 stays off that page. Eilish No. 2 is now on woody perfumes under $50 (rule widened to palo santo or ebony; oakmoss still does not qualify) and on long-lasting perfumes under $50 (3.4 oz eau de parfum, $34.95). That long-lasting page is still not a wear-time test. The husband guide no longer says H24 has no note line.

**Titles/meta**
- "Fragrance Deals Today: Up to 76% Off | ScentDealsDaily" is now "Fragrance Deals Today: From $17.95 (76% Off)". The with-name candidate was 61 characters, so the brand name is left off (44). The meta still names 44 deals from $17.95 (146).
- "Men's Cologne Deals: Up to 74% Off Today | ScentDealsDaily" is now "Men's Cologne Deals: From $17.95 (74% Off) | ScentDealsDaily" (60). The meta names Calvin Klein Free Cologne (159).
- "Women's Perfume Deals: Up to 76% Off Today | ScentDealsDaily" is now "Women's Perfume Deals: From $20.95 (76% Off)" (44). The with-name candidate exceeded 60. The meta names Peace Love & Juicy Couture (121).
- "Unisex Fragrance Deals Today (Oct 24): Up to 64% Off" is now "Unisex Fragrance Deals: From $24.95 (64% Off)" (45). The meta still names CK One, CK Everyone, and H24 (142).
- "Affiliate Disclosure | ScentDealsDaily" (38) is now "Affiliate Disclosure: Commissions at No Extra Cost" (50). The meta is unchanged (158).
- Baccarat Rouge 540 and Creed dupe-hub metas now keep the longest note list that fits: Baccarat 114 to 143 characters, Creed 128 to 158. Titles are unchanged. The Kilian hub from-price moved from $24.95 to $25.95 because today's dupe row prices Khamrah Qahwa at $25.95. **All titles are ≤60. All metas are 70–160.**

**Checks (local build on the 14:56Z data):** 160 HTML pages (157 indexable + noindex /subscribed/ + noindex 404 + noindex gift alias), all 452 JSON-LD blocks parse, 0 broken internal links, 0 github.io links, no duplicate titles or descriptions, all titles ≤60, all metas 70–160 characters, every canonical and og:url on https://scentdealsdaily.com. Every Offer price on the 5 new pages matches that bottle's deals.json price, the other retailer's comp, or a stored compare price. sitemap.xml (157 URLs), llms.txt and feed.xml (77 items) include the 5 new pages, and the feed and sitemap parse as XML. CNAME, both Google verification tags, the Pinterest and Impact tags, the Cloudflare beacon, CJ sids (gifts- on the new guides, cmp- on the vs page), the Brevo form, /subscribed/ (noindex) and feed.xml are all intact. Four new gift pins use the existing 1000×1500 template. weekly-email.yml and send_weekly_email.py weren't touched. No script fetched a CJ or other affiliate tracking URL; the build only string-checks those links. IndexNow is still the daily.yml step that runs on every push to main.

**Deploy:** optimizer commit 7da1496 is on main. Push-triggered daily-refresh run 40208618617 (head 7da1496, https://github.com/Aministan/scentdealsdaily/actions/runs/40208618617) passed build and deploy. That job refreshed prices and the bot committed f4e26c8 "daily refresh" (data stamped 2026-10-25T15:47:43Z: still 44 deals, same ids, no price changes; compare rows kept the same prices). The five new URLs returned 200 on https://scentdealsdaily.com right after that deploy, and the live sitemap, llms.txt, and feed.xml include them. Live titles match the built titles, canonicals stay on https://scentdealsdaily.com, and each page still has FAQPage plus ItemList or Product JSON-LD. This follow-up commit is only the log.

**Open:** no affiliate click or sale data is in the repo. 4 dupes are unpriced (Afnan 9PM, Club de Nuit Iconic, Club de Nuit Woman, Al Nashama Caprice). CK Defy is not a live deal, so its vs page stays off. Azzaro Cologne, Burberry Touch, Burberry Hero, Bottled No. 6, and Romance still have conflicting or missing notes. Vs and gift-guide pages drop a bottle that stops being a deal. A roundup URL can 404 if it falls under 3 live picks. Owner-only: resubmit the sitemap if Search Console has not picked up the new URLs, and the affiliate applications (CJ, Rakuten, Awin, and brand-by-brand Impact) still have to be finished in those dashboards.

## 2026-10-26 (Mon) — daily optimization pass

**Refresh status:** site live on the custom domain. https://scentdealsdaily.com/ and the four new gift URLs return 200. https://aministan.github.io/scentdealsdaily/ returns 301 to https://scentdealsdaily.com/ (GET, not followed). The earlier refresh today was commit 93b841c, data stamped 2026-10-26T13:11:59Z. Push-triggered daily-refresh run 40352320772 (head 29dff00, https://github.com/Aministan/scentdealsdaily/actions/runs/40352320772) passed build and deploy. The bot committed 8eb62ad "daily refresh" (data stamped 2026-10-26T15:44:50Z: still 44 deals, 27 at FragranceShop and 17 at Perfumania, same ids, no price changes). That bot push did not start a second workflow. The deployed artifact was built after refresh.py, so the live pages use the 15:44Z check. 11/15 dupes priced, 4 dropped (CK Defy still has no 15% variant, so /vs/ck-defy-vs-ck-free/ stays off; Sweet Like Candy is gone; Gucci Bloom and Lancôme Idôle are under 15% below Ulta). This pass did not re-fetch prices. The log commit retriggers daily-refresh.

**Muse.ai deals:** muse_deals.json is byte-identical to the Oct 15 file and to the file attached for this run (56 rows, sha256 9fbb4705b29545a5209f1bc75ccce9a1aa4fe9bdc55a5c987e07957bc88c03a7). Nothing new to merge. The file has no FragranceShop or Perfumania rows, and no Amazon rows. Still skipped: every eBay seller, Walmart (PerfumesAmerica), Nordstrom Rack, and the Sephora reference row. Ulta rows stay compare prices already on the bottles we sell. No prices were invented.

**New pages (4, data-driven through config `gift_guides`, so they survive the rebuild)**
- /gifts/perfume-gifts-for-aunt/: 9 women's perfumes, from $21.95 (Burberry London 1.0 oz $21.95, CK Beauty 3.4 oz $23.95, Boss Woman 3.0 oz $25.95, Eternity 3.4 oz $29.95, Green Tea 3.4 oz $31.95, Clinique Happy 1.0 oz $49.95, Olympea 1.7 oz $59.95, Bright Crystal Absolu 3.0 oz $69.95, Poême 3.4 oz $83.95). Curated ids. It shares London, Beauty, Eternity, Green Tea, Happy, and Poême with the grandma page, and it drops La Vie Est Belle, Café Rose, and Romance. It keeps Boss Woman, Olympea, and Bright Crystal Absolu, which the grandma list does not. The sister page keeps Peace Love & Juicy Couture, Eternity Air, Dylan Blue Pour Femme, Eilish, and Donna Born in Roma, which this page leaves off. It does not call a scent an aunt perfume.
- /gifts/cologne-gifts-for-uncle/: 8 men's colognes, from $17.95 (CK Free 3.4 oz $17.95, Chrome Legend 4.2 oz $22.95, Burberry Weekend 1.7 oz $23.95, Bottled Unlimited 3.3 oz $31.95, Versace Pour Homme 1.0 oz $45.95, Bvlgari Man Wood Neroli 3.4 oz $46.95, Legend Spirit 1.7 oz $61.95, Acqua di Gio 3.4 oz $66.95). Curated ids. The grandpa page keeps CK One and Mefisto, which this page leaves off. This page keeps CK Free and Chrome Legend, which the grandpa list does not. The brother page shares Acqua di Gio only. It does not call a scent an uncle cologne.
- /gifts/fragrance-gifts-for-boss/: 8 bottles at $40 or more, from $45.95 (Pour Homme $45.95, Wood Neroli $46.95, Clinique Happy $49.95, Legend Spirit $61.95, Dylan Blue Pour Femme 3.4 oz $64.95, Hermès H24 1.7 oz $64.95, Acqua di Gio $66.95, Coach 2.0 oz $68.95). `min_price` 40, minis excluded. Men's, women's, and unisex. It shares no bottle with coworker gifts under $40 or teacher gifts under $40. The father-in-law page keeps Boss In Motion and Uomo Born in Roma, which this page leaves off. This page keeps Happy and Dylan Blue Pour Femme, which the father-in-law list does not. It does not call a scent a boss fragrance or office-safe. H24's note line stays the Perfumania product copy stored Oct 25 (clary sage, narcissus, rosewood, sclarene).
- /gifts/perfume-gifts-for-her-under-30/: 6 women's perfumes under $30, from $20.95 (Peace Love & Juicy Couture 3.4 oz $20.95, Eternity Air 3.4 oz $20.95, Burberry London 1.0 oz $21.95, CK Beauty 3.4 oz $23.95, Boss Woman 3.0 oz $25.95, Eternity 3.4 oz $29.95). `max_price` 30, minis excluded, curated ids. A checked price of $30 or more drops off on the next rebuild. Best perfume deals under $30 is the deal roundup of these same six bottles, ranked by price per ounce, titled "Best Perfume Deals Under $30 Today: 6 Picks From $20.95". This page is the holiday gift list, lowest price first, with the size and the retailer note line. The under-$40 her guide still keeps bottles from $30 up and bottles with no note line (Touch, Romance). This page leaves Touch and Romance off.
Holiday copy runs through December 20, 2026. Each new page has ItemList (Product/AggregateOffer) and FAQPage JSON-LD, and a 1000×1500 pin in site/media/pins/. Inbound internal links: aunt 71, uncle 67, boss 71, her under $30 60 (homepage holiday chips, the gifts hub, related gift pages, and brand, fragrance, and vs pages that share a bottle). CJ sids on the new pages are gifts-&lt;slug&gt;-grid and gifts-&lt;slug&gt;-also.

**Skipped:** /gifts/cologne-gifts-for-him-under-30/. Men's bottles under $30 with a stored retailer note line are CK Free $17.95, Chrome Legend $22.95, and Burberry Weekend $23.95. Adding unisex CK One $24.95 and CK Everyone $29.95 makes five. Azzaro Cologne $25.95 is the only other men's bottle under $30, and its listing copy describes a different scent, so it stays off. The gift catalog has no non-mini men's or unisex bottle under $30 (Burberry Brit at $23.85 is a 1.0 oz mini). That is five noted bottles, short of six. /best/cologne-deals-under-30/ already lists those five and already leaves Azzaro off. No thin page was added.

**Titles/meta**
- Brand pages and the brands index led with "Up to N% Off" and no dollar price. They now lead with the lowest checked price. Examples: "Azzaro Cologne Deals: From $22.95 (65% Off)" (43), "Calvin Klein Perfume & Cologne Deals: From $17.95 (74% Off)" (59), "Coach Cologne Deals: From $68.95 (27% Off) | ScentDealsDaily" (60), brands index "Fragrance Deals by Brand: From $17.95 (76% Off)" (47). The longer with-name candidates that exceed 60 characters are dropped by the existing fit(). Brand metas were already price-bearing and were left as they were.
- New gift titles: "Perfume gifts for aunt: From $21.95 | ScentDealsDaily" (53), "Cologne gifts for uncle: From $17.95 | ScentDealsDaily" (54), "Fragrance gifts for boss: From $45.95 | ScentDealsDaily" (55), "Perfume gifts for her under $30: From $20.95" (44). Her-under-$30 meta is "6 women's perfume gifts under $30, starting at $20.95 for Peace Love & Juicy Couture Perfume (3.4 oz) at FragranceShop. Up to 76% off. Checked Oct 26, 2026." (156). The under-$30 deal roundup title and meta are unchanged. **All titles are ≤60. All metas are 70–160.**

**Checks (local build on the 13:11Z data):** 164 HTML pages (161 indexable + noindex /subscribed/ + noindex 404 + noindex gift alias), all 485 JSON-LD blocks parse, 0 broken internal links, 0 github.io links, no duplicate titles or descriptions, all titles ≤60, all metas 70–160 characters, every canonical and og:url on https://scentdealsdaily.com. 1,652 Offer prices sitewide match a deals.json deal price, the other retailer's comp, a gifts-catalog price, or a dupe price or comp. sitemap.xml (161 URLs), llms.txt and feed.xml (81 items) include the 4 new pages, and the feed and sitemap parse as XML. CNAME is scentdealsdaily.com. Both Google verification tags, the Pinterest and Impact tags, the Cloudflare beacon, the Brevo form, and CJ sids are intact. Four new gift pins use the existing 1000×1500 template. No new script and no new image above the fold. weekly-email.yml and send_weekly_email.py weren't touched. No script fetched a CJ or other affiliate tracking URL; the build only string-checks those links. IndexNow is still the daily.yml step that runs on every push to main.

**Deploy:** optimizer commit 29dff00 is on main. Push-triggered daily-refresh run 40352320772 (head 29dff00, https://github.com/Aministan/scentdealsdaily/actions/runs/40352320772) passed build and deploy. The bot committed 8eb62ad "daily refresh" during that job (timestamps only; prices unchanged). The four new URLs returned 200 on https://scentdealsdaily.com right after that deploy, and the live sitemap, llms.txt, and feed.xml include them. Live titles match the built titles, canonicals and og:url stay on https://scentdealsdaily.com, and each new page has FAQPage plus ItemList JSON-LD. This follow-up commit is only the log.

## 2026-10-27 (Tue) — daily optimization pass

**Refresh status:** site live on the custom domain. The earlier refresh today is commit 6e9080a, data stamped 2026-10-27T13:05:55Z: 43 live deals (27 at FragranceShop, 16 at Perfumania), 32 gift-catalog rows, 12/15 dupes priced. Hermès H24 dropped again, so /vs/h24-vs-legend-spirit/, /brands/hermes/, and /fragrance/hermes-h24-eau-de-toilette/ leave the sitemap. Curated guides that list H24 keep the id and omit the card. The woody-amber lead no longer says H24 is on the page; that roundup is 6 picks from $17.95. CK Defy is still not a live deal, so /vs/ck-defy-vs-ck-free/ stays off. The committed HTML was still stamped Oct 26, and the Afnan 9PM page still said there was no live price, even though deals.json has $39.99. This build brings the HTML in line with that file. This pass did not re-fetch prices. The push triggers another refresh.

**Muse.ai deals:** muse_deals.json is byte-identical to the Oct 15 file and to the file attached for this run (56 rows, every date_checked 2026-10-15, sha256 9fbb4705b29545a5209f1bc75ccce9a1aa4fe9bdc55a5c987e07957bc88c03a7). Nothing new to merge. The file has no FragranceShop or Perfumania rows, and no Amazon rows. Still skipped: every eBay seller, Walmart (PerfumesAmerica), Nordstrom Rack, and the Sephora reference row. Ulta rows stay compare prices already on the bottles we sell. No prices were invented.

**New pages (5 gift guides + 1 vs, data-driven through config `gift_guides` and `vs`, so they survive the rebuild)**
- /gifts/perfume-gifts-for-niece/: 8 women's perfumes, from $20.95 (Peace Love & Juicy Couture 3.4 oz $20.95, Eternity Air 3.4 oz $20.95, Burberry London 1.0 oz $21.95, CK Beauty 3.4 oz $23.95, Eternity 3.4 oz $29.95, Eilish No. 2 3.4 oz $34.95, Dylan Blue Pour Femme 3.4 oz $64.95, Poême 3.4 oz $83.95). Curated ids. The sister page keeps Boss Woman, Green Tea, Clinique Happy, Olympea, Eilish, Bright Crystal Absolu, and Donna Born in Roma. This page keeps London, CK Beauty, Eternity, Eilish No. 2, and Poême. Shared with sister: Peace Love & Juicy Couture, Eternity Air, and Dylan Blue Pour Femme. Shared with the daughter page: Eilish No. 2 and Dylan Blue Pour Femme only. Shared with the aunt page: London, CK Beauty, Eternity, and Poême. It does not call a scent a niece perfume.
- /gifts/cologne-gifts-for-nephew/: 8 men's and unisex bottles, from $22.95 (Chrome Legend 4.2 oz $22.95, CK One 1.7 oz $24.95, CK Everyone 3.3 oz $29.95, Eros Flame 1.7 oz $45.95, Eros 1.7 oz $51.95, Most Wanted Parfum 1.7 oz $53.95, Stronger With You Intensely 1.7 oz $70.95, Le Beau 4.2 oz $75.95). Curated ids. The son page keeps Weekend, Bottled Unlimited, In Motion, Pour Homme, and Coach. This page keeps CK One, CK Everyone, Most Wanted, and Stronger With You Intensely. Shared with son: Chrome Legend, Eros Flame, Eros, and Le Beau. The brother page keeps In Motion, Acqua di Gio, Coach, and Uomo Born in Roma. This page keeps Chrome Legend, CK One, and CK Everyone, which the brother list does not. It does not call a scent a nephew cologne.
- /gifts/his-and-hers-fragrance-gifts/: 4 house pairs, 8 separate bottles, from $21.95 (Burberry Weekend 1.7 oz $23.95 with London 1.0 oz $21.95, Boss Bottled Unlimited 3.3 oz $31.95 with Boss Woman 3.0 oz $25.95, Versace Eros 1.7 oz EDT $51.95 with Dylan Blue Pour Femme 3.4 oz $64.95, Valentino Uomo Born in Roma 1.7 oz $91.95 with Donna Born in Roma 1.7 oz $94.95). These are not boxed sets. The grid sorts by price, so a pair is not side by side. Only Uomo and Donna share the 1.7 oz size. It does not call a pair a couples perfume.
- /gifts/hanukkah-fragrance-gifts/: 8 bottles, one for each night, lowest price first, from $17.95 (CK Free 3.4 oz $17.95, Peace Love & Juicy Couture 3.4 oz $20.95, Chrome Legend 4.2 oz $22.95, CK One 1.7 oz $24.95, Eternity 3.4 oz $29.95, Boss In Motion 3.0 oz $44.95, Clinique Happy 1.0 oz $49.95, Legend Spirit 1.7 oz $61.95). Hanukkah 2026 begins at sundown on Friday, December 4 and ends December 12. This is not the Secret Santa under-$30 list. In Motion, Happy, and Legend Spirit stay over $30. It does not call a scent a Hanukkah fragrance.
- /gifts/fragrance-gifts-for-new-mom/: 8 lighter women's and unisex bottles, from $20.95 (Eternity Air 3.4 oz $20.95, Burberry London 1.0 oz $21.95, CK Beauty 3.4 oz $23.95, CK One 1.7 oz $24.95, Boss Woman 3.0 oz $25.95, CK Everyone 3.3 oz $29.95, Green Tea 3.4 oz $31.95, Clinique Happy 1.0 oz $49.95). Christmas perfume gifts for mom is the $50-and-up list (Olympea, Dylan Blue, Eilish, Bright Crystal Absolu, La Vie Est Belle, Poême, Donna Born in Roma, Café Rose). The two pages share no bottle. The aunt page shares London, CK Beauty, Boss Woman, Green Tea, and Happy. This page keeps Eternity Air, CK One, and CK Everyone. The coworker page shares Eternity Air, CK One, Boss Woman, CK Everyone, and Green Tea. This page keeps London, CK Beauty, and Happy. It does not call a scent a new-mom perfume.
- /vs/eilish-vs-la-vie-est-belle/: Eilish 3.4 oz eau de parfum $68.95 vs La Vie Est Belle 1.0 oz eau de parfum $70.95. Notes are the stored retailer lines only: sugar, red berries, vanilla, cacao, and tonka against pear, iris, praline, vanilla, and tonka. The intro names the sizes and does not hardcode a dollar price. It points at the existing La Vie Est Belle vs Donna Born in Roma page instead of repeating that comparison. Title: "Eilish vs La Vie Est Belle: Which to Buy? From $68.95" (53).
Holiday copy runs through December 20, 2026. Each new gift page has ItemList (Product/AggregateOffer) and FAQPage JSON-LD, and a 1000×1500 pin in site/media/pins/. The vs page has Product/AggregateOffer and FAQPage JSON-LD. Inbound internal links: niece 75, nephew 78, his-and-hers 79, Hanukkah 81, new mom 76, Eilish vs La Vie Est Belle 24 (homepage holiday chips, the gifts hub, related gift pages, and brand, fragrance, and vs pages that share a bottle). CJ sids on the new gift pages are gifts-&lt;slug&gt;-grid and gifts-&lt;slug&gt;-also. The vs page uses cmp-eilish-vs-la-vie-est-belle-grid, -table, and -also.

**Skipped:** /gifts/perfume-gifts-for-granddaughter/. Women's bottles with a stored note line that are not already the niece daytime list or the new-mom light list collapse into the daughter sweet set (Olympea, Dylan Blue, Eilish, Bright Crystal Absolu, Donna Born in Roma) or the aunt classic set. A list of six or more would share five or more bottles with one of those pages. /gifts/cologne-gifts-for-grandson/. A list that stays off the grandpa page (CK Free, Chrome Legend, Eros Flame, Most Wanted, Le Beau, Coach, plus a unisex bottle) shares about six of eight bottles with the nephew page. Publishing both would be the same guide twice. No thin page was added.

**Titles/meta**
- "Long-Lasting Perfumes Under $50 Today: 7 Picks From $20.95" is now "Best Long-Lasting Perfumes Under $50: 7 Picks From $20.95" (57). The roundup title was missing Best. Adding Best dropped the Today candidate because that string no longer fit in 60 characters. The price lead stayed.
- "Woody Perfumes Under $50 Today: 5 Picks From $21.95" is now "Best Woody Perfumes Under $50 Today: 5 Picks From $21.95" (56). Same Best prefix. The price lead stayed.
- Afnan 9PM is priced at $39.99 in today's deals.json. The rebuilt title is "Best Jean Paul Gaultier Ultra Male Dupe: Afnan 9PM $39.99" (57). The meta now says "$39.99 for 3.4 oz. at Perfumania today" (139). The previous HTML said there was no live retailer price.
- The unisex page is the two bottles still in the deals file. Title "Unisex Fragrance Deals: From $24.95 (64% Off)" (45). Meta "2 authentic unisex fragrance deals: CK One $24.95, CK Everyone Unisex Fragrance $29.95. Up to 64% off at authorized retailers. Checked Oct 27, 2026." (148). H24 is not named.
- Best, vs, and dupe title fit() now try a price-bearing fallback before the no-price candidate. Titles that already fit were left on the earlier candidate. The three dupes with no stored price stay without a dollar: Armaf Club de Nuit Iconic, Armaf Club de Nuit Woman, and Lattafa Al Nashama Caprice.
- New gift titles: "Perfume gifts for niece: From $20.95 | ScentDealsDaily" (54), "Cologne gifts for nephew: From $22.95 | ScentDealsDaily" (55), "His and hers fragrance gifts: From $21.95 | ScentDealsDaily" (59), "Hanukkah fragrance gifts: From $17.95 | ScentDealsDaily" (55), "Fragrance gifts for new mom: From $20.95 | ScentDealsDaily" (58). Metas are 150, 145, 142, 140, and 153 characters. **All titles are ≤60. All metas are 70–160.**

**Checks (local build on the 13:05Z data):** 169 HTML pages (166 in the sitemap + noindex /subscribed/ + noindex 404 + noindex gift alias), all 501 JSON-LD blocks parse, 0 broken internal links, 0 github.io links, no duplicate titles or descriptions, all titles ≤60, all metas 70–160 characters, every canonical and og:url on https://scentdealsdaily.com. 1,760 Offer prices sitewide match a deals.json deal price, the other retailer's comp, a gifts-catalog price, or a dupe price or comp. sitemap.xml (166 URLs), llms.txt and feed.xml (88 items) include the 6 new pages, and the feed and sitemap parse as XML. CNAME is scentdealsdaily.com. Both Google verification tags, the Pinterest and Impact tags, the Cloudflare beacon, the Brevo form, and CJ sids are intact. Five new gift pins use the existing 1000×1500 template. No new script and no new image above the fold. weekly-email.yml and send_weekly_email.py weren't touched. No script fetched a CJ or other affiliate tracking URL; the build only string-checks those links. IndexNow is still the daily.yml step that runs on every push to main.

**Deploy:** optimizer commit a66bb4b is on main. Push-triggered daily-refresh run 40535353639 (head a66bb4b, https://github.com/Aministan/scentdealsdaily/actions/runs/40535353639) passed build and deploy. The bot committed 6b4267e "daily refresh" (data stamped 2026-10-27T15:52:56Z: still 43 deals, same ids). Three prices moved: Azzaro Cologne 3.4 oz $25.95 to $17.95 at FragranceShop, Versace Pour Homme 1.0 oz $45.95 to $49.99 at Perfumania, and Tom Ford Café Rose 3.4 oz $196.95 to $199.99 at Perfumania. None of those three bottles is on the five new gift pages or the new vs page, so those from-prices are unchanged. The boss gift title on the live site is now "Fragrance gifts for boss: From $46.95 | ScentDealsDaily" because Wood Neroli at $46.95 is the lowest bottle still on that list. The six new URLs returned 200 on https://scentdealsdaily.com right after that deploy, and the live sitemap, llms.txt, and feed.xml include them. The homepage holiday chips and the gifts hub link the five new gift pages. Live titles match the built titles, canonicals and og:url stay on https://scentdealsdaily.com, and each new gift page has FAQPage plus ItemList JSON-LD. The vs page has FAQPage plus Product/AggregateOffer. This follow-up commit is only the log. No affiliate tracking URL was fetched: the live check requested only https://scentdealsdaily.com URLs and did not follow redirects.

**Open:** no affiliate click or sale data is in the repo. 3 dupes are unpriced (Club de Nuit Iconic, Club de Nuit Woman, Al Nashama Caprice). CK Defy is not a live deal, so its vs page stays off. H24 is not a live deal, so its vs page, brand page, and fragrance URL stay off until it returns. Azzaro Cologne, Burberry Touch, Burberry Hero, Bottled No. 6, and Romance still have conflicting or missing notes. Vs and gift-guide pages drop a bottle that stops being a deal. A roundup URL can 404 if it falls under 3 live picks. Owner-only: resubmit the sitemap if Search Console has not picked up the new URLs, and the affiliate applications (CJ, Rakuten, Awin, and brand-by-brand Impact) still have to be finished in those dashboards.

## 2026-10-28 (Wed) — luxury gifts under $100

**Deals file:** data/deals.json stamped 2026-10-27T16:37:34Z, 43 live deals. Prices on the new page are that file's checked prices. No price was typed into the generator.

**Added:** /gifts/luxury-fragrance-gifts-under-100/. 7 single bottles whose checked compare-at is $120 or more and whose checked price is under $100, lowest price first: The Most Wanted Parfum $53.95/$120, Dylan Blue Pour Femme $64.95/$120, Le Beau $75.95/$130, Poême $83.95/$126, Donna Born in Roma $94.95/$145, Bottled No. 6 $95.95/$139, Burberry Hero $99.95/$137. Same `min_was` 120 rule as luxury fragrance gifts, plus `max_price` 100 and `exclude_set`. Bottles at $100 and up stay on luxury fragrance gifts (Uomo Born in Roma Intense $117.95, Mefisto $189.95, Café Rose $199.99). The $110 compare-at bottles stay on the gendered luxury pages (Uomo Born in Roma $91.95, Bright Crystal Absolu $69.95). No existing /gifts/ or /best/ page was a luxury list capped at today's price under $100. Title "Luxury fragrance gifts under $100: From $53.95" (46). Meta 146 characters. ItemList and FAQPage JSON-LD. Pin site/media/pins/luxury-fragrance-gifts-under-100.png, 1000×1500. Linked from the /gifts/ hub, the three luxury pages, and the luxury deals roundup. Sitemap includes the URL. CJ sids are gifts-luxury-fragrance-gifts-under-100-grid and -also.

**Skipped:** /gifts/luxury-unisex-fragrance-gifts/. The deals file has 2 unisex bottles, CK One $24.95 (compare-at $59) and CK Everyone $29.95 (compare-at $84). Neither meets the luxury compare-at floor of $110 or $120. Hermès H24 is not a live deal. The gift catalog has no unisex row. That is 2 bottles, short of 6. /unisex/ already lists those two. No thin page was added.

## 2026-10-29 (Thu) — holiday gift guides

**Deals file:** data/deals.json stamped 2026-10-28T17:09:47Z, 42 live deals. Prices on the new pages are that file's checked prices. No price was typed into the generator. None of these URLs were on origin/main.

**Added (4, config `gift_guides`, so they survive the rebuild)**
- /gifts/perfume-gifts-for-granddaughter/: 7 women's perfumes, from $21.95 (London 1.0 oz $21.95, Boss Woman 3.0 oz $25.95, Eilish No. 2 3.4 oz $34.95, Olympea 1.7 oz $59.95, Eilish 3.4 oz $68.95, La Vie Est Belle 1.0 oz $70.95, Poême 3.4 oz $83.95). Shares 3 with niece and 4 with daughter. Keeps Boss Woman, Olympea, Eilish, and La Vie Est Belle, which the niece list does not.
- /gifts/cologne-gifts-for-grandson/: 7 men's colognes, from $17.95 (CK Free 3.4 oz $17.95, Chrome Legend 4.2 oz $22.95, Weekend 1.7 oz $23.95, In Motion 3.0 oz $44.95, Most Wanted 1.7 oz $53.95, Stronger With You Intensely 1.7 oz $70.95, Uomo Born in Roma Intense 3.4 oz $117.95). Shares 3 with nephew and 1 with grandpa.
- /gifts/cologne-gifts-for-new-dad/: 6 bottles, from $17.95 (CK Free 3.4 oz $17.95, CK One 1.7 oz $24.95, CK Everyone 3.3 oz $29.95, Bottled Unlimited 3.3 oz $31.95, Coach 2.0 oz $68.95, Uomo Born in Roma Intense 3.4 oz $117.95). Cologne gifts for dad stays every men's cologne at $50 or more. This list keeps four bottles under that floor. Shares 2 with the uncle list and 2 with the grandson list.
- /gifts/perfume-gifts-for-mom-under-50/: 6 women's perfumes under $50, from $20.95 (Eternity Air 3.4 oz $20.95, CK Beauty 3.4 oz $23.95, Eternity 3.4 oz $29.95, Green Tea 3.4 oz $31.95, Eilish No. 2 3.4 oz $34.95, Clinique Happy 1.0 oz $49.95). `max_price` 50. Shares no bottle with Christmas perfume gifts for mom. Leaves off Touch and Romance, which have no note line.

Each page has ItemList and FAQPage JSON-LD, a 1000×1500 pin, a hub link, homepage holiday chip, and related-guide links. Sitemap, llms.txt, and feed.xml include the URLs.

**Skipped:** /gifts/fragrance-gifts-for-teen-girl/ and /gifts/cologne-gifts-for-teen-boy/. Noted women's bottles under $40 are the perfume-gifts-for-her-under-40 list minus Touch and Romance, which have no note line. Noted men's bottles under $50 are cologne gifts for him under $50 minus Azzaro Cologne, whose listing copy conflicts. A longer teen-boy list collapses into cologne gifts for son or nephew. /gifts/fragrance-gifts-for-teens/ already covers the mixed under-$40 set. /gifts/fragrance-gifts-for-couples/ and a combined in-laws page. His-and-hers, perfume gifts for mother-in-law, and cologne gifts for father-in-law are already on main. A new page would be those lists again. No thin page was added.

## 2026-10-29 (Thu) — Christmas dad, teens, stepdad, couples

**Deals file:** data/deals.json stamped 2026-10-29T00:16:05Z, 42 live deals. muse_deals.json was not changed. No price was typed into the generator. data/deals.json was not edited.

**Added (5, config `gift_guides`, so they survive the rebuild)**
- /gifts/christmas-cologne-gifts-for-dad/: 6 men's colognes at $50 or more, from $61.95 (Legend Spirit 1.7 oz $61.95 at Perfumania, Acqua di Gio 3.4 oz $66.95, Le Beau 4.2 oz $75.95, Uomo Born in Roma 1.7 oz $91.95, Uomo Born in Roma Intense 3.4 oz $117.95, Mefisto 3.4 oz $189.95). `min_price` 50 plus curated ids. Cologne gifts for dad stays every men's cologne at $50 or more, including Eros, Most Wanted, Coach, Stronger With You Intensely, and the three bottles with no note line (Wanted by Night, Bottled No. 6, Burberry Hero). This page leaves those off. Shares 3 with father-in-law and 4 with husband. Christmas perfume gifts for mom stays the women's $50-and-up list. The two pages share no bottle.
- /gifts/cologne-gifts-for-teen-boys/: 6 bottles under $40, from $17.95 (CK Free 3.4 oz $17.95, Chrome Legend 4.2 oz $22.95, Weekend 1.7 oz $23.95, CK One 1.7 oz $24.95, CK Everyone 3.3 oz $29.95, Bottled Unlimited 3.3 oz $31.95). `max_price` 40, men's and unisex, curated ids. Azzaro Cologne stays off because its listing copy names no notes. Shares 3 with son and nephew, 4 with uncle and new dad. Keeps CK Free, CK One, and CK Everyone, which the son list does not. The mixed teens page still keeps the women's bottles this page leaves off.
- /gifts/perfume-gifts-for-teen-girls/: 6 women's perfumes, from $20.95 (Peace Love & Juicy Couture 3.4 oz $20.95, Boss Woman 3.0 oz $25.95, Eternity 3.4 oz $29.95, Eilish No. 2 3.4 oz $34.95, Dylan Blue Pour Femme 3.4 oz $64.95, Eilish 3.4 oz $68.95). Curated ids. Dylan Blue and Eilish are over the mixed teens cap, so they stay off fragrance gifts for teens. Shares 4 with sister and niece, 3 with daughter. Keeps Peace Love & Juicy Couture, Boss Woman, and Eternity, which the daughter list does not.
- /gifts/cologne-gifts-for-stepdad/: 6 bottles, from $29.95 (CK Everyone 3.3 oz $29.95, Eros Flame 1.7 oz $45.95, Most Wanted 1.7 oz $53.95, Le Beau 4.2 oz $75.95, Uomo Born in Roma Intense 3.4 oz $117.95, Mefisto 3.4 oz $189.95). Shares no bottle with father-in-law or uncle. Shares 3 with Christmas cologne gifts for dad and 3 with brother.
- /gifts/fragrance-gifts-for-couples/: 2 house pairs, 4 separate bottles, from $17.95 (CK Free 3.4 oz $17.95 with Eternity 3.4 oz $29.95, Eros Flame 1.7 oz $45.95 with Bright Crystal Absolu 3.0 oz $69.95). Not boxed sets. Shares no bottle with his and hers fragrance gifts, which keeps the Burberry, Hugo Boss, Eros/Dylan Blue, and Uomo/Donna pairs.

Each page has ItemList (Product/Offer) and FAQPage JSON-LD, a canonical on https://scentdealsdaily.com/gifts/<slug>/, a 1000×1500 pin, a hub link, a homepage holiday chip, and chips to the related guides. Sitemap, llms.txt, and feed.xml include the URLs.

**Skipped:** /gifts/cologne-gifts-for-him-under-30/. Noted bottles under $30 are CK Free, Chrome Legend, Weekend, CK One, and CK Everyone. Those five are already on the new teen-boys page, which adds only Bottled Unlimited. Azzaro Cologne is still the extra men's bottle under $30, and its listing copy names no notes. /gifts/fragrance-gifts-for-her-under-25/. Four women's bottles are under $25 (Peace Love & Juicy Couture, Eternity Air, London, CK Beauty). All four are already the start of perfume gifts for her under $30, and all four are on perfume gifts for niece. /gifts/perfume-gifts-for-stepmom/. A six-bottle list that stays off the mother-in-law page shares four or five bottles with perfume gifts for sister or best friend. That is the teen-girl list again. No thin page was added.

**Titles/meta**
- "La Vie Est Belle vs Donna Born in Roma Compared: From $70.95" (60) is now "La Vie Est Belle vs Donna Roma: Which to Buy? From $70.95" (57). Meta now leads with the buy choice: "Buy the praline gourmand or the jasmine vanilla. La Vie Est Belle vs Donna Born in Roma: $70.95 (1.0 oz) vs $94.95 (1.7 oz). Checked Oct 29, 2026." (146). The H1 stays the full comparison name.
- "Dylan Blue vs Bright Crystal Absolu Compared: From $64.95" (57) is now "Dylan Blue vs Crystal Absolu: Which to Buy? From $64.95" (55). Meta: "Buy the apple-rose perfume or the peony-amber one. Dylan Blue vs Bright Crystal Absolu: $64.95 (3.4 oz) vs $69.95 (3.0 oz). Checked Oct 29, 2026." (145).
- "Acqua di Gio vs Versace Pour Homme Compared: From $49.99" (56) is now "Acqua di Gio vs Pour Homme: Which to Buy? From $49.99" (53). Meta: "Buy the aquatic classic or the citrus-herbal cologne. Acqua di Gio vs Versace Pour Homme: $66.95 (3.4 oz) vs $49.99 (1.0 oz). Checked Oct 29, 2026." (147).
- "Best Vanilla & Sweet Fragrance Deals: 11 Picks From $45.95" (58) is now "Best Sweet Vanilla Deals to Buy Today: 11 Picks From $45.95" (59). Meta: "Sweet vanilla perfume and cologne to buy. 11 picks from $45.95 (Versace Eros Flame Cologne), all 15%+ off. Checked Oct 29, 2026." (128).
- "Creed Aventus Dupe: Armaf Club de Nuit Intense Man $39.99" (57) is now "Best Aventus Dupe: Armaf Club de Nuit Intense Man $39.99" (56). The meta still names Creed Aventus and the $39.99 Perfumania price.

**Checks:** local build on the 2026-10-29T00:16:05Z deals file. Sitemap 174 URLs (was 169). New gift titles are 44, 58, 59, 56, and 58 characters. The five changed titles are 57, 55, 53, 59, and 56. Metas on those pages are 70–160. CNAME is scentdealsdaily.com. Both Google verification tags stay on the homepage. No new JavaScript. Gift cards stay lazy-loaded with explicit image sizes. data/deals.json and muse_deals.json were not edited. No request was made to a CJ, Awin, Rakuten, or /go tracking URL.

**Deploy:** optimizer commit 9a87402 is on main. Push-triggered daily-refresh run 40904131969 (head 9a87402, https://github.com/Aministan/scentdealsdaily/actions/runs/40904131969) passed build and deploy. The bot committed c55a750 "daily refresh" during that job. After that deploy, these URLs returned 200 on https://scentdealsdaily.com and are in the live sitemap (174 URLs): /gifts/christmas-cologne-gifts-for-dad/, /gifts/cologne-gifts-for-teen-boys/, /gifts/perfume-gifts-for-teen-girls/, /gifts/cologne-gifts-for-stepdad/, /gifts/fragrance-gifts-for-couples/. The live Christmas dad title is still "Christmas cologne gifts for dad: From $61.95", with canonical https://scentdealsdaily.com/gifts/christmas-cologne-gifts-for-dad/ and ItemList plus FAQPage JSON-LD. IndexNow during the workflow: api.indexnow.org 200 and yandex.com/indexnow 200 for 174 sitemap URLs. A follow-up ping of the 5 new pages, the 3 retitled comparisons, the vanilla roundup, the Aventus dupe, and the homepage also returned 200 from both endpoints (11 URLs). The live check requested only https://scentdealsdaily.com URLs and did not follow redirects.

## 2026-10-30 (Fri) — holiday gift guides

**Deals file:** data/deals.json stamped 2026-10-30T13:14:43Z, 42 live deals. Prices on the new pages are that file's checked prices. No price was typed into the generator. data/deals.json was not edited. muse_deals.json is byte-identical to the file attached for this run (sha256 9fbb4705b29545a5209f1bc75ccce9a1aa4fe9bdc55a5c987e07957bc88c03a7). Nothing new to merge.

**Added (5, config `gift_guides`, so they survive the rebuild)**
- /gifts/perfume-gifts-for-stepmom/: 6 women's perfumes, from $20.95 (Eternity Air 3.4 oz $20.95, Eilish No. 2 3.4 oz $34.95, Olympea 1.7 oz $59.95, Dylan Blue Pour Femme 3.4 oz $64.95, Poeme 3.4 oz $83.95, Cafe Rose 3.4 oz $199.99). Shares only Poeme with perfume gifts for mother-in-law. Keeps Eternity Air and Dylan Blue, which the daughter-in-law list does not.
- /gifts/christmas-perfume-gifts-for-wife/: 6 women's perfumes, from $31.95 (Green Tea 3.4 oz $31.95, Eilish No. 2 3.4 oz $34.95, Dylan Blue 3.4 oz $64.95, Eilish 3.4 oz $68.95, Bright Crystal Absolu 3.0 oz $70.95, Cafe Rose 3.4 oz $199.99). Shares 3 with perfume gifts for wife (Green Tea, Bright Crystal Absolu, Cafe Rose). Leaves off CK One, Romance, Eternity, Clinique Happy, Olympea, La Vie Est Belle, Poeme, and Donna Born in Roma. Keeps Green Tea and Eilish No. 2, which are under the Christmas-mom floor of $50.
- /gifts/perfume-gifts-for-daughter-in-law/: 6 women's perfumes, from $31.95 (Green Tea 3.4 oz $31.95, Eilish No. 2 3.4 oz $34.95, Olympea 1.7 oz $59.95, Eilish 3.4 oz $68.95, Poeme 3.4 oz $83.95, Cafe Rose 3.4 oz $199.99). Shares 3 with perfume gifts for daughter and 2 with perfume gifts for mother-in-law. Leaves off Dylan Blue, Bright Crystal Absolu, La Vie Est Belle, and Donna Born in Roma.
- /gifts/cologne-gifts-for-son-in-law/: 6 bottles, from $17.95 (CK Free 3.4 oz $17.95, Weekend 1.7 oz $23.95, CK Everyone 3.3 oz $29.95, Bottled Unlimited 3.3 oz $31.95, Eros 1.7 oz $51.95, Uomo Born in Roma Intense 3.4 oz $117.95). Shares no bottle with cologne gifts for father-in-law. Shares 3 with cologne gifts for son. Keeps Eros and Uomo Born in Roma Intense, which are over the teen-boys cap.
- /gifts/christmas-cologne-gifts-for-husband/: 6 men's colognes, from $44.95 (In Motion 3.0 oz $44.95, Most Wanted 1.7 oz $53.95, Stronger With You Intensely 1.7 oz $70.95, Le Beau 4.2 oz $75.95, Uomo Born in Roma Intense 3.4 oz $117.95, Mefisto 3.4 oz $189.95). Shares 3 with cologne gifts for husband and 3 with Christmas cologne gifts for dad. In Motion is under $50, so it stays off cologne gifts for dad. Shares only Uomo Born in Roma Intense with cologne gifts for son-in-law.

Each page has ItemList (Product/Offer) and FAQPage JSON-LD, a canonical on https://scentdealsdaily.com/gifts/<slug>/, a 1000×1500 pin, a hub link, a homepage holiday chip, and chips to the related guides. Sitemap and llms.txt include the URLs.

**Skipped:** /gifts/cologne-gifts-for-him-under-30/. Noted bottles under $30 are CK Free, Chrome Legend, Weekend, CK One, and CK Everyone. Those five are already on cologne gifts for teen boys, which adds only Bottled Unlimited at $31.95. Azzaro Cologne is still the extra men's bottle under $30, and its listing copy names no notes. /gifts/perfume-gifts-for-her-under-25/. Four women's bottles are under $25 (Peace Love & Juicy Couture, Eternity Air, London, CK Beauty). All four already open perfume gifts for her under $30 and perfume gifts for niece. No thin page was added.

**Titles/meta**
- "Fragrance gifts for him: From $17.95 | ScentDealsDaily" is now "2026 Holiday Cologne Gift Deals for Him: From $17.95" (52). Meta: "Holiday 2026 cologne gift deals for him. 12 men's bottles from $17.95 (Calvin Klein Free Cologne), up to 74% off. Checked Oct 30, 2026." (135).
- "Fragrance gifts for her: From $20.95 | ScentDealsDaily" is now "2026 Holiday Perfume Gift Deals for Her: From $20.95" (52). Meta: "Holiday 2026 perfume gift deals for her. 12 women's bottles from $20.95 (Peace Love & Juicy Couture Perfume), up to 76% off. Checked Oct 30, 2026." (146).
- "Fragrance gifts under $50: From $17.95 | ScentDealsDaily" is now "Fragrance Gift Deals Under $50 (2026): From $17.95" (50). Meta: "Holiday 2026 fragrance gift deals under $50. 12 bottles from $17.95 (Calvin Klein Free Cologne), up to 76% off. Checked Oct 30, 2026." (133).
- "Men's Cologne Deals: From $17.95 (74% Off) | ScentDealsDaily" is now "Holiday Men's Cologne Gift Deals 2026: From $17.95 (74% Off)" (60). Meta: "21 men's cologne gift deals for the 2026 holidays, from $17.95 (Calvin Klein Free Cologne), up to 74% off. Checked Oct 30, 2026." (128).
- "Women's Perfume Deals: From $20.95 (76% Off)" is now "Holiday Women's Perfume Deals 2026: From $20.95 (76% Off)" (57). Meta: "19 women's perfume gift deals for the 2026 holidays, from $20.95 (Peace Love & Juicy Couture Perfume), up to 76% off. Checked Oct 30, 2026." (139).

**Checks:** local build on the 2026-10-30T13:14:43Z deals file. Sitemap 179 URLs (was 174). New gift titles are 56, 45, 46, 59, and 48 characters. The five changed titles are 52, 52, 50, 60, and 57. All titles are ≤60. All metas are 70–160. No duplicate titles or descriptions. CNAME is scentdealsdaily.com. Both Google verification tags stay on the homepage. No new JavaScript. Gift cards stay lazy-loaded. data/deals.json and muse_deals.json were not edited. No request was made to a CJ, Awin, Rakuten, or /go tracking URL.

**Deploy:** optimizer commit 970243a is on origin/main. Push-triggered daily-refresh run 41083697746 (head 970243a, https://github.com/Aministan/scentdealsdaily/actions/runs/41083697746) passed build and deploy. The bot committed 21bcb82 "daily refresh" (data stamped 2026-10-30T15:46:01Z: still 42 deals, same ids, no price changes). After that deploy these URLs returned 200 on https://scentdealsdaily.com, with canonicals on https://scentdealsdaily.com and ItemList plus FAQPage JSON-LD, and they are in the live sitemap (179 URLs): /gifts/perfume-gifts-for-stepmom/, /gifts/christmas-perfume-gifts-for-wife/, /gifts/perfume-gifts-for-daughter-in-law/, /gifts/cologne-gifts-for-son-in-law/, /gifts/christmas-cologne-gifts-for-husband/. Live titles match the built titles, including the five retitled hubs. IndexNow during the workflow: api.indexnow.org 200 and yandex.com/indexnow 200 for 179 sitemap URLs. A follow-up ping of the 5 new pages, the 5 retitled pages, the gifts hub, and the homepage also returned 200 from both endpoints (12 URLs). The live check requested only https://scentdealsdaily.com URLs and did not follow redirects.

## 2026-10-31 (Sat) — holiday gift guides

**Deals file:** data/deals.json stamped 2026-10-31T14:34:35Z, 51 live deals. Prices on the new pages are that file's checked prices. No price was typed into the generator. data/deals.json was not edited.

**Muse.ai deals:** muse_deals.json is byte-identical to the file attached for this run (56 rows, sha256 9fbb4705b29545a5209f1bc75ccce9a1aa4fe9bdc55a5c987e07957bc88c03a7). Nothing new to merge. Still skipped: every eBay seller, Walmart (PerfumesAmerica), Nordstrom Rack, and the Sephora reference row. Ulta rows stay compare prices already on the bottles we sell. No prices were invented.

**Added (5, config `gift_guides` and `vs`, so they survive the rebuild)**
- /gifts/classic-cologne-gifts/: 6 bottles, from $24.95 (CK One 1.7 oz $24.95 at Perfumania, Cool Water 4.2 oz $39.99 at FragranceNet, Versace Pour Homme 1.0 oz $49.99, CK One 6.7 oz $50.99 at FragranceNet, Eternity for men 3.3 oz $51.99 at FragranceNet, Acqua di Gio 3.4 oz $66.95). Shares 2 with cologne gifts for boyfriend (Pour Homme and Acqua di Gio) and shares no bottle with Christmas cologne gifts for boyfriend. Cool Water, men's Eternity, and the 6.7 oz CK One have no note line, because the FragranceNet excerpt names the size and the price and does not name notes.
- /gifts/christmas-cologne-gifts-for-boyfriend/: 6 bottles, from $17.95 (CK Free 3.4 oz $17.95, Chrome Legend 4.2 oz $22.95, Weekend 1.7 oz $23.95, Boss In Motion 3.0 oz $44.95, CK Everyone 6.7 oz $56.99 at FragranceNet, Burberry Touch for men 3.3 oz $57.99 at FragranceNet). Shares no bottle with cologne gifts for boyfriend or with classic cologne gifts. Shares 3 with cologne gifts for teen boys (CK Free, Chrome Legend, Weekend) and leaves off that page's CK One 1.7 oz, CK Everyone 3.3 oz, and Bottled Unlimited.
- /gifts/christmas-perfume-gifts-for-girlfriend/: 6 women's perfumes, from $27.95 (Touch for women 1.7 oz $27.95, Green Tea 3.4 oz $31.95, Obsession 3.3 oz $40.99 at FragranceNet, Happy 3.4 oz $57.99 at FragranceNet, Euphoria 3.3 oz $83.99 at FragranceNet, Light Blue 3.3 oz $91.99 at FragranceNet). Shares no bottle with perfume gifts for girlfriend, which keeps the 1.0 oz Happy. Shares Green Tea with Christmas perfume gifts for wife. Shares the 3.4 oz Happy, Euphoria, and Light Blue with Christmas perfume gifts for mom, and leaves Touch, Green Tea, and Obsession off that page because they are under its floor.
- /vs/cool-water-vs-acqua-di-gio/: Cool Water 4.2 oz eau de toilette $39.99 at FragranceNet vs Acqua di Gio 3.4 oz eau de toilette $66.95. Cool Water's note line is the one already on the Davidoff brand guide (mint, sea water, sandalwood, cedar). Acqua di Gio's note line is the one already stored on Acqua di Gio vs Versace Pour Homme. The FragranceNet excerpt does not name notes. Title: "Buy Cool Water or Acqua di Gio: Which to Buy? From $39.99" (57).
- /vs/light-blue-vs-clinique-happy/: Light Blue 3.3 oz eau de toilette $91.99 at FragranceNet vs Clinique Happy 3.4 oz eau de parfum $57.99 at FragranceNet. This is not the 1.0 oz Happy on Clinique Happy vs Green Tea. Light Blue's note line is the one already on the Dolce & Gabbana brand guide (apple, Sicilian lemon, cedar, white rose). Happy's note line is the Perfumania copy already stored for this scent. Title: "Buy Light Blue or Happy: Which to Buy? From $57.99" (50).

Each gift page has ItemList (Product/Offer) and FAQPage JSON-LD, a canonical on https://scentdealsdaily.com/gifts/<slug>/, a 1000×1500 pin, a hub link, a homepage holiday chip, and chips to the related guides. Each vs page has Product/Offer and FAQPage JSON-LD and a canonical on https://scentdealsdaily.com/vs/<slug>/. Sitemap, llms.txt, and feed.xml include the five URLs. Inbound HTML pages: classic 88, Christmas boyfriend 86, Christmas girlfriend 87, Cool Water vs Acqua di Gio 28, Light Blue vs Happy 28.

**Skipped:** a separate best fresh/aquatic cologne roundup. /best/fresh-citrus-cologne-deals/ already lists Acqua di Gio, CK One, CK Everyone, Versace Pour Homme, and Legend Spirit. Cool Water was not added to that roundup, because the FragranceNet product excerpt does not name notes and the roundup only keeps a bottle whose retailer description names them. Publishing a second aquatic page would repeat that fresh list. /gifts/christmas-cologne-gifts-for-boyfriend/ was not a copy of /gifts/cologne-gifts-for-boyfriend/: the everyday page is the fresh and vanilla men's list from $30 up to $150, and the Christmas page shares no bottle with it.

**Titles/meta**
- "Unisex Fragrance Deals: From $24.95 (64% Off)" (48) is now "Holiday Unisex Fragrance Gifts 2026: From $24.95 (64% Off)" (58). Meta: "4 unisex fragrance gift deals for the 2026 holidays, from $24.95 (Calvin Klein CK One), up to 64% off. Checked Oct 31, 2026." (124).
- "Versace Eros vs Eros Flame: Which to Buy? From $45.95" (54) is now "Buy Eros or Eros Flame: Which to Buy? From $45.95" (49). Meta: "Buy the minty sweet cologne or the warmer pepper one. Versace Eros vs Eros Flame: $51.95 (1.7 oz) vs $45.95 (1.7 oz). Checked Oct 31, 2026." (139).
- "CK One vs CK Everyone: Which to Buy? From $24.95" (48) is now "Buy CK One or Everyone: Which to Buy? From $24.95" (49). Meta: "Buy the citrus classic or the orange-tea flanker. CK One vs CK Everyone: $24.95 (1.7 oz) vs $29.95 (3.3 oz). Checked Oct 31, 2026." (130).
- "CK Eternity vs Eternity Air: Which to Buy? From $20.95" (54) is now "Buy Eternity or Eternity Air: Which to Buy? From $20.95" (55). Meta: "Buy the green floral or the lighter daytime flanker. CK Eternity vs Eternity Air: $29.95 (3.4 oz) vs $20.95 (3.4 oz). Checked Oct 31, 2026." (139).
- "Green Tea vs Eternity Air: Which to Buy? From $20.95" (52) is now "Buy Green Tea or Eternity Air: Which to Buy? From $20.95" (56). Meta: "Buy the tea-citrus perfume or the grapefruit one. Green Tea vs Eternity Air: $31.95 (3.4 oz) vs $20.95 (3.4 oz). Checked Oct 31, 2026." (134).

**Checks:** local build on the 2026-10-31T14:34:35Z deals file. Sitemap 197 URLs (was 192). New gift titles are 52, 50, and 51 characters. The two new vs titles are 57 and 50. The five changed titles are 58, 49, 49, 55, and 56. All titles are ≤60. All metas are 70–160. No duplicate titles or descriptions. Every Offer price on the five new pages is a deals.json price or comp. CNAME is scentdealsdaily.com. Both Google verification tags stay on the homepage. No new JavaScript. Gift cards stay lazy-loaded. data/deals.json and muse_deals.json were not edited. No request was made to a CJ, Awin, Rakuten, or /go tracking URL.

**Deploy:** this push triggers daily-refresh (refresh + build + IndexNow + Pages). Live confirmation is added after that run finishes.

## 2026-11-01 (Sun) — daily optimization pass

**Refresh status:** site live on the custom domain before this pass. origin/main was b841dc4 "daily refresh" after PR #34 (Cyber Monday, Christmas cologne gifts for him, Christmas perfume gifts for her). data/deals.json is stamped 2026-11-01T00:12:51Z: 51 live deals (26 FragranceShop, 15 Perfumania, 10 FragranceNet). This pass did not re-fetch prices. The push triggers daily-refresh.

**Muse.ai deals:** muse_deals.json is byte-identical to the file attached for this run (56 rows, sha256 9fbb4705b29545a5209f1bc75ccce9a1aa4fe9bdc55a5c987e07957bc88c03a7). Nothing new to merge. Sellers in the file are Ulta, Nordstrom Rack, eBay, Sephora (reference), and Walmart (PerfumesAmerica). Still skipped: every eBay seller, Walmart (PerfumesAmerica), Nordstrom Rack, and the Sephora reference row. Ulta rows stay compare prices already on the bottles we sell. No FragranceShop, Perfumania, or Amazon rows. No prices were invented.

**New pages (5, data-driven so they survive the rebuild)**
- /gifts/best-selling-colognes-2026/: config `gift_guides`, 6 men's colognes people still ask for by name, lowest price first, from $39.99 (Cool Water 4.2 oz $39.99 at FragranceNet, Eros Flame 1.7 oz $45.95, Eros 1.7 oz $51.95, The Most Wanted Parfum 1.7 oz $53.95, Acqua di Gio 3.4 oz $66.95, Le Beau 4.2 oz $75.95). Not a sales chart. The intro says we do not have unit sales. Shares 2 with classic cologne gifts (Cool Water, Acqua di Gio) and 3 with cologne gifts for husband (Eros, Acqua di Gio, Le Beau). Keeps Eros Flame and The Most Wanted, which the husband list does not. Cool Water has no note line, because the FragranceNet excerpt names the size and the price and does not name notes. Title: "Buy Best-Selling Colognes 2026: From $39.99" (43).
- /gifts/best-selling-perfumes-2026/: config `gift_guides`, 6 women's perfumes people still ask for by name, from $20.95 (Peace Love & Juicy Couture 3.4 oz $20.95, Eternity 3.4 oz $29.95, Dylan Blue Pour Femme 3.4 oz $64.95, Eilish 3.4 oz $68.95, La Vie Est Belle 1.0 oz $70.95, Light Blue 3.3 oz $91.99 at FragranceNet). Not a sales chart. Shares 2 with perfume gifts for wife (Eternity, La Vie Est Belle) and 1 with Christmas perfume gifts for girlfriend (Light Blue). Light Blue has no note line on the card. The apple, lemon, cedar, and white rose line stays the one already on the Dolce & Gabbana brand guide, used on Light Blue vs Clinique Happy. Title: "Buy Best-Selling Perfumes 2026: From $20.95" (43).
- /gifts/christmas-gift-sets-under-50/: built with the other boxed-set pages from the gift catalog, 6 sets under $50, from $31.95 (Perry Ellis 360 miniature set $31.95, Jennifer Lopez Live Luxe $31.95, Guess Girl $32.95, Calvin Klein 4-piece miniature set $47.95, Red Wood $48.95, Lattafa Yara $49.95). Holiday gift sets still lists every boxed set under $75, so these six also sit there. Sets at $50 up to $75 stay only on that page. Sets at $75 and up stay on gift sets. Title: "Buy Christmas Gift Sets Under $50: From $31.95" (46).
- /vs/eros-vs-acqua-di-gio/: config `vs`. Eros 1.7 oz eau de toilette $51.95 at FragranceShop vs Acqua di Gio 3.4 oz eau de toilette $66.95 at FragranceShop. Eros's note line is the one already stored on Le Beau vs Versace Eros (mint, green apple, lemon; tonka bean, ambroxan; vanilla, cedar, vetiver). Acqua di Gio's note line is the one already stored on Acqua di Gio vs Versace Pour Homme. Not a wear-time test. Title: "Buy Eros or Acqua di Gio: Which to Buy? From $51.95" (51).
- /black-friday-fragrance-deals-under-30/: same generator path as the other Black Friday landings, 14 single bottles under $30, largest discount first, from $17.95. Men's, women's, and unisex. Secret Santa fragrances under $30 is the gift-exchange list of regular bottles under $30, lowest price first. Best fragrance deals under $30 ranks that budget by price per ounce. This page is the Black Friday list. A bottle at $30 or more drops off on the next rebuild. Title: "Black Friday Deals Under $30: From $17.95" (41).

Each gift page has ItemList (Product/Offer) and FAQPage JSON-LD, a canonical on https://scentdealsdaily.com/gifts/<slug>/, a 1000×1500 pin, a hub link, a homepage holiday chip, and chips on the related guides. The vs page has Product/Offer and FAQPage JSON-LD and a canonical on https://scentdealsdaily.com/vs/eros-vs-acqua-di-gio/. The Black Friday under-$30 page has ItemList and FAQPage, a canonical on https://scentdealsdaily.com/black-friday-fragrance-deals-under-30/, and links from the gift nav, the Black Friday note, the homepage chip row, Cyber Monday, and the gifts hub. Sitemap (205 URLs), llms.txt, and feed.xml (118 items) include the five URLs.

**Skipped:** /gifts/stocking-stuffer-fragrances/ is already fragrance stocking stuffers at $25 or less, including minis. /gifts/secret-santa-fragrances-under-30/ is already the under-$30 exchange list. A white-elephant page of those same bottles would be that list again. /gifts/under-50/ is already the holiday under-$50 hub (12 lowest). /gifts/cologne-gifts-for-dad/ and /gifts/christmas-cologne-gifts-for-dad/ are already the dad lists. A Black Friday unisex landing would be the 4 unisex bottles already on /unisex/ (Holiday Unisex Fragrance Gifts 2026). The Black Friday gender pages require 6 bottles, so that page was not added. Those 4 unisex bottles under $30 are on the new Black Friday under-$30 page.

**Merchant order:** scripts/merchants.py. When two approved stores are within 5% of the cheaper price on the same bottle, the buy button goes to the higher commission. A wider gap keeps the lower price. Rates used from the repo, plus the Rakuten rate for this rule: Perfumania reported ~10% in docs/affiliate-programs.md (that file also notes another listing at 3.2%), FragranceShop 5%, FragranceNet 0.10%. refresh.py's FragranceShop and FragranceNet apply steps use the same rule, so the next daily refresh keeps it. Today's file has no affiliate pair inside 5%, so no buy button moved. The closest miss is Burberry Touch for women: FragranceShop $27.95 vs Perfumania $29.99, 7.3% apart, so the cheaper FragranceShop button stays. Using 3.2% for Perfumania instead of the reported ~10% would not move a button either, because no CJ pair and no CJ-vs-Rakuten pair is inside 5%. The comparison table still badges the actual lowest price when the buy-button store is listed first. The disclosure page says a within-5% gap uses the higher-commission store.

**Conversion:** gift guides, the gifts hub, for him, for her, under $50, Black Friday (mixed, cologne, perfume, and under $30), and Cyber Monday now open with a checked stamp and a lead block: lowest price on that page, the bottle name, and a Buy button, before the chip nav and the long intro. Card images stay lazy-loaded. The lead block has no image. No new JavaScript.

**Titles/meta**
- Gifts hub is now "Buy Holiday Fragrance Gifts 2026: From $17.95" (45).
- "Black Friday Cologne Deals: From $17.95" is now "Black Friday Cologne Deals 2026: From $17.95" (44).
- "Black Friday Perfume Deals: From $20.95" is now "Black Friday Perfume Deals 2026: From $20.95" (44). The mixed page stays "Black Friday Perfume Deals 2026: From $17.95".
- Christmas cologne gifts for him is now "Buy Christmas Cologne for Him 2026: From $17.95" (47).
- Christmas perfume gifts for her is now "Buy Christmas Perfume for Her 2026: From $20.95" (47).
**All titles are ≤60. All metas are 70–160.**

**Checks:** local build on the 2026-11-01T00:12:51Z deals file. Sitemap 205 URLs. 208 HTML files (205 in the sitemap plus noindex /subscribed/, noindex 404, and noindex gift alias). New titles are 43, 43, 46, 51, and 41 characters. The five changed titles are 45, 44, 44, 47, and 47. No duplicate titles or descriptions. Every Offer price on the new pages is a deals.json price. CNAME is scentdealsdaily.com. Both Google verification tags, the Pinterest and Impact tags, the Cloudflare beacon, the Brevo form, and CJ sids (gifts-best-selling-colognes-2026-grid and -also, and the same pattern on the other new gift page) stay in place. Rakuten deep links still have no sid, which is the existing FragranceNet wrapper. No new script and no new image above the fold. data/deals.json and muse_deals.json were not edited. No request was made to a CJ, Awin, Rakuten, or /go tracking URL. The build only string-checks those links.

**Deploy:** optimizer commit 0868f17 is on main. Push-triggered daily-refresh run 41327646093 (head 0868f17, https://github.com/Aministan/scentdealsdaily/actions/runs/41327646093) passed build and deploy. The bot committed bc38687 "daily refresh" (data stamped 2026-11-01T16:41:59Z: still 51 deals, same ids, no price or retailer changes). That bot push did not start a second workflow. After that deploy these URLs returned 200 on https://scentdealsdaily.com, with canonicals on https://scentdealsdaily.com, and they are in the live sitemap (205 URLs), llms.txt, and feed.xml: /gifts/best-selling-colognes-2026/, /gifts/best-selling-perfumes-2026/, /gifts/christmas-gift-sets-under-50/, /vs/eros-vs-acqua-di-gio/, /black-friday-fragrance-deals-under-30/. Live titles match the built titles. The cologne, perfume, gift-set, and Black Friday pages have FAQPage plus ItemList JSON-LD. The vs page has FAQPage plus Product JSON-LD. IndexNow during the workflow: api.indexnow.org 200 and yandex.com/indexnow 200 for 205 sitemap URLs. The live check requested only https://scentdealsdaily.com URLs and did not follow redirects. This follow-up commit is only the log.

## 2026-11-02 (Mon) — holiday buying pages

**Deals file:** data/deals.json stamped 2026-11-02T14:24:09Z, 51 live deals. Prices on the new pages are that file's checked prices. No price was typed into the generator. data/deals.json was not edited. This pass did not re-fetch prices. The push triggers daily-refresh.

**Muse.ai deals:** muse_deals.json is byte-identical to the file attached for this run (56 rows, sha256 9fbb4705b29545a5209f1bc75ccce9a1aa4fe9bdc55a5c987e07957bc88c03a7). Nothing new to merge. Still skipped: every eBay seller, Walmart (PerfumesAmerica), Nordstrom Rack, and the Sephora reference row. Ulta rows stay compare prices already on the bottles we sell. No prices were invented.

**Skipped as duplicates:** stocking-stuffer fragrance gifts under $25 (/gifts/stocking-stuffer-fragrances/ and the noindex alias /gifts/fragrance-stocking-stuffers-under-25/), cologne gifts for dad and Christmas cologne gifts for dad, Christmas perfume gifts for mom and perfume gifts for mom under $50, Black Friday cologne deals, fragrance gifts for teens, cologne gifts for teen boys, perfume gifts for teen girls, and fragrance gifts for college students. Those URLs were already on main.

**New pages (5, data-driven so they survive the rebuild)**
- /gifts/cologne-gifts-for-brother-in-law/: config `gift_guides`, 6 men's colognes, lowest price first, from $39.99 (Cool Water 4.2 oz $39.99 at FragranceNet, Boss In Motion 3.0 oz $44.95, men's Eternity 3.3 oz $51.99 at FragranceNet, Burberry Touch for men 3.3 oz $57.99 at FragranceNet, Coach 2.0 oz $68.95, Uomo Born in Roma 1.7 oz $91.95). Shares 3 with cologne gifts for brother (In Motion, Coach, Uomo) and 3 with cologne gifts for father-in-law. Shares no bottle with cologne gifts for uncle. Keeps Cool Water, men's Eternity, and Touch for men, which the brother list and the uncle list leave off. Cool Water, men's Eternity, and Touch for men have no note line, because the FragranceNet excerpt names the size and the price and does not name notes. Title: "Buy Cologne for Brother-in-Law 2026: From $39.99" (48).
- /gifts/perfume-gifts-for-sister-in-law/: config `gift_guides`, 6 women's perfumes, from $20.95 (Eternity Air 3.4 oz $20.95, Eilish No. 2 3.4 oz $34.95, Dylan Blue Pour Femme 3.4 oz $64.95, Eilish 3.4 oz $68.95, Euphoria 3.3 oz $83.99 at FragranceNet, Light Blue 3.3 oz $91.99 at FragranceNet). Shares 3 with perfume gifts for sister. Shares no bottle with perfume gifts for mother-in-law or perfume gifts for aunt. Shares Euphoria and Light Blue with Christmas perfume gifts for girlfriend. Euphoria and Light Blue have no note line on the card. Title: "Buy Perfume for Sister-in-Law 2026: From $20.95" (47).
- /gifts/perfume-gifts-for-hostess/: config `gift_guides`, 6 women's perfumes to hand a host, from $27.95 (Touch for women 1.7 oz $27.95, Romance 1.0 oz $28.95, Clinique Happy 3.4 oz $57.99 at FragranceNet, Olympea 1.7 oz $59.95, Euphoria 3.3 oz $83.99, Cafe Rose 3.4 oz $199.99). Shares 3 with Christmas perfume gifts for girlfriend and 3 with perfume gifts for wife. Shares Euphoria only with perfume gifts for sister-in-law. Shares no bottle with fragrance gifts for coworkers under $40. Not a boxed set. Title: "Buy Hostess Perfume Gifts 2026: From $27.95" (43).
- /cyber-monday-cologne-deals/: men's cologne under $50, largest discount first, 9 bottles from $17.95 (CK Free 3.4 oz $17.95 through Versace Pour Homme 1.0 oz $49.99). Black Friday cologne deals stays every men's cologne, including bottles at $50 and up. Cologne gifts for him under $50 is the same budget sorted by the lowest price. A bottle at $50 or more drops off on the next rebuild. Title: "Buy Cyber Monday Cologne Deals 2026: From $17.95" (48).
- /cyber-monday-perfume-deals/: women's perfume under $50, largest discount first, 12 bottles from $20.95 (Peace Love & Juicy Couture 3.4 oz $20.95 through Obsession 3.3 oz $40.99). Black Friday perfume deals stays every women's perfume, including bottles at $50 and up. Perfume gifts for her under $50 sorts that budget by the lowest price. Title: "Buy Cyber Monday Perfume Deals 2026: From $20.95" (48).

Each gift page has ItemList (Product/AggregateOffer, with an Offer per checked store) and FAQPage JSON-LD, a canonical on https://scentdealsdaily.com/gifts/<slug>/, a 1000×1500 pin, a lead price and Buy button before the intro, a hub link, a homepage holiday chip, and chips on the related guides. Each Cyber Monday page has the same ItemList and FAQPage pattern, a canonical on https://scentdealsdaily.com/cyber-monday-cologne-deals/ or /cyber-monday-perfume-deals/, and links from the homepage chip row, the gift nav, the Black Friday note, and the matching Black Friday gender page. Sitemap (210 URLs) and llms.txt include the five URLs.

**Merchant order:** no two approved-store prices in today's file are within 5%, so no buy button moved. The rule in scripts/merchants.py is unchanged (Perfumania, then FragranceShop, then FragranceNet).

**Titles/meta**
- "Black Friday Perfume Deals 2026: From $17.95" is now "Buy Black Friday Perfume Deals 2026: From $17.95" (48). The H1 stays "Black Friday perfume deals 2026".
- "Black Friday Cologne Deals 2026: From $17.95" is now "Buy Black Friday Cologne Deals 2026: From $17.95" (48).
- "Black Friday Perfume Deals 2026: From $20.95" on the women's page is now "Buy Black Friday Perfume Deals 2026: From $20.95" (48).
- "Cyber Monday Fragrance Deals 2026: From $17.95" is now "Buy Cyber Monday Fragrance Deals 2026: From $17.95" (50).
Holiday gift guides, Black Friday, Cyber Monday, Christmas hubs, and the best-selling pages already open with the lowest checked price and a Buy button before the chip nav. Card images stay lazy-loaded with width and height. **All titles are ≤60. All metas are 70–160.**

**Checks:** local build on the 2026-11-02T14:24:09Z deals file. Sitemap 210 URLs (was 205). 213 HTML files (210 in the sitemap plus noindex /subscribed/, noindex 404, and noindex gift alias). New titles are 48, 47, 43, 48, and 48 characters. The four retitled holiday landings are 48, 48, 48, and 50. No duplicate titles or descriptions. Every Offer price on the five new pages is a deals.json price or comp. CNAME is scentdealsdaily.com. Both Google verification tags stay on every page. No new JavaScript. data/deals.json and muse_deals.json were not edited. No request was made to a CJ, Awin, Rakuten, or /go tracking URL. The build only string-checks those links.

**Deploy:** optimizer commit cd7f414 is on main. Push-triggered daily-refresh run 41483955077 (head cd7f414, https://github.com/Aministan/scentdealsdaily/actions/runs/41483955077) passed build and deploy. The bot committed 92681d2 "daily refresh" (data stamped 2026-11-02T16:41:56Z: still 51 deals, same ids, no price or retailer changes). That bot push did not start a second workflow. After that deploy these URLs returned 200 on https://scentdealsdaily.com, with canonicals on https://scentdealsdaily.com, FAQPage plus ItemList JSON-LD, a lead Buy button, and they are in the live sitemap (210 URLs) and llms.txt: /gifts/cologne-gifts-for-brother-in-law/, /gifts/perfume-gifts-for-sister-in-law/, /gifts/perfume-gifts-for-hostess/, /cyber-monday-cologne-deals/, /cyber-monday-perfume-deals/. Live titles match the built titles. IndexNow during the workflow: api.indexnow.org 200 and yandex.com/indexnow 200 for 210 sitemap URLs. A follow-up ping of the 5 new pages, the 4 retitled Black Friday and Cyber Monday landings, and the homepage returned 200 from api.indexnow.org (10 URLs). The first Yandex attempt dropped the connection; the retry returned 200 for the same 10 URLs. The live check requested only https://scentdealsdaily.com URLs and did not follow redirects. This follow-up commit is only the log.

## 2026-11-03 (Tue) — holiday optimizer

**Deals file:** data/deals.json stamped 2026-11-02T20:46:00Z, 51 live deals. Prices on the new pages are that file's checked prices. No price was typed into the generator. data/deals.json was not edited. This pass did not re-fetch prices. The push triggers daily-refresh.

**Muse.ai deals:** muse_deals.json is byte-identical to the file attached for this run (56 rows, sha1 26cbc2509317eb00083be99cb218afc8c4359a31, sha256 9fbb4705b29545a5209f1bc75ccce9a1aa4fe9bdc55a5c987e07957bc88c03a7). Nothing new to merge. Still skipped: every eBay seller, Walmart (PerfumesAmerica), Nordstrom Rack, and the Sephora reference row. Ulta rows stay compare prices already on the bottles we sell. No HeavenScent rows. No prices were invented.

**Search Console:** docs/ has no impressions export or query report. Titles and metas were not retuned from a Search Console file. Prior Merchant listings notes in this log stay as they were.

**Skipped as near-duplicates:** Black Friday designer perfume under $50 is the same 12 women's bottles as /cyber-monday-perfume-deals/, which already sorts that budget by the largest discount. Black Friday cologne under $50 is the same 9 men's bottles as /cyber-monday-cologne-deals/. A white-elephant page of every bottle at $25 or less would repeat /gifts/stocking-stuffer-fragrances/ (the Nov 1 skip). Perfume gifts for her under $25 is still the four women's bottles already on perfume gifts for her under $30.

**New pages (4, config `gift_guides`, so they survive the rebuild)**
- /gifts/christmas-cologne-gift-sets/: `sets_only` and gender men. 5 men's boxed sets, lowest price first, from $31.95 (Perry Ellis 360 miniature set $31.95, Paco Rabanne 4-piece $64.95, Polo Classic mini $64.95, Jean Paul Gaultier set $76.95, Versace Eros set $102.99, all at Perfumania). Holiday gift sets is the mixed under-$75 list. Gift sets is the mixed $75-and-up list. This page is every men's set and leaves every women's set off. The line under each card is the retailer's contents list. Title: "Buy Christmas Cologne Sets for Men: From $31.95" (47).
- /gifts/christmas-perfume-gift-sets/: `sets_only` and gender women. 16 women's boxed sets, from $31.95 (Jennifer Lopez Live Luxe $31.95 through Burberry Her and Burberry Goddess at $140.95). It keeps the women's sets under $75 and the women's sets at $75 and up, and it leaves the men's sets off. Title: "Buy Christmas Perfume Sets for Her: From $31.95" (47).
- /gifts/white-elephant-fragrances-under-25/: `max_price` 25 and `min_oz` 3, minis and sets excluded. 5 full-size bottles, from $17.95 (CK Free 3.4 oz $17.95, Peace Love & Juicy Couture 3.4 oz $20.95, Eternity Air 3.4 oz $20.95, Chrome Legend 4.2 oz $22.95, CK Beauty 3.4 oz $23.95). Stocking stuffers still keep the minis and the bottles under 3 oz. Secret Santa still keeps regular bottles under $30. A bottle at $25 or more, or under 3 oz, drops off on the next rebuild. Title: "Buy White Elephant Fragrance Gifts: From $17.95" (47).
- /gifts/fragrance-gifts-for-him-under-25/: gender men, `max_price` 25, minis and sets excluded. 4 men's colognes, from $17.95 (CK Free 3.4 oz $17.95, Azzaro Cologne 1.7 oz $17.95, Chrome Legend 4.2 oz $22.95, Burberry Weekend 1.7 oz $23.95). Unisex bottles stay off. Cologne gifts for him under $50 keeps every men's cologne under $50. Azzaro Cologne has no note line, because its listing copy conflicts. Title: "Buy Fragrance Gifts for Him Under $25: From $17.95" (50).

Each page has ItemList (Product/Offer or AggregateOffer) and FAQPage JSON-LD, a canonical on https://scentdealsdaily.com/gifts/<slug>/, a 1000×1500 pin, a lead price and Buy button before the intro, and links from the homepage, the gifts hub, Black Friday, and Cyber Monday directly under that lead button. Inbound HTML pages: cologne sets 84, perfume sets 84, white elephant 106, him under $25 96. Sitemap (214 URLs), llms.txt, and feed.xml include the four URLs.

**Merchant order:** no two approved-store prices in today's file are within 5%, so no buy button moved. The rule in scripts/merchants.py is unchanged (Perfumania, then FragranceShop, then FragranceNet). The closest miss remains Burberry Touch for women, FragranceShop $27.95 vs Perfumania $29.99, about 7% apart.

**Conversion:** the homepage, /gifts/, /black-friday-fragrance-deals/, and /cyber-monday-fragrance-deals/ keep the lowest checked price and Buy button above the new-page links. On a 390×640 viewport those four hubs show the $17.95 CK Free price, the FragranceShop Buy button, and the four new links without scrolling. Mobile header, title, and lead spacing are tighter so that button stays in view. Card images stay lazy-loaded. No new JavaScript.

**Checks:** local build on the 2026-11-02T20:46:00Z deals file. Sitemap 214 URLs (was 210). 217 HTML files (214 in the sitemap plus noindex /subscribed/, noindex 404, and noindex gift alias). New titles are 47, 47, 47, and 50 characters. All titles are ≤60. All metas are 70–160. No duplicate titles or descriptions. Every Offer price on the four new pages is a deals.json price or comp. CNAME is scentdealsdaily.com. Both Google verification tags, the Pinterest and Impact tags, and the Cloudflare beacon stay in place. No request was made to a CJ, Awin, Rakuten, or /go tracking URL. The build only string-checks those links.

**Deploy:** this push triggers daily-refresh (refresh + build + IndexNow + Pages). Live confirmation is added after that run finishes.

## 2026-11-05 (Thu) — optimizer

**Refresh status:** origin/main at the start of this pass was 488dfd9 "daily refresh" (2026-11-04). The live homepage before this push was already 200. data/deals.json is stamped 2026-11-04T18:37:59Z (Nov 4, 2026 2:37 PM ET): 51 live deals. This pass did not edit data/deals.json and did not re-fetch prices. The push triggers daily-refresh, which owns the next price check.

**Muse result:** muse_deals.json is identical to the attached file (56 rows, sha1 26cbc2509317eb00083be99cb218afc8c4359a31). Nothing merged. Still skipped: every eBay row, Walmart/PerfumesAmerica, Nordstrom Rack, and the Sephora reference row. Ulta stays compare-only. No Amazon rows. No prices were invented.

**Skipped / replaced:** none of the five new URLs. All five met their bottle minimum on the Nov 4 deals file, so no backup page was substituted. Discount sort is not a gift-guide option, so /gifts/black-friday-gift-sets/ is lowest checked price first, under $100, not largest-discount order.

**New pages (config `gift_guides`, so they survive the rebuild). Prices are the Nov 4 deals.json prices.**
- /gifts/christmas-cologne-gifts-for-son/: six warmer men's bottles under $80, lowest price first, from $44.95 (Boss In Motion 3.0 oz $44.95 at Perfumania, Eros Flame 1.7 oz $45.95, Eros 1.7 oz $51.95, The Most Wanted Parfum 1.7 oz $53.95, Stronger With You Intensely 1.7 oz $70.95, Le Beau 4.2 oz $75.95). Cologne gifts for son keeps the fresh starters (Chrome Legend, Weekend, Bottled Unlimited, Pour Homme, Coach). This page leaves those off and adds The Most Wanted and Stronger With You Intensely. Title: "Buy Christmas Cologne for Son: From $44.95" (42).
- /gifts/christmas-cologne-gifts-for-brother/: six fresher daytime men's bottles, from $22.95 (Chrome Legend 4.2 oz $22.95, Weekend 1.7 oz $23.95, Bottled Unlimited 3.3 oz $31.95, Pour Homme 1.0 oz $49.99 at Perfumania, Legend Spirit 1.7 oz $61.95 at Perfumania, Acqua di Gio 3.4 oz $66.95). Shares only Acqua di Gio with cologne gifts for brother. Bottled Unlimited and Pour Homme are on none of cologne gifts for brother, Christmas cologne gifts for boyfriend, Christmas cologne gifts for husband, or Christmas cologne gifts for dad. Title: "Buy Christmas Cologne for Brother: From $22.95" (46).
- /gifts/christmas-perfume-gifts-for-sister/: six lighter floral and fresh women's bottles, from $20.95 (Peace Love & Juicy Couture 3.4 oz $20.95, Eternity Air 3.4 oz $20.95, Burberry London 1.0 oz $21.95, CK Beauty 3.4 oz $23.95, Boss Woman 3.0 oz $25.95, Eternity 3.4 oz $29.95). Shares Peace Love & Juicy Couture, Eternity Air, and Boss Woman with perfume gifts for sister. Burberry London, CK Beauty, and Eternity are on none of that page, Christmas perfume gifts for girlfriend, Christmas perfume gifts for wife, or Christmas perfume gifts for mom (the mom page starts at $50). Title: "Buy Christmas Perfume for Sister: From $20.95" (45).
- /gifts/winter-cologne-gifts/: men's bottles already on warm-spicy-cologne-deals or woody-amber-cologne-deals, minis and sets excluded, from $17.95 (CK Free 3.4 oz $17.95, Boss In Motion 3.0 oz $44.95, Eros Flame 1.7 oz $45.95, The Most Wanted 1.7 oz $53.95, Coach 2.0 oz $68.95, Stronger With You Intensely 1.7 oz $70.95, Mefisto 3.4 oz $189.95). Seven bottles. The intro says we do not invent a winter note; the card uses the retailer line already stored. It is not cologne gifts for husband and not classic cologne gifts. Title: "Buy Winter Cologne Gifts: From $17.95" (37).
- /gifts/black-friday-gift-sets/: sets_only, mixed gender, checked price under $100, lowest price first. 16 sets, from $31.95 (Perry Ellis 360 miniature set $31.95 through Good Girl 4-piece $86.95). Holiday gift sets stops under $75 at twelve sets. Christmas gift sets under $50 stops under $50. The gender Christmas set pages have no cap, so Versace Eros at $102.99 and the sets above it stay off this page. Black Friday framing is through November 27, 2026. Title: "Buy Black Friday Gift Sets: From $31.95" (39).

Each page has ItemList (Product with AggregateOffer) and FAQPage JSON-LD, a canonical on https://scentdealsdaily.com/gifts/<slug>/, a 1000×1500 pin, and a lead price plus Buy button before the intro. The homepage chip row and the /gifts/ hub list the five pages with the other holiday links, and the four hubs (home, /gifts/, Black Friday, Cyber Monday) also link them directly under the lead Buy button. Sitemap (219 URLs), llms.txt, and feed.xml (132 items) include the five URLs.

**Merchant order:** scripts/merchants.py was not changed. On this file the build logged "no buy button moved (no two affiliate prices within 5%)". Order stays Perfumania, then FragranceShop, then FragranceNet.

**Titles/meta**
- Mixed Black Friday page: "Buy Black Friday Perfume Deals 2026 Now: From $17.95" (52). Meta names Black Friday perfume deals 2026, Cyber Monday cologne deals, and shopping now for November 27.
- /black-friday-cologne-deals/: "Buy Black Friday Cologne Deals 2026 Now: From $17.95" (52).
- /black-friday-perfume-deals/: "Buy Black Friday Perfume Deals 2026 Now: From $20.95" (52).
- /black-friday-fragrance-deals-under-30/: "Buy Black Friday Deals Under $30 Now: From $17.95" (49).
The H1s and URLs are unchanged. Lead Buy stays above the intro. No new JavaScript. Card images stay lazy. The lead block has no image.

**Checks:** local build on the 2026-11-04T18:37:59Z deals file. Sitemap 219 URLs (was 214). 222 HTML files (219 in the sitemap plus noindex /subscribed/, noindex 404, and noindex gift alias). The five new titles are 42, 46, 45, 37, and 39 characters. The four Black Friday titles are 52, 52, 52, and 49. All titles are ≤60. All metas on those pages are 70–160. No duplicate titles. CNAME is scentdealsdaily.com. Both Google site-verification meta tags stay on every page. data/deals.json and muse_deals.json were not edited. No request was made to a CJ, Awin, Rakuten, or /go tracking URL. Affiliate links were checked by string format only.

**Deploy:** this push triggers daily-refresh (refresh + build + IndexNow + Pages). Live 200s, canonicals, and the Action run URL are added after that run finishes.

## 2026-11-06 (Fri) — conversion pass and holiday buying pages

**Refresh status:** origin/main at the start of this pass was df46305 "daily refresh" (2026-11-05). The live homepage before this push was already 200. data/deals.json is stamped 2026-11-05T18:44:39Z (Nov 5, 2026 2:44 PM ET): 51 live deals. This pass did not edit data/deals.json and did not re-fetch prices. The push triggers daily-refresh, which owns the next price check.

**Muse result:** muse_deals.json is identical to the attached file (56 rows, sha1 26cbc2509317eb00083be99cb218afc8c4359a31). Nothing merged. Still skipped: every eBay row, Walmart/PerfumesAmerica, Nordstrom Rack, and the Sephora reference row. Ulta stays compare-only. No Amazon rows. No HeavenScent. No prices were invented.

**Skipped:** cyber-monday-cologne-under-30. Men's cologne under $30, minis and sets excluded, is 4 bottles on this file. Cyber Monday perfume under $30 fills with 8, so that is the page that was added.

**Conversion**
- Gift guides (config guides and the hardcoded gift lists), the gifts hub, for him, for her, under $50, Black Friday (mixed, cologne, perfume, and under $30), and Cyber Monday (mixed, cologne, and perfume) now put the product cards immediately after the lead Buy and one sentence. The chip nav, the rest of the intro, and the affiliate disclosure sit after the cards and before the FAQ.
- `.lead-offer` is `position:sticky; top:0; z-index:30` with a solid white background, so the best-price Buy stays on screen while the cards scroll. Pure CSS. No new JavaScript. Card images stay lazy. The lead block has no image.
- Homepage: the lead Buy stays above the Brevo form. A compact chip strip sits directly under that Buy and before the form: Black Friday cologne, Black Friday perfume, Black Friday under $30, Cyber Monday, and Black Friday gift sets.

**Merchant order:** scripts/merchants.py was not changed. On this file the build logged "no buy button moved (no two affiliate prices within 5%)". Order stays Perfumania, then FragranceShop, then FragranceNet. A wider gap still keeps the lower price.

**New pages (5, config `gift_guides`, so they survive the rebuild). Prices are the Nov 5 deals.json prices.**
- /gifts/black-friday-cologne-under-40/: men's cologne, max price under $40, minis and sets excluded, lowest price first, 6 bottles from $17.95 (CK Free 3.4 oz $17.95 at FragranceShop, Azzaro Cologne 1.7 oz $17.95, Chrome Legend 4.2 oz $22.95, Weekend 1.7 oz $23.95, Boss Bottled Unlimited 3.3 oz $31.95, Cool Water 4.2 oz $39.99 at FragranceNet). Best men's cologne under $40 is the same budget without a Black Friday date. Black Friday cologne deals keeps bottles at $40 and up and sorts by the discount. Azzaro Cologne and Cool Water have no note line. Title: "Buy Black Friday Cologne Under $40: From $17.95" (47).
- /gifts/black-friday-perfume-under-40/: women's perfume under $40, minis and sets excluded, 11 bottles from $20.95 (Peace Love & Juicy Couture 3.4 oz $20.95 at FragranceShop through Eilish No. 2 3.4 oz $34.95). Perfume gifts for her under $40 is the same cap through December 20, without a Black Friday date. Black Friday perfume deals keeps bottles at $40 and up. Title: "Buy Black Friday Perfume Under $40: From $20.95" (47).
- /gifts/thanksgiving-fragrance-gifts/: women's bottles already on the floral perfume roundup, minis and sets excluded, 13 bottles from $20.95 (Peace Love & Juicy Couture 3.4 oz $20.95 through Cafe Rose 3.4 oz $199.99 at Perfumania). Thanksgiving 2026 is Thursday, November 26. Perfume gifts for a hostess stays the six-bottle list (Touch, Romance, the 3.4 oz Happy, Olympea, Euphoria, Cafe Rose). This page leaves the first five of those off. It can share Cafe Rose. The Happy deal here is the 1.0 oz floral-roundup bottle at $31.99, not the 3.4 oz hostess deal. Title: "Buy Thanksgiving Fragrance Gifts: From $20.95" (45).
- /gifts/cyber-monday-gift-sets/: sets only, checked price under $100, 16 sets from $31.95 (Perry Ellis 360 miniature set $31.95 at Perfumania through Good Girl 4-piece $86.95). Cyber Monday 2026 is Monday, November 30. Black Friday fragrance gift sets is the November 27 list of that same cap. Holiday gift sets stops under $75 and at twelve. Title: "Buy Cyber Monday Gift Sets: From $31.95" (39).
- /gifts/cyber-monday-perfume-under-30/: women's perfume under $30, minis and sets excluded, 8 bottles from $20.95 (Peace Love & Juicy Couture 3.4 oz $20.95 through Eternity 3.4 oz $29.95). Cyber Monday perfume deals is women's perfume under $50, largest discount first. Perfume gifts for her under $30 is six noted bottles and leaves off Touch and Romance. This page keeps those two. Title: "Buy Cyber Monday Perfume Under $30: From $20.95" (47).

Each page has ItemList (Product with AggregateOffer) and FAQPage JSON-LD, a canonical on https://scentdealsdaily.com/gifts/<slug>/, a 1000×1500 pin, and a lead price plus Buy button before the cards. The homepage chip row, the /gifts/ hub, and the Black Friday and Cyber Monday pages link the five guides. Sitemap (224 URLs), llms.txt, and feed.xml (137 items) include the five URLs.

**Titles/meta**
The four existing Black Friday landings already use "Buy … 2026 Now" and were left on those titles: mixed "Buy Black Friday Perfume Deals 2026 Now: From $17.95" (52), cologne "Buy Black Friday Cologne Deals 2026 Now: From $17.95" (52), perfume "Buy Black Friday Perfume Deals 2026 Now: From $20.95" (52), under $30 "Buy Black Friday Deals Under $30 Now: From $17.95" (49). The five new titles are 47, 47, 45, 39, and 47 characters. All titles are ≤60. All metas are 70–160. No duplicate titles or descriptions.

**Checks:** local build on the 2026-11-05T18:44:39Z deals file. Sitemap 224 URLs (was 219). 227 HTML files (224 in the sitemap plus noindex /subscribed/, noindex 404, and noindex gift alias). 0 broken internal links. 677 JSON-LD blocks parsed. 0 github.io links. Every canonical is on https://scentdealsdaily.com. CNAME is scentdealsdaily.com. Both Google site-verification meta tags stay on every page. data/deals.json and muse_deals.json were not edited. No request was made to a CJ, Awin, Rakuten, or /go tracking URL. The build string-checked 3,449 affiliate hrefs.

**Deploy:** this push triggers daily-refresh (refresh + build + IndexNow + Pages). Live 200s are the workflow's job after the push.

## 2026-11-07 (Sat) — holiday buying pages

**Refresh status:** origin/main at the start of this pass was 10207de "daily refresh" (2026-11-06). data/deals.json is stamped 2026-11-06T17:57:04Z (Nov 6, 2026 1:57 PM ET): 52 live deals. The extra bottle versus the Nov 6 optimizer is Hermès H24 eau de toilette, 1.7 oz, $64.95 at Perfumania. This pass did not edit data/deals.json and did not re-fetch prices. The push triggers daily-refresh, which owns the next price check. Rebuilding on this file also publishes the Hermès brand page, the H24 deal page, and H24 vs Legend Spirit, which were already in config and were not in the HTML committed before that refresh.

**Muse result:** muse_deals.json is identical to the attached file (56 rows, sha1 26cbc2509317eb00083be99cb218afc8c4359a31). Nothing merged. Still skipped: every eBay row, Walmart/PerfumesAmerica, Nordstrom Rack, and the Sephora reference row. Ulta stays compare-only. No Amazon rows. No HeavenScent. No prices were invented.

**Skipped as already covered:** stocking-stuffer fragrances under $25 (full bottles and minis together) and the minis page at any price. A minis-only cut at $25 has 2 catalog rows, under the 6-bottle floor. Christmas cologne for husband, dad, boyfriend, and him, and Christmas perfume for wife, mom, girlfriend, and her, already exist. Best-selling colognes 2026 and best-selling perfumes 2026 already exist. A second full Black Friday catalog would repeat /black-friday-fragrance-deals/. Cyber Monday cologne under $30 is still 4 men's bottles.

**Merchant order:** scripts/merchants.py was not changed. On this file the build logged "no buy button moved (no two affiliate prices within 5%)". Order stays Perfumania, then FragranceShop, then FragranceNet.

**Conversion**
- Christmas cologne for dad, husband, and boyfriend, and Christmas perfume for mom, wife, and girlfriend, now use Buy titles with the from-price. The lead block already sat above the cards. It now says "Price checked" next to the Buy button.
- Best-selling colognes 2026 and best-selling perfumes 2026 keep "Buy … From $…" titles. Their metas now lead with Buy and the from-price.
- Calvin Klein, Versace, Giorgio Armani, Juicy Couture, Burberry, and Hugo Boss open with the lowest checked price and a Buy button, then the cards, then the house copy. Titles lead with Buy and the from-price. No new JavaScript. Card images stay lazy. The lead block has no image.

**New pages (4, config `gift_guides`, so they survive the rebuild). Prices are the Nov 6 deals.json prices.**
- /gifts/early-black-friday-fragrance-deals/: sealed bottles at 50% off or more, minis and sets excluded, lowest price first, 17 bottles from $17.95 (CK Free 3.4 oz $17.95 at FragranceShop through The Most Wanted Parfum 1.7 oz $55.95). Black Friday fragrance deals keeps every bottle, including discounts under 50%, and sorts by the discount. Azzaro Cologne and Cool Water have no note line. Title: "Buy Early Black Friday Fragrance Deals: From $17.95" (51).
- /gifts/last-minute-christmas-fragrance-gifts/: 3 oz or larger, checked price from $25 up to under $40, minis and sets excluded, 7 bottles from $25.95 (Boss Woman 3.0 oz $25.95 at FragranceShop, CK Everyone 3.3 oz $29.95, Eternity 3.4 oz $29.95, Bottled Unlimited 3.3 oz $31.95, Green Tea 3.4 oz $31.95, Eilish No. 2 3.4 oz $34.95, Cool Water 4.2 oz $39.99 at FragranceNet). White elephant gifts are the full-size bottles under $25, so the two pages share no bottle. Cool Water has no note line. Title: "Buy Last-Minute Christmas Fragrance Gifts: From $25.95" (54).
- /gifts/christmas-vanilla-fragrance-gifts/: bottles already on the vanilla roundup, minis and sets excluded, 11 bottles from $45.95 (Eros Flame 1.7 oz $45.95 at FragranceShop through Uomo Born in Roma Intense 3.4 oz $117.95). Winter cologne gifts is the warm and woody men's list. This page can share Eros Flame, The Most Wanted, and Stronger With You Intensely with that list and leaves CK Free, Boss In Motion, Coach, and Mefisto off. Title: "Buy Christmas Vanilla Fragrance Gifts: From $45.95" (50).
- /gifts/christmas-minis-under-40/: travel sizes only, checked price under $40, 7 minis from $14.95 (Fantasy 1.0 oz $14.95 at Perfumania, Brit 1.0 oz $23.85, Amor Amor 1.0 oz $25.69, Oscar 1.0 oz $28.99, Cool Water for women 1.0 oz $32.95, Pleasures 1.0 oz $33.95, Chrome 1.0 oz $39.99, all at Perfumania). The all-minis page keeps travel sizes at $40 and up. Stocking stuffers under $25 keep full bottles. No rollerball is in the catalog. Title: "Buy Christmas Fragrance Minis Under $40: From $14.95" (52).

Each page has ItemList (Product with AggregateOffer) and FAQPage JSON-LD, a canonical on https://scentdealsdaily.com/gifts/<slug>/, a 1000×1500 pin, and a lead price plus Buy button before the cards. The homepage chip row, the /gifts/ hub, for him, for her, and the Black Friday and Cyber Monday pages link the four guides. Sitemap (231 URLs), llms.txt, and feed.xml (142 items) include the four URLs.

**Titles/meta**
- Christmas perfume for wife: "Buy Christmas Perfume for Wife: From $31.95" (43).
- Christmas cologne for dad: "Buy Christmas Cologne for Dad: From $61.95" (42).
- Christmas cologne for husband: "Buy Christmas Cologne for Husband: From $44.95" (46).
- Christmas perfume for girlfriend: "Buy Christmas Perfume for Girlfriend: From $27.95" (49).
- Christmas perfume for mom: "Buy Christmas Perfume for Mom: From $57.99" (42).
- Christmas cologne for boyfriend: "Buy Christmas Cologne for Boyfriend: From $17.95" (48).
- Best-selling colognes 2026 stays "Buy Best-Selling Colognes 2026: From $39.99" (43). Meta 156.
- Best-selling perfumes 2026 stays "Buy Best-Selling Perfumes 2026: From $20.95" (43). Meta 149.
- Calvin Klein: "Buy Calvin Klein Perfume & Cologne: From $17.95" (47).
- Versace: "Buy Versace Perfume & Cologne: From $45.95" (42).
- Giorgio Armani: "Buy Giorgio Armani Cologne: From $66.95" (39).
- Juicy Couture: "Buy Juicy Couture Perfume: From $20.95" (38).
- Burberry: "Buy Burberry Perfume & Cologne: From $21.95" (43).
- Hugo Boss: "Buy Hugo Boss Perfume & Cologne: From $25.95" (44).
The four new titles are 51, 54, 50, and 52 characters. All titles are ≤60. All metas are 70–160. No duplicate titles or descriptions.

**Checks:** local build on the 2026-11-06T17:57:04Z deals file. Sitemap 231 URLs (was 224 before H24 and these four guides). 234 HTML files (231 in the sitemap plus noindex /subscribed/, noindex 404, and noindex gift alias). 0 broken internal links. 700 JSON-LD blocks parsed. 0 github.io links. Every canonical is on https://scentdealsdaily.com. CNAME is scentdealsdaily.com. Both Google site-verification meta tags stay on every page. data/deals.json and muse_deals.json were not edited. No request was made to a CJ, Awin, Rakuten, or /go tracking URL. The build string-checked 3,558 affiliate hrefs.

**Deploy:** this push triggers daily-refresh (refresh + build + IndexNow + Pages). Live 200s are the workflow's job after the push.

## 2026-11-08 (Sun) — holiday buying pages

**Refresh status:** origin/main at the start of this pass was 75840bf "daily refresh" (2026-11-07). data/deals.json is stamped 2026-11-07T16:50:12Z (Nov 7, 2026 12:50 PM ET): 52 live deals. This pass did not edit data/deals.json and did not re-fetch prices. The push triggers daily-refresh, which owns the next price check. Sitemap lastmod stays 2026-11-07 until that refresh rewrites the stamp.

**Muse result:** muse_deals.json is identical to the attached file (56 rows, sha1 26cbc2509317eb00083be99cb218afc8c4359a31). Nothing merged. Still skipped: every eBay row, Walmart/PerfumesAmerica, Nordstrom Rack, Amazon, marketplace sellers, and the Sephora reference row. Ulta stays compare-only. No HeavenScent. No prices were invented.

**Skipped:** unisex holiday fragrance gifts. Full unisex bottles on this file are 5 (CK One 1.7 oz $24.95, CK Everyone 3.3 oz $29.95, CK One 6.7 oz $50.99, CK Everyone 6.7 oz $56.99, H24 1.7 oz $64.95). That is under the 6-bottle floor. Cyber Monday cologne under $30 is still 4 men's bottles, so that page stayed skipped. The under-$40 cut fills.

**Merchant order:** scripts/merchants.py was not changed. On this file the build logged "no buy button moved (no two affiliate prices within 5%)". Order stays Perfumania, then FragranceShop, then FragranceNet.

**Conversion**
- Fragrance gifts for teens under $40 already had the lead Buy, "Price checked", and the cards before the chip nav. The title now leads with Buy. Title: "Buy Fragrance Gifts for Teens Under $40: From $17.95" (52). Meta 150, and it leads with Buy and the from-price. 19 bottles, lead CK Free 3.4 oz $17.95 at FragranceShop.
- Perfume gifts for mother-in-law already had that same layout. Title: "Buy Perfume for Mother-in-Law: From $21.95" (42). Meta 159. 10 bottles, lead Burberry London 1.0 oz $21.95 at FragranceShop.
- Luxury fragrance gifts under $100 already had a Buy title ("Buy Luxury Fragrance Gifts Under $100 2026: From $55.95", 55) and the lead Buy. The meta now leads with Buy and the from-price (159). 8 bottles, lead The Most Wanted Parfum 1.7 oz $55.95 at FragranceShop. Body copy was left as it was.

**New pages (5, config `gift_guides`, so they survive the rebuild). Prices are the Nov 7 deals.json prices.**
- /gifts/veterans-day-cologne-gifts/: men's cologne, 3 oz or larger, minis and sets excluded, lowest price first, 14 bottles from $17.95 (CK Free 3.4 oz $17.95 at FragranceShop through Mefisto 3.4 oz $189.95 at Perfumania). Veterans Day 2026 is Wednesday, November 11. The copy shops through Sunday, November 15. Christmas cologne gifts for him keeps every men's cologne, including 1.7 oz and 1.0 oz bottles this page drops. Cologne gifts for dad starts at $50 and keeps those smaller sizes. Fragrance gifts for him is the shorter discount-sorted list. Cool Water, men's Eternity, Touch for men, Wanted, Bottled No. 6, and Hero have no note line. Title: "Buy Veterans Day Cologne Gifts: From $17.95" (43).
- /gifts/cyber-monday-cologne-under-40/: men's cologne under $40, minis and sets excluded, lowest price first, 6 bottles from $17.95 (CK Free 3.4 oz $17.95, Azzaro Cologne 1.7 oz $17.95, Chrome Legend 4.2 oz $22.95, Weekend 1.7 oz $23.95, Bottled Unlimited 3.3 oz $31.95, Cool Water 4.2 oz $39.99 at FragranceNet). Cyber Monday 2026 is November 30. Black Friday cologne under $40 is the November 27 list of that same cap. Cyber Monday cologne deals is men's cologne under $50, largest discount first. Azzaro Cologne and Cool Water have no note line. Title: "Buy Cyber Monday Cologne Under $40: From $17.95" (47).
- /gifts/christmas-fragrance-gifts-under-30/: mixed bottles, 3 oz or larger, checked price under $30, minis and sets excluded, 8 bottles from $17.95 (CK Free 3.4 oz $17.95, Peace Love & Juicy Couture 3.4 oz $20.95, Eternity Air 3.4 oz $20.95, Chrome Legend 4.2 oz $22.95, CK Beauty 3.4 oz $23.95, Boss Woman 3.0 oz $25.95, CK Everyone 3.3 oz $29.95 at Perfumania, Eternity 3.4 oz $29.95). Secret Santa under $30 keeps the 1.7 oz and 1.0 oz bottles this page drops. Black Friday deals under $30 sorts every bottle under $30 by the discount, for November 27. Title: "Buy Christmas Fragrance Gifts Under $30: From $17.95" (52).
- /gifts/black-friday-perfume-under-30/: women's perfume under $30, minis and sets excluded, 8 bottles from $20.95 (Peace Love & Juicy Couture 3.4 oz $20.95 at FragranceShop through Eternity 3.4 oz $29.95). Black Friday 2026 is November 27. Black Friday perfume under $40 keeps bottles from $30 up to under $40. Cyber Monday perfume under $30 is the November 30 list of this same cap. Touch for women and Romance have no note line. Title: "Buy Black Friday Perfume Under $30: From $20.95" (47).
- /gifts/friendsgiving-fragrance-gifts/: bottles already on the fresh cologne roundup or the fresh perfume roundup, checked price under $100, minis and sets excluded, 14 bottles from $20.95 (Eternity Air 3.4 oz $20.95 at FragranceShop through Uomo Born in Roma 1.7 oz $91.95 at Perfumania). Friendsgiving weekend 2026 is November 21 and 22, before Thanksgiving on November 26. Thanksgiving fragrance gifts is the floral list. Perfume gifts for a hostess is six named bottles this filter leaves off, except where a bottle is also on a fresh roundup. Coworker gifts stop under $40. Mefisto is on the fresh roundup at $189.95, so the under-$100 cap leaves it off. Title: "Buy Friendsgiving Fragrance Gifts: From $20.95" (46).

Each page has ItemList (Product with AggregateOffer) and FAQPage JSON-LD, a canonical on https://scentdealsdaily.com/gifts/<slug>/, a 1000×1500 pin, and a lead price plus Buy button before the cards. The homepage chip row, the /gifts/ hub, for him, for her, and the Black Friday and Cyber Monday pages link the five guides. Sitemap (236 URLs), llms.txt, and feed.xml (147 items) include the five URLs.

**Titles/meta**
The five new titles are 43, 47, 52, 47, and 46 characters. Teens is 52, mother-in-law is 42, luxury under $100 stays 55. All titles are ≤60. All metas are 70–160 (teens 150, mother-in-law 159, luxury under $100 159, new pages 156, 159, 149, 153, and 152). No duplicate titles or descriptions.

**Checks:** local build on the 2026-11-07T16:50:12Z deals file. Sitemap 236 URLs (was 231). 239 HTML files (236 in the sitemap plus noindex /subscribed/, noindex 404, and noindex gift alias). 0 broken internal links. 714 JSON-LD blocks parsed. 0 github.io links. Every canonical is on https://scentdealsdaily.com. CNAME is scentdealsdaily.com. Both Google site-verification meta tags stay on every page. data/deals.json and muse_deals.json were not edited. No request was made to a CJ, Awin, Rakuten, or /go tracking URL. The build string-checked 3,653 affiliate hrefs.

**Deploy:** this push triggers daily-refresh (refresh + build + IndexNow + Pages). Live 200s are the workflow's job after the push.

## 2026-11-09 (Mon) — category CTR and holiday buying pages

**Refresh status:** origin/main at the start of this pass was 43c60a8 "daily refresh" (2026-11-08). data/deals.json is stamped 2026-11-08T17:03:14Z (Nov 8, 2026 1:03 PM ET on the site's existing clock): 52 live deals. That refresh committed deals.json only, so the HTML on main still said Nov 7 until this rebuild. This pass did not edit data/deals.json and did not re-fetch prices. The push triggers daily-refresh, which owns the next price check.

**Muse result:** muse_deals.json is identical to the attached file (56 rows, sha1 26cbc2509317eb00083be99cb218afc8c4359a31). Nothing merged. Still skipped: every eBay row, Walmart/PerfumesAmerica, Nordstrom Rack, Amazon, marketplace sellers, and the Sephora reference row. Ulta stays compare-only. No HeavenScent. No prices were invented.

**Skipped as already on the site:** Christmas gifts for him under $50 is /gifts/cologne-gifts-for-him-under-50/. Black Friday cologne deals, Black Friday perfume deals, Cyber Monday gift sets, stocking stuffers under $25, and the minis page already exist. The new filters are not those lists.

**Merchant order:** scripts/merchants.py now treats prices within $2 as close, instead of within 5%. Higher commission still wins inside that band (Perfumania, then FragranceShop, then FragranceNet). A wider gap keeps the lower price. On this file the build moved 1 buy button: Calvin Klein Free 3.4 oz, FragranceShop $17.95 vs Perfumania $19.95. Perfumania is the button. The $17.95 FragranceShop price stays on the card as also-at. Against the stored $70 compare-at the Perfumania price is 72% off, still above the 15% floor. No other affiliate pair was within $2.

**Conversion (generator, so the daily refresh keeps it)**
- /men/, /women/, and /unisex/ titles are shopping queries with the month, the lowest checked price, and the max percent off. Each page opens with "Prices checked" and a sticky lead Buy for the lowest price, then the cards, then FAQ. ItemList (Product/Offer) and FAQPage JSON-LD. No new JavaScript. The lead block has no image. Card images stay lazy.
- /men/: "Men's Cologne Deals Nov 2026: From $17.95 (72% Off)" (51). Meta 127. Lead Azzaro Cologne 1.7 oz $17.95 at FragranceShop.
- /women/: "Women's Perfume Deals Nov 2026: From $20.95 (76% Off)" (53). Meta 149. Lead Peace Love & Juicy Couture 3.4 oz $20.95 at FragranceShop.
- /unisex/: "Unisex Fragrance Deals Nov 2026: From $24.95 (64% Off)" (54). Meta 136. Lead CK One 1.7 oz $24.95 at Perfumania.
- Impression gift pages already had the lead Buy and a price-checked line: /gifts/, /gifts/luxury-fragrance-gifts/, /gifts/cologne-gifts-for-teen-boys/, /gifts/perfume-gifts-for-teen-girls/, /gifts/fragrance-gifts-for-teens/, /gifts/perfume-gifts-for-mother-in-law/. The build checks that the Buy stays above the cards.

**New pages (5, config `gift_guides`, so they survive the rebuild). Prices are the Nov 8 deals.json prices after the $2 merchant rule.**
- /gifts/stocking-stuffers-for-men/: men's cologne and men's travel sprays under $35, sets excluded, 6 items from $17.95 (Azzaro Cologne 1.7 oz $17.95 at FragranceShop, CK Free 3.4 oz $19.95 at Perfumania, Chrome Legend 4.2 oz $22.95, Brit 1.0 oz $23.85 at Perfumania, Weekend 1.7 oz $23.95, Bottled Unlimited 3.3 oz $31.95). The mixed stocking page stops at $25 and keeps women's perfume. Title: "Buy Stocking Stuffers for Men: From $17.95" (42).
- /gifts/stocking-stuffers-for-her/: women's perfume and women's travel sprays under $30, sets excluded, 11 items from $14.95 (Fantasy 1.0 oz $14.95 at Perfumania through Eternity 3.4 oz $29.95). Black Friday perfume under $30 is full bottles only. Title: "Buy Stocking Stuffers for Her: From $14.95" (42).
- /gifts/black-friday-designer-cologne/: men's cologne with a checked compare-at of $80 or more and a price under $80, minis and sets excluded, 11 bottles from $39.99 (Cool Water 4.2 oz $39.99 at FragranceNet through Le Beau 4.2 oz $78.95). Black Friday cologne deals keeps every men's cologne. Luxury cologne for him starts at a $110 compare-at and keeps bottles at $80 and up. Title: "Buy Black Friday Designer Cologne: From $39.99" (46).
- /gifts/black-friday-luxury-perfume/: women's perfume with a checked compare-at of $110 or more, 7 bottles from $64.95 (Dylan Blue Pour Femme 3.4 oz $64.95 at FragranceShop, Bright Crystal Absolu 3.0 oz $70.95, Poeme 3.4 oz $83.95 at Perfumania, Euphoria 3.3 oz $88.99 at FragranceNet, Light Blue 3.3 oz $91.99 at FragranceNet, Donna Born in Roma 1.7 oz $94.95, Cafe Rose 3.4 oz $199.99 at Perfumania). Luxury perfume gifts for her also keeps unisex H24. This page leaves H24 off. Title: "Buy Black Friday Luxury Perfume: From $64.95" (44).
- /gifts/cyber-monday-perfume-gift-sets/: women's boxed sets under $100, 12 sets from $31.95 (Jennifer Lopez Live Luxe $31.95 at Perfumania through Good Girl 4-piece $86.95). Cyber Monday gift sets is the mixed list of that cap. Christmas perfume gift sets for her also keeps the women's sets at $100 and up. Title: "Buy Cyber Monday Perfume Sets for Her: From $31.95" (50).

Each new page has ItemList (Product with AggregateOffer) and FAQPage JSON-LD, a canonical on https://scentdealsdaily.com/gifts/<slug>/, a 1000×1500 pin, and a lead price plus Buy button before the cards. /men/ or /women/, the /gifts/ hub, for him, for her, and the related guides link them. Sitemap (241 URLs), llms.txt, and feed.xml (152 items) include the five URLs.

**Titles/meta**
Category titles are 51, 53, and 54 characters. Category metas are 127, 149, and 136. The five new titles are 42, 42, 46, 44, and 50. Their metas are 143, 157, 151, 159, and 116. All titles are ≤60. All metas are 70–160. No duplicate titles or descriptions.

**Checks:** local build on the 2026-11-08T17:03:14Z deals file. Sitemap 241 URLs (was 236). 244 HTML files (241 in the sitemap plus noindex /subscribed/, noindex 404, and noindex gift alias). The build's link, JSON-LD, pin, and affiliate-string audits passed. 0 github.io links. Every canonical is on https://scentdealsdaily.com. CNAME is scentdealsdaily.com. Both Google site-verification meta tags stay on every page. data/deals.json and muse_deals.json were not edited. No request was made to a CJ, Awin, Rakuten, or /go tracking URL. The build string-checked 3,736 affiliate hrefs.

**Deploy:** this push triggers daily-refresh (refresh + build + IndexNow + Pages). Live 200s are confirmed after that run.

## 2026-11-10 (Tue) — men's CTR and five holiday buying pages

**Refresh status:** origin/main at the start of this pass was 087c692 "daily refresh" (2026-11-10). The live homepage was already 200. data/deals.json is stamped 2026-11-10T02:03:16Z (Nov 9, 2026 10:03 PM ET on the site's existing clock): 88 live deals. That stamp is the push-triggered refresh from PR #38 (run 42740035179, started 2026-11-10T02:03:09Z, success). The scheduled cron (`17 11 * * *`) had not produced a run by 16:25Z. The Nov 9 scheduled run (42702433239) failed. This pass did not edit data/deals.json and did not re-fetch prices. The push triggers daily-refresh, which owns the next price check. The committed HTML was behind that deals file: live /men/ already said 74% off, while the HTML on main still said 80% off. This rebuild matches the Nov 10 file. The leftover /fragrance/montblanc-legend-cologne-6-7-oz/ file already 404s live; the sized URL is gone and /fragrance/montblanc-legend-cologne/ is the page that returns 200.

**Muse result:** muse_deals.json is identical to the attached file (56 rows, sha1 26cbc2509317eb00083be99cb218afc8c4359a31). Nothing merged. Still skipped: every eBay row, Walmart/PerfumesAmerica, Nordstrom Rack, Amazon, marketplace sellers, HeavenScent, and the Sephora reference row. Ulta stays compare-only. No prices were invented.

**Merchant order:** scripts/merchants.py was not changed. On this file the build logged "no buy button moved (no two affiliate prices within $2)". Order stays Perfumania, then FragranceShop, then FragranceNet.

**Conversion (generator, so the daily refresh keeps it)**
- /men/ title now leads with Buy. Title: "Buy Men's Cologne Deals Nov 2026: From $17.95 (74% Off)" (55). Meta 128: "Buy men's cologne deals from $17.95 (Calvin Klein Free Cologne). Up to 74% off before Black Friday. Prices checked Nov 10, 2026." The live title before this push was "Men's Cologne Deals Nov 2026: From $17.95 (74% Off)". The lead Buy stays Calvin Klein Free 3.4 oz at $17.95 at FragranceShop, above the cards. /women/ and /unisex/ keep their current titles.
- /men/ and /women/ each get a compact "Black Friday by brand" chip row after the cards. It links the /black-friday/<brand>/ pages that include that gender's bottles: 16 houses on /men/ and 16 on /women/. Maison Margiela is unisex only, so it stays off both rows. The lead price and Buy stay above the cards. No new JavaScript. Card images stay lazy.
- Each indexable /brands/<brand>/ page already linked to /black-friday/<brand>/, and each Black Friday brand page already linked back. This build checks all 20 pairs in both directions.

**New pages (5, config `gift_guides`, so they survive the rebuild). Prices are the Nov 10 deals.json prices.**
- /gifts/perfume-gifts-for-her-under-25/: women's full bottles under $25, minis and sets excluded, lowest price first, 4 bottles from $20.95 (Peace Love & Juicy Couture 3.4 oz $20.95 at FragranceShop, Eternity Air 3.4 oz $20.95, Burberry London 1.0 oz $21.95, CK Beauty 3.4 oz $23.95). Fragrance gifts for him under $25 is the men's list at that cap. Perfume gifts for her under $30 keeps Boss Woman and Eternity, which are $25 or more. Title: "Buy Perfume Gifts for Her Under $25: From $20.95" (48).
- /gifts/christmas-cologne-gifts-under-100/: men's full bottles from $50 up to under $100, 25 bottles from $51.95 (Montblanc Legend 6.7 oz $51.95 at FragranceShop through Burberry Hero 3.4 oz $99.95). Cologne gifts for dad keeps every men's cologne at $50 or more, including Eau Sauvage $101.95, Y Intense $109.95, Uomo Born in Roma Intense $117.95, Sauvage eau de parfum $144.95, Sauvage Elixir $162.95, and Mefisto $189.95. Christmas cologne gifts for him also keeps the bottles under $50. Title: "Buy Christmas Cologne Under $100: From $51.95" (45).
- /gifts/christmas-perfume-gifts-under-100/: women's full bottles from $50 up to under $100, 19 bottles from $57.95 (Dolce & Gabbana The One 2.5 oz $57.95 at FragranceShop). Christmas perfume gifts for mom keeps every women's perfume at $50 or more, including Good Girl Blush $100.95, Idôle $104.95, Paradoxe $106.95, Libre $113.95, J'adore $128.95, and Café Rose $199.99. Christmas perfume gifts for her also keeps the bottles under $50. Title: "Buy Christmas Perfume Under $100: From $57.95" (45).
- /gifts/black-friday-unisex-fragrance-deals/: unisex full bottles, minis and sets excluded, 8 bottles from $24.95 (CK One 1.7 oz $24.95 at Perfumania, CK Everyone 3.3 oz $29.95 at Perfumania, Your Turn 3.4 oz $40.95 at FragranceShop, CK One 6.7 oz $50.99 at FragranceNet, CK Everyone 6.7 oz $56.99 at FragranceNet, Replica Afternoon Delight 3.4 oz $78.95, Replica Jazz Club 3.4 oz $81.95, Replica Bubble Bath 3.4 oz $81.95, the last three at FragranceShop). Black Friday cologne deals and Black Friday perfume deals leave unisex bottles off. The Nov 8 pass skipped a unisex holiday page because that file had 5 full unisex bottles. This file has 8. Title: "Buy Black Friday Unisex Fragrance: From $24.95" (46).
- /gifts/cyber-monday-luxury-fragrance-deals/: men's, women's, and unisex full bottles with a checked compare-at of $110 or more, 43 bottles from $40.95 (Billie Eilish Your Turn 3.4 oz $40.95 at FragranceShop). Luxury fragrance gifts starts at a $120 compare-at. Eight bottles on this page have a compare-at from $110 to $119 and stay off that page: Your Turn, My Happy Peony Picnic, Bright Crystal Absolu, Bad Boy, Luna Rossa Ocean, Black Opium, Euphoria, and Uomo Born in Roma. Black Friday luxury perfume is women's perfume only. Cyber Monday 2026 is November 30. Title: "Buy Cyber Monday Luxury Fragrance: From $40.95" (46).

Each new page has ItemList (Product with AggregateOffer) and FAQPage JSON-LD, a BreadcrumbList, a canonical on https://scentdealsdaily.com/gifts/<slug>/, a 1000×1500 pin, and a lead price plus Buy button before the cards. The homepage chip row, the /gifts/ hub, for him, for her, /men/ or /women/ or /unisex/, and the related guides link them. Sitemap (307 URLs), llms.txt, and feed.xml (177 items) include the five URLs.

**Titles/meta**
The men's title is 55 characters and the meta is 128. The five new titles are 48, 45, 45, 46, and 46. Their metas are 155, 149, 156, 156, and 157. All titles are ≤60. All metas are 70–160. No duplicate titles or descriptions.

**Checks:** local build on the 2026-11-10T02:03:16Z deals file. Sitemap 307 URLs (was 302). 310 HTML files (307 in the sitemap plus noindex /subscribed/, noindex 404, and noindex gift alias). 0 broken internal links. 1,017 JSON-LD blocks parsed. 0 github.io links. Every canonical is on https://scentdealsdaily.com. CNAME is scentdealsdaily.com. Both Google site-verification meta tags, the Impact tag, the Pinterest tag, the Cloudflare beacon, and the Brevo form stay on the pages that already had them. data/deals.json and muse_deals.json were not edited. No request was made to a CJ, Awin, Rakuten, or /go tracking URL. The build string-checked 4,880 affiliate hrefs.

**Deploy:** this push triggers daily-refresh (refresh + build + IndexNow + Pages). Live 200s are confirmed after that run.

## 2026-11-11 (Wed) — women's and unisex CTR, four Christmas buying pages

**Refresh status:** origin/main at the start of this pass was ac23dc46 "daily refresh". data/deals.json is stamped 2026-11-10T18:39:57Z (Nov 10, 2026 2:39 PM ET on the site's existing clock): 88 live deals. This pass did not edit data/deals.json and did not re-fetch prices. Muse deals were not merged. No prices were invented.

**Skipped as already on the site:** /gifts/christmas-cologne-gifts-for-dad/ and /gifts/best-selling-perfumes-2026/. A men's-only gift-set page under $50 has one set (Perry Ellis 360 miniature set, $31.95 at Perfumania), under the 4-product floor, so that URL was not added.

**Merchant order:** scripts/merchants.py was not changed. FragranceShop is 5% and already wins the buy button when another approved store is within $2. On this file the build logged "no buy button moved (no two affiliate prices within $2)". Calvin Klein Free 3.4 oz is already $17.95 at FragranceShop, $2.00 under Perfumania's $19.95, so the button stays on FragranceShop.

**Conversion (generator, so the daily refresh keeps it)**
- /women/ title now leads with Buy, in the same shape as /men/. Title: "Buy Women's Perfume Deals Nov 2026: From $20.95 (76% Off)" (57). Meta 139: "Buy women's perfume deals from $20.95 (Peace Love & Juicy Couture Perfume). Up to 76% off before Black Friday. Prices checked Nov 10, 2026." Lead is Peace Love & Juicy Couture 3.4 oz at $20.95 at FragranceShop. The 76% is the highest checked women's discount.
- /unisex/ title: "Buy Unisex Fragrance Deals Nov 2026: From $24.95 (65% Off)" (58). Meta 125: "Buy unisex fragrance deals from $24.95 (Calvin Klein CK One). Up to 65% off before Black Friday. Prices checked Nov 10, 2026." Lead is CK One 1.7 oz at $24.95 at Perfumania. No FragranceShop price for that bottle is within $2.
- Homepage title: "Buy Fragrance Deals Today: From $17.95 (76% Off)" (48). Meta 89 names the $17.95 floor, the 76% max, and "Prices checked Nov 10, 2026."
- /black-friday/ title: "Buy Black Friday Deals 2026: From $17.95" (40). Meta 126. The sub line is "Prices checked Nov 10, 2026."
- On a 390×700 phone screen, /women/, /unisex/, the homepage, and /black-friday/ show the lowest price and a Buy button without scrolling. The mobile nav stays on one row. The date comes from deals.json "updated". No new JavaScript and no new photo on the lead block.

**New pages (4, config `gift_guides`, so they survive the rebuild). Prices are the Nov 10 deals.json prices.**
- /gifts/christmas-gift-sets-for-her-under-50/: women's boxed sets under $50, 5 sets from $31.95 (Jennifer Lopez Live Luxe 3-piece $31.95 at Perfumania, Guess Girl 3-piece $32.95, Calvin Klein miniature set $47.95, Dsquared2 Red Wood 2-piece $48.95, Lattafa Yara 4-piece $49.95). Christmas perfume gift sets for her keeps the women's sets at $50 and up. Christmas gift sets under $50 also keeps the men's Perry Ellis set. Title: "Buy Christmas Gift Sets for Her Under $50: From $31.95" (54).
- /gifts/christmas-gift-sets-for-men-under-100/: men's boxed sets under $100, 5 sets from $31.95 (Perry Ellis 360 miniature set $31.95 at Perfumania, Paco Rabanne 4-piece $64.95, Polo Classic mini set $64.95, Versace Eros 2-piece $66.95 at FragranceShop, Jean Paul Gaultier set $76.95). Christmas cologne gift sets for men also keeps the Versace Eros set at $102.99 at Perfumania. Title: "Buy Christmas Gift Sets for Men Under $100: From $31.95" (55).
- /gifts/christmas-cologne-gifts-under-50/: men's cologne, 3 oz or larger, under $50, 5 bottles from $17.95 (Calvin Klein Free 3.4 oz $17.95 at FragranceShop, Chrome Legend 4.2 oz $22.95, Bottled Unlimited 3.3 oz $31.95, Cool Water 4.2 oz $39.99 at FragranceNet, Boss In Motion 3.0 oz $44.95 at Perfumania). Cologne gifts for him under $50 keeps the 1.7 oz and 1.0 oz bottles this page drops. Title: "Buy Christmas Cologne Under $50: From $17.95" (44).
- /gifts/christmas-perfume-gifts-under-50/: women's perfume, 3 oz or larger, under $50, 9 bottles from $20.95 (Peace Love & Juicy Couture 3.4 oz $20.95 at FragranceShop through My Happy Peony Picnic 3.4 oz $43.95). Perfume gifts for her under $50 keeps Burberry London 1.0 oz, Touch 1.7 oz, Romance 1.0 oz, and the 1.0 oz Clinique Happy. Title: "Buy Christmas Perfume Under $50: From $20.95" (44).

Each new page has ItemList (Product with AggregateOffer) and FAQPage JSON-LD, a BreadcrumbList, a canonical on https://scentdealsdaily.com/gifts/<slug>/, a 1000×1500 pin, and a lead price plus Buy button before the cards. The homepage, /gifts/, /men/ or /women/, /black-friday/, for him or for her, and the related brand pages link them. Sitemap (311 URLs), llms.txt, and feed.xml include the four URLs.

**Titles/meta**
Women's title is 57 characters and the meta is 139. Unisex is 58 and 125. Homepage is 48 and 89. The Black Friday hub is 40 and 126. The four new titles are 54, 55, 44, and 44. Their metas are 115, 116, 148, and 157. All titles are ≤60. All metas are 70–160. No duplicate titles or descriptions.

**Checks:** local build on the 2026-11-10T18:39:57Z deals file. Sitemap 311 URLs (was 307). 0 broken internal links. JSON-LD parsed (314 pages, 311 breadcrumbs, 2,099 product offers, 302 FAQ pages). 0 github.io links. Every canonical is on https://scentdealsdaily.com. CNAME is scentdealsdaily.com. Both Google site-verification meta tags stay on every page. data/deals.json and muse_deals.json were not edited. No request was made to a CJ, Awin, Rakuten, or /go tracking URL. The build string-checked 4,920 affiliate hrefs.

**Deploy:** this push goes straight to main and triggers daily-refresh (refresh + build + IndexNow + Pages). Live 200s are checked after that run.

## 2026-11-12 (Thu) — seller-page Buy fold, four holiday lists for the bottles that sold

**Refresh status:** origin/main at the start of this pass was 55e88f40 "daily refresh". data/deals.json is stamped 2026-11-11T18:55:32Z (Nov 11, 2026 2:55 PM ET): 89 live deals. This pass did not edit data/deals.json and did not re-fetch prices. muse_deals.json is unchanged since Nov 6 (sha1 26cbc25093, same file as the attached upload). No new 15%+ authorized-retailer row was merged. No prices were invented.

**Skipped as already on the site:** /black-friday/jean-paul-gaultier/, /black-friday/maison-margiela/, /black-friday/calvin-klein/, /gifts/best-selling-colognes-2026/, and /gifts/christmas-cologne-gifts-under-100/. Those URLs stay. The new pages are tighter lists.

**Merchant order:** scripts/merchants.py was not changed. The build logged "no buy button moved (no two affiliate prices within $2)". Calvin Klein Free 3.4 oz is $17.95 at FragranceShop and $19.95 at Perfumania, a $2.00 gap, so the higher-commission store is already the lower price and the button stays on FragranceShop. The price table on each seller page lists that buy-button store first. The deal-page FAQ now says the two prices are within $2 when the button is the higher-commission store.

**Conversion (generator, so the daily refresh keeps it)**
The 17 FragranceShop-family deal pages for the bottles that sold and their closest siblings now lead with a sticky price and one Buy button, then the sibling links, then the photo. The check date is that bottle's checked time from deals.json. On a 390×700 phone screen, Le Male Le Parfum shows $93.95 and Buy at FragranceShop before the bottle photo. The same fold is on the Le Male Christmas gift page, where Ultra Male at $77.95 is the lowest price.
- Le Male line: Le Male Le Parfum $93.95, Le Male Elixir $93.95, Ultra Male $77.95, all at FragranceShop. Titles 54, 51, and 47. Metas 122, 119, and 115.
- Replica: Afternoon Delight $78.95, Jazz Club $81.95, Bubble Bath $81.95, all at FragranceShop. Titles 54, 46, and 48. Metas 119, 111, and 113.
- Calvin Klein: 11 bottles from CK Free $17.95 at FragranceShop through Euphoria $88.99 at FragranceNet. CK One 1.7 oz stays at Perfumania ($24.95; FragranceNet is $29.99, wider than $2). Titles 35–57. Metas 94–116.
Each of these titles starts with Buy, is ≤60 characters, and includes the checked price. Each meta is 70–160 characters, starts with Buy, and includes "Prices checked". No duplicate titles. CJ SIDs on the deal pages stay deal-slug-placement. Hub links to these bottles keep the product slug.

**New pages (4, config `gift_guides`, so they survive the rebuild). Prices are the Nov 11 deals.json prices.**
- /gifts/le-male-christmas-gifts/: Le Male Le Parfum 4.2 oz $93.95, Le Male Elixir 4.2 oz $93.95, Ultra Male 4.2 oz $77.95, all at FragranceShop. Lowest price first, so Ultra Male leads. Le Beau stays on best-selling colognes 2026. Title: "Buy Le Male Christmas Gifts Under $100: From $77.95" (51). Meta 150.
- /gifts/replica-christmas-gifts/: Afternoon Delight 3.4 oz $78.95, Jazz Club 3.4 oz $81.95, Bubble Bath 3.4 oz $81.95, all at FragranceShop. Title: "Buy Replica Christmas Fragrance Gifts: From $78.95" (50). Meta 154.
- /gifts/calvin-klein-christmas-fragrance-deals/: 11 Calvin Klein bottles from $17.95 (CK Free 3.4 oz at FragranceShop through Euphoria 3.3 oz $88.99 at FragranceNet). Title: "Buy Calvin Klein Christmas Deals: From $17.95" (45). Meta 154.
- /gifts/black-friday-calvin-klein-under-30/: 6 Calvin Klein bottles under $30, from $17.95 (CK Free, Eternity Air $20.95, Beauty $23.95, CK One 1.7 oz $24.95 at Perfumania, CK Everyone 3.3 oz $29.95 at Perfumania, Eternity 3.4 oz $29.95). Title: "Buy Black Friday CK Deals Under $30: From $17.95" (48). Meta 150.

Each new page has ItemList (Product with AggregateOffer) and FAQPage JSON-LD, a BreadcrumbList, a canonical on https://scentdealsdaily.com/gifts/<slug>/, a 1000×1500 pin, and a lead price plus Buy button before the cards. Inbound links: the homepage, /gifts/, the matching gender page, the brand page, and the Black Friday brand page. The Le Male, Replica, and Calvin Klein deal pages also link the guide that contains that bottle. Sitemap (318 URLs, was 314), llms.txt, and feed.xml (186 items) include the four URLs.

**Titles/meta**
The four new titles are 51, 50, 45, and 48. Their metas are 150, 154, 154, and 150. The 17 seller-page titles are 35–57 and the metas are 94–122. All titles are ≤60. All metas are 70–160. No duplicate titles or descriptions.

**Checks:** local build on the 2026-11-11T18:55:32Z deals file. Sitemap 318 URLs (was 314). 0 broken internal links. JSON-LD parsed (321 pages, 318 breadcrumbs, 247 item lists, 2,136 product offers, 309 FAQ pages). 0 github.io links. Every canonical is on https://scentdealsdaily.com. CNAME is scentdealsdaily.com. Both Google site-verification meta tags stay on every page. data/deals.json and muse_deals.json were not edited. weekly-email.yml and send_weekly_email.py were not edited. No request was made to a CJ, Awin, Rakuten, or /go tracking URL. The build string-checked 4,992 affiliate hrefs. A local phone-size render of the Le Male Le Parfum deal page and the Le Male Christmas gift page showed the price and Buy button before the bottle photo. Affiliate hosts were mapped to localhost for that render.

**Deploy:** optimizer commit bf6d18ed is on origin/main. Push-triggered daily-refresh run 43263716653 (head bf6d18ed, https://github.com/Aministan/scentdealsdaily/actions/runs/43263716653) passed build and deploy. The bot committed 18a326fc "daily refresh" during that job (data stamped 2026-11-12T16:54:29Z, still 89 deals). After that deploy these URLs returned 200 on https://scentdealsdaily.com, with canonicals on https://scentdealsdaily.com, and they are in the live sitemap (318 URLs, lastmod 2026-11-12): /gifts/le-male-christmas-gifts/, /gifts/replica-christmas-gifts/, /gifts/calvin-klein-christmas-fragrance-deals/, /gifts/black-friday-calvin-klein-under-30/, /fragrance/jean-paul-gaultier-le-male-le-parfum-cologne/, /fragrance/calvin-klein-free-cologne/, /fragrance/maison-margiela-replica-afternoon-delight/. Live titles match the built titles. The gift pages say "Prices checked Nov 12, 2026." The homepage returned 200.
