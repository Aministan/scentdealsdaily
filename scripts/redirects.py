#!/usr/bin/env python3
"""Redirect pages for retired URLs (Search Console "Not found (404)", Dec 16).

GitHub Pages cannot do server 301s, so each old path gets a noindex page with
a meta refresh, a canonical, JS location.replace, and a visible link. These
pages are written after the sitemap, llms.txt, and feeds, and are never added
to them. A path that is a real built page again is left alone. If a target
ever stops being built, the redirect falls back to its section hub, then the
homepage, and says so, instead of blocking the deploy.
"""
import html
import os

REDIRECTS = {
    "/gifts/christmas-gift-sets-for-men-under-100/": "/gifts/gift-sets/",
    "/gifts/christmas-cologne-gifts-for-brother/": "/gifts/cologne-gifts-for-brother/",
    "/gifts/christmas-cologne-gifts-for-son/": "/gifts/cologne-gifts-for-son/",
    "/gifts/christmas-perfume-gifts-for-sister/": "/gifts/perfume-gifts-for-sister/",
    "/best/afternoon-delight-deal/": "/fragrance/maison-margiela-replica-afternoon-delight/",
    "/best/ck-free-deal/": "/fragrance/calvin-klein-free-cologne/",
    "/best/donna-born-in-roma-deal/": "/fragrance/valentino-donna-born-in-roma-perfume/",
    "/best/fresh-perfume-deals-under-50/": "/best/perfume-deals-under-50/",
    "/best/good-girl-blush-deal/": "/fragrance/carolina-herrera-good-girl-blush-perfume/",
    "/best/jazz-club-deal/": "/fragrance/maison-margiela-replica-jazz-club/",
    "/best/maison-margiela-replica-scents/": "/brands/maison-margiela/",
    "/best/uomo-born-in-roma-deal/": "/fragrance/valentino-uomo-born-in-roma-cologne/",
    "/brands/hermes/": "/fragrance/hermes-h24-eau-de-toilette/",
    "/brands/ralph-lauren/": "/fragrance/ralph-lauren-romance-perfume/",
    "/gifts/good-girl-perfume-gift-deals/": "/best/good-girl-deal/",
    "/gifts/replica-christmas-gifts/": "/gifts/replica-gifts-december-2026/",
    "/best/bad-boy-deal/": "/fragrance/carolina-herrera-bad-boy-cologne/",
    "/best/most-wanted-3-4-deal/": "/fragrance/azzaro-the-most-wanted-parfum-cologne-3-4-oz/",
    "/best/most-wanted-parfum-deal/": "/fragrance/azzaro-the-most-wanted-parfum-cologne-3-4-oz/",
    "/best/stronger-with-you-intensely-deal/": "/fragrance/giorgio-armani-stronger-with-you-intensely-cologne/",
    "/best/warm-spicy-cologne-deals/": "/best/woody-amber-cologne-deals/",
}


def _built(out, path):
    return os.path.isfile(os.path.join(out, path.lstrip("/"), "index.html"))


def write_redirects(out, base, prefix=""):
    written = []
    for old, target in REDIRECTS.items():
        if _built(out, old):
            print(f"redirect {old}: real page built, left alone")
            continue
        chosen = target
        if not _built(out, chosen):
            hub = "/" + target.strip("/").split("/")[0] + "/"
            chosen = hub if _built(out, hub) else "/"
            print(f"redirect {old}: target {target} not built, falling back to {chosen}")
        url = f"{base}{prefix}{chosen}"
        esc = html.escape(url, quote=True)
        page = (
            "<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
            "<meta name=\"google-site-verification\" content=\"GASeKy1uEWpsrSn1II701znBYlw6mBhAwvimW0Yi8Io\" />\n"
            "<meta name=\"google-site-verification\" content=\"AnNdRzKxRNra8nkj3gri7zC9kJYJ-aZehksWkrfImx4\" />\n"
            "<!-- Google tag (gtag.js) -->\n"
            "<script async src=\"https://www.googletagmanager.com/gtag/js?id=G-XKR2Q2MGNY\"></script>\n"
            "<script>\n"
            "  window.dataLayer = window.dataLayer || [];\n"
            "  function gtag(){dataLayer.push(arguments);}\n"
            "  gtag('js', new Date());\n"
            "  gtag('config', 'G-XKR2Q2MGNY');\n"
            "</script>\n"
            f"<script src=\"{prefix}/channel.js\" defer></script>\n"
            "<title>This page has moved | ScentDealsDaily</title>\n"
            "<meta name=\"robots\" content=\"noindex\">\n"
            f"<meta http-equiv=\"refresh\" content=\"0; url={esc}\">\n"
            f"<link rel=\"canonical\" href=\"{esc}\">\n"
            f"<script>location.replace({url!r} + location.search + location.hash);</script>\n"
            "</head>\n<body>\n"
            f"<p>This page has moved. <a href=\"{esc}\">Continue to {html.escape(chosen)}</a></p>\n"
            "</body>\n</html>\n"
        )
        dest = os.path.join(out, old.lstrip("/"))
        os.makedirs(dest, exist_ok=True)
        with open(os.path.join(dest, "index.html"), "w", encoding="utf-8") as fh:
            fh.write(page)
        written.append((old, chosen))
    print(f"redirects: {len(written)} retired URLs redirect to built pages")
    return written
