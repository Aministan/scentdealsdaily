#!/usr/bin/env python3
"""Render data/deals.json -> static site in site/. Usage: SITE_URL=https://... python3 scripts/build.py

Also writes site/404.html (branded, noindex). That file is not added to sitemap.xml,
llms.txt, the feed, or IndexNow, which submits the sitemap.
Every page except the homepage, the 404, and a gift URL that canonicalizes to
another guide gets a visible breadcrumb trail and one BreadcrumbList JSON-LD
block. A parent crumb is emitted only when that hub page was built (for example
/gifts/); a section with no hub is skipped.
"""
import json, os, html, re, datetime, urllib.parse, shutil, tempfile
import links
import merchants
import stock_state
import price_index
try:
    import pins as giftpins
except ImportError as _pin_err:
    raise SystemExit("gift pin images need Pillow. Install it with: python3 -m pip install pillow") from _pin_err
import product_images
try:
    from zoneinfo import ZoneInfo
    ET=ZoneInfo("America/New_York")
except Exception:
    ET=datetime.timezone(datetime.timedelta(hours=-5))
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT=f"{ROOT}/site"
# site/ is wiped and regenerated; keep promo videos in site/media across that rebuild.
_media_tmp=None
if os.path.isdir(f"{OUT}/media"):
    _media_tmp=tempfile.mkdtemp(prefix="sdd-media-")
    shutil.copytree(f"{OUT}/media", f"{_media_tmp}/media")
if os.path.isdir(OUT): shutil.rmtree(OUT)
os.makedirs(OUT, exist_ok=True)
shutil.copyfile(os.path.join(ROOT, "scripts", "channel.js"), os.path.join(OUT, "channel.js"))
BASE=os.environ.get("SITE_URL","https://scentdealsdaily.com").rstrip("/")
_b=urllib.parse.urlsplit(BASE); BASE=urllib.parse.urlunsplit((_b.scheme,_b.netloc.lower(),_b.path,"",""))  # CI passes "Aministan.github.io"; canonicals, sitemap and IndexNow need the lowercase host
PREFIX=os.environ.get("PATH_PREFIX","")  # custom domain scentdealsdaily.com serves from the root (was /scentdealsdaily on aministan.github.io)
FEED_HREF=f"{BASE}{PREFIX}/feed.xml"
CUSTOM_DOMAIN=os.environ.get("CUSTOM_DOMAIN","scentdealsdaily.com")  # written to site/CNAME so every rebuild keeps the GitHub Pages custom domain
NEWSLETTER_ENDPOINT=os.environ.get("NEWSLETTER_ENDPOINT","#newsletter-placeholder")
NAME="ScentDealsDaily"
D=json.load(open(f"{ROOT}/data/deals.json"))
_sku_n=links.attach_image_skus(D.get("deals"))+links.attach_image_skus(D.get("gifts"))+links.attach_image_skus(D.get("dupes"))
if _sku_n:
    print(f"image sku: {_sku_n} rows tagged from an fs###### photo")
CFG=json.load(open(f"{ROOT}/data/config.json"))
BRAND_GUIDES=json.load(open(f"{ROOT}/data/brand_guides.json"))
def _load_gift_noindex():
    """Slugs that stay live but are too thin to index. A missing file is a build error."""
    raw=json.load(open(f"{ROOT}/data/noindex_gifts.json"))
    slugs=raw.get("slugs") if isinstance(raw, dict) else raw
    if not isinstance(slugs, list) or not all(isinstance(s, str) and s and "/" not in s for s in slugs):
        raise SystemExit("data/noindex_gifts.json needs a slugs list of page slugs")
    return frozenset(slugs)
GIFT_NOINDEX=_load_gift_noindex()
# Guides that fall under their minimum stay on disk as noindex,follow.
_THIN_GIFT_NOINDEX=set()
def gift_noindex(slug):
    return bool(slug) and (slug in GIFT_NOINDEX or slug in _THIN_GIFT_NOINDEX or slug in GIFT_CANONICAL_OVERRIDES)
def sale_archive_expired(now=None):
    """Nov 2026 Black Friday and Cyber Monday pages stay live as archives after Dec 1."""
    now=now or _promo_now()
    return now>=datetime.datetime(2026, 12, 2, 0, 0, 0, tzinfo=ET)
def sale_archive_path(path):
    """True for an expired Black Friday or Cyber Monday archive URL this pass noindexes."""
    stem=(path or "").replace("\\","/").lstrip("/")
    if stem.endswith("/index.html"):
        stem=stem[:-len("/index.html")]
    elif stem.endswith("index.html"):
        stem=stem[:-len("index.html")]
    stem=stem.strip("/")
    if stem=="black-friday" or stem.startswith("black-friday/") or stem.startswith("black-friday-"):
        return True
    if stem.startswith("cyber-monday-") or stem=="best/cyber-monday-cologne-deal":
        return True
    return False
def sale_archive_noindex(path):
    return sale_archive_expired() and sale_archive_path(path)
UTILITY_SITEMAP_OMIT=("/sponsor/","/privacy/","/disclosure/")
def sitemap_urls():
    """Indexable pages for sitemap.xml. Utility pages stay live and stay out of the sitemap."""
    omit={f"{BASE}{PREFIX}{path}" for path in UTILITY_SITEMAP_OMIT}
    return [u for u in PAGES if u not in omit]
def write_sitemap():
    day=max(upd.astimezone(ET).date(), datetime.datetime.now(ET).date())
    open(f"{OUT}/sitemap.xml","w").write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+"".join(f"<url><loc>{u}</loc><lastmod>{day:%Y-%m-%d}</lastmod></url>" for u in sitemap_urls())+"</urlset>\n")
# One page per intent (Dec 21, 2026 lab): these gift guides stay live at 200
# so existing links keep working, but they canonicalize to the page that owns
# the intent, carry noindex,follow, and stay out of the sitemap. /vs/ owns
# branded comparisons; /fragrance-gift-sets/ is the header-linked gift-set hub.
GIFT_CANONICAL_OVERRIDES={
    "good-girl-vs-la-vie-est-belle": "/vs/la-vie-est-belle-vs-good-girl/",
    "gift-sets": "/fragrance-gift-sets/",
}
GIFT_CANONICAL_OVERRIDE_RELS={f"gifts/{_s}/index.html" for _s in GIFT_CANONICAL_OVERRIDES}
def _thin_gift_fallback(slug, text):
    """True for a published guide under its bottle minimum this build.

    Such a guide stays on disk as noindex,follow (see _THIN_GIFT_NOINDEX),
    so audits written for indexable guides must not also demand the bottle
    minimum, sitemap/llms/feed listing, or hub links from it. The fallback
    itself is still checked: noindex,follow on the page, and the URL out of
    sitemap.xml, llms.txt, and feed.xml. A statically noindexed guide takes
    the same path. Indexable guides return False and keep every existing check.
    """
    if slug not in _THIN_GIFT_NOINDEX and slug not in GIFT_NOINDEX:
        return False
    rel=f"gifts/{slug}/index.html"
    if 'content="noindex,follow"' not in text.split("</head>", 1)[0]:
        raise SystemExit(f"{rel}: a noindex guide is still indexed")
    loc=f"{BASE}{PREFIX}/gifts/{slug}/"
    for listing in ("sitemap.xml", "llms.txt", "feed.xml"):
        path=f"{OUT}/{listing}"
        if os.path.isfile(path) and loc in open(path, encoding="utf-8").read():
            raise SystemExit(f"{rel}: a noindex guide is in {listing}")
    print(f"{rel}: noindex, still on disk")
    return True
# Related-link rail on each /gifts/ page. Indexed, proven, or Search Console pages only.
GIFT_RELATED_RAIL=(
    "christmas-fragrance-gifts-for-her","christmas-fragrance-gifts-for-him","best-fragrance-gifts-under-100",
    "christmas-cologne-gifts-for-him-under-100","christmas-perfume-gifts-for-her-under-100","best-selling-fragrance-gifts-december-2026",
    "for-him","for-her","le-male-christmas-gifts","la-vie-est-belle-christmas-gifts",
    "good-girl-perfume-gift-deals","best-selling-colognes-2026","christmas-cologne-gifts-under-100",
    "christmas-perfume-gifts-under-100","luxury-fragrance-gifts","stocking-stuffer-minis",
    "veterans-day-cologne-gifts","holiday-gift-sets","fragrance-gifts-for-teens",
    "perfume-gifts-for-mother-in-law","black-friday-gift-sets",
)
e=html.escape
CJ_PM="https://www.tkqlhce.com/click-101905413-15733833"
CJ_FS="https://www.anrdoezrs.net/click-101905413-16941523"
# Rakuten Advertising deep link. id is the publisher tracking id; do not encode the asterisk.
RAKUTEN_DEEPLINK="https://click.linksynergy.com/deeplink?id=cED93qTW*cI&mid=216"
def _host(url):
    return (urllib.parse.urlparse(url).hostname or "").lower()
def is_perfumania(url):
    if not isinstance(url,str) or not url: return False
    if "tkqlhce.com/click-101905413-15733833" in url: return True
    h=_host(url)
    return h=="perfumania.com" or h.endswith(".perfumania.com")
def is_fragranceshop(url):
    if not isinstance(url,str) or not url: return False
    if "anrdoezrs.net/click-101905413-16941523" in url: return True
    h=_host(url)
    return h=="fragranceshop.com" or h.endswith(".fragranceshop.com")
def is_fragrancenet(url):
    if not isinstance(url,str) or not url: return False
    h=_host(url)
    return h=="fragrancenet.com" or h.endswith(".fragrancenet.com")
def is_ecosmetics(url):
    if not isinstance(url,str) or not url: return False
    h=_host(url)
    return h=="ecosmetics.com" or h.endswith(".ecosmetics.com")
def is_hottperfume(url):
    if not isinstance(url,str) or not url: return False
    h=_host(url)
    return h=="hottperfume.com" or h.endswith(".hottperfume.com")
def is_rakuten(url):
    if not isinstance(url,str) or not url: return False
    h=_host(url)
    return h=="click.linksynergy.com" or h.endswith(".linksynergy.com")
def is_cj(url):
    """Any CJ click URL for this publisher (click-101905413-<adid>), whatever the domain or ad id."""
    return isinstance(url,str) and "click-101905413-" in url
def is_affiliate(url):
    return is_perfumania(url) or is_fragranceshop(url) or is_fragrancenet(url) or is_ecosmetics(url) or is_hottperfume(url) or is_cj(url) or is_rakuten(url)
# Page context for the CJ shopper id. Set with use_sid() before a page's HTML is built.
CTX={"type":"site","slug":""}
def _sid_part(s):
    return re.sub(r"-{2,}","-",re.sub(r"[^a-z0-9-_]+","-",(s or "").lower())).strip("-")
def use_sid(typ, slug=""):
    CTX["type"]=_sid_part(typ) or "site"
    CTX["slug"]=_sid_part(slug)
def make_sid(placement, product=""):
    """<pagetype>-<slug>-<placement>, charset [a-z0-9-_], at most 64 characters.

    A hub Buy link passes the product slug. It is placed in front of the page
    slug, so a sid that does not fit keeps the product and cuts the page slug.
    The placement (cta, table, grid, also) is never the part that is cut.
    Deal pages already store the product as the page slug and stay as they are.
    """
    typ,page,place=CTX["type"],CTX["slug"],_sid_part(placement) or "link"
    extra="" if typ=="deal" else _sid_part(product)
    slug="-".join(p for p in (extra, page) if p)
    sid="-".join(p for p in (typ, slug, place) if p)
    if len(sid)<=64: return sid
    budget=64-len(typ)-len(place)-2
    cut=""
    if slug and budget>=1:
        cut=slug[:budget].rstrip("-")
        if len(slug)>budget and "-" in cut: cut=cut.rsplit("-",1)[0]
        cut=cut.strip("-")
    sid="-".join(p for p in (typ, cut, place) if p)
    return sid[:64].strip("-")
def add_sid(url, sid):
    """Put sid on the CJ click URL. Leave every other query parameter, including url=, byte-for-byte."""
    sid_q=urllib.parse.quote(sid, safe="-_")
    frag=""
    if "#" in url:
        url,frag=url.split("#",1); frag="#"+frag
    if "?" not in url: return url+"?sid="+sid_q+frag
    base,query=url.split("?",1)
    parts=[p for p in query.split("&") if p and not p.startswith("sid=")]
    return base+"?sid="+sid_q+(("&"+("&".join(parts))) if parts else "")+frag
_SID_PRODUCTS=None
def product_slug_for_url(url):
    """Product slug for a retailer URL already stored on a deal, gift, or dupe. No network."""
    global _SID_PRODUCTS
    if _SID_PRODUCTS is None:
        mapping={}
        def remember(raw, slug_s):
            if isinstance(raw, str) and raw and slug_s:
                mapping.setdefault(raw, slug_s)
        for d in list(D.get("deals") or [])+list(D.get("gifts") or [])+list(D.get("dupes") or []):
            if d.get("brand") and d.get("name"):
                slug_s=frag_slug(d)
            elif d.get("dupe"):
                slug_s=slug(str(d["dupe"]))
            else:
                continue
            remember(d.get("url"), slug_s)
            also=d.get("also")
            if isinstance(also, dict):
                remember(also.get("url"), slug_s)
            for c in d.get("comps") or []:
                if isinstance(c, dict):
                    remember(c.get("url"), slug_s)
        try:
            import sales_pages
            sales=sales_pages.load_sales()
        except Exception:
            sales={}
        extra=[]
        best=sales.get("bestsellers") or {}
        extra.extend(best.get("fragranceshop") or [])
        extra.extend(best.get("fragrancenet") or [])
        extra.extend(sales.get("gift_sets") or [])
        extra.extend(sales.get("le_male") or [])
        for row in extra:
            if isinstance(row, dict):
                remember(row.get("url"), sales_pages._slug(sales_pages._label(row)))
        _SID_PRODUCTS=mapping
    if not isinstance(url, str) or not url:
        return ""
    return _SID_PRODUCTS.get(url) or ""
def affiliate_url(url, placement="link", product=""):
    """CJ deep link for Perfumania and FragranceShop. Rakuten deep link for FragranceNet."""
    if not isinstance(url,str) or not url: return url
    if not product and CTX.get("type")!="deal":
        product=product_slug_for_url(url)
    sid=make_sid(placement, product)
    if is_cj(url): return add_sid(url, sid)
    if is_ecosmetics(url):
        import ecosmetics
        click=ecosmetics.click_for(url)
        if click: return add_sid(click, sid)
        return url
    if is_hottperfume(url):
        import hottperfume
        click=hottperfume.click_for(url)
        if click: return click
        return url
    if is_rakuten(url): return url
    if is_fragrancenet(url):
        return RAKUTEN_DEEPLINK+"&murl="+urllib.parse.quote(url, safe="")
    cj = CJ_PM if is_perfumania(url) else CJ_FS if is_fragranceshop(url) else None
    if not cj: return url
    p=urllib.parse.urlparse(url)
    base=cj+"?sid="+urllib.parse.quote(sid, safe="-_")
    if (p.path or "") in ("","/") and not p.query and not p.fragment: return base
    return base+"&url="+urllib.parse.quote(url,safe="")
def ext_a(url, inner, cls="", style="", placement="link", product=""):
    href=e(affiliate_url(url, placement, product))
    extra=(f' class="{cls}"' if cls else "")+(f" style='{style}'" if style else "")
    # Affiliate anchors are for a person clicking. No prefetch, prerender, or dns-prefetch.
    if is_affiliate(url) or links.is_tracking_url(url):
        return f'<a{extra} rel="nofollow sponsored noopener" target="_blank" href="{href}">{inner}</a>'
    return f"<a{extra} rel='nofollow sponsored noopener' target=_blank href='{href}'>{inner}</a>"
def slug(s): return re.sub(r"[^a-z0-9]+","-",s.lower()).strip("-")
def frag_slug(d):
    """Fragrance URL. A second size of a name already on the site gets the size in the path."""
    base=slug(f"{d['brand']} {d['name']}")
    if d.get("url_size"): return slug(f"{d['brand']} {d['name']} {d.get('size') or ''}")
    return base
def _load_youtube_shorts():
    """Verified Buffer Shorts. A missing file skips every embed. A bad row is dropped."""
    path=os.path.join(ROOT, "data", "youtube-shorts.json")
    if not os.path.isfile(path):
        return {}
    try:
        rows=json.load(open(path, encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"youtube shorts skipped: {exc}")
        return {}
    if not isinstance(rows, list):
        print("youtube shorts skipped: data/youtube-shorts.json is not a list")
        return {}
    found={}
    for row in rows:
        if not isinstance(row, dict):
            continue
        vid=row.get("videoId") or ""
        target=row.get("targetPath") or ""
        embed=row.get("embedUrl") or ""
        watch=row.get("youtubeUrl") or ""
        thumb=row.get("thumbnailUrl") or ""
        title=row.get("title") or ""
        uploaded=row.get("uploadDate") or ""
        duration=row.get("durationIso") or ""
        if not re.fullmatch(r"[A-Za-z0-9_-]{11}", vid):
            continue
        if target!=f"/fragrance/{target.strip('/').split('/')[-1]}/" or not target.startswith("/fragrance/"):
            continue
        if embed!=f"https://www.youtube-nocookie.com/embed/{vid}":
            continue
        if watch!=f"https://www.youtube.com/shorts/{vid}":
            continue
        if thumb!=f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg":
            continue
        if not title or not uploaded.endswith("Z") or not re.fullmatch(r"PT\d+S", duration):
            continue
        found[target]=row
    return found
YT_SHORTS=_load_youtube_shorts()
def youtube_short_for(d):
    """The Short for this priced bottle. A dropped or unpriced SKU returns nothing."""
    if not isinstance(d, dict) or d.get("kept_missing") or d.get("in_stock") is False:
        return None
    if not d.get("brand") or not d.get("name"):
        return None
    if not price_is_current(d.get("checked")):
        return None
    price=d.get("price")
    if isinstance(price, bool) or not isinstance(price, (int, float)) or price<=0:
        return None
    return YT_SHORTS.get(f"/fragrance/{frag_slug(d)}/")
def youtube_short_html(d):
    """Click-to-play facade below the fold. YouTube JS loads only after a click."""
    row=youtube_short_for(d)
    if not row:
        return ""
    title=row["title"]
    watch=row["youtubeUrl"]
    embed=row["embedUrl"]
    thumb=row["thumbnailUrl"]
    return (
        "<section class='box short-check'><h2 style='margin-top:0'>Short video price check</h2>"
        f"<p class='meta'>{e(title)}</p>"
        "<div class='short-video'>"
        f"<a href='{e(watch)}' data-yt-embed='{e(embed)}' data-yt-title='{e(title)}' rel='noopener'>"
        f"<img src='{e(thumb)}' alt='{e(title)}' width='480' height='360' loading='lazy' decoding='async'>"
        "<span class='short-play'><span>Play short</span></span></a>"
        "</div>"
        f"<noscript><p><a href='{e(watch)}' rel='noopener'>Watch the short on YouTube</a></p></noscript>"
        f"<p class='meta'><a href='{e(watch)}' rel='noopener'>Open on YouTube</a></p>"
        "</section>"
    )
def youtube_short_ld(d):
    row=youtube_short_for(d)
    if not row:
        return None
    title=row["title"]
    return {
        "@context": "https://schema.org",
        "@type": "VideoObject",
        "name": title,
        "description": f"{title} Short video price check from ScentDealsDaily.",
        "thumbnailUrl": row["thumbnailUrl"],
        "uploadDate": row["uploadDate"],
        "duration": row["durationIso"],
        "contentUrl": row["youtubeUrl"],
        "embedUrl": row["embedUrl"],
    }
import unicodedata
BRAND_CANON={"Lancome":"Lancôme","Mont Blanc":"Montblanc","Hermes":"Hermès"}  # retailer spellings -> the brand's own; one brand page
def canon(b): return BRAND_CANON.get(b,b)
def bslug(b): return slug(unicodedata.normalize("NFKD",canon(b)).encode("ascii","ignore").decode())
def sz(size): return re.sub(r"\s+"," ",size or "").strip().rstrip(".")
def _fullname(d):
    """Display name without a doubled brand ("Azzaro Azzaro Cologne" -> "Azzaro Cologne"). URLs keep brand+name slugs."""
    b,n=d['brand'],d['name']; cb=canon(b)
    if n.lower().startswith(b.lower()+" "): return cb+n[len(b):]
    if n.lower().startswith(cb.lower()+" "): return n
    last=cb.split()[-1]
    if " " in cb and n.lower().startswith(last.lower()+" "): return cb+n[len(last):]  # Hugo Boss + "Boss Bottled ..." -> "Hugo Boss Bottled ..."
    def fold(s):
        return re.sub(r"[^a-z0-9]+"," ", s.lower().replace("&"," and ")).strip()
    folded, brand_folded=fold(n), fold(cb)
    words=[w for w in brand_folded.split() if w!="and"]
    if folded==brand_folded or folded.startswith(brand_folded+" ") or (words and all(re.search(r"\b"+re.escape(w)+r"\b", folded) for w in words)):
        return n
    return f"{cb} {n}"
def fullname(d):
    """Display name; drops a stray "Spray" before Cologne/Perfume ("Defy Spray Cologne" -> "Defy Cologne")."""
    return re.sub(r" Spray (Cologne|Perfume)$",r" \1",_fullname(d))
# US fluid ounce. Used only after the size string itself parses as one volume.
FL_OZ_ML=29.5735295625
_OZ_UNIT=re.compile(r"(\d+(?:\.\d+)?)\s*(?:fl\.?\s*)?oz\b", re.I)
_ML_UNIT=re.compile(r"(\d+(?:\.\d+)?)\s*ml\b", re.I)
_AMBIGUOUS_SIZE=re.compile(r"\b(?:sets?|coffrets?|pieces|piece|pcs)\b", re.I)
CHECKOUT_NOTE="The retailer's checkout price governs."
def parse_volume(size):
    """(ounces, milliliters) from one size string.

    A missing size, a set, or two amounts is unparseable and returns None.
    A single ounce fills milliliters by the fluid-ounce factor. A single
    milliliter fills ounces the same way. Both units on one size are kept
    as written.
    """
    text=size if isinstance(size, str) else ""
    if not text.strip() or _AMBIGUOUS_SIZE.search(text): return None
    ozs=_OZ_UNIT.findall(text)
    mls=_ML_UNIT.findall(text)
    if len(ozs)>1 or len(mls)>1 or (not ozs and not mls): return None
    try:
        oz_v=float(ozs[0]) if ozs else None
        ml_v=float(mls[0]) if mls else None
    except ValueError:
        return None
    if oz_v is not None and oz_v<=0: return None
    if ml_v is not None and ml_v<=0: return None
    if oz_v is None and ml_v is None: return None
    if oz_v is None: oz_v=ml_v/FL_OZ_ML
    if ml_v is None: ml_v=oz_v*FL_OZ_ML
    return oz_v, ml_v
def oz(size):
    vol=parse_volume(size); return vol[0] if vol else None
def _price_of(d):
    if not isinstance(d, dict): return None
    price=d.get("price")
    if isinstance(price, bool) or not isinstance(price, (int, float)) or price<=0: return None
    return float(price)
def _unit_rate(d, idx):
    vol=parse_volume(d.get("size") if isinstance(d, dict) else "")
    price=_price_of(d)
    if not vol or price is None: return None
    denom=vol[idx]
    if not denom: return None
    return price/denom
def per_oz(d):
    return _unit_rate(d, 0)
def per_ml(d):
    return _unit_rate(d, 1)
def unit_money(value):
    if value is None: return ""
    if value<0.005: return f"${value:.3f}"
    return f"${value:.2f}"
def unit_pair(d):
    po, pm=per_oz(d), per_ml(d)
    if po is None or pm is None: return ""
    return f"{unit_money(po)}/oz · {unit_money(pm)}/ml"
def unit_price_html(d):
    pair=unit_pair(d)
    if not pair: return ""
    return f"<p class='unit'>{pair}</p>"
def price_unit_note(d):
    """Unit prices when the size parses, and the checkout note either way."""
    pair=unit_pair(d)
    if pair: return f"<p class='unit'>{pair}. {CHECKOUT_NOTE}</p>"
    return f"<p class='meta'>{CHECKOUT_NOTE}</p>"
def unit_bits(d, note=False):
    """Inline unit price for a grid price card. No extra grid item."""
    pair=unit_pair(d)
    bits=f" <span class='unit'>{pair}</span>" if pair else ""
    if note: bits+=f" <span class='meta'>{CHECKOUT_NOTE}</span>"
    return bits
def sort_key(d):
    """Hidden sort fields. Omitted when the price or the size cannot be used."""
    if not isinstance(d, dict): return ""
    bits=[]
    price=_price_of(d)
    if price is not None: bits.append(f'data-price="{price:.2f}"')
    off=d.get("pct_off")
    if isinstance(off, (int, float)) and not isinstance(off, bool): bits.append(f'data-off="{int(off)}"')
    po=per_oz(d)
    if po is not None: bits.append(f'data-oz="{po:.4f}"')
    if not bits: return ""
    return "<span class='sort-key' hidden "+" ".join(bits)+"></span>"
def sort_bar():
    return ("<div class='sortbar'>"
            "<label class='meta' for='deal-sort'>Sort</label>"
            "<select id='deal-sort'>"
            "<option value='featured' selected>Featured</option>"
            "<option value='price'>Price</option>"
            "<option value='off'>% off</option>"
            "<option value='oz'>$/oz</option>"
            "</select>"
            f"<span class='meta'>{CHECKOUT_NOTE}</span></div>")
def _check_volume():
    if oz("3.4 oz.")!=3.4 or oz("3.4 fl oz")!=3.4: raise SystemExit("ounce parser missed a single size")
    if oz("Gift set") is not None or oz("") is not None or oz("3.4 oz and 1.7 oz") is not None:
        raise SystemExit("unparseable size produced a volume")
    ml=parse_volume("100 ml")
    if not ml or abs(ml[1]-100)>0.001: raise SystemExit("milliliter parser missed a single size")
    both=parse_volume("3.4 oz / 100 ml")
    if not both or abs(both[0]-3.4)>0.001 or abs(both[1]-100)>0.001:
        raise SystemExit("a size with both units was not kept as written")
    if abs(per_oz({"price":34.0,"size":"3.4 oz."})-10)>0.01: raise SystemExit("per ounce math")
    if per_oz({"price":10,"size":""}) is not None or per_oz({"size":"3.4 oz."}) is not None or per_ml({"price":"9.99","size":"3.4 oz."}) is not None:
        raise SystemExit("a missing price or size invented a unit price")
_check_volume()
def money(x): return f"${x:,.2f}"
def fit(cands,n=60):
    """First candidate that fits n chars (search-result width), else the shortest."""
    cands=[c for c in cands if c]
    return next((c for c in cands if len(c)<=n),min(cands,key=len))
def clip(t,n=160):
    """Trim a meta description at a word boundary so it isn't cut mid-word in results."""
    if len(t)<=n: return t
    t=t[:n-1].rsplit(" ",1)[0].rstrip(",;:(–-. ")
    return t+"."
upd=datetime.datetime.strptime(D["updated"],"%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)
upd_h=upd.astimezone(ET).strftime("%b %-d, %Y %-I:%M %p ET")
# The price-check time in data/deals.json. Article pins use it as published and modified.
_ARTICLE_STAMP=D["updated"] if re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", str(D.get("updated") or "")) else ""
def checked_h(raw):
    """Price-check time for one row. Same ET format as the file timestamp."""
    m=re.match(r"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})Z", str(raw or ""))
    if not m: return str(raw) if raw and "T" not in str(raw) else upd_h
    dt=datetime.datetime.strptime(m.group(1), "%Y-%m-%dT%H:%M:%S").replace(tzinfo=datetime.timezone.utc)
    return dt.astimezone(ET).strftime("%b %-d, %Y %-I:%M %p ET")
_FRESH_NOW=datetime.datetime.now(datetime.timezone.utc)
FRESH_NOTE_H=48
FRESH_HIDE_H=72
FRESH_STATS={"noted":[],"hidden":[]}
NOV15={"replaced":[],"hidden":[]}
def checked_dt(raw):
    m=re.match(r"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})Z", str(raw or ""))
    if not m: return None
    return datetime.datetime.strptime(m.group(1), "%Y-%m-%dT%H:%M:%S").replace(tzinfo=datetime.timezone.utc)
def row_age_hours(raw):
    """Hours since this row's checked time. A missing stamp uses the deals file time."""
    dt=checked_dt(raw)
    if dt is None: dt=upd
    return (_FRESH_NOW-dt).total_seconds()/3600.0
def row_freshness(raw):
    """fresh, note (not checked this cycle, or older than 48h), or hide (older than 72h)."""
    age=row_age_hours(raw)
    if age>FRESH_HIDE_H: return "hide"
    if age>FRESH_NOTE_H: return "note"
    dt=checked_dt(raw)
    if dt is None or (upd-dt).total_seconds()/3600.0>stock_state.FEED_WINDOW_H: return "note"
    return "fresh"
def row_is_fresh(row):
    """Verified in stock in the latest check. Blocked/stale rows are unknown, never current."""
    return stock_state.is_fresh(row, upd, _FRESH_NOW)
def confirmed_rows(rows):
    """Fresh rows when any exist; otherwise the visible last-price rows."""
    rows=list(rows or [])
    return [d for d in rows if row_is_fresh(d)] or rows
def lowest_confirmed(rows):
    return min(confirmed_rows(rows), key=lambda d:(d["price"], -(d.get("pct_off") or 0), d.get("id") or ""))
def unknown_note_html(row):
    if not isinstance(row, dict) or stock_state.state(row, upd, _FRESH_NOW)!=stock_state.UNKNOWN: return ""
    return f"<p class='meta fresh-note'>last checked {e(checked_date(row.get('checked')))}. Stock was not confirmed in the latest check.</p>"
def price_is_current(raw):
    return row_freshness(raw)!="hide"
def checked_date(raw):
    dt=checked_dt(raw) or upd
    et=dt.astimezone(ET)
    return f"{et:%b %-d, %Y}"
def is_nov15_stamp(raw):
    dt=checked_dt(raw)
    if dt is None: return False
    et=dt.astimezone(ET)
    return et.date()==datetime.date(2026,11,15)
def record_row(kind, key, raw):
    state=row_freshness(raw)
    label=f"{kind}: {key}" if key else kind
    if state=="note": FRESH_STATS["noted"].append((label, checked_date(raw)))
    elif state=="hide": FRESH_STATS["hidden"].append((label, checked_date(raw)))
    return state
def freshness_note_html(raw):
    if row_freshness(raw)!="note": return ""
    return f"<p class='meta fresh-note'>last checked {e(checked_date(raw))}</p>"
def out_of_stock_note(url):
    """One sentence for a bottle page whose last store link has no current price."""
    plain=links.retailer_url(url) if url else ""
    if is_fragranceshop(plain):
        return "<p>Currently out of stock at FragranceShop.</p>"
    if is_hottperfume(plain):
        return "<p>Currently out of stock at HottPerfume.</p>"
    if is_fragrancenet(plain):
        return "<p>Currently out of stock at FragranceNet.</p>"
    if is_perfumania(plain):
        return "<p>Currently out of stock at Perfumania.</p>"
    if is_ecosmetics(plain):
        return "<p>Currently out of stock at eCosmetics.</p>"
    return ""
def check_today_link(url, label=None):
    """Tracked store CTA. A plain merchant product URL is never the href."""
    plain=links.retailer_url(url) if url else ""
    if not isinstance(plain, str) or not plain.startswith(("http://","https://")): return ""
    if links.is_tracking_url(plain) or links.is_internal_redirect(plain): return ""
    if label is None:
        if is_fragranceshop(plain): label="Check current price at FragranceShop"
        elif is_perfumania(plain): label="Check current price at Perfumania"
        elif is_fragrancenet(plain): label="Check current price at FragranceNet"
        elif is_hottperfume(plain): label="Check current price at HottPerfume"
        elif is_ecosmetics(plain): label="Check current price at eCosmetics"
        else: return ""
    return "<p>"+ext_a(plain, e(label), cls="btn", style="max-width:340px", placement="cta")+"</p>"
CSS="""*{box-sizing:border-box}body{margin:0;font:16px/1.5 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:#1d1b20;background:#faf8f5}
a{color:#6b2d5c}header{background:#1d1b20;color:#fff;padding:14px 16px}header a{color:#fff;text-decoration:none}
.logo{font-weight:800;font-size:20px;letter-spacing:-.5px}.logo span{color:#e7b75f}nav{display:flex;gap:14px;flex-wrap:wrap;margin-top:6px;font-size:14px}
main{max-width:1100px;margin:0 auto;padding:16px}h1{font-size:26px;line-height:1.2;margin:8px 0}.sub{color:#5f5a66;margin:0 0 16px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:14px}
.card{background:#fff;border:1px solid #ece7e1;border-radius:14px;padding:12px;display:flex;flex-direction:column}
.card img{width:100%;aspect-ratio:1;object-fit:contain;background:#fff}.badge{display:inline-block;background:#c0392b;color:#fff;border-radius:6px;padding:1px 7px;font-size:13px;font-weight:700}
.brand{font-size:12px;text-transform:uppercase;letter-spacing:.06em;color:#7a7480;margin-top:6px}.nm{font-weight:650;margin:2px 0}
.price{font-size:22px;font-weight:800}.was{color:#8d8791;text-decoration:line-through;margin-left:6px}.meta{font-size:12px;color:#7a7480}.fresh-note{display:block;margin:4px 0;color:#6b2d5c;font-weight:650}.also{font-size:12px;color:#7a7480;margin:6px 0 8px}
.unit{font-size:13px;color:#5f5a66}.sort-key{display:none}
.sortbar{display:flex;flex-wrap:wrap;align-items:center;gap:8px 12px;margin:0 0 10px}
.sortbar select{font:inherit;font-size:14px;padding:4px 8px;border:1px solid #e3ddd6;border-radius:8px;background:#fff;color:#1d1b20}
.btn{display:block;text-align:center;background:#6b2d5c;color:#fff;border-radius:10px;padding:10px;margin-top:auto;text-decoration:none;font-weight:650}
.lead-offer{background:#fff;border:1px solid #ece7e1;border-radius:14px;padding:12px 14px;margin:0 0 14px;position:sticky;top:0;z-index:30;box-shadow:0 2px 10px rgba(29,27,32,.08)}
.lead-offer .lead-name,.lead-offer .lead-price{margin:4px 0}.lead-offer .btn{margin-top:8px}
.fold-deals{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:0 0 12px}
.fold-deals>.meta{grid-column:1/-1}
.fold-deal{background:#fff;border:1px solid #ece7e1;border-radius:12px;padding:8px 10px}
.fold-deal .lead-name,.fold-deal .lead-price{margin:2px 0}.fold-deal .price{font-size:20px}.fold-deal .btn{margin-top:6px;padding:8px 10px}
.bottle-thumb{width:88px;height:88px;object-fit:contain;background:#faf8f5;border-radius:10px;display:block}
.lead-offer:has(>.bottle-thumb),.fold-deal:has(>.bottle-thumb){display:grid;grid-template-columns:88px minmax(0,1fr);column-gap:10px;align-items:center}
.lead-offer:has(>.bottle-thumb)>.meta,.lead-offer:has(>.bottle-thumb)>.btn,.fold-deal:has(>.bottle-thumb)>.btn{grid-column:1/-1}
.lead-offer:has(>.bottle-thumb)>.bottle-thumb,.fold-deal:has(>.bottle-thumb)>.bottle-thumb{grid-column:1;grid-row:auto/span 2;align-self:center}
.lead-offer:has(>.bottle-thumb)>.lead-name,.lead-offer:has(>.bottle-thumb)>.lead-price,.fold-deal:has(>.bottle-thumb)>.lead-name,.fold-deal:has(>.bottle-thumb)>.lead-price{grid-column:2;min-width:0}
.bf-banner{background:#1d1b20;color:#fff;text-align:center;margin:0;padding:6px 12px;font-size:14px;line-height:1.45}.bf-banner a{color:#e7b75f;font-weight:700;text-decoration:none}
.proven-picks{margin:0 0 8px;font-size:14px;line-height:1.4}.proven-picks a{display:inline-block;margin:0 8px 4px 0}
.selling-now{background:#fff;border:1px solid #ece7e1;border-radius:14px;padding:12px 14px;margin:0 0 14px}
.selling-now .selling-label{margin:0 0 6px;font-size:16px}.selling-now ul{margin:0 0 8px;padding-left:18px}.selling-now li{margin:2px 0}
.selling-now .btn{max-width:340px;margin-top:8px}
.promo-callout,.promo-code{background:#fff8ea;border:1px solid #e7b75f;border-radius:12px;padding:8px 12px;margin:0 0 10px}.promo-code{font-weight:650}
.hp-code{background:#fff8ea;border:1px solid #e7b75f;border-radius:10px;padding:6px 10px;margin:8px 0 0;font-size:13px;line-height:1.35;color:#1d1b20}
.hp-banner{margin:10px 0 12px}.code-chip{font:inherit;font-weight:750;letter-spacing:.03em;background:#1d1b20;color:#e7b75f;border:0;border-radius:6px;padding:1px 8px;cursor:pointer}
.code-chip.copied{background:#2e7d4f;color:#fff}.before-code{font-weight:650;color:#6b2d5c}
.lead-offer>.hp-code,.card>.hp-code{grid-column:1/-1}
.top-disclosure{font-size:11px;line-height:1.25;color:#6f6976;margin:0}
.lead-offer>.top-disclosure,.fold-deal>.top-disclosure,.mix-deal>.top-disclosure,.card>.top-disclosure,.selling-now>.top-disclosure{grid-column:1/-1;margin:2px 0 0}
.lead-offer>.top-disclosure+a.btn,.fold-deal>.top-disclosure+a.btn,.mix-deal>.top-disclosure+a.btn,.card>.top-disclosure+a.btn,.selling-now>.top-disclosure+a.btn{margin-top:4px}
.card-pills{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:0 0 6px}
.card-pills .code-chip,.lead-price .code-chip{font-size:12px}
.mix-deals{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:0 0 12px}
.mix-deals>.meta{grid-column:1/-1}
.mix-deal{background:#fff;border:1px solid #ece7e1;border-radius:12px;padding:8px 10px}
.mix-deal .lead-name,.mix-deal .lead-price{margin:2px 0}.mix-deal .price{font-size:20px}.mix-deal .btn{margin-top:6px;padding:8px 10px}
.mix-deal:has(>.bottle-thumb){display:grid;grid-template-columns:88px minmax(0,1fr);column-gap:10px;align-items:center}
.mix-deal:has(>.bottle-thumb)>.card-pills,.mix-deal:has(>.bottle-thumb)>.btn,.mix-deal:has(>.bottle-thumb)>.hp-code{grid-column:1/-1}
.mix-deal:has(>.bottle-thumb)>.bottle-thumb{grid-column:1;grid-row:2 / span 2;align-self:center}
.mix-deal:has(>.bottle-thumb)>.lead-name,.mix-deal:has(>.bottle-thumb)>.lead-price{grid-column:2;min-width:0}
@media(max-width:640px){.top-disclosure{margin:0}.mix-deals{grid-template-columns:1fr;gap:6px;margin:0 0 8px}.mix-deal{padding:6px 8px}.mix-deal .btn{padding:8px}}
.badge.best{background:#1d1b20}
.badge.recorded{background:#3d3a40;font-weight:650;font-size:12px;line-height:1.3}
.drops{background:#fff;border:1px solid #ece7e1;border-radius:14px;padding:10px 12px;margin:0 0 12px}
.drops h2{font-size:16px;margin:0 0 4px}.drops ul{margin:0;padding-left:18px}.drops li{margin:2px 0}
.price-history h2{font-size:16px;margin:0 0 6px}.spark{display:block;margin:2px 0 6px}
.fs-picks{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:10px;margin:0 0 14px}
.fs-pick{background:#fff;border:1px solid #ece7e1;border-radius:12px;padding:8px;display:flex;flex-direction:column}
.fs-pick img{width:100%;aspect-ratio:1;object-fit:contain;background:#fff}
.fs-pick .pick-name,.fs-pick .pick-price{margin:2px 0}.fs-pick .price{font-size:18px}
.box{background:#fff;border:1px solid #ece7e1;border-radius:14px;padding:16px;margin:18px 0}
table{width:100%;border-collapse:collapse;background:#fff}th,td{text-align:left;padding:10px;border-bottom:1px solid #eee;vertical-align:top}
.chips a{display:inline-block;margin:3px;padding:4px 10px;border-radius:99px;background:#fff;border:1px solid #e3ddd6;text-decoration:none;font-size:14px}
.brand-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:12px}
.brand-tile{display:flex;flex-direction:column;gap:2px;background:#fff;border:1px solid #ece7e1;border-radius:14px;padding:12px 14px;text-decoration:none;color:inherit}
.brand-tile .price{font-size:20px}
.index-kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:10px;margin:0 0 16px}
.index-kpi{background:#fff;border:1px solid #ece7e1;border-radius:14px;padding:12px 14px}
.index-kpi .kpi-value{font-size:26px;font-weight:800;line-height:1.15;margin:0}
.index-kpi .kpi-label{font-size:13px;color:#6f6976;margin:4px 0 0}
.index-scroll{overflow-x:auto}
.index-bars{margin-top:8px}
.index-bar-row{display:grid;grid-template-columns:minmax(7.5rem,12rem) 1fr 3.6rem;gap:8px;align-items:center;margin:5px 0}
.index-bar-label{font-size:14px}
.index-bar-track{display:block;background:#f3efe9;border-radius:99px;height:12px;overflow:hidden}
.index-bar-fill{display:block;height:100%;background:#6b2d5c;border-radius:99px}
.index-bar-value{font-size:13px;font-weight:700;text-align:right}
.cite{background:#faf8f5;border:1px dashed #d9d3cc;border-radius:10px;padding:10px 12px;font:13px/1.45 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;white-space:pre-wrap;overflow-wrap:anywhere}
@media(max-width:640px){.index-bar-row{grid-template-columns:1fr 3.4rem}.index-bar-label{grid-column:1/-1}.index-kpi .kpi-value{font-size:22px}}
footer{max-width:1100px;margin:20px auto;padding:16px;font-size:13px;color:#6f6976}
.nl{margin:18px 0}.nl-foot{margin:0 0 12px}
.price-alert{max-width:540px}
.price-alert h2{font-size:20px;margin:0 0 8px}
.price-alert .sub{margin:0 0 10px}
.price-alert label{display:block;font-weight:600;font-size:14px;color:#5f5a66;margin:10px 0 4px}
.price-alert input[type=email],.price-alert input[type=number]{width:100%;box-sizing:border-box;padding:11px 12px;border:1px solid #d9d3cc;border-radius:10px;font:16px/1.4 inherit;color:#1d1b20;background:#fff}
.price-alert button{display:inline-block;margin-top:12px;background:#6b2d5c;color:#fff;border:0;border-radius:10px;padding:11px 16px;font:inherit;font-size:16px;font-weight:700;cursor:pointer;min-width:140px}
.price-alert-hp{position:absolute;left:-9999px;height:0;width:0;opacity:0}
.crumbs{font-size:13px;color:#6f6976;margin:0 0 8px}.crumbs a{text-decoration:none}.crumbs a:hover{text-decoration:underline}.crumbs .sep{margin:0 .35em;color:#b5aeb8}.crumbs [aria-current=page]{color:#5f5a66}nav a[aria-current=page]{text-decoration:underline}
.nav-scroll{min-width:0;max-width:100%}
.more-btn{display:inline-block;margin:8px 0 16px;background:#fff;color:#6b2d5c;border:1px solid #e3ddd6;border-radius:10px;padding:8px 14px;font:inherit;font-weight:650;cursor:pointer}
.more-grid.is-clipped>:nth-child(n+13){display:none}
.short-video{position:relative;max-width:280px;margin:8px 0 0;background:#1d1b20;border-radius:12px;overflow:hidden}
.short-video a{display:block;position:relative;color:#fff;text-decoration:none}
.short-video img{display:block;width:100%;height:auto;aspect-ratio:9/16;object-fit:cover;background:#1d1b20}
.short-video .short-play{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;border:0;background:rgba(29,27,32,.28);color:#fff;font:inherit;font-weight:750;cursor:pointer}
.short-video .short-play span{background:#6b2d5c;border-radius:99px;padding:8px 14px}
.short-video iframe{display:block;width:100%;aspect-ratio:9/16;border:0;background:#000}
@media(max-width:640px){header{padding:6px 10px}.logo{font-size:18px;line-height:1.2}.nav-scroll{position:relative}.nav-scroll::after{content:"";position:absolute;right:0;top:0;bottom:0;width:36px;pointer-events:none;background:linear-gradient(90deg,rgba(29,27,32,0),#1d1b20)}nav{flex-wrap:nowrap;overflow-x:auto;margin-top:1px;gap:10px;font-size:13px;line-height:1.2;scrollbar-width:thin}nav::-webkit-scrollbar{height:4px}nav::-webkit-scrollbar-thumb{background:#e7b75f;border-radius:4px}nav a{flex:0 0 auto}main{padding:8px 12px}h1{font-size:20px;line-height:1.15;margin:0}.sub{margin:0 0 6px;font-size:13px;line-height:1.3}.crumbs{margin:0 0 2px;font-size:12px}.lead-offer{padding:8px 10px;margin:0 0 8px}.lead-offer .lead-name,.lead-offer .lead-price{margin:2px 0}.lead-offer .btn{margin-top:6px;padding:12px}.fold-deals{grid-template-columns:1fr;gap:6px;margin:0 0 8px}.fold-deal{padding:6px 8px}.fold-deal .btn{padding:8px}table,thead,tbody,tr,td{display:block}thead{display:none}td{border:0;padding:4px 10px}tr{border-bottom:1px solid #eee;padding:8px 0}.price-shot{flex-direction:column;align-items:flex-start}.price-shot>img{order:2;width:180px;height:auto}.price-alert{padding:12px}.price-alert button{width:100%}.index-table{display:table;min-width:640px}.index-table thead{display:table-header-group}.index-table tbody{display:table-row-group}.index-table tr{display:table-row;border:0;padding:0}.index-table th,.index-table td{display:table-cell;padding:8px;border-bottom:1px solid #eee}}"""
BREVO_URL="https://dc62f1d4.sibforms.com/serve/MUIFAEr2_FjNas7tKaQpb8Gb1G8G8lAWo4YUlMQLlesHgqoeXDeb81p6QoFTA97ntOQFoJ4oeYqYMvNLQ_abdWQ7yXLxfV3Ip6_yAkBb31h5wt_6nN7ia5t-doG3uLTnPam6d-V-faigM0xHfhmkEvb_KToQHCq2QIwPP4u-dsOd3SyYzJzE8_dUkbPBtLTO2DT2MnTeld3EP66vtQ=="
# Brevo's embed uses fixed ids, so the full form is included once per page. The footer is a link to the hosted form.
BREVO_HEAD="""<link rel="stylesheet" href="https://sibforms.com/forms/end-form/build/sib-styles.css">
<style>
  @font-face {font-display:block;font-family:Roboto;src:url(https://assets.brevo.com/font/Roboto/Latin/normal/normal/7529907e9eaf8ebb5220c5f9850e3811.woff2) format("woff2"),url(https://assets.brevo.com/font/Roboto/Latin/normal/normal/25c678feafdc175a70922a116c9be3e7.woff) format("woff")}
  @font-face {font-display:fallback;font-family:Roboto;font-weight:600;src:url(https://assets.brevo.com/font/Roboto/Latin/medium/normal/6e9caeeafb1f3491be3e32744bc30440.woff2) format("woff2"),url(https://assets.brevo.com/font/Roboto/Latin/medium/normal/71501f0d8d5aa95960f6475d5487d4c2.woff) format("woff")}
  @font-face {font-display:fallback;font-family:Roboto;font-weight:700;src:url(https://assets.brevo.com/font/Roboto/Latin/bold/normal/3ef7cf158f310cf752d5ad08cd0e7e60.woff2) format("woff2"),url(https://assets.brevo.com/font/Roboto/Latin/bold/normal/ece3a1d82f18b60bcce0211725c476aa.woff) format("woff")}
  :where(.sib-form-message-panel){display:none}
  :where(.sib-form-message-panel .sib-notification__icon){width:20px;height:20px}
  #sib-container input:-ms-input-placeholder{text-align:left;color:#8d8791}
  #sib-container input::placeholder,#sib-container textarea::placeholder{text-align:left;color:#8d8791;font-family:inherit}
  #sib-container a{text-decoration:underline;color:#6b2d5c}
  .sib-form{padding:0;background:transparent;text-align:left}
  #sib-form{display:block;margin:0}
  #sib-container{max-width:540px;width:100%;box-sizing:border-box}
  #sib-container .entry__field{display:block}
  #sib-container input.input{width:100%;box-sizing:border-box;padding:11px 12px;border:1px solid #d9d3cc;border-radius:10px;font:16px/1.4 inherit;color:#1d1b20;background:#fff}
  #sib-container .sib-form-block__button{font-family:inherit;cursor:pointer;width:auto;min-width:140px}
  .input--hidden{position:absolute;left:-9999px;height:0;width:0;opacity:0}
  @media(max-width:640px){#sib-container{padding-left:12px;padding-right:12px}#sib-container .sib-form-block__button{width:100%}}
</style>"""
BREVO_FORM=f"""<section class="nl" id="newsletter" aria-label="Weekly fragrance deals"><div class="sib-form" style="text-align:left;background:transparent">
<div id="sib-form-container" class="sib-form-container">
<div id="error-message" class="sib-form-message-panel" style="font-size:15px;text-align:left;color:#661d1d;background-color:#ffeded;border-color:#ff4949;border-radius:10px;max-width:540px"><div class="sib-form-message-panel__text sib-form-message-panel__text--center"><svg viewBox="0 0 512 512" class="sib-icon sib-notification__icon"><path d="M256 40c118.621 0 216 96.075 216 216 0 119.291-96.61 216-216 216-119.244 0-216-96.562-216-216 0-119.203 96.602-216 216-216m0-32C119.043 8 8 119.083 8 256c0 136.997 111.043 248 248 248s248-111.003 248-248C504 119.083 392.957 8 256 8zm-11.49 120h22.979c6.823 0 12.274 5.682 11.990 12.5l-7 168c-.268 6.428-5.556 11.5-11.99 11.5h-8.979c-6.433 0-11.722-5.073-11.99-11.5l-7-168c-.283-6.818 5.167-12.5 11.99-12.5zM256 340c-15.464 0-28 12.536-28 28s12.536 28 28 28 28-12.536 28-28-12.536-28-28-28z"/></svg><span class="sib-form-message-panel__inner-text">Your subscription could not be saved. Please try again.</span></div></div>
<div id="success-message" class="sib-form-message-panel" style="font-size:15px;text-align:left;color:#085229;background-color:#e7faf0;border-color:#13ce66;border-radius:10px;max-width:540px"><div class="sib-form-message-panel__text sib-form-message-panel__text--center"><svg viewBox="0 0 512 512" class="sib-icon sib-notification__icon"><path d="M256 8C119.033 8 8 119.033 8 256s111.033 248 248 248 248-111.033 248-248S392.967 8 256 8zm0 464c-118.664 0-216-96.055-216-216 0-118.663 96.055-216 216-216 118.664 0 216 96.055 216 216 0 118.663-96.055 216-216 216zm141.63-274.961L217.15 376.071c-4.705 4.667-12.303 4.637-16.97-.068l-85.878-86.572c-4.667-4.705-4.637-12.303.068-16.97l8.52-8.451c4.705-4.667 12.303-4.637 16.970.068l68.976 69.533 163.441-162.13c4.705-4.667 12.303-4.637 16.97.068l8.451 8.52c4.668 4.705 4.637 12.303-.068 16.97z"/></svg><span class="sib-form-message-panel__inner-text">Check your inbox to confirm your subscription.</span></div></div>
<div id="sib-container" class="sib-container--large sib-container--vertical" style="max-width:540px;text-align:left;background:#fff;border:1px solid #ece7e1;border-radius:14px;padding:8px 16px 16px">
<form id="sib-form" method="POST" action="{BREVO_URL}" data-type="subscription">
<div style="padding:8px 0"><div class="sib-form-block" style="font-size:20px;font-weight:700;text-align:left;color:#1d1b20;background:transparent"><p style="margin:0">Weekly fragrance deals</p></div></div>
<div style="padding:0 0 8px"><div class="sib-form-block" style="font-size:15px;text-align:left;color:#5f5a66;background:transparent"><div class="sib-text-form-block"><p style="margin:0">The best authentic fragrance price drops, every Friday. Unsubscribe anytime.</p></div></div></div>
<div style="padding:8px 0"><div class="sib-input sib-form-block"><div class="form__entry entry_block"><div class="form__label-row"><label class="entry__label" style="font-weight:600;text-align:left;font-size:14px;color:#5f5a66" for="EMAIL" data-required="*">Enter your email address to subscribe</label><div class="entry__field"><input class="input" type="text" id="EMAIL" name="EMAIL" autocomplete="off" inputmode="email" autocapitalize="off" spellcheck="false" placeholder="you@email.com" data-required="true" required></div></div><label class="entry__error entry__error--primary" style="font-size:14px;text-align:left;color:#661d1d;background-color:#ffeded;border-color:#ff4949;border-radius:10px"></label></div></div></div>
<div style="padding:8px 0"><div class="sib-form-block" style="text-align:left"><button class="sib-form-block__button sib-form-block__button-with-loader" style="font-size:16px;font-weight:700;color:#fff;background:#6b2d5c;border:0;border-radius:10px;padding:11px 16px" form="sib-form" type="submit"><svg class="icon clickable__icon progress-indicator__icon sib-hide-loader-icon" viewBox="0 0 512 512"><path d="M460.116 373.846l-20.823-12.022c-5.541-3.199-7.54-10.159-4.663-15.874 30.137-59.886 28.343-131.652-5.386-189.946-33.641-58.394-94.896-95.833-161.827-99.676C261.028 55.961 256 50.751 256 44.352V20.309c0-6.904 5.808-12.337 12.703-11.982 83.556 4.306 160.163 50.864 202.11 123.677 42.063 72.696 44.079 162.316 6.031 236.832-3.14 6.148-10.75 8.461-16.728 5.01z"/></svg>Subscribe</button></div></div>
<input type="text" name="email_address_check" value="" class="input--hidden"><input type="hidden" name="locale" value="en">
</form></div></div></div></section>"""
BREVO_JS="""<script>
  window.REQUIRED_CODE_ERROR_MESSAGE = 'Please choose a country code';
  window.LOCALE = 'en';
  window.EMAIL_INVALID_MESSAGE = window.SMS_INVALID_MESSAGE = "The information provided is invalid. Please review the field format and try again.";
  window.REQUIRED_ERROR_MESSAGE = "This field cannot be left blank. ";
  window.GENERIC_INVALID_MESSAGE = "The information provided is invalid. Please review the field format and try again.";
  window.INVALID_NUMBER = "The information provided is invalid. Please review the field format and try again.";
  window.INVALID_DATE = "Please enter a valid date";
  window.REQUIRED_MULTISELECT_MESSAGE = 'Please select at least 1 option';
  window.translation = {common:{selectedList:'{quantity} list selected',selectedLists:'{quantity} lists selected',selectedOption:'{quantity} selected',selectedOptions:'{quantity} selected'}};
  var AUTOHIDE = Boolean(0);
</script>
<script defer src="https://sibforms.com/forms/end-form/build/main.js"></script>"""
NL_FOOT=f'<p class="nl-foot"><a href="{BREVO_URL}">Weekly fragrance deals</a>, every Friday.</p>'
# Per-bottle Brevo form. Unique ids so this can sit beside the weekly newsletter form.
ALERT_BREVO_URL="https://dc62f1d4.sibforms.com/serve/MUIFADZ_owcLByLRrCwrq3s1s2X1Vt_KNFxhXOu4dkYbwmRFEmUgKRoNK1kv62RKQJGIXSaLpnfmF_GNkkPDZFchY9uxF97DrtEUThAIfq3YLUNAdJ5L62OyvwgkXUEnU-PvKbl_G6FmHMloG_c6ZcSi7brZMu8aMrN3B1cbHA2QGlaarTP6FTBgC7WyifOFFO68BxuP1dF0lutW5g=="
ALERT_FORM_ID="6b2ae3b0fb097108bdee9359"
def alert_bottle_key(row):
    """Stable bottle key for ALERT_BOTTLE. Live deals use the deals.json id."""
    if not isinstance(row, dict): return ""
    bottle=(row.get("id") or "").strip()
    if bottle: return bottle
    slug=(row.get("slug") or "").strip()
    if slug: return slug
    if row.get("brand") and row.get("name"):
        return frag_slug(row)
    return ""
def alert_target_default(price):
    """About 10% below the checked price, rounded down to a whole dollar, minimum 1."""
    if isinstance(price, bool) or not isinstance(price, (int, float)) or price<=0:
        return None
    return max(1, int(float(price)*0.9))
def price_alert_form(row, priced=True):
    """Self-contained price-drop alert card. Standard POST; no Brevo embed ids."""
    bottle=alert_bottle_key(row)
    if not bottle: return ""
    price=_price_of(row) if priced else None
    target=alert_target_default(price)
    target_val=f' value="{target}"' if target is not None else ""
    hint=("The default is about 10% below the checked price, rounded down to the nearest dollar. You can type a different target."
          if target is not None else
          "Enter the price you want. We will email you when this bottle is at or below that amount.")
    return (
        f'<section class="box price-alert" id="price-alert" aria-label="Price-drop alert for this bottle">'
        f'<h2>Get a price-drop alert for this bottle</h2>'
        f'<p class="sub">Free double opt-in alert. Confirm from the email we send, then we write when this bottle drops to or below your target price. {hint}</p>'
        f'<form id="price-alert-form" method="POST" action="{ALERT_BREVO_URL}">'
        f'<input type="hidden" name="ALERT_BOTTLE" id="price-alert-bottle" value="{e(bottle)}">'
        f'<label for="price-alert-email">Email</label>'
        f'<input type="email" name="EMAIL" id="price-alert-email" autocomplete="email" inputmode="email" autocapitalize="off" spellcheck="false" placeholder="you@email.com" required>'
        f'<label for="price-alert-target">Alert me at or below ($)</label>'
        f'<input type="number" name="ALERT_TARGET" id="price-alert-target" min="1" step="1" inputmode="numeric" required{target_val}>'
        f'<input type="text" name="email_address_check" value="" class="price-alert-hp" tabindex="-1" autocomplete="off" aria-hidden="true">'
        f'<input type="hidden" name="locale" value="en">'
        f'<button type="submit">Get the alert</button>'
        f'</form>'
        f'<p class="meta">This alert is only for this bottle. The Friday newsletter is a separate signup. Unsubscribe anytime.</p>'
        f'</section>'
    )
SORT_JS="""<script defer>
(function(){
  var sel=document.getElementById("deal-sort");
  if(!sel) return;
  var grids=document.querySelectorAll("[data-sort-grid]");
  function num(el, name){
    var k=el.querySelector(".sort-key");
    if(!k) return null;
    var raw=k.getAttribute(name);
    if(raw==null||raw==="") return null;
    var v=parseFloat(raw);
    return isNaN(v)?null:v;
  }
  for(var g=0;g<grids.length;g++){
    var kids=grids[g].children;
    for(var i=0;i<kids.length;i++) kids[i].setAttribute("data-order", String(i));
  }
  function rank(el, mode){
    var order=parseFloat(el.getAttribute("data-order"))||0;
    if(mode==="featured") return [0, order, 0];
    var v=num(el, mode==="price"?"data-price":mode==="off"?"data-off":"data-oz");
    if(v==null) return [1, order, 0];
    if(mode==="off") v=-v;
    return [0, v, order];
  }
  sel.addEventListener("change", function(){
    var mode=sel.value;
    for(var g=0;g<grids.length;g++){
      var grid=grids[g];
      var items=Array.prototype.slice.call(grid.children);
      items.sort(function(a,b){
        var ra=rank(a, mode), rb=rank(b, mode);
        if(ra[0]!==rb[0]) return ra[0]-rb[0];
        if(ra[1]!==rb[1]) return ra[1]<rb[1]?-1:1;
        return ra[2]-rb[2];
      });
      for(var i=0;i<items.length;i++) grid.appendChild(items[i]);
    }
  });
})();
</script>"""
MORE_JS="""<script>
document.querySelectorAll(".more-grid").forEach(function(grid){
  var n=parseInt(grid.getAttribute("data-more")||"12",10);
  if(grid.children.length<=n) return;
  grid.classList.add("is-clipped");
  var btn=document.createElement("button");
  btn.type="button";
  btn.className="more-btn";
  btn.textContent="Show more";
  btn.addEventListener("click",function(){grid.classList.remove("is-clipped");btn.remove();});
  grid.insertAdjacentElement("afterend",btn);
});
document.addEventListener("click",function(ev){
  var btn=ev.target.closest("[data-yt-embed]");
  if(!btn) return;
  ev.preventDefault();
  var wrap=btn.closest(".short-video");
  if(!wrap) return;
  var src=btn.getAttribute("data-yt-embed")||"";
  if(src.indexOf("https://www.youtube-nocookie.com/embed/")!==0) return;
  var iframe=document.createElement("iframe");
  iframe.src=src+(src.indexOf("?")>=0?"&":"?")+"autoplay=1";
  iframe.title=btn.getAttribute("data-yt-title")||"Short video price check";
  iframe.allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture";
  iframe.allowFullscreen=true;
  iframe.setAttribute("loading","lazy");
  wrap.innerHTML="";
  wrap.appendChild(iframe);
});
</script>"""
TITLES=set()
# Sitewide share image. Same 1000x1500 navy/gold pin format as site/media/pins/.
DEFAULT_SHARE="/media/og-default.png"
_PIN_INDEX=None
def pin_index():
    """Pin stems preserved in the media copy. site/ is wiped before pages render."""
    global _PIN_INDEX
    if _PIN_INDEX is not None: return _PIN_INDEX
    found={}
    root=f"{_media_tmp}/media/pins" if _media_tmp else ""
    if root and os.path.isdir(root):
        for fn in os.listdir(root):
            if fn.lower().endswith(".png"):
                found[os.path.splitext(fn)[0]]=f"/media/pins/{fn}"
    _PIN_INDEX=found
    return found
def page_slug(path):
    rel=path
    if rel.endswith("/index.html"): rel=rel[:-len("/index.html")]
    elif rel.endswith("index.html"): rel=rel[:-len("index.html")]
    rel=rel.strip("/")
    return rel.split("/")[-1] if rel else ""
def pin_for_page(path):
    """Existing /media/pins/ image whose name matches this page, or None."""
    pins=pin_index()
    slug=page_slug(path)
    if not slug: return None
    if slug in pins: return pins[slug]
    # A more specific page keeps the pin it extends (perfume-gifts-for-her-under-50).
    prefix=[stem for stem in pins if slug.startswith(stem+"-")]
    if prefix: return pins[max(prefix, key=len)]
    if not path.startswith("gifts/"): return None
    contained=[stem for stem in pins if len(stem)>=12 and stem in slug]
    # cologne-gifts-for-dad / boyfriend share the "for him" pin; mom / girlfriend share "for her".
    if slug.startswith("cologne-gifts-for-") and "cologne-gifts-for-him" in pins:
        contained.append("cologne-gifts-for-him")
    if "perfume-gifts-for-" in slug and "perfume-gifts-for-her" in pins:
        contained.append("perfume-gifts-for-her")
    if "gift-set" in slug:
        contained.extend(stem for stem in pins if "gift-set" in stem)
    if not contained: return None
    return pins[max(set(contained), key=len)]
def share_image(path, image):
    """Absolute og:image. Caller's image, else a matching pin, else the site default."""
    chosen=image or pin_for_page(path) or DEFAULT_SHARE
    if chosen.startswith(("http://","https://")): return chosen
    if not chosen.startswith("/"): chosen="/"+chosen
    return f"{BASE}{PREFIX}{chosen}"
_IMG_SIZE={}
def local_media_path(rel):
    """A media file already on disk for this build. Does not fetch a URL."""
    if not isinstance(rel, str) or not rel.startswith("/media/"): return ""
    tail=rel[len("/media/"):].lstrip("/")
    if not tail or ".." in tail: return ""
    roots=[]
    if _media_tmp: roots.append(f"{_media_tmp}/media")
    roots.append(f"{OUT}/media")
    for root in roots:
        path=os.path.join(root, tail)
        if os.path.isfile(path) and os.path.getsize(path)>0: return path
    return ""
def image_pixel_size(rel):
    """Pixel size of a local share image. The default card is 1000 by 1500."""
    if rel in _IMG_SIZE: return _IMG_SIZE[rel]
    path=local_media_path(rel)
    size=(1000,1500)
    if path:
        try:
            from PIL import Image
            with Image.open(path) as im:
                size=im.size
        except Exception:
            size=(1000,1500)
    _IMG_SIZE[rel]=size
    return size
def existing_product_jpg(slug):
    """/media/products/<slug>.jpg when that file is already in the build."""
    slug=(slug or "").strip().strip("/")
    if not slug or "/" in slug or slug.startswith("."): return ""
    rel=f"/media/products/{slug}.jpg"
    return rel if local_media_path(rel) else ""
def simpletics_for(path):
    """Men's gift pages and /men/ only. Women's, unisex-only, and mixed hubs stay clear."""
    if path=="men/index.html": return True
    match=re.fullmatch(r"gifts/([^/]+)/index\.html", path or "")
    if not match: return False
    slug=match.group(1)
    if any(a.get("slug")==slug for a in GIFT_ALIASES):
        return False
    blocked={
        "","under-50","gift-sets","holiday-gift-sets","famous-fragrance-gifts-under-100",
        "cyber-monday-famous-fragrance-deals","best-selling-fragrance-deals-this-week",
        "calvin-klein-christmas-fragrance-deals","black-friday-calvin-klein-under-30",
        "black-friday-unisex-fragrance-deals","cyber-monday-luxury-fragrance-deals",
        "christmas-fragrance-gifts-under-30","friendsgiving-fragrance-gifts",
        "early-black-friday-fragrance-deals","last-minute-christmas-fragrance-gifts",
        "christmas-vanilla-fragrance-gifts","christmas-minis-under-40","thanksgiving-fragrance-gifts",
        "cyber-monday-gift-sets","black-friday-gift-sets","fragrance-gifts-for-teens",
        "stocking-stuffer-fragrances","luxury-fragrance-gifts","secret-santa-fragrances-under-30",
        "fragrance-gifts-for-coworkers-under-40","fragrance-gifts-for-college-students",
        "fragrance-gifts-for-teachers-under-40","fragrance-gifts-for-boss",
        "luxury-fragrance-gifts-under-100","his-and-hers-fragrance-gifts","hanukkah-fragrance-gifts",
        "fragrance-gifts-for-new-mom","fragrance-gifts-for-couples","white-elephant-fragrances-under-25",
        "paco-rabanne-christmas-gifts","replica-christmas-gifts","good-girl-vs-la-vie-est-belle",
        "afternoon-delight-good-girl-gift","good-girl-black-friday-deal","best-selling-perfume-deals-black-friday",
    }
    if slug in blocked: return False
    if any(bit in slug for bit in ("perfume","for-her","for-mom","for-wife","for-sister","girlfriend","for-daughter","grandma","niece","for-aunt","hostess","stepmom","womens","women","unisex")):
        return False
    spec=next((g for g in GIFT_GUIDES if g.get("slug")==slug), None)
    if spec:
        if spec.get("gender") in ("women","unisex"): return False
        genders=spec.get("genders") or []
        if "women" in genders: return False
        if spec.get("gender")=="men" or (genders and "men" in genders): return True
    if slug in ("for-him","best-mens-cologne-under-40","stocking-stuffers-for-men","classic-cologne-gifts","luxury-cologne-gifts-for-him"):
        return True
    if slug.startswith("cologne-gifts-") or slug.startswith("christmas-cologne"): return True
    if "cologne" in slug or "for-him" in slug or slug.startswith("le-male") or "mens-" in slug or "for-men" in slug:
        return True
    return False
def simpletics_html():
    """Shared men's add-on. The partial is the only copy of the Awin links."""
    path=os.path.join(ROOT,"includes","simpletics-men.html")
    block=open(path,encoding="utf-8").read().strip()
    if "id=\"simpletics-addon\"" not in block: raise SystemExit("simpletics partial is missing its id")
    if "awinmid=117109" not in block or "awinaffid=3128392" not in block:
        raise SystemExit("simpletics partial is missing the Awin publisher ids")
    if "simpletics.com%2Fproducts%2Ffull-styling-kit" not in block:
        raise SystemExit("simpletics partial is missing the kit target")
    if "ued=https%3A%2F%2Fsimpletics.com%2F\"" not in block:
        raise SystemExit("simpletics partial is missing the homepage target")
    return block
_HP_LINK=re.compile(r"<a\b[^>]*rel=\"nofollow sponsored noopener\"[^>]*>[^<]*HottPerfume[^<]*</a>", re.I)
_HOTT_COPY_JS=("<script>(function(){document.querySelectorAll('.code-chip').forEach(function(btn){"
    "btn.addEventListener('click',function(){var code=btn.getAttribute('data-code')||'';"
    "function done(){btn.classList.add('copied');}"
    "function fallback(){var t=document.createElement('textarea');t.value=code;document.body.appendChild(t);t.select();"
    "try{document.execCommand('copy');}catch(err){}t.remove();done();}"
    "if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(code).then(done,fallback);}else{fallback();}"
    "});});})();</script>")
def _hott_coupon():
    import hott_coupon
    return hott_coupon.load()
def _hott_note_html():
    """Coupon chip beside a HottPerfume offer. No price after the code."""
    coupon=_hott_coupon()
    if not coupon: return ""
    code=e(coupon["code"])
    return ("<p class='hp-code'>Extra 10% off $50+ at HottPerfume with code "
            f"<button type='button' class='code-chip' data-code='{code}' aria-label='Copy code {code}'>{code}</button>. "
            "Orders of $50 or more. The price shown is before this code.</p>")
def _hott_coupon_banner():
    """Homepage line. Same offer, same switch as the chip beside each HottPerfume button."""
    coupon=_hott_coupon()
    if not coupon: return ""
    code=e(coupon["code"])
    return ("<p class='hp-code hp-banner'>HottPerfume code "
            f"<button type='button' class='code-chip' data-code='{code}' aria-label='Copy code {code}'>{code}</button>: "
            "extra 10% off orders of $50 or more for ScentDealsDaily readers. "
            "Prices below are the checked prices before this code.</p>")
def _hott_chip():
    """Copy pill only. No price after the code."""
    coupon=_hott_coupon()
    if not coupon: return ""
    code=e(coupon["code"])
    return (f"<button type='button' class='code-chip' data-code='{code}' "
            f"aria-label='Copy code {code}'>{code}</button>")
_MIX_STORES=("HottPerfume","eCosmetics")
def _excluded_bottle(d):
    blob=f"{d.get('brand') or ''} {d.get('name') or ''}".lower()
    if "bright crystal" in blob: return True
    if any(bad in blob for bad in ("ray-ban","ray ban","oakley","heavenscent","heaven scent")): return True
    return False
def _other_live_prices(d):
    """Other approved stores' current prices on this bottle. Tracking URLs are not opened."""
    prices=[]
    def add(node):
        if not isinstance(node, dict): return
        if node.get("retailer") not in merchants.AFFILIATE_COMMISSION: return
        if node.get("retailer")==d.get("retailer") or not node.get("url"): return
        if not price_is_current(node.get("checked") or d.get("checked")): return
        price=node.get("price")
        if isinstance(price, bool) or not isinstance(price, (int, float)) or price<=0: return
        prices.append(float(price))
    for comp in d.get("comps") or []:
        add(comp)
    also=d.get("also")
    if isinstance(also, list):
        for item in also: add(item)
    else:
        add(also)
    return prices
def mix_deal(d):
    """HottPerfume or eCosmetics already holds the lowest or tied-lowest live price.

    Does not move the buy button and does not invent a price.
    """
    if not isinstance(d, dict) or _excluded_bottle(d): return False
    if d.get("retailer") not in _MIX_STORES: return False
    if d.get("in_stock") is False or not price_is_current(d.get("checked")): return False
    price=_price_of(d)
    if price is None or not d.get("url"): return False
    return not any(other+1e-9<price for other in _other_live_prices(d))
def savings_badge(d):
    """Percent already stored on the deal. Nothing here computes a new discount."""
    off=d.get("pct_off") if isinstance(d, dict) else None
    if isinstance(off, bool) or not isinstance(off, (int, float)) or int(off)<=0: return ""
    return f"<span class='badge'>-{int(off)}%</span>"
def mix_pills(d):
    """Savings badge and, for HottPerfume, the reader-code pill. Empty for every other store."""
    if not mix_deal(d): return ""
    bits=[bit for bit in (savings_badge(d), _hott_chip() if d.get("retailer")=="HottPerfume" else "") if bit]
    if not bits: return ""
    return f"<div class='card-pills'>{''.join(bits)}</div>"
def mix_price_bits(d):
    """Same badge and pill, without a wrapper, so a lead price stays one element."""
    if not mix_deal(d): return ""
    bits=[bit for bit in (savings_badge(d), _hott_chip() if d.get("retailer")=="HottPerfume" else "") if bit]
    return (" "+" ".join(bits)) if bits else ""
def _top_disclosure(path):
    """Homepage, best sellers, fragrance pages, and deal pages. Gift guides stay on the footer line."""
    rel=(path or "").replace("\\","/").lstrip("/")
    if rel in ("index.html","best-sellers/index.html"): return True
    if rel.startswith(("fragrance/","best/")): return True
    stem=rel[:-len("index.html")].strip("/") if rel.endswith("index.html") else rel.strip("/")
    return "/" not in stem and stem.endswith("-deals")
def _page_stem(path):
    rel=(path or "").replace("\\","/").lstrip("/")
    if rel.endswith("index.html"):
        rel=rel[:-len("index.html")]
    return rel.strip("/")
def _og_kind(path, price):
    """Pinterest rich pin type. A bottle needs a current price. Deal guides and comparisons are articles."""
    rel=(path or "").replace("\\","/").lstrip("/")
    priced=isinstance(price,(int,float)) and not isinstance(price,bool) and price>0
    if rel.startswith("fragrance/") and priced:
        return "product"
    stem=_page_stem(path)
    if stem.startswith("best/") or stem.startswith("vs/"):
        return "article"
    if "/" not in stem and stem.endswith("-deals") and not stem.startswith(("black-friday","cyber-monday")):
        return "article"
    return "website"
def _disclosure_line():
    day=f"{upd:%b %-d, %Y}"
    return ("<p class='top-disclosure'>We may earn a commission when you buy through our links. "
            f"Prices checked {e(day)}. <a href='{PREFIX}/disclosure/'>Details</a>.</p>")
_BUY_BTN=re.compile(r"""<a\b[^>]*\bclass=["']btn["' ]""")
def _place_disclosure(path, body):
    """One short line directly above the first Buy button. No button: leave it at the top of the body."""
    if not _top_disclosure(path):
        return body
    line=_disclosure_line()
    match=_BUY_BTN.search(body or "")
    if not match:
        return line+(body or "")
    return body[:match.start()]+line+body[match.start():]
def _inside_also(html, start):
    prev=html.rfind("<div class='also'>", 0, start)
    if prev<0: return False
    return html.find("</div>", prev, start)<0
def _annotate_hott_coupon(html):
    """Put the reader code next to every HottPerfume offer. Leave every other store alone."""
    note=_hott_note_html()
    if not note or not html: return html
    def also_repl(m):
        block=m.group(0)
        if not _HP_LINK.search(block): return block
        if "before code" not in block:
            block=block.replace("</div>", " <span class='before-code'>before code</span></div>", 1)
        return block+note
    html=re.sub(r"<div class='also'>.*?</div>", also_repl, html, flags=re.S)
    def link_repl(m):
        if _inside_also(html, m.start()): return m.group(0)
        if "data-mix=" in m.group(0): return m.group(0)
        if html[m.end():m.end()+80].lstrip().startswith("<p class='hp-code'"): return m.group(0)
        return m.group(0)+note
    html=_HP_LINK.sub(link_repl, html)
    html=re.sub(r"(<(?:span|div) class=(?:'meta'|\"meta\")>at HottPerfume)(?!, before code)", r"\1, before code", html)
    html=html.replace(" at HottPerfume ·", " at HottPerfume, before code ·")
    html=re.sub(r" at HottPerfume(?!, before code)(?= vs |</li>)", " at HottPerfume, before code", html)
    return html
def _body_lists_hott_deal(html):
    """True when the page body lists a HottPerfume deal price or buy link.

    Store-name mentions on About, Disclosure, and gift FAQ copy do not count.
    """
    if not html:
        return False
    if "Buy at HottPerfume" in html or "at HottPerfume" in html:
        return True
    return bool(_HP_LINK.search(html))
def _ensure_hott_deal_callout(html):
    """Put the reader-code callout on a HottPerfume deal page that has no chip yet.

    Table hubs can list a HottPerfume price without a HottPerfume Buy button.
    The annotator only writes the chip beside those buttons, so this places
    the same centralized note next to the lead offer or the deal table.
    """
    note=_hott_note_html()
    if not note or not html:
        return html
    if "class='hp-code'" in html or 'class="hp-code"' in html:
        return html
    if not _body_lists_hott_deal(html):
        return html
    lead=re.search(r"<div class=['\"]lead-offer['\"]>.*?</div>", html, flags=re.S)
    if lead:
        return html[:lead.end()]+note+html[lead.end():]
    table=html.find("<table")
    if table>=0:
        return html[:table]+note+html[table:]
    sub=re.search(r"<p class=['\"]sub['\"]>.*?</p>", html, flags=re.S)
    if sub:
        return html[:sub.end()]+note+html[sub.end():]
    heading=re.search(r"</h1>", html)
    if heading:
        return html[:heading.end()]+note+html[heading.end():]
    return note+html
def _nav_stem(path):
    rel=(path or "").replace("\\","/").lstrip("/")
    if rel.endswith("/index.html"):
        rel=rel[:-len("/index.html")]
    elif rel.endswith("index.html"):
        rel=rel[:-len("index.html")]
    return rel.strip("/")
def _site_nav(path):
    """Primary header links. /black-friday/ stays live; the nav points at the current holiday hub. /sponsor/ stays in the footer."""
    stem=_nav_stem(path)
    current="/" if not stem else "/"+stem+"/"
    items=[
        ("/", "Today's deals"),
        ("/best-sellers/", "Best sellers"),
        ("/jean-paul-gaultier-le-male-deals/", "Le Male"),
        ("/fragrance-gift-sets/", "Gift sets"),
        ("/after-christmas-fragrance-deals/", "After Christmas"),
    ]
    if cm_title_on():
        items.append(("/cyber-monday-fragrance-deals/", "Cyber Monday"))
    items.extend((
        ("/dupes/", "Dupes"),
        ("/men/", "Men"),
        ("/women/", "Women"),
        ("/brands/", "Brands"),
    ))
    bits=[]
    for href, label in items:
        on=current==href or (href!="/" and current.startswith(href))
        attr=' aria-current="page"' if on else ""
        bits.append(f'<a href="{PREFIX}{href}"{attr}>{label}</a>')
    return "".join(bits)
def page(path,title,desc,body,jsonld=None,index=True,image=None,feed=True,canonical=None,robots=None,image_alt=None,price=None,refresh=None,in_stock=None):
    body=_ensure_hott_deal_callout(_place_disclosure(path, _annotate_hott_coupon(body)))
    if path=="index.html":
        banner=_hott_coupon_banner()
        if banner:
            lead=re.search(r"<div class=['\"]lead-offer['\"]>.*?</div>", body, flags=re.S)
            if lead:
                body=body[:lead.end()]+banner+body[lead.end():]
            elif "</h1>" in body:
                body=body.replace("</h1>", "</h1>"+banner, 1)
            else:
                body=banner+body
    copy_js=_HOTT_COPY_JS if "code-chip" in (body or "") else ""
    if title in TITLES: title=f"{title} ({path.split('/')[0].title()})"
    TITLES.add(title); desc=clip(desc)
    url=f"{BASE}{PREFIX}/{path}".replace("/index.html","/")
    canon_url=canonical or url
    ld="".join(f'<script type="application/ld+json">{json.dumps(j,ensure_ascii=False)}</script>' for j in (jsonld or []))
    p=PREFIX
    has_form='id="sib-form"' in body
    brevo_head=BREVO_HEAD if has_form else ""
    brevo_js=BREVO_JS if has_form else ""
    if robots is None:
        robots_tag="" if index else '<meta name="robots" content="noindex">'
    else:
        robots_tag=f'<meta name="robots" content="{e(robots)}">'
    refresh_tag=""
    if refresh:
        if not str(refresh).startswith(("https://","http://","/")):
            raise SystemExit("refresh target is not a page URL")
        refresh_tag=f'<meta http-equiv="refresh" content="0;url={e(refresh)}">'
        refresh_tag+=f'<script>location.replace({json.dumps(str(refresh))} + location.search + location.hash);</script>'
    if simpletics_for(path):
        body=body+simpletics_html()
    chosen=image or pin_for_page(path) or DEFAULT_SHARE
    img=share_image(path, chosen)
    if isinstance(chosen, str) and chosen.startswith("/"):
        img_w,img_h=image_pixel_size(chosen)
    else:
        img_w,img_h=(1000,1500)
    alt=image_alt or title
    price_meta=""
    if isinstance(price,(int,float)) and not isinstance(price,bool) and price>0:
        price_meta=(f'<meta property="product:price:amount" content="{price:.2f}">'
                    f'<meta property="product:price:currency" content="USD">')
    sort_js=SORT_JS if path in ("men/index.html","women/index.html","best-sellers/index.html") else ""
    og_kind=_og_kind(path, price if isinstance(price,(int,float)) and not isinstance(price,bool) else None)
    rich=""
    if og_kind=="product":
        avail="oos" if in_stock is False else "instock"
        rich=(f'<meta property="og:availability" content="{avail}">'
              f'<meta property="product:availability" content="{avail}">')
    elif og_kind=="article" and _ARTICLE_STAMP:
        rich=(f'<meta property="article:published_time" content="{_ARTICLE_STAMP}">'
              f'<meta property="article:modified_time" content="{_ARTICLE_STAMP}">')
    social=(f'<meta property="og:type" content="{og_kind}"><meta property="og:site_name" content="{e(NAME)}">'
             f'<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">'
             f'<meta property="og:url" content="{canon_url}">'
             f'<meta property="og:image" content="{e(img)}"><meta property="og:image:width" content="{img_w}"><meta property="og:image:height" content="{img_h}">'
             f'<meta property="og:image:alt" content="{e(alt)}">'
             f'{price_meta}{rich}'
             f'<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{e(title)}">'
             f'<meta name="twitter:description" content="{e(desc)}"><meta name="twitter:image" content="{e(img)}">')
    doc=f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="google-site-verification" content="GASeKy1uEWpsrSn1II701znBYlw6mBhAwvimW0Yi8Io" />
<meta name="google-site-verification" content="AnNdRzKxRNra8nkj3gri7zC9kJYJ-aZehksWkrfImx4" />
<meta name='impact-site-verification' value='6f939439-73de-427f-89fc-c18dc2f9f64d'>
<meta name="p:domain_verify" content="7833fa67293af531c9de288142c68c3c"/>
<!-- Google tag (gtag.js) -->
<script async src="https://www.googletagmanager.com/gtag/js?id=G-XKR2Q2MGNY"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){{dataLayer.push(arguments);}}
  gtag('js', new Date());
  gtag('config', 'G-XKR2Q2MGNY');
</script>
<script src="{p}/channel.js" defer></script>
{robots_tag}<title>{e(title)}</title><meta name="description" content="{e(desc)}"><link rel="canonical" href="{canon_url}">
{refresh_tag}
<link rel="alternate" type="application/rss+xml" title="ScentDealsDaily" href="{FEED_HREF}">
{social}<link rel="preconnect" href="https://cdn.shopify.com"><style>{CSS}</style>{brevo_head}{ld}</head><body>
<header><a class="logo" href="{p}/">Scent<span>Deals</span>Daily</a><div class="nav-scroll"><nav>{_site_nav(path)}</nav></div></header>{fs_sale_banner()}
<main>{("" if "class='promo-code'" in body else promo_code_banner()) if _show_code_banner(path) else ""}{body}</main><footer>{NL_FOOT}<p>We may earn a commission when you buy through our links, at no extra cost to you. Affiliate links go to Perfumania, FragranceShop, FragranceNet, eCosmetics, and HottPerfume. Men's gift pages may also include a sponsored Simpletics link.</p>
<p><b>Affiliate disclosure:</b> some links may earn us a commission at no cost to you. <a href="{p}/disclosure/">Details</a>.
We list only authorized or long-established retailers, never gray-market marketplaces. Prices change fast; each deal shows when we last checked it. Not affiliated with any brand.</p>
<p>© {upd.year} {NAME} · <a href="https://x.com/ScentDealsDly">Follow daily deals on X</a> · <a href="{p}/about/">About</a> · <a href="{p}/how-we-check-prices/">How we check prices</a> · <a href="{p}/fragrance-price-index/">Fragrance Discount Index</a> · <a href="{p}/guides/fragranceshop-vs-fragrancenet-vs-perfumania/">Store comparison</a> · <a href="{p}/christmas-shipping-deadlines-2026/">Christmas shipping</a> · <a href="{p}/coupons/">Coupons</a> · <a href="{p}/privacy/">Privacy</a> · <a href="{p}/gifts/">Holiday gifts</a> · <a href="{p}/sponsor/">Sponsor</a> · <a href="{p}/llms.txt">llms.txt</a> · <a href="{p}/sitemap.xml">sitemap</a></p>
<p><img src="https://hits.sh/scentdealsdaily.com.svg?label=visitors" alt="visitor count" loading="lazy" height="20"></p></footer>{brevo_js}{sort_js}{MORE_JS}{copy_js}<!-- Cloudflare Web Analytics --><script defer src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon='{{"token": "5bfd6f8b561c42e982e52bf2a553ff60"}}'></script><!-- End Cloudflare Web Analytics --></body></html>"""
    fp=f"{OUT}/{path}"; os.makedirs(os.path.dirname(fp),exist_ok=True); open(fp,"w").write(doc)
    if not index: return
    PAGES.append(url)
    k=feed_kind(path)
    if feed and k: FEED.append((k,title,url,desc))
PAGES=[]
FEED=[]  # (kind, title, url, plain meta description) for deal and comparison pages
_COMPARE_HUBS=(
    "jean-paul-gaultier-le-male-deals",
    "carolina-herrera-good-girl-deals",
    "lancome-la-vie-est-belle-deals",
    "maison-margiela-replica-jazz-club-deals",
    "maison-margiela-replica-afternoon-delight-deals",
    "azzaro-the-most-wanted-deals",
    "paco-rabanne-1-million-lucky-deals",
    "versace-dylan-blue-pour-femme-deals",
    "montblanc-legend-deals",
    "paco-rabanne-invictus-deals",
    "valentino-born-in-roma-deals",
    "yves-saint-laurent-black-opium-deals",
    "giorgio-armani-acqua-di-gio-deals",
    "versace-eros-deals",
    "hugo-boss-bottled-deals",
    "giorgio-armani-stronger-with-you-deals",
    "after-christmas-fragrance-deals",
    "boxing-day-fragrance-deals",
    "new-years-eve-fragrance-deals",
    "guides/fragranceshop-vs-fragrancenet-vs-perfumania",
)
def feed_kind(path):
    if path.startswith("fragrance/"): return "deal"
    if path.startswith("christmas-shipping-deadlines-2026") or path.startswith("coupons/"): return "compare"
    if path.startswith(_COMPARE_HUBS): return "compare"
    if path.startswith("vs/") or path.startswith("best/") or path.startswith("gifts/") or path.startswith("notes/") or path.startswith("black-friday") or path.startswith("cyber-monday"): return "compare"
    if path.startswith("dupes/") and path!="dupes/index.html": return "hub"
    if path.startswith("dupe/"): return "dupe"
    return None
def also_line(d):
    """Other approved stores for this bottle. A stale or unmatched price is left off."""
    rows=[]
    seen=set()
    def add(a):
        if not isinstance(a, dict) or a.get("price") is None or not a.get("url"): return
        if a.get("retailer") not in merchants.AFFILIATE_COMMISSION: return
        if a.get("retailer")==d.get("retailer"): return
        if not price_is_current(a.get("checked") or d.get("checked")): return
        try:
            price=round(float(a["price"]), 2)
        except (TypeError, ValueError):
            return
        if price<=0: return
        key=(a.get("retailer"), price)
        if key in seen: return
        seen.add(key)
        rows.append(dict(a, price=price))
    also=d.get("also")
    if isinstance(also, list):
        for item in also:
            add(item)
    else:
        add(also)
    comps=d.get("comps")
    if isinstance(comps, dict):
        comps=[comps]
    if isinstance(comps, list):
        for c in comps:
            add(c)
    if not rows: return ""
    button=d.get("price") if isinstance(d.get("price"), (int, float)) and not isinstance(d.get("price"), bool) else None
    def rank(a):
        price=float(a["price"])
        close=button is not None and round(price, 2)<=round(float(button)*(1+merchants.CLOSE_RATIO), 2)+1e-9
        if close:
            return (0, -merchants.commission(a.get("retailer")), price, a.get("retailer") or "")
        return (1, price, -merchants.commission(a.get("retailer")), a.get("retailer") or "")
    rows.sort(key=rank)
    product=frag_slug(d) if d.get("brand") and d.get("name") else ""
    return "".join(f"<div class='also'>also at {ext_a(a['url'], e(a['retailer']), placement='also', product=product)} · ${float(a['price']):.2f}</div>" for a in rows)
# Neutral stand-in when the retailer data has no photo. Not a product picture.
_PLACEHOLDER_SVG='<svg xmlns="http://www.w3.org/2000/svg" width="400" height="400" viewBox="0 0 400 400"><rect width="400" height="400" fill="#f4f1ec"/><rect x="168" y="88" width="64" height="16" rx="3" fill="#d5cfc7"/><path d="M156 110h88v188a30 30 0 0 1-30 30h-28a30 30 0 0 1-30-30V110z" fill="#e6e0d8" stroke="#c8c2ba" stroke-width="3"/><text x="200" y="358" text-anchor="middle" font-family="system-ui,sans-serif" font-size="18" fill="#7a7480">No photo</text></svg>'
PLACEHOLDER_SRC="data:image/svg+xml,"+urllib.parse.quote(_PLACEHOLDER_SVG)
MISSING_PHOTOS=[]
def retailer_image(d):
    """Photo already stored on the product: retailer feed or the retailer's own image URL. Never macys.com."""
    url=(d.get("image") or "").strip() if isinstance(d.get("image"),str) else ""
    if not url.startswith(("http://","https://")): return ""
    host=(urllib.parse.urlparse(url).hostname or "").lower()
    if not host or "macys" in host: return ""
    return url
def product_alt(d):
    """'<Brand> <Name> <size> <type> bottle' from the fields we already store.

    Name and size alone left hundreds of product images with short,
    context-free alt text. The type and the word bottle give the image
    its deal context without inventing anything the data does not hold.
    """
    if d.get("brand") and d.get("name"): name=fullname(d)
    else: name=(d.get("dupe") or d.get("name") or "Fragrance").strip()
    size=sz(d.get("size") or "")
    if size and size.lower() not in name.lower(): name=f"{name} {size}"
    typ=(d.get("type") or "").strip()
    if typ and typ.lower() not in name.lower(): name=f"{name} {typ}"
    if "bottle" not in name.lower(): name=f"{name} bottle"
    return name
def hosted_photo_slug(slug, remote=""):
    """Site path for a product photo. Existing files win. A plain merchant image URL is cached later under the same name."""
    slug=(slug or "").strip().strip("/")
    if not slug or "/" in slug or slug.startswith("."): return ""
    rel=f"/media/products/{slug}.jpg"
    roots=[]
    if _media_tmp: roots.append(f"{_media_tmp}/media/products")
    roots.append(f"{OUT}/media/products")
    for root in roots:
        path=os.path.join(root, f"{slug}.jpg")
        if os.path.isfile(path) and os.path.getsize(path)>0: return rel
    remote=(remote or "").strip() if isinstance(remote, str) else ""
    if not remote.startswith(("http://","https://")): return ""
    if links.is_tracking_url(remote) or links.is_internal_redirect(remote): return ""
    host=(urllib.parse.urlparse(remote).hostname or "").lower()
    if not host or "macys" in host: return ""
    return rel
def hosted_photo(d):
    slug=frag_slug(d) if d.get("brand") and d.get("name") else ""
    return hosted_photo_slug(slug, retailer_image(d))
def card_img(d, eager=False, alt=None):
    """Same img markup as the roundup cards: dimensions, lazy (unless the LCP slot), async decode."""
    src=hosted_photo(d)
    if not src:
        src=PLACEHOLDER_SRC
        key=d.get("id") or product_alt(d)
        if key not in {row["key"] for row in MISSING_PHOTOS}:
            MISSING_PHOTOS.append({"key":key,"label":product_alt(d),"brand":d.get("brand") or "","name":d.get("name") or d.get("dupe") or "","size":sz(d.get("size") or "")})
    ld='fetchpriority="high"' if eager else 'loading="lazy"'
    alt=product_alt(d) if alt is None else alt
    return f'<img {ld} decoding="async" src="{e(src)}" alt="{e(alt)}" width="400" height="400">'
THUMB_PX=88
def _safe_photo(d):
    """Local product photo already stored for this deal. Never a tracking or remote URL."""
    src=hosted_photo(d)
    if not isinstance(src, str) or not src.startswith("/"): return ""
    if src.startswith(("http://","https://","data:")): return ""
    if links.is_tracking_url(src) or links.is_internal_redirect(src): return ""
    return src
def bottle_thumb(d, eager=False):
    """88px bottle photo to the left of the name and price. Omitted when the deal has no safe image."""
    src=_safe_photo(d)
    if not src: return ""
    loading="eager" if eager else "lazy"
    return (f"<img class='bottle-thumb' loading='{loading}' decoding='async' src='{e(src)}' "
            f"alt='{e(product_alt(d))}' width='{THUMB_PX}' height='{THUMB_PX}'>")
def _price_card_open(kind, thumb=""):
    return f"<div class='{kind}'>{thumb}"
def _is_thumb_tag(tag):
    return "bottle-thumb" in (tag or "")
def _lead_photo(fragment):
    """A product photo inside a price card, other than the small bottle thumbnail."""
    return any(not _is_thumb_tag(tag) for tag in re.findall(r"<img\b[^>]*>", fragment or "", re.I))
def _photo_at(text, start=0):
    """Index of the first product photo. Bottle thumbnails on price cards do not count."""
    for m in re.finditer(r"<img\b[^>]*>", (text or "")[start:], re.I):
        if not _is_thumb_tag(m.group(0)):
            return start+m.start()
    return -1
def share_kwargs(d):
    """og:image, alt, and product price for one bottle. No image until the jpg is in the build."""
    if not isinstance(d, dict): return {}
    slug_s=frag_slug(d) if d.get("brand") and d.get("name") else ""
    out={"image_alt":product_alt(d)}
    img=existing_product_jpg(slug_s)
    if img: out["image"]=img
    if row_is_fresh(d):
        amount=_price_of(d)
        if amount is not None:
            out["price"]=amount
            out["in_stock"]=d.get("in_stock") is not False
    return out
def card(d,eager=False):
    if not price_is_current(d.get("checked")): return ""
    sold="<span class='badge best'>Best seller</span>" if _deal_orders(d)>0 else ""
    low=recorded_low_html(d)
    price=_price_of(d)
    was=d.get("was")
    price_html=f"${price:.2f}" if price is not None else ""
    was_html=f'<span class="was">${was:.2f}</span>' if isinstance(was,(int,float)) and not isinstance(was,bool) else ""
    off=d.get("pct_off")
    pills=mix_pills(d)
    off_html="" if "badge" in pills else (f"<span class='badge'>-{int(off)}%</span>" if isinstance(off,(int,float)) and not isinstance(off,bool) else "")
    return f"""<article class="card">{sort_key(d)}{pills}{card_img(d, eager, alt=product_alt(d))}
<div>{off_html}{sold}{low}</div><div class="brand">{e(canon(d['brand']))}</div><div class="nm"><a href="{PREFIX}/fragrance/{frag_slug(d)}/">{e(d['name'])}</a> · {e(d.get('size') or '')}</div>
<div><span class="price">{price_html}</span>{was_html}</div>
{unit_price_html(d)}
<div class="meta">at {e(d.get('retailer') or '')} · checked {checked_h(d.get('checked'))} · {('crossed-out = price at '+e(d['was_label'])) if d.get('was_label') else ('a crossed-out price is the compare-at already stored for this bottle, not a HottPerfume price' if d.get('retailer')=='HottPerfume' else '"was" = retailer\'s listed compare-at price')}</div>
{unknown_note_html(d) or freshness_note_html(d.get('checked'))}
{also_line(d)}
{ext_a(d['url'], f"Buy at {e(d.get('retailer') or '')}", cls="btn", placement="grid", product=frag_slug(d))}</article>"""
def conc_name(t):
    """Concentration label from the stored type. Only the values we already record."""
    low=(t or "").strip().lower()
    if not low: return ""
    if low=="parfum" or low.startswith("parfum "): return "Parfum"
    if "parfum" in low: return "Eau de Parfum"
    if "toilette" in low: return "Eau de Toilette"
    return re.sub(r"\s+"," ",t.strip())
def check_day(raw):
    """Date of a price check. Unparseable notes fall back to the file's updated date."""
    m=re.match(r"(\d{4}-\d{2}-\d{2})", str(raw or ""))
    return m.group(1) if m else upd.strftime("%Y-%m-%d")
PRICE_UNTIL=(upd+datetime.timedelta(days=1)).strftime("%Y-%m-%d")
def product_description(d):
    """Description from brand, name, concentration, size, and gender. No claims we did not check."""
    if d.get("brand") and d.get("name"):
        short=re.sub(r" (Cologne|Perfume|Unisex Fragrance)$","",fullname(d)).strip()
    else:
        short=(d.get("dupe") or d.get("name") or "").strip()
    conc=conc_name(d.get("type"))
    size=sz(d.get("size") or "")
    bits=[short]
    if conc and conc.lower() not in short.lower(): bits.append(conc)
    if size and size not in short: bits.append(size)
    text=" ".join(b for b in bits if b)
    if d.get("gender")=="men": text+=" for men"
    elif d.get("gender")=="women": text+=" for women"
    elif d.get("gender")=="unisex": text+=" for men and women"
    text+=", compared across authorized retailers."
    if d.get("contents"):
        text+=" "+str(d["contents"]).strip().rstrip(".")+"."
    return text
def offer_rows(d):
    raw=d.get("comps") if isinstance(d, dict) else None
    if isinstance(raw, dict):
        raw=[raw]
    elif not isinstance(raw, list):
        raw=[]
    rows=[]
    for c in raw:
        if not isinstance(c, dict): continue
        price=c.get("price")
        if isinstance(price, bool) or not isinstance(price, (int, float)) or not c.get("url") or not c.get("retailer"):
            continue
        offer=dict(c); offer.setdefault("checked", d.get("checked"))
        if not row_is_fresh(offer): continue
        rows.append(offer)
    if rows: return rows
    if isinstance(d.get("price"),(int,float)) and not isinstance(d.get("price"),bool) and d.get("url") and d.get("retailer") and (row_is_fresh(d) or d.get("in_stock") is False):
        return [{"retailer":d["retailer"],"price":d["price"],"url":d["url"],"checked":d.get("checked"),"in_stock":d.get("in_stock")}]
    return []
def offer_node(c, d):
    """One store's checked price. Shipping and returns stay off: we are not the seller and do not have that data."""
    avail="https://schema.org/OutOfStock" if c.get("in_stock") is False else "https://schema.org/InStock"
    return {"@type":"Offer","price":f"{c['price']:.2f}","priceCurrency":"USD","availability":avail,
            "url":links.retailer_url(c["url"]) or c["url"],"seller":{"@type":"Organization","name":c["retailer"]},
            "priceValidUntil":PRICE_UNTIL,"validFrom":check_day(c.get("checked") or d.get("checked"))}
def aggregate_offer(d):
    nodes=[offer_node(c,d) for c in offer_rows(d)]
    if not nodes: return None
    prices=[float(o["price"]) for o in nodes]
    return {"@type":"AggregateOffer","lowPrice":f"{min(prices):.2f}","highPrice":f"{max(prices):.2f}",
            "offerCount":len(nodes),"priceCurrency":"USD","offers":nodes}
def prod_ld(d, name=None, brand=None):
    if name is None:
        name=(f"{fullname(d)} {d.get('size') or ''}".strip() if d.get("brand") and d.get("name") else (d.get("dupe") or d.get("name") or ""))
    if brand is None:
        brand=canon(d["brand"]) if d.get("brand") else (d.get("dupe") or "").split(" ")[0]
    product={"@context":"https://schema.org","@type":"Product","name":name,"description":product_description(d)}
    if brand: product["brand"]={"@type":"Brand","name":brand}
    img=hosted_photo(d)
    if img: product["image"]=f"{BASE}{PREFIX}{img}"
    offers=aggregate_offer(d)
    if offers: product["offers"]=offers
    return product
def itemlist(ds,name):
    items=[]
    for d in ds:
        if not price_is_current(d.get("checked")): continue
        label=fullname(d) if d.get("contents") else f"{fullname(d)} {d['size']}".strip()
        item=prod_ld(d, name=label, brand=canon(d["brand"]))
        item.pop("@context",None)
        if not item.get("offers"): continue
        items.append({"@type":"ListItem","position":len(items)+1,"item":item})
    return {"@context":"https://schema.org","@type":"ItemList","name":name,"itemListElement":items}
def schema_count(ds):
    """Rows with a verified Offer. Blocked/stale rows stay visible, without schema."""
    return sum(1 for d in ds if price_is_current(d.get("checked")) and offer_rows(d))
deals=D["deals"]
for _d in deals:
    record_row("deal", _d.get("id") or fullname(_d), _d.get("checked"))
    for _c in _d.get("comps") or []:
        if isinstance(_c, dict) and _c.get("retailer") and _c.get("retailer")!=_d.get("retailer"):
            record_row("comp", f"{_d.get('id')}|{_c.get('retailer')}", _c.get("checked") or _d.get("checked"))
for _g in D.get("gifts") or []:
    if isinstance(_g, dict):
        record_row("gift", _g.get("id") or _g.get("name") or "gift", _g.get("checked"))
import ecosmetics
ecosmetics.attach(deals)
import hottperfume
_HP_MAIN_BEFORE=sum(1 for _d in deals if isinstance(_d, dict) and _d.get("retailer")=="HottPerfume")
hottperfume.attach(deals)
def _offer_is_current(node, fallback):
    """A comparison price older than 72 hours must not replace a current one."""
    if not isinstance(node, dict):
        return False
    return price_is_current(node.get("checked") or fallback)
for _d in deals:
    if not isinstance(_d, dict):
        continue
    _comps=_d.get("comps")
    if isinstance(_comps, list):
        _d["comps"]=[_c for _c in _comps if _offer_is_current(_c, _d.get("checked"))]
    if isinstance(_d.get("also"), dict) and not _offer_is_current(_d.get("also"), _d.get("checked")):
        _d.pop("also", None)
_merchant_moves=merchants.apply_rows(deals)+merchants.apply_rows(D.get("dupes") or [])
ecosmetics.finish(deals)
with open(f"{ROOT}/data/deals.json","w", encoding="utf-8") as _deal_file:
    json.dump(D, _deal_file, indent=1)
    _deal_file.write("\n")
_HP_MAIN_AFTER=sum(1 for _d in deals if isinstance(_d, dict) and _d.get("retailer")=="HottPerfume")
HP_ONLY_PAGES=[]
print(f"hottperfume buy button: {_HP_MAIN_BEFORE} stored as the retailer, {_HP_MAIN_AFTER} after the tie-or-better rule")
if _merchant_moves:
    print(f"merchant order: buy button moved on {_merchant_moves} bottles (within 5%, higher commission)")
else:
    print("merchant order: no buy button moved (no two affiliate prices within 5%)")
BYID={d['id']:d for d in deals}
def _hydrate_clone_dupes():
    """Fill a clone_deal_id dupe from that live bottle when refresh left it unpriced."""
    filled=0
    for d in D.get("dupes") or []:
        if not isinstance(d, dict):
            continue
        src=BYID.get(d.get("clone_deal_id") or "")
        if not src:
            continue
        for key in ("type", "gender", "size"):
            if src.get(key) and not d.get(key):
                d[key]=src[key]
        if dupe_priced(d):
            continue
        if src.get("in_stock") is False:
            continue
        price=src.get("price")
        if isinstance(price, bool) or not isinstance(price, (int, float)) or price<=0:
            continue
        if not src.get("url") or not src.get("retailer") or not src.get("size"):
            continue
        for key in ("price", "was", "pct_off", "size", "retailer", "url", "checked",
                    "image", "sku", "comps", "fs", "in_stock", "also", "type", "gender"):
            if src.get(key) is not None:
                d[key]=src[key]
        filled+=1
    if filled:
        print(f"clone deal prices: {filled} dupes filled from clone_deal_id")
# ---- roundups (/best/...) and dupe hubs (/dupes/<hub>/): data-driven so they survive the daily rebuild ----
U50="the price must be under $50 right now"
def _config_roundup(raw):
    """One /best/ page from config. A missing lead, or a require_all page missing any bottle, is skipped."""
    want=[i.get("id") for i in (raw.get("items") or []) if isinstance(i, dict) and i.get("id")]
    cap=raw.get("max_price", 1e9)
    items=[BYID[i] for i in want if i in BYID and BYID[i]["price"]<cap]
    slug_s=raw.get("slug") or "(missing)"
    missing=[i for i in want if i not in BYID]
    if raw.get("require_all") and missing:
        print(f"SKIP /best/{slug_s}/: missing {', '.join(missing)}")
        return None
    lead=raw.get("lead_id")
    have={d.get("id") for d in items}
    if lead and lead not in have:
        if raw.get("lead_soft"):
            print(f"/best/{slug_s}/: lead {lead} left the price check; another priced bottle leads")
        else:
            print(f"SKIP /best/{slug_s}/: lead {lead} left the price check")
            return None
    if len(items)<3:
        return None
    notes={i["id"]: i["notes"] for i in (raw.get("items") or []) if isinstance(i, dict) and i.get("id") and i.get("notes")}
    return dict(raw, items=items, notes=notes)
_config_roundups=[row for row in (_config_roundup(raw) for raw in CFG.get("roundups", [])) if row]
ROUNDUPS=[r for r in [
  {"slug":"cologne-deals-under-50","title":"Best Cologne Deals Under $50","noun":"cologne","who":"men's and unisex","scope":"under $50","rule":U50,"items":[d for d in deals if d['gender'] in ('men','unisex') and d['price']<50]},
  {"slug":"perfume-deals-under-50","title":"Best Perfume Deals Under $50","noun":"perfume","who":"women's and unisex","scope":"under $50","rule":U50,"items":[d for d in deals if d['gender'] in ('women','unisex') and d['price']<50]},
  {"slug":"fragrance-deals-under-30","title":"Best Fragrance Deals Under $30","noun":"fragrance","who":"men's, women's and unisex","scope":"under $30","rule":"the price must be under $30 right now",
   "lead":"Full-size designer bottles you can buy for less than $30 today, mixed across men's, women's and unisex picks.","items":[d for d in deals if d['price']<30]},
  {"slug":"luxury-fragrance-deals","title":"Best Luxury Fragrance Deals","noun":"luxury fragrance","who":"prestige","scope":"with a $120+ list price","rule":"the bottle's listed price (or another authorized retailer's price) must be $120 or more",
   "lead":"Prestige perfumes and colognes that normally list for $120 or more, discounted at authorized retailers today. Good for gifts or a bottle you would not usually pay full price for.","items":[d for d in deals if d['was']>=120]},
 ]+_config_roundups if len(r["items"])>=3]
def roundups_of(d): return [r for r in ROUNDUPS if d in r['items']]
def _deal_blob(d):
    return " ".join(str(d.get(k) or "") for k in ("name","brand","type","size","retailer","url")).lower()
def early_gift_ok(d):
    """A checked bottle we can recommend. Testers, decants, Amazon, and a price older than 72h stay out."""
    if not price_is_current(d.get("checked")): return False
    if d.get("in_stock") is False: return False
    if isinstance(d.get("price"), bool) or not isinstance(d.get("price"), (int, float)): return False
    if not d.get("url") or not d.get("retailer"): return False
    blob=_deal_blob(d)
    if re.search(r"\b(tester|testers|decant|decants)\b", blob): return False
    host=(urllib.parse.urlparse(d.get("url") or "").hostname or "").lower()
    if "amazon" in blob or "amazon." in host or host.endswith("amazon.com"): return False
    return True
def early_mini(d):
    blob=_deal_blob(d)
    if re.search(r"\b(mini|minis|miniature|travel|travel-size|travelsize|rollerball|roller-ball)\b", blob): return True
    o=oz(d.get("size") or "")
    return o is not None and o<1
def _row_key(d):
    return (d.get("id"), sz(d.get("size") or ""))
def _looks_like_set(d):
    """Boxed set. A mini bottle is not one, even when the word miniature appears beside a single size."""
    if d.get("kind")=="mini": return False
    if d.get("kind")=="set": return True
    blob=_deal_blob(d)
    if any(s in blob for s in ("gift set","gift-set","coffret","discovery set","mini set")): return True
    return bool(re.search(r"\b\d+\s*-?\s*(pc|piece|pcs)\b", blob) and "set" in blob)
def _catalog_travel():
    """Minis, rollerballs, and travel sizes already checked in the gift catalog. No invented rows."""
    rows=[]
    for d in D.get("gifts") or []:
        if _looks_like_set(d) or not early_gift_ok(d): continue
        if d.get("kind")=="mini":
            rows.append(d); continue
        blob=_deal_blob(d)
        if re.search(r"\b(mini|minis|miniature|travel(?:\s*|-)?size|travelsize|roller-?ball)\b", blob):
            rows.append(d)
    return rows
NOTE_BY_ID={}
for _r in CFG.get("roundups",[]):
    for _it in _r.get("items",[]):
        if _it.get("id") and _it.get("notes"): NOTE_BY_ID.setdefault(_it["id"], _it["notes"])
def guide_rows(spec):
    if spec.get("travel_only"):
        # 0.3–1.0 oz minis already in the gift catalog. A full bottle is not one.
        rows=[]; seen=set()
        for d in _catalog_travel():
            key=_row_key(d)
            if key in seen: continue
            seen.add(key)
            rows.append(d)
    elif spec.get("sets_only"):
        # Boxed sets from the checked gift catalog. A single bottle is not a set.
        rows=[]; seen=set()
        for d in list(D.get("gifts") or [])+list(deals):
            if not early_gift_ok(d): continue
            if not (d.get("kind")=="set" or _looks_like_set(d)): continue
            key=_row_key(d)
            if key in seen: continue
            seen.add(key)
            rows.append(d)
    else:
        rows=[d for d in deals if early_gift_ok(d)]
        if spec.get("include_travel"):
            # Same retailer handle can be a full bottle in deals and a smaller mini in the catalog.
            seen={_row_key(d) for d in rows}
            for d in _catalog_travel():
                key=_row_key(d)
                if key in seen: continue
                rows.append(d)
                seen.add(key)
    if spec.get("gender"): rows=[d for d in rows if d["gender"]==spec["gender"]]
    if spec.get("genders"): rows=[d for d in rows if d["gender"] in spec["genders"]]
    cap=spec.get("max_price")
    if isinstance(cap,(int,float)) and not isinstance(cap,bool):
        if spec.get("max_price_inclusive"):
            rows=[d for d in rows if d["price"]<=cap]
        else:
            rows=[d for d in rows if d["price"]<cap]
    floor_price=spec.get("min_price")
    if isinstance(floor_price,(int,float)) and not isinstance(floor_price,bool): rows=[d for d in rows if d["price"]>=floor_price]
    floor=spec.get("min_was")
    if isinstance(floor,(int,float)) and not isinstance(floor,bool):
        rows=[d for d in rows if isinstance(d.get("was"),(int,float)) and not isinstance(d.get("was"),bool) and d["was"]>=floor]
    if spec.get("exclude_mini"): rows=[d for d in rows if not early_mini(d)]
    if spec.get("exclude_set"): rows=[d for d in rows if not _looks_like_set(d)]
    min_oz=spec.get("min_oz")
    if isinstance(min_oz,(int,float)) and not isinstance(min_oz,bool):
        rows=[d for d in rows if (oz(d.get("size") or "") or 0)>=min_oz]
    min_pct=spec.get("min_pct")
    if isinstance(min_pct,(int,float)) and not isinstance(min_pct,bool):
        rows=[d for d in rows if (d.get("pct_off") or 0)>=min_pct]
    wanted=spec.get("roundups")
    if wanted:
        # Only bottles already on a notes roundup. A note line exists for each of those ids.
        known={r["slug"]: r for r in CFG.get("roundups", [])}
        missing=[s for s in wanted if s not in known]
        if missing:
            raise SystemExit("gift guide unknown roundup: "+", ".join(missing))
        ids=set()
        for s in wanted:
            for it in known[s].get("items") or []:
                if it.get("id") and it.get("notes"): ids.add(it["id"])
        rows=[d for d in rows if d.get("id") in ids]
    allow=spec.get("ids")
    if allow is not None:
        # Curated recipient lists. A missing id is a deal that left the file, not a bottle we invent.
        if not isinstance(allow, list) or not allow or any(not isinstance(x, str) or not x for x in allow):
            raise SystemExit(f"gift guide {spec.get('slug')}: ids must be a non-empty list of deal ids")
        known_ids={d.get("id") for d in deals}
        absent=[i for i in allow if i not in known_ids]
        if absent:
            print(f"gift guide {spec.get('slug')}: not in deals.json: {', '.join(absent)}")
        in_rows={d.get("id") for d in rows}
        filtered=[i for i in allow if i in known_ids and i not in in_rows]
        if filtered:
            print(f"gift guide {spec.get('slug')}: ids outside this guide's filters: {', '.join(filtered)}")
        allow_set=set(allow)
        rows=[d for d in rows if d.get("id") in allow_set]
        if not rows:
            # Every curated id left the price check. Skip the guide. Do not fail the build.
            print(f"gift guide {spec.get('slug')}: none of the listed ids are checked deals, skipped")
            return []
        prices=[d["price"] for d in rows]
        print(f"gift guide {spec.get('slug')}: {len(rows)} curated picks, ${min(prices):.2f}–${max(prices):.2f}")
    rows.sort(key=lambda d:(d["price"], -(d.get("pct_off") or 0), d["id"]))
    return rows
def _format_cap(raw, cap):
    """Fill {cap} in a guide's copy. The number is the cap this build actually used."""
    token=f"{cap:g}"
    spec=dict(raw)
    spec["max_price"]=cap
    for key in ("title","chip","filled_label","empty","empty_desc","intro"):
        if isinstance(spec.get(key), str): spec[key]=spec[key].replace("{cap}", token)
    if spec.get("faq"):
        spec["faq"]=[[q.replace("{cap}", token), a.replace("{cap}", token)] for q,a in spec["faq"]]
    choose=spec.get("choose")
    if isinstance(choose, str):
        spec["choose"]=choose.replace("{cap}", token)
    elif isinstance(choose, list):
        spec["choose"]=[p.replace("{cap}", token) if isinstance(p, str) else p for p in choose]
    return spec
def materialize_guide(raw):
    if "{cap}" not in json.dumps(raw):
        return dict(raw, picks=guide_rows(raw))
    spec=_format_cap(raw, raw.get("max_price"))
    picks=guide_rows(spec)
    need=raw.get("min_picks")
    fb=raw.get("fallback_max_price")
    if (isinstance(need, int) and not isinstance(need, bool)
            and isinstance(fb, (int, float)) and not isinstance(fb, bool)
            and len(picks)<need):
        spec=_format_cap(raw, fb)
        picks=guide_rows(spec)
        print(f"gift guide {spec['slug']}: {need} picks needed, cap raised to ${fb:g} ({len(picks)} picks)")
    prices=[d["price"] for d in picks]
    span=f"${min(prices):.2f}–${max(prices):.2f}" if prices else "none"
    print(f"gift guide {spec['slug']}: {len(picks)} picks, {span}, cap ${spec['max_price']:g}")
    return dict(spec, picks=picks)
def _split_gift_specs(specs):
    """A guide with canonical_slug is an old URL. It is not a second indexable list."""
    live=[]; aliases=[]
    for spec in specs:
        if spec.get("canonical_slug"): aliases.append(spec)
        else: live.append(spec)
    return live, aliases
_LIVE_GUIDE_SPECS, GIFT_ALIASES=_split_gift_specs(CFG.get("gift_guides",[]))
GIFT_GUIDES=[materialize_guide(spec) for spec in _LIVE_GUIDE_SPECS]
_live_slugs={g["slug"] for g in GIFT_GUIDES}
for _alias in GIFT_ALIASES:
    _aslug=_alias.get("slug") or ""
    _target=_alias.get("canonical_slug") or ""
    if not _aslug or not _target or _aslug==_target:
        raise SystemExit(f"gift alias needs a slug and a different canonical_slug: {_aslug or '(missing)'}")
    if _target not in _live_slugs:
        raise SystemExit(f"gift alias {_aslug}: canonical_slug {_target} is not a gift guide")
    if _aslug in _live_slugs:
        raise SystemExit(f"gift alias {_aslug} is also a live guide")
def _published_gift_slugs():
    """Gift URLs already in git. A thin day noindexes those instead of deleting them."""
    try:
        import subprocess
        out=subprocess.check_output(["git","ls-files","site/gifts"], cwd=ROOT, text=True)
    except Exception:
        return set()
    slugs=set()
    for line in out.splitlines():
        parts=line.strip().split("/")
        if len(parts)>=4 and parts[0]=="site" and parts[1]=="gifts" and parts[-1]=="index.html":
            slugs.add(parts[2])
    return slugs
_PUBLISHED_GIFTS=_published_gift_slugs()
_kept_guides=[]
for _g in GIFT_GUIDES:
    _need=_g.get("min_bottles")
    if isinstance(_need, int) and not isinstance(_need, bool) and len(_g.get("picks") or [])<_need:
        if _g.get("slug") in _PUBLISHED_GIFTS:
            print(f"gift page /gifts/{_g['slug']}/: only {len(_g.get('picks') or [])} bottles, need {_need}. Page stays up, noindex.")
            _THIN_GIFT_NOINDEX.add(_g["slug"])
        else:
            print(f"SKIP gift page /gifts/{_g['slug']}/: only {len(_g.get('picks') or [])} bottles, need {_need}. Page was not generated.")
            continue
    _kept_guides.append(_g)
GIFT_GUIDES=_kept_guides
# Duplicate-set guard for the guides audit_nov20_pages covers, plus the
# December best-selling guide that collapsed into the wife guide on the
# Dec 18 refresh. Within this watched set, a guide whose priced set ends
# up identical to an earlier guide is a duplicate, not a deploy failure:
# the first guide in config order stays indexed, and a later duplicate
# that is already published takes the same noindex path as a thin guide
# (out of sitemap.xml, llms.txt, and feed.xml). Guides outside the watched
# set are untouched; seasonal pairs no audit compares keep their state.
_DUP_WATCH={"perfume-gifts-for-wife-under-100","cologne-gifts-for-husband-under-100","cologne-gifts-for-boyfriend-under-100","best-selling-fragrance-deals-this-week","best-selling-perfume-gifts-under-100-december-2026"}
_seen_pick_sets={}
_dedup_guides=[]
for _g in GIFT_GUIDES:
    _picks=_g.get("picks") or []
    _key=tuple(f"{d['id']}|{sz(d.get('size') or '')}|{d['price']:.2f}" for d in _picks) if _picks else None
    if _g["slug"] in _DUP_WATCH and _key is not None and _key in _seen_pick_sets:
        _first=_seen_pick_sets[_key]
        if _g["slug"] in _PUBLISHED_GIFTS:
            print(f"gift page /gifts/{_g['slug']}/: same products as {_first}. Page stays up, noindex.")
            _THIN_GIFT_NOINDEX.add(_g["slug"])
        else:
            print(f"SKIP gift page /gifts/{_g['slug']}/: same products as {_first}. Page was not generated.")
            continue
    elif _key is not None:
        _seen_pick_sets.setdefault(_key, _g["slug"])
    _dedup_guides.append(_g)
GIFT_GUIDES=_dedup_guides
# Relative paths of gift URLs that stay up but canonicalize to another guide.
# They are not in the sitemap, and they do not own that canonical path.
ALIAS_RELS=set()
# Old /fragrance/ paths that canonicalize to the published product page.
FRAG_ALIAS_RELS=set()
HUBS=[]
for h in CFG.get("hubs",[]):
    ms=[x for x in D["dupes"] if any(m in x["original"] for m in h["match"])]
    if len(ms)>=2: HUBS.append(dict(h,items=ms,topic=h["title"].replace("Best ","").replace(" Dupes","")))
def hub_of(d): return next((h for h in HUBS if d in h["items"]),None)
def _vs_live(deal):
    """A bottle with a price and a store URL. A missing row or a blank price is None."""
    if not isinstance(deal, dict) or deal.get("in_stock") is False: return None
    if _price_of(deal) is None or not deal.get("url") or not deal.get("retailer"): return None
    if not deal.get("brand") or not deal.get("name"): return None
    return deal
VS_ALL=[]
for _raw in CFG.get("vs", []) or []:
    if not isinstance(_raw, dict) or not _raw.get("slug") or not _raw.get("title") or not _raw.get("a") or not _raw.get("b"):
        print("SKIP vs: a comparison is missing a slug, title, or bottle id")
        continue
    _a=_vs_live(BYID.get(_raw.get("a")))
    _b=_vs_live(BYID.get(_raw.get("b")))
    if not _a and _raw.get("a_fallback"):
        _a=_vs_live(BYID.get(_raw.get("a_fallback")))
    if not _b and _raw.get("b_fallback"):
        _b=_vs_live(BYID.get(_raw.get("b_fallback")))
    VS_ALL.append(dict(_raw, A=_a, B=_b))
VS=[v for v in VS_ALL if v.get("A") and v.get("B")]
def vs_of(d):
    did=(d or {}).get("id")
    if did:
        return [v for v in VS if (isinstance(v.get("A"), dict) and v["A"].get("id")==did) or (isinstance(v.get("B"), dict) and v["B"].get("id")==did)]
    return [v for v in VS if d is v["A"] or d is v["B"]]
def bestchips(): return ("<section class='box'><h2 style='margin-top:0'>Shop by budget, scent &amp; dupe guides</h2><div class='chips'>"
    +"".join(f"<a href='{PREFIX}/best/{r['slug']}/'>{e(r['title'])}</a>" for r in ROUNDUPS)
    +"".join(f"<a href='{PREFIX}/dupes/{h['slug']}/'>{e(h['title'])}</a>" for h in HUBS)
    +(f"<a href='{PREFIX}/vs/'>All comparisons</a>" if VS else "")
    +"".join(f"<a href='{PREFIX}/vs/{v['slug']}/'>{e(v['title'])}</a>" for v in VS)+"</div></section>") if (ROUNDUPS or HUBS or VS) else ""
# Evergreen occasion lists. A slug is linked only after that roundup still has enough priced bottles.
OCCASION_PAGES=(
    ("winter-colognes-under-100", "Winter colognes under $100"),
    ("office-colognes-under-100", "Office colognes under $100"),
    ("date-night-colognes-under-100", "Date-night colognes under $100"),
    ("long-lasting-colognes-under-100", "Long-lasting colognes under $100"),
    ("compliment-getting-colognes-under-100", "Compliment-getting colognes under $100"),
)
def occasion_chips():
    built={r["slug"] for r in ROUNDUPS}
    bits=[f"<a href='{PREFIX}/best/{slug}/'>{e(label)}</a>" for slug, label in OCCASION_PAGES if slug in built]
    if not bits: return ""
    return "<p class='chips' id='occasion-colognes'>"+"".join(bits)+"</p>"
# New holiday landings lead the chip row. A guide that missed its bottle minimum is already gone.
_NOV23_GIFTS=(
    "la-vie-est-belle-black-friday-deal",
    "good-girl-vs-la-vie-est-belle",
    "cyber-monday-womens-perfume-under-100",
    "le-male-le-parfum-or-elixir",
    "afternoon-delight-good-girl-gift",
)
_NOV26_GIFTS=(
    "cyber-monday-famous-fragrance-deals",
    "best-selling-perfume-deals-black-friday",
)
_DEC3_GIFTS=(
    "christmas-fragrance-gifts-for-her",
    "christmas-fragrance-gifts-for-him",
    "best-fragrance-gifts-under-100",
)
_DEC4_GIFTS=(
    "christmas-cologne-gifts-for-him-under-100",
    "christmas-perfume-gifts-for-her-under-100",
    "best-selling-fragrance-gifts-december-2026",
)
_DEC6_GIFTS=(
    "best-selling-cologne-gifts-under-100-december-2026",
    "best-selling-perfume-gifts-under-100-december-2026",
    "replica-gifts-december-2026",
)
_NEW_GIFT_SLUGS=_DEC6_GIFTS+_DEC4_GIFTS+_DEC3_GIFTS+_NOV26_GIFTS+_NOV23_GIFTS+("christmas-cologne-gifts-for-dad-under-100","perfume-gifts-for-wife-under-100","cologne-gifts-for-husband-under-100","cologne-gifts-for-boyfriend-under-100","best-selling-fragrance-deals-this-week","paco-rabanne-christmas-gifts","1-million-christmas-cologne-deals","best-selling-cologne-gifts-black-friday","black-friday-best-selling-perfume-gifts","la-vie-est-belle-christmas-gifts","good-girl-perfume-gift-deals","best-selling-womens-perfume-gifts-under-100","famous-fragrance-gifts-under-100","le-male-christmas-gifts","replica-christmas-gifts","calvin-klein-christmas-fragrance-deals","black-friday-calvin-klein-under-30","christmas-gift-sets-for-her-under-50","christmas-gift-sets-for-men-under-100","christmas-cologne-gifts-under-50","christmas-perfume-gifts-under-50","perfume-gifts-for-her-under-25","christmas-cologne-gifts-under-100","christmas-perfume-gifts-under-100","black-friday-unisex-fragrance-deals","cyber-monday-luxury-fragrance-deals","stocking-stuffers-for-men","stocking-stuffers-for-her","black-friday-designer-cologne","black-friday-luxury-perfume","cyber-monday-perfume-gift-sets","veterans-day-cologne-gifts","cyber-monday-cologne-under-40","christmas-fragrance-gifts-under-30","black-friday-perfume-under-30","friendsgiving-fragrance-gifts","early-black-friday-fragrance-deals","last-minute-christmas-fragrance-gifts","christmas-vanilla-fragrance-gifts","christmas-minis-under-40","black-friday-cologne-under-40","black-friday-perfume-under-40","thanksgiving-fragrance-gifts","cyber-monday-gift-sets","cyber-monday-perfume-under-30")
_PRIORITY_GIFT_SLUGS=_NEW_GIFT_SLUGS+("christmas-cologne-gifts-for-son","christmas-cologne-gifts-for-brother","christmas-perfume-gifts-for-sister","winter-cologne-gifts","black-friday-gift-sets","christmas-cologne-gift-sets","christmas-perfume-gift-sets","white-elephant-fragrances-under-25","fragrance-gifts-for-him-under-25")
_guide_chip={g["slug"]: (g.get("chip") or g["title"]) for g in GIFT_GUIDES}
SEO_GIFTS=[(slug, _guide_chip[slug]) for slug in _NEW_GIFT_SLUGS if slug in _guide_chip]+[
 ("perfume-gifts-for-her-under-50","Perfume gifts for her under $50"),
 ("best-mens-cologne-under-40","Best men's cologne under $40"),
 ("stocking-stuffer-minis","Stocking stuffer fragrance minis & travel sizes"),
 ("holiday-gift-sets","Fragrance gift sets for the holidays"),
]+[(slug, _guide_chip[slug]) for slug in _PRIORITY_GIFT_SLUGS if slug in _guide_chip and slug not in _NEW_GIFT_SLUGS]+[(g["slug"], g.get("chip") or g["title"]) for g in GIFT_GUIDES if g["slug"] not in _PRIORITY_GIFT_SLUGS]
# Filled as each gift subpage is written, then spliced into the hub, homepage,
# and sibling pages. The sitemap is the same page() pass, so a new guide is linked
# from the build that adds it.
GIFT_SUBPAGES=[]
# (slug, h1, picks actually rendered) for each /gifts/<slug>/ page. The hub is not included.
GIFT_PAGE_PICKS=[]
GIFT_HUB_MARK="<!--gift-guides-->"
GIFT_HOME_MARK="<!--holiday-gift-guides-->"
GENDER_GIFT_MARK="<!--gender-holiday-guides-->"
BF_BRAND_ROW_MARK="<!--bf-brand-row-->"
NEW_HOLIDAY_MARK="<!--new-holiday-links-->"
MONEY_MARK="<!--money-pages-->"
NEW_HOLIDAY_SLUGS=_PRIORITY_GIFT_SLUGS
GIFT_MORE_MARK="<!--more-gift-guides-->"
BRAND_GIFT_MARK="<!--brand-gift-guides-->"
DUPE_GIFT_MARK="<!--dupe-gift-guides-->"
FRAGRANCE_GIFT_MARK="<!--fragrance-gift-guides-->"
VS_GIFT_MARK="<!--vs-gift-guides-->"
# (relative path, comparison) for each /vs/ page this build wrote.
VS_PAGES=[]
# (relative path, deal) for each /fragrance/ page this build wrote.
FRAGRANCE_PAGES=[]
# Compact homepage set. Titles come from GIFT_SUBPAGES, not from this tuple.
HOME_GIFT_SLUGS=("best-selling-cologne-gifts-under-100-december-2026","best-selling-perfume-gifts-under-100-december-2026","replica-gifts-december-2026","christmas-cologne-gifts-for-him-under-100","christmas-perfume-gifts-for-her-under-100","best-selling-fragrance-gifts-december-2026","christmas-fragrance-gifts-for-her","christmas-fragrance-gifts-for-him","best-fragrance-gifts-under-100","paco-rabanne-christmas-gifts","1-million-christmas-cologne-deals","best-selling-cologne-gifts-black-friday","black-friday-best-selling-perfume-gifts","la-vie-est-belle-christmas-gifts","good-girl-perfume-gift-deals","best-selling-womens-perfume-gifts-under-100","famous-fragrance-gifts-under-100","le-male-christmas-gifts","replica-christmas-gifts","calvin-klein-christmas-fragrance-deals","black-friday-calvin-klein-under-30","christmas-gift-sets-for-her-under-50","christmas-gift-sets-for-men-under-100","christmas-cologne-gifts-under-50","christmas-perfume-gifts-under-50","perfume-gifts-for-her-under-25","christmas-cologne-gifts-under-100","christmas-perfume-gifts-under-100","black-friday-unisex-fragrance-deals","cyber-monday-luxury-fragrance-deals","stocking-stuffers-for-men","stocking-stuffers-for-her","black-friday-designer-cologne","black-friday-luxury-perfume","cyber-monday-perfume-gift-sets","veterans-day-cologne-gifts","cyber-monday-cologne-under-40","christmas-fragrance-gifts-under-30","black-friday-perfume-under-30","friendsgiving-fragrance-gifts","early-black-friday-fragrance-deals","last-minute-christmas-fragrance-gifts","christmas-vanilla-fragrance-gifts","christmas-minis-under-40","for-him","for-her","under-50","holiday-gift-sets","black-friday-cologne-under-40","black-friday-perfume-under-40","thanksgiving-fragrance-gifts","cyber-monday-gift-sets","cyber-monday-perfume-under-30","christmas-cologne-gifts-for-son","christmas-cologne-gifts-for-brother","christmas-perfume-gifts-for-sister","winter-cologne-gifts","black-friday-gift-sets","perfume-gifts-for-her-under-50","perfume-gifts-for-her-under-30","best-mens-cologne-under-40","christmas-gift-sets-under-50","christmas-cologne-gift-sets","christmas-perfume-gift-sets","white-elephant-fragrances-under-25","fragrance-gifts-for-him-under-25","fragrance-gifts-for-teens","fragrance-gifts-for-coworkers-under-40","fragrance-gifts-for-teachers-under-40","fragrance-gifts-for-college-students","fragrance-gifts-for-boss","stocking-stuffer-fragrances","perfume-gifts-for-wife","cologne-gifts-for-husband","perfume-gifts-for-grandma","perfume-gifts-for-aunt","cologne-gifts-for-grandpa","cologne-gifts-for-uncle","perfume-gifts-for-sister","perfume-gifts-for-niece","perfume-gifts-for-daughter","cologne-gifts-for-brother","cologne-gifts-for-nephew","cologne-gifts-for-son","perfume-gifts-for-best-friend","perfume-gifts-for-mother-in-law","cologne-gifts-for-father-in-law","his-and-hers-fragrance-gifts","hanukkah-fragrance-gifts","fragrance-gifts-for-new-mom","perfume-gifts-for-granddaughter","cologne-gifts-for-grandson","cologne-gifts-for-new-dad","perfume-gifts-for-mom-under-50","christmas-cologne-gifts-for-dad","cologne-gifts-for-teen-boys","perfume-gifts-for-teen-girls","cologne-gifts-for-stepdad","fragrance-gifts-for-couples","perfume-gifts-for-stepmom","christmas-perfume-gifts-for-wife","perfume-gifts-for-daughter-in-law","cologne-gifts-for-son-in-law","christmas-cologne-gifts-for-husband","classic-cologne-gifts","christmas-cologne-gifts-for-boyfriend","christmas-perfume-gifts-for-girlfriend","christmas-cologne-gifts-for-him","christmas-perfume-gifts-for-her","best-selling-colognes-2026","best-selling-perfumes-2026","cologne-gifts-for-brother-in-law","perfume-gifts-for-sister-in-law","perfume-gifts-for-hostess")
def register_gift_subpage(slug, title):
    if not slug or not str(title or "").strip():
        raise SystemExit("gift guide missing a slug or page title")
    if any(s==slug for s,_ in GIFT_SUBPAGES):
        raise SystemExit(f"gift guide registered twice: {slug}")
    GIFT_SUBPAGES.append((slug, str(title).strip()))
# The five FragranceShop bottles this week is built around. Prices stay the deals.json prices.
_SOLD_DEAL_IDS=(
    "fs-jpg-le-male-le-parfum-4-2",
    "fs-lancome-la-vie-est-belle-edp-3-4",
    "fs-ch-good-girl-edp-2-7",
    "fs-mm-afternoon-delight-edt-3-4",
    "calvin-klein-free-mens-eau-de-toilette-spray",
)
_SOLD_BEST={
    "fs-jpg-le-male-le-parfum-4-2": "le-male-le-parfum-deal",
    "fs-lancome-la-vie-est-belle-edp-3-4": "la-vie-est-belle-deal",
    "fs-ch-good-girl-edp-2-7": "good-girl-deal",
    "fs-mm-afternoon-delight-edt-3-4": "afternoon-delight-deal",
    "calvin-klein-free-mens-eau-de-toilette-spray": "ck-free-deal",
}
def christmas_delivery_line(retailer):
    """Order-by line for the lead store. Empty when that store published no open date.

    A missing merchant, a missing shipping file, or a date that has passed
    returns nothing. The line is not shown outside the Christmas title window,
    and shipping.py also hides it after December 25.
    """
    try:
        if not holiday_gift_on():
            return ""
        import shipping
        return shipping.line_html(retailer) or ""
    except Exception:
        return ""
def lead_offer(rows, week_row=None, prefer=None, gift=False):
    """Checked price and one Buy button before the rest of the page.

    Gift guides use the lowest checked price. prefer is a proven bottle still
    in the price check; a missing bottle leaves the lowest price. Merchant
    order is already applied to these deals by merchants.apply_rows.
    week_row adds the Black Friday week line on a proven bottle's /best/ page.
    """
    forced=None
    if isinstance(prefer, dict) and prefer.get("url") and prefer.get("in_stock") is not False and isinstance(prefer.get("price"), (int, float)) and not isinstance(prefer.get("price"), bool) and price_is_current(prefer.get("checked")):
        forced=prefer
    if not rows and not forced: return ""
    live=[row for row in (rows or []) if row.get("in_stock") is not False and price_is_current(row.get("checked"))]
    fresh_rows=[row for row in live if row_is_fresh(row)]
    pool=fresh_rows or live
    if forced and fresh_rows and not row_is_fresh(forced):
        forced=None
    if forced:
        d=forced
    else:
        if not pool: return ""
        d=min(pool, key=lambda row:(row["price"], -(row.get("pct_off") or 0), row["id"]))
    size=sz(d.get("size") or "")
    size_bit=f" · {e(size)}" if size else ""
    label="Buy at "+e(d["retailer"])+" →"
    ship="<p class='meta'>Free U.S. shipping on orders over $50</p>" if d.get("retailer")=="FragranceShop" else ""
    stamp=f"Lowest confirmed price on this page · Price checked {e(checked_h(d.get('checked')))}" if row_is_fresh(d) else f"Price checked {e(checked_h(d.get('checked')))} · stock not confirmed in the latest check"
    if week_row and week_row.get("id") in _SOLD_DEAL_IDS and bf_week_on():
        stamp=f"Black Friday week price, checked {e(checked_h(week_row.get('checked')))}"
    elif forced and d.get("id") in _SOLD_DEAL_IDS and bf_week_on():
        stamp=f"Black Friday week price, checked {e(checked_h(d.get('checked')))}"
    elif forced:
        stamp=f"Price checked {e(checked_h(d.get('checked')))}" if row_is_fresh(d) else f"Price checked {e(checked_h(d.get('checked')))} · stock not confirmed in the latest check"
    cm=""
    if d.get("id") in _SOLD_DEAL_IDS and cm_hook_on():
        cm=" <span class='meta'>Cyber Monday is November 30</span>"
    thumb=bottle_thumb(d, True)
    low=recorded_low_html(d)
    low_html=f" {low}" if low else ""
    deliver=christmas_delivery_line(d.get("retailer"))
    return (f"<div class='lead-offer'><p class='meta'>{stamp}</p>{thumb}"
            f"<p class='lead-name'><b>{e(fullname(d))}</b>{size_bit}</p>"
            f"<p class='lead-price'><span class='price'>${d['price']:.2f}</span>{cm}{low_html}{mix_price_bits(d)} <span class='meta'>at {e(d['retailer'])}</span>{unit_bits(d, note=True)}</p>"
            f"{ext_a(d['url'], label, cls='btn', style='max-width:340px', placement='cta', product=frag_slug(d) if d.get('brand') and d.get('name') else '')}{ship}{deliver}</div>")
def fs_row(d):
    """FragranceShop price for this bottle. The buy button may already be another store."""
    if not isinstance(d, dict) or d.get("in_stock") is False:
        return None
    if d.get("retailer")=="FragranceShop" and d.get("url"):
        price=d.get("price")
        if isinstance(price,(int,float)) and not isinstance(price,bool) and price>0 and price_is_current(d.get("checked")):
            return {"price":float(price),"url":d["url"],"checked":d.get("checked")}
    for c in d.get("comps") or []:
        if not isinstance(c, dict) or c.get("retailer")!="FragranceShop" or not c.get("url"):
            continue
        price=c.get("price")
        if isinstance(price,bool) or not isinstance(price,(int,float)) or price<=0:
            continue
        checked=c.get("checked") or d.get("checked")
        if not price_is_current(checked):
            continue
        return {"price":float(price),"url":c["url"],"checked":checked}
    return None
def fs_fold_ok(d):
    """A sealed bottle that still has a current FragranceShop price. Sets, testers, and decants stay out."""
    if fs_row(d) is None: return False
    blob=" ".join(str(d.get(k) or "") for k in ("name","type","size","url")).lower()
    if re.search(r"\b(tester|testers|decant|decants)\b", blob): return False
    if "gift set" in blob or "coffret" in blob: return False
    if re.search(r"\b\d+\s*-?\s*(pc|piece|pcs)\b", blob) and "set" in blob: return False
    return True
def _fold_blob(d):
    brand=unicodedata.normalize("NFKD", d.get("brand") or "").encode("ascii","ignore").decode().lower()
    name=(d.get("name") or "").lower()
    size=re.sub(r"\s+","",(d.get("size") or "").lower())
    return brand, name, size
def _fold_match(d, needle):
    """A string needle matches the brand or the name. A dict can require the size and the exact name.

    A dict with sku matches that deals.json sku only. A different size of the same name does not.
    """
    if isinstance(needle, dict) and needle.get("sku"):
        return (d.get("sku") or "") == needle["sku"]
    brand, name, size=_fold_blob(d)
    blob=f"{brand} {name}"
    if isinstance(needle, str):
        return (needle or "").lower() in blob
    if not isinstance(needle, dict): return False
    want_brand=(needle.get("brand") or "").lower()
    if want_brand and want_brand not in brand: return False
    exact=(needle.get("name_is") or "").lower()
    if exact and name!=exact: return False
    want_name=(needle.get("name") or "").lower()
    if want_name and want_name not in name: return False
    want_size=re.sub(r"\s+","",(needle.get("size") or "").lower())
    if want_size and want_size not in size: return False
    return bool(exact or want_name or want_brand)
def _fold_pins(pool, needles):
    """Bottles named in needles, in that order, when they are already in this page's pool."""
    pinned=[]
    for needle in needles or ():
        if needle is None or needle=="": continue
        hit=next((d for d in pool if _fold_match(d, needle) and d not in pinned), None)
        if hit: pinned.append(hit)
    return pinned
def fs_fold_html(rows, pins=(), skip_ids=()):
    """FragranceShop deals with a price and a Buy button, before the rest of the page.

    pins are product names, or name-and-size dicts, already in deals.json. They lead.
    A page with no pins still shows the three steepest FragranceShop discounts.
    Extra pins stay, so a bottle that has sold is not cut off to keep the count at three.
    skip_ids drops a bottle that is already the lead Buy, so the fold does not repeat it.
    """
    skipped=set(skip_ids or ())
    pool=[d for d in rows if fs_fold_ok(d) and d.get("id") not in skipped]
    pool=confirmed_rows(pool)
    pool.sort(key=lambda d:(-(d.get("pct_off") or 0), d["price"], d.get("id") or ""))
    pinned=_fold_pins(pool, pins)
    hero=None
    if rows:
        live=[row for row in rows if row.get("in_stock") is not False]
        hero=min(live or list(rows), key=lambda row:(row["price"], -(row.get("pct_off") or 0), row.get("id") or ""))
    hero_id=hero.get("id") if isinstance(hero, dict) else None
    # The lead Buy already shows the hero. A filler must not repeat it. An explicit pin still stays.
    rest=[d for d in pool if d not in pinned and d.get("id")!=hero_id]
    n=max(3, len(pinned))
    picks=(pinned+rest)[:n]
    if len(picks)<3: return ""
    bits=[]
    for d in picks:
        offer=fs_row(d) or d
        size=sz(d.get("size") or "")
        size_bit=f" · {e(size)}" if size else ""
        thumb=bottle_thumb(d, False)
        bits.append(
            f"{_price_card_open('fold-deal', thumb)}"
            f"<p class='lead-name'><b>{e(fullname(d))}</b>{size_bit}</p>"
            f"<p class='lead-price'><span class='price'>${float(offer['price']):.2f}</span> <span class='meta'>at FragranceShop</span>{unit_bits(dict(d, price=offer['price']))}</p>"
            f"{ext_a(offer['url'], 'Buy at FragranceShop →', cls='btn', placement='cta', product=frag_slug(d))}"
            "</div>")
    hub=""
    if any("most wanted" in f"{d.get('brand') or ''} {d.get('name') or ''}".lower() for d in picks):
        hub=f"<p class='chips'><a href='{PREFIX}/azzaro-the-most-wanted-deals/'>Azzaro The Most Wanted deals</a></p>"
    return ("<div class='fold-deals' id='fs-deals'><p class='meta'>Top FragranceShop deals · Price checked "
            f"{e(upd_h)}</p>"+"".join(bits)+"</div>"+hub)
_SHARPEST_SPECS=(
    {"name":"ultra male","size":"4.2"},
    {"name":"le male le parfum","size":"4.2"},
    {"brand":"azzaro","name":"most wanted parfum","size":"3.4"},
)
def sharpest_deals_html():
    """The three sharpest live deals, pinned under the homepage lead.

    Ultra Male, Le Male Le Parfum, and Azzaro The Most Wanted Parfum, in
    that order, matched from the current price check. A bottle that left
    the check or went out of stock drops out; nothing is invented to
    fill its slot. Prices and stores are the checked rows, as everywhere.
    """
    pool=[d for d in deals if fs_fold_ok(d) and price_is_current(d.get("checked"))]
    picks=[]
    for spec in _SHARPEST_SPECS:
        hit=next((d for d in pool if _fold_match(d, spec) and d not in picks), None)
        if hit: picks.append(hit)
    if len(picks)<2: return ""
    bits=[]
    for d in picks:
        size=sz(d.get("size") or "")
        size_bit=f" · {e(size)}" if size else ""
        bits.append(
            f"<div class='mix-deal'>{bottle_thumb(d, False)}"
            f"<p class='lead-name'><a href='{PREFIX}/fragrance/{frag_slug(d)}/'><b>{e(fullname(d))}</b></a>{size_bit}</p>"
            f"<p class='lead-price'><span class='price'>${float(d['price']):.2f}</span> "
            f"<span class='meta'>at {e(d['retailer'])}</span></p>"
            f"{ext_a(d['url'], 'Buy at '+e(d['retailer'])+' \u2192', cls='btn', placement='cta', product=frag_slug(d))}"
            "</div>")
    print(f"sharpest deals: {len(picks)} pinned on the homepage")
    return ("<div class='mix-deals' id='sharpest-deals'><p class='meta'>Sharpest deals right now"
            f" · Prices checked {e(upd_h)}</p>"+"".join(bits)+"</div><!--sharpest-end-->")
def post_cutoff_note_html():
    """Post-cutoff wording for the homepage, Dec 19 to Dec 25 only.

    Standard shipping at the stores here runs 5 to 10 business days, so
    past Dec 19 a bottle ordered now is not expected by December 25. The
    note pivots the framing to self-buy, gift cards, and after-Christmas
    prices, and points at each store's own published order-by dates.
    Outside that window it renders nothing.
    """
    if not holiday_gift_on(): return ""
    try:
        today=_promo_now().date()
    except Exception:
        return ""
    if not (datetime.date(2026, 12, 19) <= today <= datetime.date(2026, 12, 25)): return ""
    return ("<div class='box' id='post-cutoff-note'><p style='margin:0'><b>Past the Christmas shipping cutoff for standard shipping.</b> "
            "Most stores here ship in 5 to 10 business days, so a bottle ordered now is not expected by December 25. "
            "These prices are live for buying for yourself, for gift-card shoppers, and for after-Christmas deals. "
            f"<a href='{PREFIX}/boxing-day-fragrance-deals/'>Boxing Day fragrance deals</a> and "
            f"<a href='{PREFIX}/after-christmas-fragrance-deals/'>After-Christmas fragrance deals</a> list Boxing Day cologne and perfume prices and gift-card budget picks. "
            f"Each store's own order-by dates are on the <a href='{PREFIX}/christmas-shipping-deadlines-2026/'>Christmas shipping deadlines</a> page.</p></div>")
def commission_fold_html(rows, skip_ids=()):
    """Compact row for bottles HottPerfume or eCosmetics already prices lowest.

    The checked price stays the price. The code pill does not subtract 10%.
    """
    skipped=set(skip_ids or ())
    pool=[d for d in rows or [] if mix_deal(d) and d.get("id") not in skipped]
    pool.sort(key=lambda d:(-(d.get("pct_off") or 0), d["price"], d.get("id") or ""))
    picks=[]
    for store in _MIX_STORES:
        hit=next((d for d in pool if d.get("retailer")==store), None)
        if hit: picks.append(hit)
    for d in pool:
        if len(picks)>=3: break
        if d not in picks: picks.append(d)
    picks=picks[:3]
    if not picks: return ""
    bits=[]
    for d in picks:
        size=sz(d.get("size") or "")
        size_bit=f" · {e(size)}" if size else ""
        bits.append(
            f"<div class='mix-deal'>{mix_pills(d)}{bottle_thumb(d, False)}"
            f"<p class='lead-name'><a href='{PREFIX}/fragrance/{frag_slug(d)}/'><b>{e(fullname(d))}</b></a>{size_bit}</p>"
            f"<p class='lead-price'><span class='price'>${float(d['price']):.2f}</span> "
            f"<span class='meta'>at {e(d['retailer'])}</span></p>"
            f"{ext_a(d['url'], 'Buy at '+e(d['retailer'])+' →', cls='btn', placement='cta', product=frag_slug(d)).replace('<a ', '<a data-mix=\"1\" ', 1)}"
            "</div>")
    stores=", ".join(dict.fromkeys(d["retailer"] for d in picks))
    print(f"commission mix: {len(picks)} above the fold ({stores})")
    return ("<div class='mix-deals' id='mix-deals'><p class='meta'>Lowest checked price at HottPerfume or eCosmetics"
            f" · Price checked {e(upd_h)}</p>"+"".join(bits)+"</div><!--mix-end-->")
def more_grid(inner, limit=12):
    """Long grids stay in the HTML. A short script hides the tail until Show more."""
    n=inner.count('<article class="card">')+inner.count("<article class='card'>")
    if n<=limit: return f"<div class='grid'>{inner}</div>"
    return f"<div class='grid more-grid' data-more='{limit}'>{inner}</div>"
_LUCKY_PIN={"brand":"paco","name":"1 million lucky","size":"3.4"}
_SHOPPER_SPECS=(
    "le male le parfum",
    "le male elixir",
    {"brand":"margiela","name":"jazz club","size":"3.4"},
    _LUCKY_PIN,
)
def _winner_orders():
    """Order counts from data/winners.json, keyed by FragranceShop SKU. A shared export group uses orders_group_count.

    A missing or unreadable file returns no orders. It does not fail the build.
    """
    path=os.path.join(ROOT, "data", "winners.json")
    if not os.path.isfile(path): return {}
    try:
        data=json.load(open(path, encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        print("winners.json could not be read; order counts skipped")
        return {}
    if not isinstance(data, dict): return {}
    ranks={}
    for row in data.get("winners") or []:
        if not isinstance(row, dict): continue
        def _count(value):
            return value if isinstance(value, int) and not isinstance(value, bool) else 0
        orders=_count(row.get("orders"))+_count(row.get("orders_group_count"))
        if orders<=0: continue
        for key in (row.get("sku"), row.get("deal_id"), row.get("slug")):
            if isinstance(key, str) and key:
                ranks[key]=max(ranks.get(key, 0), orders)
    return ranks
def _deal_orders(d):
    """Order count for a checked bottle. Matches the SKU, the deal id, or the page slug."""
    ranks=_winner_orders()
    if not ranks or not isinstance(d, dict): return 0
    keys=[d.get("sku"), d.get("id")]
    if d.get("brand") and d.get("name"):
        keys.append(frag_slug(d))
    best=0
    for key in keys:
        if isinstance(key, str) and key:
            best=max(best, ranks.get(key, 0))
    return best
def proven_bottle(rows, gender=None):
    """Highest winners.json order count still in rows. A dropped SKU returns None.

    The count is the full file, not a short window. Le Male Elixir's November 27–28
    orders are a fold pin beside Le Male Le Parfum. They do not replace this sort.
    FragranceShop only. That is the merchant on every commission row in winners.json.
    """
    pool=[]
    for d in rows or []:
        if not isinstance(d, dict) or d.get("in_stock") is False: continue
        if isinstance(d.get("price"), bool) or not isinstance(d.get("price"), (int, float)): continue
        if not d.get("url") or d.get("retailer")!="FragranceShop": continue
        if gender and d.get("gender")!=gender: continue
        if not price_is_current(d.get("checked")): continue
        if _deal_orders(d)<=0: continue
        pool.append(d)
    if not pool: return None
    fresh_pool=[d for d in pool if row_is_fresh(d)]
    pool=fresh_pool or pool
    pool.sort(key=lambda d:(-_deal_orders(d), d["price"], d.get("id") or ""))
    return pool[0]
def shopper_picks():
    """Le Male Le Parfum, Le Male Elixir, Jazz Club, and 1 Million Lucky, when they are still FragranceShop deals.

    The row follows data/winners.json order count, highest first. A bottle with no mapped SKU stays at the end.
    """
    found=[]
    for spec in _SHOPPER_SPECS:
        hit=next((d for d in deals if fs_fold_ok(d) and _fold_match(d, spec) and d not in found), None)
        if hit: found.append(hit)
    found.sort(key=lambda d:(-_deal_orders(d), d.get("price") or 0, d.get("id") or ""))
    return found
def _pick_label(d):
    full=fullname(d)
    for prefix in ("Jean Paul Gaultier ", "Maison Margiela ", "Paco Rabanne "):
        if full.startswith(prefix): return full[len(prefix):]
    return full
def proven_picks_html():
    """Short row: the three bottles shoppers bought, at the prices in deals.json, plus the Black Friday list."""
    rows=shopper_picks()
    if not rows: return ""
    bits=[f"<a href='{PREFIX}/fragrance/{frag_slug(d)}/'>{e(_pick_label(d))} ${d['price']:.2f}</a>" for d in rows]
    bf=f"<a href='{PREFIX}/black-friday-fragrance-deals/'>Black Friday fragrance deals</a>"
    return "<p class='proven-picks'><b>Proven picks</b> "+" ".join(bits)+" "+bf+"</p>"
def reader_favorites_html(genders=None):
    """Rank by winners.json order count. No order amounts and no times.

    A SKU that left the price check is skipped. An empty list omits the module.
    """
    pool=[]
    seen=set()
    allowed=set(genders) if genders else None
    for d in deals:
        if not isinstance(d, dict) or d.get("in_stock") is False: continue
        if not d.get("url"): continue
        if isinstance(d.get("price"), bool) or not isinstance(d.get("price"), (int, float)): continue
        if allowed and d.get("gender") not in allowed: continue
        if _deal_orders(d)<=0 or d.get("id") in seen: continue
        seen.add(d.get("id"))
        pool.append(d)
    if not pool: return ""
    pool.sort(key=lambda d:(-_deal_orders(d), d["price"], d.get("id") or ""))
    bits=[]
    for d in pool:
        size=sz(d.get("size") or "")
        size_bit=f" · {e(size)}" if size else ""
        bits.append(f"<li><a href='{PREFIX}/fragrance/{frag_slug(d)}/'>{e(fullname(d))}</a>{size_bit} · ${d['price']:.2f}</li>")
    hub=""
    if any("most wanted" in f"{d.get('brand') or ''} {d.get('name') or ''}".lower() for d in pool):
        hub=f"<p><a href='{PREFIX}/azzaro-the-most-wanted-deals/'>Compare Azzaro The Most Wanted</a></p>"
    return ("<section class='box' id='reader-favorites'><h2 style='margin-top:0'>Reader favorites</h2>"
            "<p class='meta'>Based on orders through ScentDealsDaily since Oct 2026.</p>"
            "<ol>"+"".join(bits)+"</ol>"+hub+"</section>")
_SELL_STORES=("FragranceShop","Perfumania","FragranceNet","eCosmetics","HottPerfume")
_SELL_FOCUS=("FS1191490","FS191152","FS190162")
_SELL_SKIP=("bright crystal","heavenscent","heaven scent")
_HISTORY_ROWS=None
def _history_rows():
    """Checked prices already stored in data/price-history.json. This does not fetch a store."""
    global _HISTORY_ROWS
    if _HISTORY_ROWS is None:
        import price_history
        _HISTORY_ROWS=price_history.load()
    return _HISTORY_ROWS
def _history_day(iso):
    day=datetime.date.fromisoformat(iso)
    return f"{day:%b} {day.day}, {day.year}"
RM20={"lows":set(),"drops":[]}
def _deal_history_keys(d):
    keys=[]
    if not isinstance(d, dict): return keys
    for key in (d.get("sku"), d.get("id")):
        if isinstance(key, str) and key.strip() and key.strip() not in keys:
            keys.append(key.strip())
    return keys
def _offer_price_today(d, merchant):
    """Current checked price at one approved store. A missing row is (None, None)."""
    if not isinstance(d, dict) or merchant not in ("FragranceShop","Perfumania","FragranceNet","eCosmetics"):
        return None, None
    price=None
    checked=None
    if d.get("retailer")==merchant:
        price, checked=d.get("price"), d.get("checked")
    else:
        comps=d.get("comps")
        if isinstance(comps, dict): comps=[comps]
        if not isinstance(comps, list): comps=[]
        for c in comps:
            if isinstance(c, dict) and c.get("retailer")==merchant:
                price, checked=c.get("price"), c.get("checked") or d.get("checked")
                break
        if price is None:
            also=d.get("also") if isinstance(d.get("also"), dict) else {}
            if also.get("retailer")==merchant:
                price, checked=also.get("price"), also.get("checked") or d.get("checked")
    if isinstance(price, bool) or not isinstance(price, (int, float)) or price<=0:
        return None, None
    return round(float(price), 2), checked
def _history_points(sku, merchant):
    try:
        import price_history
        return price_history.points_for(_history_rows(), sku, merchant)
    except Exception:
        return []
def recorded_low_html(d):
    """Factual recorded-low line for the buy-button store. Absent when the series does not qualify."""
    try:
        import price_history
        merchant=d.get("retailer") if isinstance(d, dict) else ""
        price, _checked=_offer_price_today(d, merchant)
        if price is None: return ""
        for sku in _deal_history_keys(d):
            info=price_history.recorded_low(_history_points(sku, merchant), price)
            if not info: continue
            if d.get("id"): RM20["lows"].add(d.get("id"))
            label=price_history.since_label(info["since"])
            return f"<span class='badge recorded'>Lowest price we've recorded at {e(merchant)} since {e(label)}</span>"
    except Exception as exc:
        print(f"recorded low skipped: {exc}")
    return ""
def todays_drops():
    """In-stock bottles under 48 hours whose price fell versus their own median. At most 6."""
    try:
        import price_history
    except Exception:
        return []
    found=[]
    seen=set()
    for d in deals:
        if not isinstance(d, dict) or d.get("in_stock") is False or not d.get("url"): continue
        if not d.get("brand") or not d.get("name") or not price_is_current(d.get("checked")): continue
        age=row_age_hours(d.get("checked"))
        if age is None or age>=48: continue
        best=None
        for merchant in ("FragranceShop","Perfumania","FragranceNet","eCosmetics"):
            price, checked=_offer_price_today(d, merchant)
            if price is None: continue
            store_age=row_age_hours(checked or d.get("checked"))
            if store_age is None or store_age>=48: continue
            for sku in _deal_history_keys(d):
                drop=price_history.today_drop(_history_points(sku, merchant), price, (checked or d.get("checked") or "")[:10])
                if not drop: continue
                if best is None or (drop["drop_pct"], drop["drop_amt"])>(best["drop"]["drop_pct"], best["drop"]["drop_amt"]):
                    best={"deal":d,"merchant":merchant,"price":price,"drop":drop}
                break
        if not best or best["deal"].get("id") in seen: continue
        seen.add(best["deal"].get("id"))
        found.append(best)
    found.sort(key=lambda r:(-r["drop"]["drop_pct"], -r["drop"]["drop_amt"], r["deal"].get("id") or ""))
    return found[:6]
def todays_drops_html():
    try:
        rows=todays_drops()
    except Exception as exc:
        print(f"today's drops skipped: {exc}")
        return ""
    RM20["drops"]=rows
    if not rows: return ""
    bits=[]
    for r in rows:
        d=r["deal"]
        med=r["drop"]["median"]
        size=sz(d.get("size") or "")
        size_bit=f" · {e(size)}" if size else ""
        bits.append(
            f"<li><a href='{PREFIX}/fragrance/{frag_slug(d)}/'>{e(fullname(d))}</a>{size_bit}"
            f" · ${r['price']:.2f} at {e(r['merchant'])}"
            f" · ${r['drop']['drop_amt']:.2f} under its ${med:.2f} median"
            f" over {r['drop']['days']} recorded days</li>")
    return ("<section class='drops' id='todays-drops'><h2>Today's drops</h2>"
            "<p class='meta'>Compared with that bottle's own median at the same store. A drop over 60%, or a history that looks like two sizes, is left off.</p><ul>"
            +"".join(bits)+"</ul></section>")
def price_history_block(d):
    """Recorded low, high, and days per store, under the Buy button. A missing series is omitted."""
    try:
        import price_history
    except Exception:
        return ""
    if not isinstance(d, dict): return ""
    order=[]
    if d.get("retailer"): order.append(d.get("retailer"))
    order += ["FragranceShop","Perfumania","FragranceNet","eCosmetics"]
    seen=set()
    parts=[]
    first_dates=[]
    for merchant in order:
        if merchant in seen or merchant not in getattr(price_history, "MERCHANTS", ()): continue
        seen.add(merchant)
        pts=[]
        for sku in _deal_history_keys(d):
            pts=_history_points(sku, merchant)
            if pts: break
        st=price_history.series_stats(pts) if pts else None
        if not st: continue
        first_dates.append(st["first"])
        price, checked=_offer_price_today(d, merchant)
        low_html=""
        drop_html=""
        if price is not None:
            info=price_history.recorded_low(pts, price)
            if info:
                if d.get("id"): RM20["lows"].add(d.get("id"))
                low_html=f"<p class='meta'>Lowest price we've recorded at {e(merchant)} since {e(price_history.since_label(info['since'], st['last']))}.</p>"
            drop=price_history.today_drop(pts, price, (checked or d.get("checked") or "")[:10])
            fresh=row_age_hours(checked or d.get("checked"))
            if drop and d.get("in_stock") is not False and fresh is not None and fresh<48:
                drop_html=(f"<p class='meta'>${price:.2f} is ${drop['drop_amt']:.2f} under the ${drop['median']:.2f} median"
                           f" of the previous {drop['days']} recorded days at {e(merchant)}.</p>")
        spark=price_history.sparkline_svg(pts)
        parts.append(
            f"<div class='history-store'><p><b>{e(merchant)}</b> · recorded low ${st['low']:.2f}"
            f" · recorded high ${st['high']:.2f} · {st['days']} days</p>{spark}{low_html}{drop_html}</div>")
    if not parts: return ""
    since=""
    try:
        first=datetime.date.fromisoformat(min(first_dates))
        since=f"<p class='meta'>Price tracking since {e(f'{first:%b} {first.day}, {first.year}')}.</p>"
    except ValueError:
        since=""
    return "<section class='price-history'>"+since+"".join(parts)+"</section>"
def _sell_blob(d):
    return " ".join(str(d.get(k) or "") for k in ("brand","name","type","size","retailer","url")).lower()
def _sellable(d):
    if not isinstance(d, dict) or d.get("in_stock") is False or not d.get("url"): return False
    if not price_is_current(d.get("checked")): return False
    if isinstance(d.get("price"), bool) or not isinstance(d.get("price"), (int, float)) or d["price"]<=0: return False
    if d.get("retailer") not in _SELL_STORES: return False
    blob=_sell_blob(d)
    if any(bad in blob for bad in _SELL_SKIP): return False
    if any(bad in blob for bad in ("amazon","ebay","walmart","nordstrom","sephora")): return False
    if re.search(r"\b(tester|testers|decant|decants)\b", blob): return False
    return True
def _best_offer(d):
    """Lowest current price at an approved store. An equal eCosmetics price does not win."""
    rows=[]
    for c in offer_rows(d):
        store=c.get("retailer") or ""
        if store not in _SELL_STORES: continue
        if any(bad in store.lower() for bad in ("amazon","ebay","walmart","nordstrom","sephora")): continue
        try:
            price=round(float(c["price"]), 2)
        except (TypeError, ValueError):
            continue
        if price<=0 or not c.get("url"): continue
        rows.append({"retailer":store,"price":price,"url":c["url"]})
    if not rows and _sellable(d):
        rows.append({"retailer":d["retailer"],"price":round(float(d["price"]), 2),"url":d["url"]})
    if not rows: return None
    # HottPerfume wins a tie. eCosmetics does not.
    rows.sort(key=lambda c:(c["price"], c["retailer"]!="HottPerfume", c["retailer"]=="eCosmetics", c["retailer"]))
    return rows[0]
def _earlier_same_store(sku, store, current):
    """Most recent checked price at this store that is not today's price. None when the price has not moved."""
    if not isinstance(sku, str) or not sku or "|" in sku or store not in _SELL_STORES: return None
    try:
        current=round(float(current), 2)
    except (TypeError, ValueError):
        return None
    prior=[r for r in _history_rows() if r.get("sku")==sku and r.get("merchant")==store and round(float(r["price"]), 2)!=current]
    if not prior: return None
    prior.sort(key=lambda r:r["date"])
    return prior[-1]
def _other_live(d, offer):
    """Lowest current price at a different allowed store. A compare-at or list price is not used."""
    rows=[]
    for c in offer_rows(d):
        store=c.get("retailer") or ""
        if store not in _SELL_STORES or store==offer["retailer"]: continue
        try:
            price=round(float(c["price"]), 2)
        except (TypeError, ValueError):
            continue
        if price<=0: continue
        rows.append({"retailer":store,"price":price})
    if not rows: return None
    rows.sort(key=lambda c:(c["price"], c["retailer"]!="HottPerfume", c["retailer"]=="eCosmetics", c["retailer"]))
    return rows[0]
def _compare_clause(d, offer):
    """One calm comparison: an earlier price at this store, or a live price at another named store."""
    earlier=_earlier_same_store(d.get("sku"), offer["retailer"], offer["price"])
    if earlier:
        return f"{offer['retailer']} checked it at ${earlier['price']:.2f} on {_history_day(earlier['date'])}"
    other=_other_live(d, offer)
    if other:
        return f"{other['retailer']}'s checked price for this size is ${other['price']:.2f}"
    return ""
def _winner_records():
    path=os.path.join(ROOT, "data", "winners.json")
    try:
        data=json.load(open(path, encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    rows=[]
    for row in (data.get("winners") or []) if isinstance(data, dict) else []:
        if not isinstance(row, dict): continue
        sku=row.get("sku") if isinstance(row.get("sku"), str) else ""
        if not sku or "|" in sku or not row.get("slug"): continue
        orders=row.get("orders")
        if not isinstance(orders, int) or isinstance(orders, bool):
            orders=row.get("orders_group_count")
        if not isinstance(orders, int) or isinstance(orders, bool) or orders<=0: continue
        rows.append((orders, sku, row.get("deal_id")))
    return rows
def selling_now_rows():
    """Mapped winners still in the price check. The three recent sellers stay in when they are priced."""
    by_sku={}
    by_id={}
    for d in deals:
        if isinstance(d.get("sku"), str) and d["sku"]:
            by_sku.setdefault(d["sku"], d)
        if d.get("id"):
            by_id.setdefault(d["id"], d)
    ranked=[]
    seen=set()
    for orders, sku, deal_id in _winner_records():
        d=by_sku.get(sku) or by_id.get(deal_id)
        if not _sellable(d) or d.get("id") in seen: continue
        offer=_best_offer(d)
        if not offer: continue
        seen.add(d.get("id"))
        ranked.append({"orders":orders,"sku":sku,"deal":d,"offer":offer})
    ranked.sort(key=lambda row:(-row["orders"], row["offer"]["price"], row["deal"].get("id") or ""))
    picked=[]
    seen=set()
    def add(row):
        if row["deal"].get("id") in seen: return
        seen.add(row["deal"].get("id"))
        picked.append(row)
    for sku in _SELL_FOCUS:
        hit=next((row for row in ranked if row["sku"]==sku), None)
        if hit: add(hit)
    if len(picked)<3:
        for row in ranked:
            if len(picked)>=4: break
            add(row)
    picked.sort(key=lambda row:(-row["orders"], row["offer"]["price"], row["deal"].get("id") or ""))
    return picked[:4]
def _selling_lines(rows):
    bits=[]
    for row in rows:
        d=row["deal"]
        offer=row["offer"]
        size=sz(d.get("size") or "")
        size_bit=f" · {e(size)}" if size else ""
        bits.append(f"<li><a href='{PREFIX}/fragrance/{frag_slug(d)}/'>{e(fullname(d))}</a>{size_bit} · ${offer['price']:.2f} at {e(offer['retailer'])}</li>")
    return "".join(bits)
def _best_price_buy(rows):
    """Buy button for the lowest checked price in the list."""
    if not rows: return ""
    row=min(rows, key=lambda item:(item["offer"]["price"], -item["orders"], item["deal"].get("id") or ""))
    d=row["deal"]
    offer=row["offer"]
    label="Buy at "+e(offer["retailer"])
    return ext_a(offer["url"], label, cls="btn", style="max-width:340px", placement="cta", product=frag_slug(d))
def holiday_ship_note():
    """FragranceNet's own shipping page. Empty once those published dates have passed."""
    try:
        if not holiday_gift_on():
            return ""
        import shipping
        return shipping.line_html("FragranceNet") or ""
    except Exception:
        return ""
def selling_now_html():
    """Homepage module. Prices and store names come from the current price check."""
    rows=selling_now_rows()
    if not rows: return ""
    return ("<section class='selling-now' id='selling-now'><p class='selling-label'><b>Selling now</b></p>"
            "<ul>"+_selling_lines(rows)+"</ul>"
            +_best_price_buy(rows)
            +holiday_ship_note()
            +"</section>")
def people_buying_html():
    """Short internal-link list plus the lowest checked Buy button."""
    rows=selling_now_rows()
    if not rows: return ""
    return ("<section class='selling-now' id='people-buying'><p class='selling-label'><b>People are buying</b></p>"
            "<ul>"+_selling_lines(rows)+"</ul>"
            +_best_price_buy(rows)
            +holiday_ship_note()
            +"</section>")
_PEOPLE_BUYING_RELS=(
    "men/index.html",
    "best-sellers/index.html",
    "gifts/index.html",
    "gifts/for-him/index.html",
    "gifts/christmas-fragrance-gifts-for-him/index.html",
    "gifts/christmas-cologne-gifts-for-him/index.html",
    "gifts/christmas-cologne-gifts-under-100/index.html",
    "gifts/christmas-cologne-gifts-for-him-under-100/index.html",
    "gifts/best-fragrance-gifts-under-100/index.html",
    "gifts/best-selling-cologne-gifts-under-100-december-2026/index.html",
    "gifts/famous-fragrance-gifts-under-100/index.html",
    "gifts/le-male-christmas-gifts/index.html",
    "azzaro-the-most-wanted-deals/index.html",
    "jean-paul-gaultier-le-male-deals/index.html",
    "brands/giorgio-armani/index.html",
    "gifts/cologne-gifts-for-him-under-100/index.html",
    "gifts/christmas-cologne-gifts-for-dad-under-100/index.html",
    "best/most-wanted-3-4-deal/index.html",
    "brands/azzaro/index.html",
    "brands/jean-paul-gaultier/index.html",
)
def apply_people_buying():
    """Put the block under the lead Buy on the pages most likely to be opened."""
    block=people_buying_html()
    if not block:
        print("people are buying: no priced winners, block skipped")
        return
    chosen=[]
    for rel in _PEOPLE_BUYING_RELS:
        if os.path.isfile(f"{OUT}/{rel}"):
            chosen.append(rel)
        if len(chosen)>=15:
            break
    if len(chosen)<15:
        raise SystemExit(f"people are buying: only {len(chosen)} target pages were built")
    for rel in chosen:
        text=open(f"{OUT}/{rel}", encoding="utf-8").read()
        if "id='people-buying'" in text: continue
        main=text.split("<main>",1)
        if len(main)!=2:
            raise SystemExit(f"{rel}: no main for People are buying")
        body=main[1]
        match=re.search(r"<div class='lead-offer'>.*?</div>", body, re.S)
        if not match:
            match=re.search(r"<p class='sub'>.*?</p>", body, re.S)
        if not match:
            match=re.search(r"</h1>", body)
        if not match:
            raise SystemExit(f"{rel}: no place for People are buying")
        end=match.end()
        marker=body.find("<!--mix-end-->", end)
        if 0<=marker<=end+12000:
            end=marker+len("<!--mix-end-->")
        body=body[:end]+block+body[end:]
        open(f"{OUT}/{rel}", "w", encoding="utf-8").write(main[0]+"<main>"+body)
    print("people are buying: "+", ".join("/"+rel[:-len("index.html")] for rel in chosen))
def _quiet_copy(d, offer):
    """Card copy without the retailer's compare-at or list price."""
    shown=dict(d)
    shown["price"]=offer["price"]
    shown["retailer"]=offer["retailer"]
    shown["url"]=offer["url"]
    shown.pop("was", None)
    shown.pop("pct_off", None)
    shown.pop("was_label", None)
    return shown
def write_winner_gift_pages():
    """One gift page per recent seller, only while that bottle is still in the price check."""
    specs=(
        ("azzaro-most-wanted-christmas-gift","Azzaro Most Wanted Christmas gift","an","fs-azzaro-most-wanted-parfum-3-4",
         (("/azzaro-the-most-wanted-deals/","Azzaro The Most Wanted deals"),("/men/","Men's cologne deals"),("/gifts/christmas-cologne-gifts-under-100/","Christmas cologne gifts under $100"))),
        ("le-male-elixir-gift-for-him","Le Male Elixir gift for him","a","fs-jpg-le-male-elixir-parfum-4-2",
         (("/jean-paul-gaultier-le-male-deals/","Jean Paul Gaultier Le Male deals"),("/gifts/le-male-christmas-gifts/","Le Male cologne gifts"),("/men/","Men's cologne deals"))),
        ("acqua-di-gio-profondo-gift","Acqua di Gio Profondo gift","an","fs-armani-acqua-di-gio-profondo-edp-6-7",
         (("/brands/giorgio-armani/","Giorgio Armani deals"),("/men/","Men's cologne deals"),("/gifts/christmas-cologne-gifts-for-him/","Christmas cologne gifts for him"))),
    )
    when=f"{upd:%b %-d, %Y}"
    for slug_s, h1, article, deal_id, links_spec in specs:
        d=BYID.get(deal_id)
        if not _sellable(d):
            print(f"gift /gifts/{slug_s}/: {deal_id} is not in this price check, so the page was not generated")
            continue
        if any(g["slug"]==slug_s for g in GIFT_GUIDES) or any(s==slug_s for s,_ in GIFT_SUBPAGES) or any(a.get("slug")==slug_s for a in GIFT_ALIASES):
            print(f"gift /gifts/{slug_s}/: already present")
            continue
        offer=_best_offer(d)
        if not offer:
            print(f"gift /gifts/{slug_s}/: no allowed store price")
            continue
        shown=_quiet_copy(d, offer)
        size=sz(d.get("size") or "")
        price=f"${offer['price']:.2f}"
        clause=_compare_clause(d, offer)
        if clause:
            first=f"{fullname(d)}, {size}, is {price} at {offer['retailer']}, and {clause}."
        else:
            first=f"{fullname(d)}, {size}, is {price} at {offer['retailer']}."
        intro=first+" This page is that bottle, for a Christmas gift."
        if "$" not in first or offer["retailer"] not in first:
            raise SystemExit(f"{slug_s}: intro is missing the checked price or the store")
        if re.search(r"\b(MSRP|list price|compare-at)\b", intro, re.I):
            raise SystemExit(f"{slug_s}: intro compares to a list price")
        desc_cands=[
            f"Buy {article} {h1} from {price} at {offer['retailer']}. {clause[0].upper()+clause[1:]}. Price checked {when}." if clause else "",
            f"Buy {article} {h1} from {price} at {offer['retailer']}. {fullname(d)}, {size}. Price checked {when}.",
            f"Buy {article} {h1} from {price}. Price checked {when}.",
        ]
        desc=next((c for c in desc_cands if c and 70<=len(c)<=160 and c.startswith("Buy ") and price in c and offer["retailer"] in c), None)
        if not desc:
            raise SystemExit(f"{slug_s}: meta does not fit ({[len(c) for c in desc_cands if c]})")
        faqs=[
            (f"What does {h1} cost?",
             f"The checked price is {price} for {fullname(d)} ({size}) at {offer['retailer']}. Checked {upd_h}."),
            ("Where does the comparison come from?",
             (clause[0].upper()+clause[1:]+".") if clause else "This page states the checked price and the store. It does not add a second price."),
            ("Do you list testers, decants, or Amazon?",
             "No. This is a sealed bottle at FragranceShop, Perfumania, FragranceNet, eCosmetics, or HottPerfume."),
        ]
        chips=[]
        frag=f"/fragrance/{frag_slug(d)}/"
        chips.append(f"<a href='{PREFIX}{frag}'>{e(fullname(d))} price</a>")
        for href, label in links_spec:
            rel=href.strip("/")+"/index.html"
            if href.startswith(("/azzaro-the-most-wanted-deals/","/jean-paul-gaultier-le-male-deals/","/men/","/brands/")) or os.path.isfile(f"{OUT}/{rel}"):
                chips.append(f"<a href='{PREFIX}{href}'>{e(label)}</a>")
        extra_html=("<p class='chips'>"+"".join(chips)+"</p>") if chips else ""
        render_seo_gift(slug_s, h1, intro, [shown], faqs,
            "", "", h1.lower(), extra=holiday_ship_note(), extra_html=extra_html,
            desc_override=desc, prefer=shown)
        text=open(f"{OUT}/gifts/{slug_s}/index.html", encoding="utf-8").read()
        if "was" in text.split("<main>",1)[-1].split("Affiliate disclosure",1)[0] and "class=\"was\"" in text:
            raise SystemExit(f"{slug_s}: the card still shows a compare-at price")
        print(f"gift /gifts/{slug_s}/: {price} at {offer['retailer']}")
def proven_deal_links_html():
    """The five bottles that sold, with the deals.json price, linked to the deal page and the /best/ page.

    Internal links only. The fragrance page is the one whose Buy button has sold. The /best/ page
    is the short list that leads with that same bottle.
    """
    by_id={d.get("id"): d for d in deals}
    bits=[]
    for deal_id in _SOLD_DEAL_IDS:
        d=by_id.get(deal_id)
        if not d or d.get("in_stock") is False or not price_is_current(d.get("checked")): continue
        if not isinstance(d.get("price"), (int, float)) or isinstance(d.get("price"), bool): continue
        label=_pick_label(d)
        bits.append(f"<a href='{PREFIX}/fragrance/{frag_slug(d)}/'>{e(label)} ${d['price']:.2f}</a>")
        best=_SOLD_BEST.get(deal_id)
        if best and any(r["slug"]==best for r in ROUNDUPS):
            bits.append(f"<a href='{PREFIX}/best/{best}/'>{e(label)} deal</a>")
    if len(bits)<5: return ""
    return "<p class='proven-picks' id='sold-deal-pages'><b>Deal pages</b> "+" ".join(bits)+"</p>"
def shopper_lead():
    """One Buy button for the proven bottle with the most orders. A missing bottle leaves the row empty."""
    rows=shopper_picks()
    if not rows: return ""
    d=max(confirmed_rows(rows), key=lambda row:(_deal_orders(row), -(row.get("price") or 0), row.get("id") or ""))
    size=sz(d.get("size") or "")
    size_bit=f" · {e(size)}" if size else ""
    label="Buy at "+e(d["retailer"])+" →"
    ship="<p class='meta'>Free U.S. shipping on orders over $50</p>" if d.get("retailer")=="FragranceShop" else ""
    if d.get("id") in _SOLD_DEAL_IDS and bf_week_on():
        stamp=f"Black Friday week price, checked {e(checked_h(d.get('checked')))}"
    else:
        stamp=f"Proven pick · Price checked {e(checked_h(d.get('checked')))}" if row_is_fresh(d) else f"Proven pick · Price checked {e(checked_h(d.get('checked')))} · stock not confirmed in the latest check"
    cm=" <span class='meta'>Cyber Monday is November 30</span>" if d.get("id") in _SOLD_DEAL_IDS and cm_hook_on() else ""
    thumb=bottle_thumb(d, True)
    deliver=christmas_delivery_line(d.get("retailer"))
    return (f"<div class='lead-offer'><p class='meta'>{stamp}</p>{thumb}"
            f"<p class='lead-name'><b>{e(fullname(d))}</b>{size_bit}</p>"
            f"<p class='lead-price'><span class='price'>${d['price']:.2f}</span>{cm}{mix_price_bits(d)} <span class='meta'>at {e(d['retailer'])}</span>{unit_bits(d, note=True)}</p>"
            f"{ext_a(d['url'], label, cls='btn', style='max-width:340px', placement='cta', product=frag_slug(d))}{ship}{deliver}</div>")
_PROVEN_GRID=(
    "le male le parfum",
    {"brand":"lanc","name_is":"la vie est belle perfume","size":"3.4"},
    {"brand":"carolina","name_is":"good girl perfume","size":"2.7"},
    "afternoon delight",
    "bubble bath",
    {"brand":"margiela","name_is":"replica jazz club","size":"3.4"},
    {"sku":"FS42082"},
    {"sku":"FS1191490"},
)
PM_HOME="https://www.perfumania.com/"
_DUPE_HOUSES=("afnan","lattafa","armaf","rasasi","al haramain","barakkat","club de nuit")
def _promo_rows():
    path=os.path.join(ROOT,"data","promos.json")
    if not os.path.isfile(path): return []
    data=json.load(open(path, encoding="utf-8"))
    rows=[]
    for row in data.get("offers") or []:
        if isinstance(row, dict) and str(row.get("text") or "").strip() and row.get("start") and row.get("end"):
            rows.append(row)
    return rows
def _promo_when(row):
    start=datetime.datetime.fromisoformat(row["start"])
    end=datetime.datetime.fromisoformat(row["end"])
    if start.tzinfo is None: start=start.replace(tzinfo=ET)
    if end.tzinfo is None: end=end.replace(tzinfo=ET)
    return start, end
def _promo_now():
    return datetime.datetime.now(ET)
def bf_week_on(now=None):
    """Black Friday week label and titles: Nov 21 through Dec 1, 2026, Eastern Time.

    Dec 1 is included through 11:59:59 PM. The next day's rebuild drops the label
    and the Black Friday title lines. Prices stay the checked deals.json prices.
    """
    now=now or _promo_now()
    start=datetime.datetime(2026, 11, 21, 0, 0, 0, tzinfo=ET)
    end=datetime.datetime(2026, 12, 1, 23, 59, 59, tzinfo=ET)
    return start<=now<=end
def cm_hook_on(now=None):
    """Cyber Monday hook: Nov 27 through Dec 1, 2026, Eastern Time.

    Nov 27 is Black Friday. Cyber Monday is November 30. Dec 1 is included
    through 11:59:59 PM, the same end as Black Friday week. Nov 26 does not
    use the hook. The Dec 2 rebuild drops it. Prices stay the checked prices.
    """
    now=now or _promo_now()
    start=datetime.datetime(2026, 11, 27, 0, 0, 0, tzinfo=ET)
    end=datetime.datetime(2026, 12, 1, 23, 59, 59, tzinfo=ET)
    return start<=now<=end
def cm_title_on(now=None):
    """Cyber Monday titles and banners: Nov 29 through Dec 1, 2026, Eastern Time.

    The window opens Sunday, November 29, at 12:00 AM ET and runs through
    December 1, 11:59:59 PM ET. Nov 28 does not use the title. The Dec 2
    rebuild drops it. The daily refresh reads the clock, so the wording
    survives that rebuild. Cyber Monday itself is still November 30.
    """
    now=now or _promo_now()
    start=datetime.datetime(2026, 11, 29, 0, 0, 0, tzinfo=ET)
    end=datetime.datetime(2026, 12, 1, 23, 59, 59, tzinfo=ET)
    return start<=now<=end
def holiday_gift_on(now=None):
    """Christmas and December gift wording: Dec 2, 2026 through Jan 6, 2027, Eastern Time.

    The Cyber Monday title window ends Dec 1. This window starts the next morning
    so the daily refresh does not put Black Friday or Cyber Monday back into the
    homepage, the gender hubs, best sellers, or the Le Male titles. Jan 6 is the
    last day. After that those titles stay evergreen and do not say Black Friday.
    Prices stay the checked deals.json prices.
    """
    now=now or _promo_now()
    start=datetime.datetime(2026, 12, 2, 0, 0, 0, tzinfo=ET)
    end=datetime.datetime(2027, 1, 6, 23, 59, 59, tzinfo=ET)
    return start<=now<=end
def post_christmas_on(now=None):
    """Post-Christmas hub wording: Dec 25, 2026 through Jan 1, 2027, Eastern Time.

    The window opens Christmas Day at 12:00 AM ET and runs through January 1,
    11:59:59 PM ET. Inside it the homepage, /men/, /women/, and /best-sellers/
    drop the Christmas titles and H1s. Men and women also swap the meta
    description. Dec 24 stays on the Christmas wording. Jan 2 through Jan 6
    returns to the holiday_gift_on() Christmas window. Prices stay the checked
    deals.json prices.
    """
    now=now or _promo_now()
    start=datetime.datetime(2026, 12, 25, 0, 0, 0, tzinfo=ET)
    end=datetime.datetime(2027, 1, 1, 23, 59, 59, tzinfo=ET)
    return start<=now<=end
def le_male_christmas_titles_on(now=None):
    """Christmas wording on the evergreen Le Male titles only.

    PREP Dec 18, 2026 (DealsDaily bot direction, for the Dec 21 build): the
    Le Male product pages and the Le Male deals page are evergreen, so their
    Christmas titles end after the Dec 19-20 shipping cutoffs instead of
    running to the Jan 6 gift window. From Dec 21, 2026 those pages fall
    back to their evergreen deal titles. Dedicated /gifts/ pages, the
    homepage, and the rest of the site keep the holiday_gift_on() window.
    URLs and canonicals do not change. Prices stay the checked prices.
    """
    now=now or _promo_now()
    return holiday_gift_on(now) and now<datetime.datetime(2026, 12, 21, 0, 0, 0, tzinfo=ET)
ARCHIVE_TARGETS={
    "black-friday-fragrance-deals/index.html": "/",
    "cyber-monday-fragrance-deals/index.html": "/",
    "black-friday-cologne-deals/index.html": "/men/",
    "black-friday-perfume-deals/index.html": "/women/",
    "cyber-monday-cologne-deals/index.html": "/men/",
    "cyber-monday-perfume-deals/index.html": "/women/",
    "black-friday-fragrance-deals-under-30/index.html": "/",
    "black-friday/index.html": "/",
}
def archive_canonical(rel):
    """After the sale, Black Friday and Cyber Monday URLs point at the evergreen hub."""
    if not holiday_gift_on():
        return None
    target=ARCHIVE_TARGETS.get(rel)
    if not target:
        return None
    return f"{BASE}{PREFIX}{target}"
def archive_note(kind="bf"):
    """Dated label for a sale URL. The checked prices stay on the page."""
    if not holiday_gift_on():
        return ""
    if kind=="cm":
        text="Past event. Cyber Monday 2026 ended November 30. The prices below are the ones we checked, not a Cyber Monday sale."
    else:
        text="Past event. Black Friday 2026 ended November 27. Cyber Monday 2026 ended November 30. The prices below are the ones we checked, not a Black Friday sale."
    return (f"<div class='box'><p><b>{e(text)}</b> Current Christmas and December gift deals are on the "
            f"<a href='{PREFIX}/'>homepage</a>.</p></div>")
def promo_groups(now=None):
    """Active offers are inside start/end. Later offers have not started. Ended offers are omitted."""
    now=now or _promo_now()
    active, later=[], []
    for row in _promo_rows():
        start, end=_promo_when(row)
        if start<=now<=end: active.append(row)
        elif now<start: later.append(row)
    active.sort(key=lambda r: r["start"])
    later.sort(key=lambda r: r["start"])
    return active, later
def _promo_dates(row):
    start, end=_promo_when(row)
    if start.year==end.year and start.month==end.month:
        return f"{start:%b} {start.day}–{end.day}"
    return f"{start:%b} {start.day}–{end:%b} {end.day}"
_PROMO_JS=("<script>(function(){var n=Date.now();document.querySelectorAll('[data-promo-start]').forEach(function(el){"
            "var s=Date.parse(el.getAttribute('data-promo-start')),e=Date.parse(el.getAttribute('data-promo-end'));"
            "if(!(s<=n&&n<=e))el.remove();});})();</script>")
def promo_code_banner():
    """Active Perfumania codes only. Each link is the existing CJ deep link. JS removes a code outside its window."""
    rows=promo_groups()[0]
    if not rows: return ""
    bits=[]
    for row in rows:
        landing=(row.get("landing") or PM_HOME).strip()
        start,end=_promo_when(row)
        bits.append(
            f"<p class='promo-code' data-promo-start='{start.isoformat()}' data-promo-end='{end.isoformat()}'>"
            +ext_a(landing, e(row["text"].strip()), placement="link")
            +"</p>")
    return "".join(bits)+_PROMO_JS
def _show_code_banner(path):
    rel=path.replace("\\","/")
    stem=rel[:-len("index.html")].strip("/") if rel.endswith("index.html") else rel.strip("/")
    if stem in ("","men","women","unisex","best-sellers","black-friday"):
        return True
    if stem.startswith("black-friday/"):
        return True
    if stem in ("best/le-male-le-parfum-deal","best/la-vie-est-belle-deal","best/good-girl-deal","best/1-million-lucky-deal","best/afternoon-delight-deal","best/cyber-monday-cologne-deal","best/ck-free-deal","best/jazz-club-deal","best/acqua-di-gio-deal","best/donna-born-in-roma-deal","best/invictus-deal"):
        return True
    if stem.startswith("gifts/") and ("black-friday" in stem or "cyber-monday" in stem):
        return True
    if stem.startswith("fragrance/"):
        return _winner_orders().get(stem.split("/",1)[1], 0)>0
    return False
def promo_callout():
    """The offer that is live in Eastern Time. Nothing before it starts or after it ends."""
    return promo_code_banner()
def promo_upcoming():
    """Dated list of offers that have not ended, so a shopper can plan. Ended offers are left off."""
    rows=promo_groups()[0]+promo_groups()[1]
    if not rows: return ""
    items=[]
    for row in rows:
        where=str(row.get("where") or "").strip()
        where_bit=f" <span class='meta'>{e(where)}</span>" if where else ""
        landing=(row.get("landing") or PM_HOME).strip()
        items.append(f"<li><span class='meta'>{e(_promo_dates(row))}</span> "+ext_a(landing, e(row["text"].strip()), placement="link")+where_bit+"</li>")
    return "<section class='box' id='perfumania-offers'><h2 style='margin-top:0'>Upcoming Perfumania offers</h2><ul>"+"".join(items)+"</ul></section>"
def fs_sale_banner():
    """Slim sitewide link.

    Cyber Monday through Dec 1. Christmas and December gift wording from Dec 2
    through Jan 6, except Dec 25 through Jan 1 ET, when the banner points at the
    live Boxing Day and New Year's Eve deal hubs. Before November 29 it stays
    the Black Friday picks link.
    """
    if post_christmas_on():
        extra=""
        coupon=_hott_coupon()
        if coupon:
            extra=f" · HottPerfume code {e(coupon['code'])}: extra 10% off $50+"
        return (f"<p class='bf-banner'><a href='{PREFIX}/boxing-day-fragrance-deals/'>Boxing Day fragrance deals</a>"
                f" · <a href='{PREFIX}/new-years-eve-fragrance-deals/'>New Year's Eve fragrance deals</a>{extra}</p>")
    if holiday_gift_on():
        return f"<p class='bf-banner'><a href='{PREFIX}/gifts/'>Christmas fragrance gifts for December 2026</a></p>"
    if _promo_now()>datetime.datetime(2026, 12, 1, 23, 59, 59, tzinfo=ET): return ""
    if cm_title_on():
        return f"<p class='bf-banner'><a href='{PREFIX}/cyber-monday-fragrance-deals/'>Cyber Monday fragrance deals</a></p>"
    return f"<p class='bf-banner'><a href='{PREFIX}/black-friday-fragrance-deals/'>FragranceShop Black Friday picks</a></p>"
def fs_bf_picks(limit=12):
    """Proven FragranceShop sellers, then designer bottles by bestseller rank and percent off."""
    pool=[d for d in deals if d.get("retailer")=="FragranceShop" and fs_fold_ok(d) and isinstance(d.get("was"), (int, float)) and not isinstance(d.get("was"), bool) and d["was"]>d["price"]]
    pool=confirmed_rows(pool)  # unknown/out-of-stock rows never lead the picks while fresh rows exist
    pinned=_fold_pins(pool, _PROVEN_GRID)
    seen={d.get("id") for d in pinned}
    ranks={}
    sales_path=os.path.join(ROOT, "data", "sales.json")
    if os.path.isfile(sales_path):
        sales=json.load(open(sales_path, encoding="utf-8"))
        for i, row in enumerate((sales.get("bestsellers") or {}).get("fragranceshop") or []):
            key=slug(f"{row.get('brand') or ''} {row.get('name') or ''}")
            if key: ranks.setdefault(key, i)
    rest=[]
    for d in pool:
        if d.get("id") in seen: continue
        blob=f"{d.get('brand') or ''} {d.get('name') or ''}".lower()
        if any(h in blob for h in _DUPE_HOUSES): continue
        rest.append(d)
    rest.sort(key=lambda d: (ranks.get(slug(f"{d.get('brand') or ''} {d.get('name') or ''}"), 1000), -(d.get("pct_off") or 0), d["price"], d.get("id") or ""))
    return (pinned+rest)[:limit]
def fs_bf_section():
    picks=fs_bf_picks()
    if len(picks)<8: return ""
    bits=[]
    for d in picks:
        photo=hosted_photo(d) or PLACEHOLDER_SRC
        size=sz(d.get("size") or "")
        size_bit=f" · {e(size)}" if size else ""
        href=f"{PREFIX}/fragrance/{frag_slug(d)}/"
        bits.append(
            "<article class='fs-pick'>"
            +f"<img loading='lazy' decoding='async' src='{e(photo)}' alt='{e(product_alt(d))}' width='400' height='400'>"
            +f"<p class='pick-name'><a href='{href}'>{e(fullname(d))}</a>{size_bit}</p>"
            +f"<p class='pick-price'><span class='price'>${d['price']:.2f}</span> <span class='was'>${d['was']:.2f}</span>{unit_bits(d)}</p>"
            +ext_a(d["url"], "Buy at "+e(d["retailer"]), cls="btn", placement="grid", product=frag_slug(d))
            +"</article>")
    _pick_h="FragranceShop Christmas picks" if holiday_gift_on() else "FragranceShop Black Friday picks"
    return (f"<section class='fs-bf-picks' id='fs-bf-picks'><h2>{_pick_h}</h2>"
            f"<p class='meta'>Proven sellers first, then the steepest checked FragranceShop discounts. Price checked {e(upd_h)}.</p>"
            +"<div class='fs-picks'>"+"".join(bits)+"</div></section>")
use_sid("home")
_home_pool=[d for d in deals if price_is_current(d.get("checked"))] or deals
_home_lo=lowest_confirmed(_home_pool)["price"]
_home_mx=max(d["pct_off"] for d in _home_pool)
_home_when=f"{upd:%b %-d, %Y}"
_home_desc_cands=[]
_home_proven=proven_bottle(deals)
_home_lead=f"${_home_proven['price']:.2f}" if _home_proven else ""
if holiday_gift_on() and _home_lead:
    _home_desc_cands.append(f"Buy Christmas fragrance gifts for December 2026 from ${_home_lo:.2f}. Lead {_home_lead}. Prices checked {_home_when}.")
    _home_desc_cands.append(f"Buy December 2026 Christmas perfume and cologne from ${_home_lo:.2f}. Lead {_home_lead}. {len(deals)} deals. Prices checked {_home_when}.")
if cm_hook_on() and _home_lead:
    _home_desc_cands.append(f"Buy Black Friday 2026 and Cyber Monday perfume and cologne from ${_home_lo:.2f}. Lead {_home_lead}. Prices checked {_home_when}.")
if bf_week_on() and _home_lead:
    _home_desc_cands.append(f"Buy Black Friday 2026 perfume and cologne from ${_home_lo:.2f}. Lead {_home_lead}. {len(deals)} deals. Prices checked {_home_when}.")
_home_desc_cands+=[
    f"Buy Christmas fragrance gifts for December 2026 from ${_home_lo:.2f}. Lead {_home_lead}. {len(deals)} deals. Prices checked {_home_when}." if _home_lead else "",
    f"Buy December 2026 perfume and cologne from ${_home_lo:.2f}, up to {_home_mx}% off. {len(deals)} deals. Prices checked {_home_when}.",
    f"Buy {len(deals)} perfume and cologne deals from ${_home_lo:.2f}, up to {_home_mx}% off. Prices checked {_home_when}.",
    f"Buy designer perfume and cologne from ${_home_lo:.2f}, up to {_home_mx}% off. Prices checked {_home_when}.",
]
_home_desc=fit([c for c in _home_desc_cands if c],160)
if not (70<=len(_home_desc)<=160) or "Prices checked" not in _home_desc or _home_when not in _home_desc or f"${_home_lo:.2f}" not in _home_desc:
    raise SystemExit(f"homepage meta is {len(_home_desc)} chars or misses the price or the check date ({_home_desc})")
if post_christmas_on():
    if "Prices checked" not in _home_desc:
        raise SystemExit(f"homepage meta missed the check date ({_home_desc})")
elif holiday_gift_on() and ("Christmas" not in _home_desc or "December" not in _home_desc):
    raise SystemExit(f"homepage meta missed Christmas or December ({_home_desc})")
_home_titles=[]
if cm_title_on():
    _home_titles.append(f"Buy Fragrance Deals Cyber Monday 2026: From ${_home_lo:.2f}")
if bf_week_on():
    _home_titles.append(f"Buy Fragrance Deals Black Friday 2026: From ${_home_lo:.2f}")
elif post_christmas_on():
    _home_titles.append(f"After-Christmas Fragrance Deals: From ${_home_lo:.2f}")
elif holiday_gift_on():
    _home_titles.append(f"Buy Christmas Fragrance Sale December 2026: From ${_home_lo:.2f}")
    _home_titles.append(f"Buy Late December Fragrance Sale: From ${_home_lo:.2f}")
    _home_titles.append(f"Buy Christmas Fragrance Deals December 2026: From ${_home_lo:.2f}")
    _home_titles.append(f"Buy December 2026 Fragrance Gifts: From ${_home_lo:.2f}")
_home_titles+=[
    f"Buy Fragrance Deals Today: From ${_home_lo:.2f} ({_home_mx}% Off)",
    f"Fragrance Deals Today: From ${_home_lo:.2f} ({_home_mx}% Off)",
]
def _ready_gift(slug, label):
    if any(g["slug"]==slug and g.get("picks") for g in GIFT_GUIDES):
        return f"<a href='{PREFIX}/gifts/{slug}/'>{label}</a>"
    return ""
if holiday_gift_on():
    _home_bits=[b for b in (
        _ready_gift("christmas-fragrance-gifts-for-her","Christmas gifts for her"),
        _ready_gift("christmas-fragrance-gifts-for-him","Christmas gifts for him"),
        _ready_gift("best-fragrance-gifts-under-100","Fragrance gifts under $100"),
        _ready_gift("christmas-cologne-gifts-for-him-under-100","Christmas cologne under $100"),
        _ready_gift("christmas-perfume-gifts-for-her-under-100","Christmas perfume under $100"),
        _ready_gift("best-selling-cologne-gifts-under-100-december-2026","Best-selling cologne under $100"),
        _ready_gift("best-selling-perfume-gifts-under-100-december-2026","Best-selling perfume under $100"),
        _ready_gift("replica-gifts-december-2026","Replica gifts December 2026"),
        _ready_gift("best-selling-fragrance-gifts-december-2026","December best-selling gifts"),
        f"<a href='{PREFIX}/black-friday/'>Black Friday hub</a>",
        f"<a href='{PREFIX}/black-friday-fragrance-deals/'>Black Friday fragrance deals</a>",
        f"<a href='{PREFIX}/cyber-monday-fragrance-deals/'>Cyber Monday fragrance deals</a>",
        f"<a href='{PREFIX}/boxing-day-fragrance-deals/'>Boxing Day fragrance deals</a>",
        f"<a href='{PREFIX}/after-christmas-fragrance-deals/'>After-Christmas fragrance deals</a>",
        f"<a href='{PREFIX}/new-years-eve-fragrance-deals/'>New Year's Eve fragrance deals</a>",
        f"<a href='{PREFIX}/gifts/'>Fragrance gifts</a>",
    ) if b]
    _home_sale=" · ".join(_home_bits)
    _home_h1="After-Christmas fragrance deals and gift-card picks" if post_christmas_on() else "Late December Christmas fragrance sale 2026"
elif cm_title_on():
    _home_sale=(f"<a href='{PREFIX}/cyber-monday-fragrance-deals/'>Cyber Monday fragrance deals</a> · "
                f"<a href='{PREFIX}/black-friday-fragrance-deals/'>Black Friday fragrance deals</a> · "
                f"<a href='{PREFIX}/black-friday/'>Black Friday hub</a> · "
                f"<a href='{PREFIX}/gifts/'>Fragrance gifts</a>")
    _home_h1="Today's best designer fragrance deals"
else:
    _home_sale=(f"<a href='{PREFIX}/black-friday-fragrance-deals/'>Black Friday fragrance deals</a> · "
                f"<a href='{PREFIX}/black-friday/'>Black Friday hub</a> · "
                f"<a href='{PREFIX}/gifts/'>Fragrance gifts</a>")
    _home_h1="Today's best designer fragrance deals"
_home_title=fit(_home_titles)
if post_christmas_on():
    if "After-Christmas" not in _home_title or "Fragrance Deals" not in _home_title or f"${_home_lo:.2f}" not in _home_title or len(_home_title)>60:
        raise SystemExit(f"homepage title missed the post-Christmas wording ({_home_title})")
elif holiday_gift_on() and ("Christmas" not in _home_title or "December" not in _home_title):
    raise SystemExit(f"homepage title missed Christmas or December ({_home_title})")
page("index.html",_home_title,
 _home_desc,
 f"<h1>{e(_home_h1)}</h1>"
 +lead_offer(deals, prefer=proven_bottle(deals))
 +f"<p class='sub'>Prices checked {e(_home_when)}. {len(deals)} live deals · {_home_sale}</p>"
 +promo_callout()
 +post_cutoff_note_html()
 +sharpest_deals_html()
 +commission_fold_html(deals, (_home_proven.get("id"),) if isinstance(_home_proven, dict) else ())
 +todays_drops_html()
 +occasion_chips()
 +proven_picks_html()
 +proven_deal_links_html()
 +selling_now_html()
 +fs_fold_html(deals, (
    {"sku":"FS1191490"}, {"sku":"FS190074"}, "ultra male",
    "le male elixir", "le male le parfum", _LUCKY_PIN,
    {"brand":"carolina","name_is":"good girl perfume","size":"2.7"},
    {"brand":"carolina","name_is":"good girl blush perfume","size":"2.7"},
    {"sku":"FS42082"},
    {"brand":"lanc","name_is":"la vie est belle perfume","size":"3.4"},
    "afternoon delight", "free cologne"))
 +reader_favorites_html()
 +fs_bf_section()
 +MONEY_MARK
 +NEW_HOLIDAY_MARK
 +BREVO_FORM
 +more_grid("".join(card(d,i<2) for i,d in enumerate(deals)))
 +"<!--sales-push-->"+bestchips()
 +"<section class='box'><h2 style='margin-top:0'>Why trust these deals?</h2><p>We only list authorized or long-established retailers (no anonymous marketplace sellers), re-check every price and stock status daily, and drop expired deals automatically. Want the smell for less? See our <a href='"+PREFIX+"/dupes/'>dupes directory</a>.</p></section>",
 [itemlist(deals,"Today's designer fragrance deals"),{"@context":"https://schema.org","@type":"WebSite","name":NAME,"url":BASE+PREFIX+"/"}],
 **share_kwargs(_home_proven))
# confirmation page for the Brevo double opt-in email; not for search
top=deals[:4]
use_sid("sub")
page("subscribed/index.html",f"You're subscribed | {NAME}",
 "Thanks for confirming your ScentDealsDaily email. The Friday note lists fragrance discounts we checked.",
 f"""<h1>You're subscribed</h1>
<p>Thanks for confirming. Every Friday morning you'll get the week's biggest real fragrance discounts.</p>
<p class="sub">Add <a href="mailto:deals@scentdealsdaily.com">deals@scentdealsdaily.com</a> to your contacts so the Friday email doesn't land in spam.</p>
<p><a class="btn" href="{PREFIX}/" style="max-width:280px">Today's deals</a></p>
<h2>A few of today's deals</h2><div class="grid">{''.join(card(d) for d in top)}</div>""",
 index=False)
def dupe_priced(d):
    """A clone with a checked price, store, and URL. A dropped SKU is not priced."""
    if not isinstance(d, dict): return False
    if d.get("in_stock") is False: return False
    price=d.get("price")
    if isinstance(price, bool) or not isinstance(price, (int, float)) or price<=0: return False
    return bool(d.get("url") and d.get("retailer") and d.get("size"))
_hydrate_clone_dupes()
def _dupe_words_early(s):
    return re.sub(r"[^a-z0-9]+"," ", str(s or "").lower())
def dupe_original_deal(d):
    """Live original bottle from today's deals, or None. A missing SKU is skipped."""
    if not isinstance(d, dict): return None
    oid=d.get("original_id")
    if oid and oid in BYID and _vs_live(BYID.get(oid)):
        return BYID[oid]
    want=_dupe_words_early(d.get("original") or "")
    if len(want)<8: return None
    hits=[]
    for row in deals:
        blob=_dupe_words_early(f"{row.get('brand') or ''} {row.get('name') or ''}")
        if want in blob or blob in want:
            live=_vs_live(row)
            if live: hits.append(live)
    if not hits: return None
    hits.sort(key=lambda row:(row["price"], row["id"]))
    return hits[0]
def dupe_clone_count(d):
    orig=(d or {}).get("original")
    return sum(1 for x in D.get("dupes") or [] if x.get("original")==orig and dupe_priced(x))
def dupe_indexable(d):
    """Index a priced pair with 2+ clones, or a live original-vs-clone comparison."""
    if not dupe_priced(d):
        return not d.get("rm19")
    if not d.get("rm19"):
        return True
    if dupe_clone_count(d)>=2: return True
    if dupe_original_deal(d): return True
    return False
def per_100ml(d):
    pm=per_ml(d) if isinstance(d, dict) else None
    if pm is None: return None
    return pm*100.0
def inspiration_label(d):
    kind=(d.get("inspiration") or "community view").strip().lower()
    if kind=="seller-stated" and d.get("inspiration_cite"):
        return "seller-stated"
    return "community view"
def inspiration_html(d):
    label=inspiration_label(d)
    cite=d.get("inspiration_cite") or "Cited clone lists compare this bottle with the designer original. The seller page checked for this pair does not state that inspiration."
    return (f"<p class='meta'><b>{e(label)}</b>: {e(cite)}</p>")
def dupe_href(x):
    return f"{PREFIX}/dupe/{slug(x['original']+' dupe '+x['dupe'])}/"
# dupes
use_sid("dupes")
def source_link(u, i):
    """Visible source name. The href is still the stored URL. Tracking hosts are not requested."""
    host=(urllib.parse.urlparse(u).hostname or "").lower()
    if host.startswith("www."): host=host[4:]
    label=host or f"source {i+1}"
    if is_perfumania(u):
        return f'<a href="{e(affiliate_url(u, "src"))}" rel="nofollow sponsored noopener" target="_blank">{e(label)}</a>'
    return f"<a href='{e(u)}' rel='noopener' target='_blank'>{e(label)}</a>"
def designer_price_text(d):
    raw=re.sub(r"\s+"," ",str(d.get("original_price") or "")).strip()
    if not raw or raw.lower() in ("varies","price: varies"):
        return "Not checked on the designer site"
    return raw
rows="".join(f"""<tr><td><b>{e(d['original'])}</b>{('<div class=meta>'+e(d['original_price'])+'</div>') if d.get('original_price') else ''}</td>
<td><b><a href='{PREFIX}/dupe/{slug(d["original"]+" dupe "+d["dupe"])}/'>{e(d['dupe'])}</a></b><div class=meta>{e(d['notes'])}</div><div class=meta>{e(inspiration_label(d))}</div></td>
<td><b>${d['price']:.2f}</b> ({e(d['size'])}) {(' · $%.2f/100ml' % per_100ml(d)) if per_100ml(d) else ''} {ext_a(d['url'], e(d.get('retailer') or 'Retailer'), placement='table')}<div class=meta>checked {checked_h(d.get('checked'))}</div></td>
<td class=meta>{' '.join(source_link(s, i) for i,s in enumerate(d['sources']))}</td></tr>""" for d in D["dupes"] if isinstance(d.get("price"),(int,float)) and not isinstance(d.get("price"),bool))
faq={"@context":"https://schema.org","@type":"FAQPage","mainEntity":[{"@type":"Question","name":f"What is the best dupe for {d['original']}?","acceptedAnswer":{"@type":"Answer","text":f"{d['dupe']} is a widely cited alternative to {d['original']} ({d['notes']})."+(f" It was ${d['price']:.2f} for {d['size']} at {d.get('retailer') or 'the retailer'} as of {upd:%Y-%m-%d}." if d['price'] else "")}} for d in D["dupes"]]}
_dupe_priced=[d for d in D["dupes"] if isinstance(d.get("price"),(int,float)) and not isinstance(d.get("price"),bool)]
_dupe_lo=min(_dupe_priced,key=lambda d:d["price"]) if _dupe_priced else None
_dupe_from=(f" From ${_dupe_lo['price']:.2f}" if _dupe_lo else "")
page("dupes/index.html",fit([f"Best Fragrance Dupes {upd.year}: {len(D['dupes'])} Clones{_dupe_from} | {NAME}",f"Best Fragrance Dupes {upd.year}: {len(D['dupes'])} Clones{_dupe_from}",f"Best Fragrance Dupes {upd.year}: {len(D['dupes'])} Clones With Live Prices"]),
 fit([f"Creed Aventus, Baccarat Rouge 540, Angels' Share and Sauvage Elixir dupes. {len(_dupe_priced)} of {len(D['dupes'])} have a checked price"+(_dupe_from.lower() if _dupe_lo else "")+f". Sources cited. Checked {upd:%b %-d, %Y}.",
      f"{len(D['dupes'])} designer fragrance dupes, {len(_dupe_priced)} with a checked price"+(_dupe_from.lower() if _dupe_lo else "")+f". Creed, Baccarat Rouge 540, Angels' Share and more. Checked {upd:%b %-d, %Y}.",
      "Creed Aventus, Baccarat Rouge 540, Angels' Share, Sauvage Elixir and more: the most-cited affordable dupes, with today's prices and sources."],160),
 f"<h1>Designer fragrance dupes directory</h1><p class='sub'>Popular designer → affordable alternative pairs, cited from fragrance community rankings. Dupes are legally sold originals \"inspired by\" a scent — not counterfeits.</p>"+(("<p class='chips'>Compare guides: "+"".join(f"<a href='{PREFIX}/dupes/{h['slug']}/'>{e(h['title'])}</a>" for h in HUBS)+"</p>") if HUBS else "")+f"<table><thead><tr><th>Designer original</th><th>Dupe</th><th>Today's price</th><th>Sources</th></tr></thead><tbody>{rows}</tbody></table>{BREVO_FORM}",[faq])
def _live_rows(rows):
    live=[row for row in rows if row.get("in_stock") is not False]
    return live or list(rows)
def _best_price(rows):
    return min(_live_rows(rows), key=lambda row:(row["price"], -(row.get("pct_off") or 0), row["id"]))
def holiday_ctr_title(rows, templates):
    """Title for a page that already ranks. Price and percent come from the rows."""
    lo=_best_price(rows)
    price=f"${lo['price']:.2f}"
    off=max(int(d.get("pct_off") or 0) for d in rows)
    built=[]
    for template in templates:
        if off<=0 and "{off}" in template: continue
        built.append(template.format(price=price, off=off))
    title=next((c for c in built if len(c)<=60 and price in c and "Black Friday 2026" in c), None)
    if not title:
        raise SystemExit(f"Black Friday title does not fit: {built}")
    return title
def holiday_ctr_meta(blurb, rows):
    """Meta that names Black Friday 2026, the checked price, and the check date."""
    lo=_best_price(rows)
    price=f"${lo['price']:.2f}"
    off=max(int(d.get("pct_off") or 0) for d in rows)
    when=f"{upd:%b %-d, %Y}"
    name=fullname(lo)
    store=lo["retailer"]
    size=sz(lo.get("size") or "")
    size_bit=f" {size}" if size else ""
    off_bit=f" Up to {off}% off." if off else ""
    cands=[
        f"Buy {blurb} for Black Friday 2026 from {price} ({name}{size_bit}) at {store}.{off_bit} Prices checked {when}.",
        f"Buy {blurb} for Black Friday 2026 from {price} ({name}) at {store}.{off_bit} Prices checked {when}.",
        f"Buy {blurb} for Black Friday 2026 from {price} at {store}.{off_bit} Prices checked {when}.",
        f"Buy {blurb} for Black Friday 2026 from {price}.{off_bit} Prices checked {when}.",
    ]
    desc=next((c for c in cands if 70<=len(c)<=160 and c.startswith("Buy ") and price in c and "Black Friday 2026" in c and "Prices checked" in c and when in c), None)
    if not desc:
        raise SystemExit(f"Black Friday meta for {blurb} does not fit ({[len(c) for c in cands]})")
    return desc
def season_links_text():
    if holiday_gift_on():
        bits=[b for b in (
            _ready_gift("christmas-fragrance-gifts-for-her","Christmas gifts for her"),
            _ready_gift("christmas-fragrance-gifts-for-him","Christmas gifts for him"),
            _ready_gift("best-fragrance-gifts-under-100","Fragrance gifts under $100"),
            _ready_gift("christmas-cologne-gifts-for-him-under-100","Christmas cologne under $100"),
            _ready_gift("christmas-perfume-gifts-for-her-under-100","Christmas perfume under $100"),
            _ready_gift("best-selling-cologne-gifts-under-100-december-2026","Best-selling cologne under $100"),
            _ready_gift("best-selling-perfume-gifts-under-100-december-2026","Best-selling perfume under $100"),
            _ready_gift("replica-gifts-december-2026","Replica gifts December 2026"),
            _ready_gift("best-selling-fragrance-gifts-december-2026","December best-selling gifts"),
        ) if b]
        bits.append(f"<a href='{PREFIX}/black-friday-fragrance-deals/'>Black Friday fragrance deals</a>")
        bits.append(f"<a href='{PREFIX}/cyber-monday-fragrance-deals/'>Cyber Monday fragrance deals</a>")
        bits.append(f"<a href='{PREFIX}/best-sellers/'>Best sellers</a>")
        return " · ".join(bits)
    cm=""
    if cm_title_on():
        cm=f"<a href='{PREFIX}/cyber-monday-fragrance-deals/'>Cyber Monday fragrance deals</a> · "
    return (cm+f"<a href='{PREFIX}/black-friday-fragrance-deals/'>Black Friday fragrance deals</a> · "
            f"<a href='{PREFIX}/best-sellers/'>Best sellers</a>")
def veterans_banner():
    """Veterans Day has passed. The same bottles still shop Black Friday and Christmas."""
    return ("<div class='box' style='margin:0 0 14px'>"
            "<h2 style='margin-top:0'>Veterans Day has passed. These colognes are ready for Black Friday and Christmas.</h2>"
            "<p>Black Friday 2026 is November 27. The bottles below are still the full-size men's colognes we checked, lowest price first.</p>"
            "<p class='chips'>"
            f"<a href='{PREFIX}/black-friday-cologne-deals/'>Black Friday cologne deals</a>"
            f"<a href='{PREFIX}/gifts/christmas-cologne-gifts-for-him/'>Christmas cologne gifts for him</a>"
            f"<a href='{PREFIX}/gifts/christmas-cologne-gifts-under-50/'>Christmas cologne gifts under $50</a>"
            f"<a href='{PREFIX}/gifts/christmas-cologne-gifts-under-100/'>Christmas cologne gifts under $100</a>"
            f"<a href='{PREFIX}/black-friday-fragrance-deals/'>Black Friday fragrance deals</a>"
            f"<a href='{PREFIX}/best-sellers/'>Best sellers</a>"
            "</p></div>")
# gender/category pages
_GENDER_FOCUS={
 "men":(("best-selling-cologne-gifts-under-100-december-2026","Best-selling cologne gifts under $100 December 2026"),("christmas-cologne-gifts-for-him-under-100","Christmas cologne gifts for him under $100"),("best-selling-fragrance-gifts-december-2026","Best-selling fragrance gifts December 2026"),("christmas-fragrance-gifts-for-him","Christmas fragrance gifts for him"),("best-fragrance-gifts-under-100","Best fragrance gifts under $100"),("le-male-le-parfum-or-elixir","Le Male Le Parfum or Elixir"),("christmas-cologne-gifts-for-dad-under-100","Christmas cologne for dad under $100"),("best-selling-mens-cologne-black-friday","Best-selling men's cologne for Black Friday"),("cologne-gifts-for-him-under-100","Cologne gifts for him under $100"),("cologne-gifts-for-husband-under-100","Cologne gifts for husband under $100"),("cologne-gifts-for-boyfriend-under-100","Cologne gifts for boyfriend under $100"),("best-selling-fragrance-deals-this-week","Best-selling fragrance deals this week"),("paco-rabanne-christmas-gifts","Paco Rabanne Christmas gifts"),("1-million-christmas-cologne-deals","1 Million cologne deals"),("best-selling-cologne-gifts-black-friday","Best-selling cologne gifts"),("famous-fragrance-gifts-under-100","Famous fragrance gifts under $100"),("christmas-cologne-gifts-under-50","Christmas cologne gifts under $50"),("christmas-gift-sets-for-men-under-100","Christmas gift sets for men under $100"),("stocking-stuffers-for-men","Stocking stuffers for men"),("black-friday-designer-cologne","Black Friday designer cologne deals"),("christmas-cologne-gifts-under-100","Christmas cologne gifts under $100")),
 "women":(("best-selling-perfume-gifts-under-100-december-2026","Best-selling perfume gifts under $100 December 2026"),("christmas-perfume-gifts-for-her-under-100","Christmas perfume gifts for her under $100"),("best-selling-fragrance-gifts-december-2026","Best-selling fragrance gifts December 2026"),("christmas-fragrance-gifts-for-her","Christmas fragrance gifts for her"),("best-fragrance-gifts-under-100","Best fragrance gifts under $100"),("la-vie-est-belle-black-friday-deal","La Vie Est Belle Black Friday deal"),("good-girl-vs-la-vie-est-belle","Good Girl vs La Vie Est Belle"),("cyber-monday-womens-perfume-under-100","Cyber Monday women's perfume under $100"),("afternoon-delight-good-girl-gift","Afternoon Delight, Good Girl, and La Vie Est Belle"),("good-girl-black-friday-deal","Good Girl Black Friday deal"),("perfume-gifts-for-wife-under-100","Perfume gifts for wife under $100"),("best-selling-fragrance-deals-this-week","Best-selling fragrance deals this week"),("black-friday-best-selling-perfume-gifts","Black Friday perfume gifts shoppers bought"),("la-vie-est-belle-christmas-gifts","La Vie Est Belle Christmas gifts"),("good-girl-perfume-gift-deals","Good Girl perfume gift deals"),("best-selling-womens-perfume-gifts-under-100","Best-selling women's perfume gifts under $100"),("christmas-perfume-gifts-under-50","Christmas perfume gifts under $50"),("christmas-gift-sets-for-her-under-50","Christmas gift sets for her under $50"),("stocking-stuffers-for-her","Stocking stuffers for her"),("perfume-gifts-for-her-under-25","Perfume gifts for her under $25"),("christmas-perfume-gifts-under-100","Christmas perfume gifts under $100"),("black-friday-luxury-perfume","Black Friday luxury perfume deals"),("cyber-monday-perfume-gift-sets","Cyber Monday perfume gift sets for her")),
 "unisex":(("replica-gifts-december-2026","Replica gifts December 2026"),("afternoon-delight-good-girl-gift","Afternoon Delight, Good Girl, and La Vie Est Belle"),("best-selling-fragrance-deals-this-week","Best-selling fragrance deals this week"),("cologne-gifts-for-boyfriend-under-100","Cologne gifts for boyfriend under $100"),("black-friday-best-selling-perfume-gifts","Black Friday perfume gifts shoppers bought"),("best-selling-cologne-gifts-black-friday","Best-selling cologne gifts"),("famous-fragrance-gifts-under-100","Famous fragrance gifts under $100"),("black-friday-unisex-fragrance-deals","Black Friday unisex fragrance deals"),),
}
_built_gift_slugs={g["slug"] for g in GIFT_GUIDES if g.get("picks")}
for g,label in [("men","Men's Cologne"),("women","Women's Perfume"),("unisex","Unisex Fragrance")]:
    ds=[d for d in deals if d["gender"]==g and price_is_current(d.get("checked"))]
    if not ds: continue
    if g=="men":
        ds.sort(key=lambda d:(d.get("in_stock") is False, d["price"], -(d.get("pct_off") or 0), d["id"]))
    use_sid(g)
    _gender_pins={"men":(
        "le male elixir", "le male le parfum", _LUCKY_PIN,
        "ultra male", {"sku":"FS1191490"}, {"sku":"FS190074"},
    ), "women":(
        {"brand":"lanc","name_is":"la vie est belle perfume","size":"3.4"},
        {"brand":"carolina","name_is":"good girl perfume","size":"2.7"},
        {"brand":"carolina","name_is":"good girl blush perfume","size":"2.7"},
        {"sku":"FS42082"},
        {"brand":"carolina","name_is":"very good girl perfume","size":"1.7"},
    ), "unisex":(
        {"brand":"margiela","name_is":"replica jazz club","size":"3.4"},
        "afternoon delight",
    )}.get(g, ())
    hub_lead=proven_bottle(ds, g) if g in ("men","women") else None
    gchip="".join(f"<a href='{PREFIX}/gifts/{gu['slug']}/'>{e(gu.get('chip') or gu['title'])}</a>" for gu in GIFT_GUIDES if any(d["gender"]==g for d in gu["picks"]) and not gift_noindex(gu["slug"]))
    mx=max(d['pct_off'] for d in ds)
    lo=lowest_confirmed(ds)
    lo_p=lo["price"]
    when=f"{upd:%b %-d, %Y}"
    mon=f"{upd:%b %Y}"
    noun={"men":"cologne","women":"perfume","unisex":"fragrance"}[g]
    query={"men":"men's cologne deals","women":"women's perfume deals","unisex":"unisex fragrance deals"}[g]
    sale={"men":"cheap designer cologne","women":"cheap designer perfume","unisex":"cheap designer fragrance"}[g]
    if g=="men":
        title_cands=[]
        if cm_title_on():
            title_cands+=[
                f"Buy {label} Cyber Monday 2026: From ${lo_p:.2f} ({mx}% Off)",
                f"Buy {label} Cyber Monday 2026: From ${lo_p:.2f}",
            ]
        if bf_week_on():
            title_cands+=[
                f"Buy {label} Black Friday 2026: From ${lo_p:.2f} ({mx}% Off)",
                f"Buy {label} Black Friday 2026: From ${lo_p:.2f}",
            ]
        elif post_christmas_on():
            title_cands+=[
                f"Men's Cologne Deals: From ${lo_p:.2f} ({mx}% Off)",
                f"After-Christmas Men's Cologne Deals: From ${lo_p:.2f} ({mx}% Off)",
            ]
        elif holiday_gift_on():
            title_cands+=[
                f"Buy Men's Cologne Christmas 2026: From ${lo_p:.2f} ({mx}% Off)",
                f"Buy Christmas Cologne December 2026: From ${lo_p:.2f} ({mx}% Off)",
            ]
        title_cands+=[
            f"Buy {label} Deals {mon}: From ${lo_p:.2f} ({mx}% Off)",
            f"Buy {label}: From ${lo_p:.2f} ({mx}% Off)",
        ]
        desc_cands=[]
        _lead_bit=f" Lead ${hub_lead['price']:.2f}." if hub_lead else ""
        if post_christmas_on():
            desc_cands.append(f"Shop men's cologne deals after Christmas from ${lo_p:.2f}.{_lead_bit} Up to {mx}% off. Gift card picks. Prices checked {when}.")
        elif holiday_gift_on():
            desc_cands.append(f"Buy Christmas cologne gifts for December 2026 from ${lo_p:.2f}.{_lead_bit} Up to {mx}% off. Prices checked {when}.")
        if cm_hook_on():
            desc_cands.append(f"Buy {query} for Black Friday 2026 and Cyber Monday from ${lo_p:.2f}.{_lead_bit} Up to {mx}% off. Prices checked {when}.")
        if bf_week_on():
            desc_cands+=[
                f"Buy {query} for Black Friday 2026 from ${lo_p:.2f}.{_lead_bit} Up to {mx}% off. Prices checked {when}.",
                f"Buy {query} for Black Friday 2026 from ${lo_p:.2f} ({fullname(lo)}). Up to {mx}% off. Prices checked {when}.",
                f"Buy men's cologne for Black Friday 2026 from ${lo_p:.2f}. Up to {mx}% off. Prices checked {when}.",
            ]
        desc_cands+=[
            f"Buy men's cologne for December 2026 from ${lo_p:.2f}.{_lead_bit} Up to {mx}% off. Prices checked {when}.",
            f"Buy men's cologne from ${lo_p:.2f}. Up to {mx}% off. Prices checked {when}.",
        ]
        hook="Cyber Monday 2026" if cm_title_on() else ("Black Friday 2026" if bf_week_on() else ("Men's Cologne Deals" if post_christmas_on() else ("Christmas 2026" if holiday_gift_on() else mon)))
    elif g=="women":
        title_cands=[]
        if cm_title_on():
            title_cands+=[
                f"Buy Women's Perfume Cyber Monday 2026: From ${lo_p:.2f} ({mx}% Off)",
                f"Buy Perfume Cyber Monday 2026: From ${lo_p:.2f} ({mx}% Off)",
            ]
        if bf_week_on():
            title_cands+=[
                f"Buy Women's Perfume Black Friday 2026: From ${lo_p:.2f} ({mx}% Off)",
                f"Buy Perfume Black Friday 2026: From ${lo_p:.2f} ({mx}% Off)",
            ]
        elif post_christmas_on():
            title_cands+=[
                f"Women's Perfume Deals: From ${lo_p:.2f} ({mx}% Off)",
                f"After-Christmas Women's Perfume Deals: From ${lo_p:.2f} ({mx}% Off)",
            ]
        elif holiday_gift_on():
            title_cands+=[
                f"Buy Women's Perfume Christmas 2026: From ${lo_p:.2f} ({mx}% Off)",
                f"Buy Christmas Perfume December 2026: From ${lo_p:.2f} ({mx}% Off)",
            ]
        title_cands+=[
            f"Buy {label} Deals {mon}: From ${lo_p:.2f} ({mx}% Off)",
            f"Buy {label}: From ${lo_p:.2f} ({mx}% Off)",
        ]
        desc_cands=[]
        _lead_bit=f" Lead ${hub_lead['price']:.2f}." if hub_lead else ""
        if post_christmas_on():
            desc_cands.append(f"Shop women's perfume deals after Christmas from ${lo_p:.2f}.{_lead_bit} Up to {mx}% off. Gift card picks. Prices checked {when}.")
        elif holiday_gift_on():
            desc_cands.append(f"Buy Christmas perfume gifts for December 2026 from ${lo_p:.2f}.{_lead_bit} Up to {mx}% off. Prices checked {when}.")
        if cm_hook_on():
            desc_cands.append(f"Buy {query} for Black Friday 2026 and Cyber Monday from ${lo_p:.2f}.{_lead_bit} Up to {mx}% off. Prices checked {when}.")
        if bf_week_on():
            desc_cands+=[
                f"Buy {query} for Black Friday 2026 from ${lo_p:.2f}.{_lead_bit} Up to {mx}% off. Prices checked {when}.",
                f"Buy {query} for Black Friday 2026 from ${lo_p:.2f} ({fullname(lo)}). Up to {mx}% off. Prices checked {when}.",
                f"Buy {query} for Black Friday 2026 from ${lo_p:.2f}. Up to {mx}% off. Prices checked {when}.",
            ]
        desc_cands+=[
            f"Buy women's perfume for December 2026 from ${lo_p:.2f}.{_lead_bit} Up to {mx}% off. Prices checked {when}.",
            f"Buy women's perfume from ${lo_p:.2f}. Up to {mx}% off. Prices checked {when}.",
        ]
        hook="Cyber Monday 2026" if cm_title_on() else ("Black Friday 2026" if bf_week_on() else ("Women's Perfume Deals" if post_christmas_on() else ("Christmas 2026" if holiday_gift_on() else mon)))
    else:
        title_cands=[
            f"Buy {label} Deals {mon}: From ${lo_p:.2f} ({mx}% Off)",
            f"{label} Deals {mon}: From ${lo_p:.2f} ({mx}% Off)",
            f"{label} Sale {mon}: From ${lo_p:.2f} ({mx}% Off)",
            f"{label} Deals: From ${lo_p:.2f} ({mx}% Off)",
        ]
        desc_cands=[
            f"Buy {query} from ${lo_p:.2f} ({fullname(lo)}). Up to {mx}% off for Christmas and December. Prices checked {when}." if holiday_gift_on() else f"Buy {query} from ${lo_p:.2f} ({fullname(lo)}). Up to {mx}% off before Black Friday. Prices checked {when}.",
            f"Buy {query} from ${lo_p:.2f}. Up to {mx}% off for December 2026. Prices checked {when}." if holiday_gift_on() else f"Buy {query} from ${lo_p:.2f}. Up to {mx}% off before Black Friday. Prices checked {when}.",
            f"Shop {query} from ${lo_p:.2f} ({fullname(lo)}). Buy now, up to {mx}% off. Prices checked {when}.",
            f"Buy {query} from ${lo_p:.2f}. Up to {mx}% off. {len(ds)} bottles. Prices checked {when}.",
            f"Shop {label.lower()} from ${lo_p:.2f}, up to {mx}% off. Prices checked {when}.",
        ]
        hook=mon
    gtitle=fit(title_cands)
    gdesc=fit(desc_cands,155)
    if post_christmas_on() and g in ("men","women"):
        if len(gtitle)>60 or hook not in gtitle or f"${lo_p:.2f}" not in gtitle or f"{mx}% Off" not in gtitle:
            raise SystemExit(f"/{g}/: title is {len(gtitle)} chars or misses the post-Christmas hook, price, or percent ({gtitle})")
    elif len(gtitle)>60 or not gtitle.startswith("Buy ") or hook not in gtitle or f"${lo_p:.2f}" not in gtitle or (g=="men" and f"{mx}% Off" not in gtitle) or (g!="men" and f"{mx}% Off" not in gtitle):
        raise SystemExit(f"/{g}/: title is {len(gtitle)} chars or misses Buy, month, price, or percent ({gtitle})")
    if not (70<=len(gdesc)<=155) or f"${lo_p:.2f}" not in gdesc or f"{mx}%" not in gdesc or "Prices checked" not in gdesc or when not in gdesc:
        raise SystemExit(f"/{g}/: meta is {len(gdesc)} chars or misses price, percent, or the check date ({gdesc})")
    if g in ("men","women") and (cm_title_on() or bf_week_on()) and "Black Friday 2026" not in gdesc:
        raise SystemExit(f"/{g}/: meta is missing Black Friday 2026 ({gdesc})")
    if g in ("men","women") and post_christmas_on():
        _pc_query="men's cologne deals" if g=="men" else "women's perfume deals"
        if _pc_query not in gdesc.lower() or "after christmas" not in gdesc.lower() or "gift card" not in gdesc.lower():
            raise SystemExit(f"/{g}/: meta is missing the post-Christmas query, after Christmas, or gift card ({gdesc})")
    elif g in ("men","women") and holiday_gift_on() and ("Christmas" not in gdesc or "December" not in gdesc):
        raise SystemExit(f"/{g}/: meta is missing Christmas or December ({gdesc})")
    if g in ("men","women") and cm_hook_on() and "Cyber Monday" not in gdesc:
        raise SystemExit(f"/{g}/: meta is missing Cyber Monday ({gdesc})")
    size_bit=f" ({sz(lo['size'])})" if lo.get("size") else ""
    faqs=[
        (f"What is the lowest {noun} price right now?",
         f"The lowest price we checked is ${lo_p:.2f} for {fullname(lo)}{size_bit} at {lo['retailer']}, {lo['pct_off']}% off. {len(ds)} bottles are on this page. Prices checked {upd_h}."),
        (f"Are these {query} authentic?",
         "Yes. Every bottle is at Perfumania, FragranceShop, FragranceNet, eCosmetics, or HottPerfume. We do not list marketplace sellers, testers, or Amazon."),
        ("How often are these prices checked?",
         f"Prices are re-checked daily. This page shows the check from {upd_h}. A deal under 15% off is dropped."),
    ]
    faq_ld={"@context":"https://schema.org","@type":"FAQPage","mainEntity":[{"@type":"Question","name":q,"acceptedAnswer":{"@type":"Answer","text":a}} for q,a in faqs]}
    faq_html="<section class='box'><h2 style='margin-top:0'>FAQ</h2>"+"".join(f"<h3>{e(q)}</h3><p>{e(a)}</p>" for q,a in faqs)+"</section>"
    focus=[(slug, text) for slug, text in _GENDER_FOCUS[g] if slug in _built_gift_slugs]
    focus_html=("<p>"+" ".join(f"<a href='{PREFIX}/gifts/{slug}/'>{e(text)}</a>." for slug, text in focus)+"</p>") if focus else ""
    sub_links=(f" {season_links_text()}." if g=="men" or cm_title_on() or holiday_gift_on() else "")
    if post_christmas_on() and g=="men":
        h1_text="Men's cologne deals"
    elif post_christmas_on() and g=="women":
        h1_text="Women's perfume deals"
    elif holiday_gift_on() and g=="men":
        h1_text="Christmas cologne gifts for December 2026"
    elif holiday_gift_on() and g=="women":
        h1_text="Christmas perfume gifts for December 2026"
    else:
        h1_text=f"{label} deals"
    fold_html=fs_fold_html(ds, _gender_pins)
    if hub_lead:
        button_line=f"The button above is {fullname(hub_lead)} at ${hub_lead['price']:.2f}, a bottle shoppers have bought here."
    else:
        button_line="The button above is the lowest price on this page."
    order_line=(" The rest of this page is lowest price first." if g=="men" else "")
    sort_html=sort_bar() if g in ("men","women") else ""
    grid_attr=" data-sort-grid" if g in ("men","women") else ""
    page(f"{g}/index.html",gtitle,
      gdesc,
      f"<h1>{h1_text}</h1><p class='sub'>Prices checked {e(when)}.{sub_links}</p>"
      +lead_offer(ds, prefer=hub_lead)
      +(occasion_chips() if g=="men" else "")
      +(proven_picks_html() if g=="men" else "")
      +"<!--proven-also-->"
      +fold_html
      +(reader_favorites_html(("men","unisex")) if g=="men" else "")
      +f"<p>{e(sale.capitalize()+' on sale at authorized retailers. '+button_line+order_line)}</p>"
      +sort_html
      +f"<div class='grid'{grid_attr}>{''.join(card(d) for d in ds)}</div>"
      +(BF_BRAND_ROW_MARK if g in ("men","women") else "")
      +GENDER_GIFT_MARK
      +focus_html+faq_html+BREVO_FORM+bestchips()+(f"<p class='chips'>{gchip}</p>" if gchip else ""),
      [itemlist(ds,label+" deals"), faq_ld],
      **(share_kwargs(hub_lead) if g in ("men","women") and hub_lead else {}))
def _guide_bits(guide):
    bits=list(guide["intro"])+list(guide["choose"])
    for item in guide["known"]:
        bits.extend((item["name"], item["text"]))
    for faq in guide["faqs"]:
        bits.extend((faq["q"], faq["a"]))
    return bits
def _reject_invented_prices(label, bits):
    blob="\n".join(bits)
    if re.search(r"[$£€]", blob):
        raise SystemExit(f"{label}: copy contains a currency sign; prices have to come from the deal grid")
    if re.search(r"\b\d+\s*%", blob):
        raise SystemExit(f"{label}: copy contains a percent off; discounts have to come from the deal grid")
def _brand_guide_or_die(b):
    guide=(BRAND_GUIDES.get("brands") or {}).get(b)
    if not guide:
        raise SystemExit(f"brand guide missing for {b}; add it to data/brand_guides.json")
    for key in ("intro","choose","known","faqs"):
        if not isinstance(guide.get(key), list) or not guide[key]:
            raise SystemExit(f"{b}: brand guide needs a non-empty {key} list")
    if len(guide["known"])<3:
        raise SystemExit(f"{b}: brand guide needs at least 3 best-known fragrances")
    if not 3<=len(guide["faqs"])<=4:
        raise SystemExit(f"{b}: brand guide needs 3 or 4 FAQs")
    for item in guide["known"]:
        if not str(item.get("name") or "").strip() or not str(item.get("text") or "").strip():
            raise SystemExit(f"{b}: a best-known fragrance is missing a name or text")
    for faq in guide["faqs"]:
        if not str(faq.get("q") or "").strip() or not str(faq.get("a") or "").strip():
            raise SystemExit(f"{b}: an FAQ is missing a question or answer")
    _reject_invented_prices(b, _guide_bits(guide))
    return guide
def _dept_line(ds):
    order=(("men","men's cologne deals"),("women","women's perfume deals"),("unisex","unisex fragrance deals"))
    have={d.get("gender") for d in ds}
    links=[f"<a href='{PREFIX}/{g}/'>{e(label)}</a>" for g,label in order if g in have]
    if not links: return ""
    if len(links)==1: return f"<p>The same check feeds the {links[0]}.</p>"
    if len(links)==2: return f"<p>The same check feeds the {links[0]} and the {links[1]}.</p>"
    return f"<p>The same check feeds the {links[0]}, the {links[1]}, and the {links[2]}.</p>"
def _known_html(b, ds, guide):
    by_id={d["id"]:d for d in ds}
    seen=set()
    parts=["<section class='box'><h2 style='margin-top:0'>Best-known fragrances to look for</h2>",
           "<p>Only the bottles in the grid have a price we checked. The other fragrances below are here so you can tell them apart. This page does not assign them a price.</p>"]
    for item in guide["known"]:
        title=e(item["name"])
        did=(item.get("deal_id") or "").strip()
        if did:
            owner=next((canon(d["brand"]) for d in deals if d["id"]==did), None)
            if owner and owner!=b:
                raise SystemExit(f"{b}: {did} belongs to {owner}")
            d=by_id.get(did)
            if d is None:
                print(f"brand guide: {b} names {did}, which is not in today's deals")
            else:
                if did in seen:
                    raise SystemExit(f"{b}: {did} is listed twice")
                seen.add(did)
                href=f"{PREFIX}/fragrance/{frag_slug(d)}/"
                title=f"<a href='{href}'>{e(item['name'])}</a>"
        parts.append(f"<h3>{title}</h3><p>{e(item['text'])}</p>")
    parts.append("</section>")
    return "".join(parts)
def _related_html(b, ds):
    seen=set(); rounds=[]
    for d in ds:
        for r in roundups_of(d):
            if r["slug"] in seen: continue
            seen.add(r["slug"]); rounds.append(r)
    seen=set(); comps=[]
    for d in ds:
        for v in vs_of(d):
            if v["slug"] in seen: continue
            seen.add(v["slug"]); comps.append(v)
    if not rounds and not comps: return ""
    parts=["<section class='box'><h2 style='margin-top:0'>Comparisons and roundups</h2>",
           f"<p>These pages already include a {e(b)} bottle from the deals we checked.</p>"]
    if comps:
        parts.append("<h3>Side-by-side comparisons</h3><div class='chips'>"+"".join(
            f"<a href='{PREFIX}/vs/{v['slug']}/'>{e(v['title'])}</a>" for v in comps)+"</div>")
    if rounds:
        parts.append("<h3>Roundups that include this brand</h3><div class='chips'>"+"".join(
            f"<a href='{PREFIX}/best/{r['slug']}/'>{e(r['title'])}</a>" for r in rounds)+"</div>")
    parts.append("</section>")
    return "".join(parts)
def _faq_parts(faqs):
    qs=[(f["q"].strip(), f["a"].strip()) for f in faqs]
    html_s="<section class='box'><h2 style='margin-top:0'>FAQ</h2>"+"".join(
        f"<h3>{e(q)}</h3><p>{e(a)}</p>" for q,a in qs)+"</section>"
    ld={"@context":"https://schema.org","@type":"FAQPage","mainEntity":[
        {"@type":"Question","name":q,"acceptedAnswer":{"@type":"Answer","text":a}} for q,a in qs]}
    return html_s, ld
def _hub_links(spec):
    best={r["slug"] for r in ROUNDUPS}
    out=[]
    for link in spec.get("links") or []:
        href=link.get("href") or ""
        label=link.get("label") or ""
        if not href.startswith("/") or not label.strip():
            raise SystemExit(f"brand hub link needs an href and a label: {href}")
        if href.startswith("/best/"):
            slug_s=href.strip("/").split("/")[-1]
            if slug_s not in best:
                print(f"brand hub: skipping {href}, that roundup is not in this build")
                continue
        elif href.strip("/") in ("men","women","unisex"):
            if not any(d.get("gender")==href.strip("/") for d in deals):
                continue
        out.append((href, label.strip()))
    return out
brands=sorted({canon(d["brand"]) for d in deals})
# Houses shoppers already buy, plus the earlier click-through brands.
# The lead Buy is the lowest checked price. The also-popular row, spliced later, links the bottles that have sold.
_BUY_FIRST_BRANDS={"Calvin Klein","Versace","Giorgio Armani","Juicy Couture","Burberry","Hugo Boss","Jean Paul Gaultier","Lancôme","Carolina Herrera","Maison Margiela","Paco Rabanne","Montblanc"}
_PROVEN_BRANDS={"Calvin Klein","Jean Paul Gaultier","Lancôme","Carolina Herrera","Maison Margiela","Paco Rabanne"}
_hub_spec=BRAND_GUIDES.get("hub") or {}
if not isinstance(_hub_spec.get("paragraphs"), list) or len(_hub_spec["paragraphs"])<2:
    raise SystemExit("brand hub guide needs at least two paragraphs")
_reject_invented_prices("brands hub", _hub_spec["paragraphs"])
for b in brands:
    ds=[d for d in deals if canon(d["brand"])==b]
    guide=_brand_guide_or_die(b)
    use_sid("brand", bslug(b))
    def short_nm(d):
        n=fullname(d).replace(b+" ","",1)
        return d['name'] if n in ("Perfume","Cologne","Eau de Toilette","Eau de Parfum") else n  # "Coach Cologne", not "Cologne"
    nm=", ".join(short_nm(d) for d in ds[:2])+(" & more" if len(ds)>2 else "")
    mx=max(d['pct_off'] for d in ds)
    one=ds[0]
    genders={d["gender"] for d in ds}
    kind="Cologne" if genders=={"men"} else "Perfume" if genders=={"women"} else "Fragrance" if genders=={"unisex"} else "Perfume & Cologne"
    if len(ds)==1:
        bm=fit([f"{fullname(one)} {sz(one['size'])} for ${one['price']:.2f} at {one['retailer']}, {one['pct_off']}% off"+(f" the {one['was_label']} price" if one.get('was_label') else f" its ${one['was']:.2f} list price")+f". Our only verified {b} deal today, checked {upd:%b %-d, %Y}.",
                f"{fullname(one)} {sz(one['size'])} for ${one['price']:.2f} at {one['retailer']}, {one['pct_off']}% off. Our only verified {b} deal today, checked {upd:%b %-d}.",
                f"{fullname(one)} {sz(one['size'])}: ${one['price']:.2f} at {one['retailer']}, {one['pct_off']}% off. Checked {upd:%b %-d}."],160)
    else:
        lo_p=lowest_confirmed(ds)['price']; hi_p=max(d['price'] for d in ds)
        bm=fit([
            f"{len(ds)} verified {b} {kind.lower()} deals from ${lo_p:.2f} to ${hi_p:.2f} ({nm}), up to {mx}% off. Checked {upd:%b %-d, %Y}.",
            f"{len(ds)} verified {b} deals from ${lo_p:.2f} ({nm}), up to {mx}% off. Checked {upd:%b %-d, %Y}.",
            f"{len(ds)} verified {b} fragrance deals from ${lo_p:.2f} ({nm}). Authentic, price-checked {upd:%b %-d, %Y}.",
        ],160)
    faq_html, faq_ld=_faq_parts(guide["faqs"])
    lo_price=lowest_confirmed(ds)["price"]
    show=ds
    title_cands=[f"{b} {kind} Deals: From ${lo_price:.2f} ({mx}% Off) | {NAME}",f"{b} {kind} Deals: From ${lo_price:.2f} ({mx}% Off)",f"{b} {kind} Deals: From ${lo_price:.2f}",f"{b} {kind} Deals: Up to {mx}% Off Today | {NAME}",f"{b} {kind} Deals: Up to {mx}% Off Today",f"{b} {kind} Deals: Up to {mx}% Off",f"{b} Fragrance Deals: Up to {mx}% Off"]
    # The bottles shoppers click through: lead price and Buy before the house essay.
    if b in _BUY_FIRST_BRANDS:
        show=sorted(ds, key=lambda d:(d["price"], -(d.get("pct_off") or 0), d["id"]))
        price=f"${lo_price:.2f}"
        title_cands=[f"Buy {b} {kind}: From {price}", f"Buy {b} Deals: From {price}", f"Buy {b}: From {price}"]
        if b=="Montblanc":
            title_cands=[f"Buy Montblanc Cologne Sale: From {price}", f"Buy Montblanc Cologne Deals: From {price}"]+title_cands
        elif b=="Paco Rabanne":
            title_cands=[f"Buy Paco Rabanne Cologne Sale: From {price}", f"Buy Paco Rabanne Sale Deals: From {price}"]+title_cands
        when=f"{upd:%b %-d, %Y}"
        if len(show)==1:
            one=show[0]
            meta_cands=[
                f"Buy {fullname(one)} {sz(one['size'])} from {price} at {one['retailer']}, {one['pct_off']}% off. Price checked {when}.",
                f"Buy {b} {kind.lower()} from {price}. {fullname(one)} at {one['retailer']}, {one['pct_off']}% off. Price checked {when}.",
                f"Buy {b} from {price} at {one['retailer']}. {one['pct_off']}% off. Price checked {when}.",
            ]
        else:
            meta_cands=[
                f"Buy {b} {kind.lower()} from {price}. {len(show)} checked deals ({nm}), up to {mx}% off. Price checked {when}.",
                f"Buy {b} from {price}. {len(show)} checked deals, up to {mx}% off. Price checked {when}.",
                f"Buy {b} {kind.lower()} from {price}. {len(show)} bottles, up to {mx}% off. Checked {when}.",
            ]
        if b=="Montblanc":
            meta_cands=[
                f"Buy the Montblanc Legend sale from {price}. Legend, Legend Blue, and Legend Spirit when each bottle is in this check. Price checked {when}.",
                f"Buy Montblanc Legend deals from {price}. {len(show)} checked bottles. Price checked {when}.",
            ]+meta_cands
        elif b=="Paco Rabanne":
            meta_cands=[
                f"Buy the Paco Rabanne Invictus sale from {price}. Invictus and the other checked Paco Rabanne bottles. Price checked {when}.",
                f"Buy Paco Rabanne deals from {price}. {len(show)} checked bottles, up to {mx}% off. Price checked {when}.",
            ]+meta_cands
        bm=next((c for c in meta_cands if 70<=len(c)<=160 and c.startswith("Buy ") and f"from {price}" in c), None)
        if not bm:
            raise SystemExit(f"{b}: buying meta does not fit ({[(len(c), c) for c in meta_cands]})")
        body=(f"<h1>{e(b)} deals</h1>"
              +lead_offer(show)
              +("<!--proven-also-->" if b in _PROVEN_BRANDS else "")
              +f"<div class='grid'>{''.join(card(d) for d in show)}</div>"
              +f"<section class='box'><h2 style='margin-top:0'>The house and its scent style</h2>{''.join(f'<p>{e(p)}</p>' for p in guide['intro'])}</section>"
              +_known_html(b, show, guide)
              +f"<section class='box'><h2 style='margin-top:0'>Which one to gift</h2>{''.join(f'<p>{e(p)}</p>' for p in guide['choose'])}{_dept_line(show)}</section>"
              +BRAND_GIFT_MARK+_related_html(b, show)+faq_html+BREVO_FORM)
    else:
        body=(f"<h1>{e(b)} deals</h1><p class='sub'>checked {upd_h}</p>"
              +f"<section class='box'><h2 style='margin-top:0'>The house and its scent style</h2>{''.join(f'<p>{e(p)}</p>' for p in guide['intro'])}</section>"
              +f"<div class='grid'>{''.join(card(d) for d in ds)}</div>"
              +_known_html(b, ds, guide)
              +f"<section class='box'><h2 style='margin-top:0'>Which one to gift</h2>{''.join(f'<p>{e(p)}</p>' for p in guide['choose'])}{_dept_line(ds)}</section>"
              +BRAND_GIFT_MARK+_related_html(b, ds)+faq_html+BREVO_FORM)
    title=fit(title_cands)
    if b in _BUY_FIRST_BRANDS:
        if len(title)>60 or not title.startswith("Buy ") or f"From ${lo_price:.2f}" not in title:
            raise SystemExit(f"{b}: title is {len(title)} chars or misses Buy / from-price ({title})")
    page(f"brands/{bslug(b)}/index.html", title, bm, body, [itemlist(show, b+" deals"), faq_ld])
_brand_mx=max(d["pct_off"] for d in deals)
_brand_lo=lowest_confirmed(deals)["price"]
_hub_paras="".join(f"<p>{e(p)}</p>" for p in _hub_spec["paragraphs"])
_hub_chips="".join(f"<a href='{PREFIX}{href}'>{e(label)}</a>" for href,label in _hub_links(_hub_spec))
_hub_body=(f"<h1>Deals by brand</h1><section class='box'><h2 style='margin-top:0'>How to use this list</h2>{_hub_paras}"
           +(f"<p class='chips'>{_hub_chips}</p>" if _hub_chips else "")
           +"</section><div class='chips'>"+"".join(f"<a href='{PREFIX}/brands/{bslug(b)}/'>{e(b)}</a>" for b in brands)+"</div>")
page("brands/index.html",fit([f"Fragrance Deals by Brand: From ${_brand_lo:.2f} ({_brand_mx}% Off) | {NAME}",f"Fragrance Deals by Brand: From ${_brand_lo:.2f} ({_brand_mx}% Off)",f"Fragrance Deals by Brand: From ${_brand_lo:.2f}",f"Fragrance Deals by Brand: Up to {_brand_mx}% Off Today",f"{len(brands)} Brands on Sale: Up to {_brand_mx}% Off"]),
 fit([f"{len(brands)} designer brands with checked deals from ${_brand_lo:.2f}, up to {_brand_mx}% off, including {', '.join(brands[:3])}. Authorized retailers. Checked {upd:%b %-d, %Y}.",
      f"{len(brands)} designer brands on sale, from ${_brand_lo:.2f}, up to {_brand_mx}% off. Including {', '.join(brands[:3])}. Checked {upd:%b %-d, %Y}.",
      f"{len(brands)} designer brands with checked perfume and cologne deals, including {', '.join(brands[:3])}. Authorized retailers only, prices checked daily."],160),
 _hub_body)
page("sponsor/index.html",f"Advertise on {NAME}: Featured Fragrance Deals","Reach shoppers ready to buy designer perfume and cologne: featured deal spots, Friday newsletter sponsorships and dupe spotlights, always labeled Sponsored.",
 f"""<h1>Feature your fragrance brand</h1><p class='sub'>Put your scent in front of shoppers who are ready to buy.</p>
<div class='box'><h2 style='margin-top:0'>Options</h2><ul><li><b>Featured deal</b> — pinned at the top of the homepage for 7 days, clearly labeled "Sponsored".</li>
<li><b>Newsletter sponsor</b> — one slot in the Friday deals email.</li><li><b>Dupe spotlight</b> — your house featured on the dupes directory (must be an original composition, not a counterfeit).</li></ul>
<p>Rules: authentic products only, every sponsored placement labeled, no fake reviews.</p>
<p>Contact: <a href="mailto:hello@scentdealsdaily.com">hello@scentdealsdaily.com</a> (pricing on request).</p></div>""")
page("disclosure/index.html",fit(["Affiliate Disclosure: Commissions at No Extra Cost",f"Affiliate Disclosure | {NAME}"]),"How ScentDealsDaily earns money: retailer affiliate commissions at no extra cost to you and clearly labeled sponsored spots. Deals are always ranked by % off.",
 """<h1>Affiliate disclosure</h1><div class='box'><p>We may earn a commission when you buy through our links, at no extra cost to you.</p>
<p>Some links on this site are affiliate links, including links to Perfumania, FragranceShop, FragranceNet, eCosmetics, and HottPerfume. If you buy through them, we may earn a commission at no extra cost to you. This never changes which deals we list. When the same sealed bottle is in stock at more than one of FragranceShop, Perfumania, and FragranceNet and the higher price is within 5% of the cheapest, the buy button goes to the higher-commission store. A wider gap keeps the lower price. eCosmetics is the buy button only when its price is lower than every other store on that bottle and size. A higher eCosmetics price is listed beside the others. HottPerfume pays 12.5%. It is the buy button when its price is equal to or lower than the other stores on that bottle and size. A higher HottPerfume price is listed beside the others. HottPerfume's suggested retail price is not shown as a was price. The other stores are noted beside the button.</p>
<p>Men's cologne gift pages may include a sponsored link to Simpletics, a men's hair-styling kit (sea salt spray, texture powder, and hair clay). That link is labeled Sponsored. It does not change the fragrance prices.</p>
<p>As an Amazon Associate we may earn from qualifying purchases (once enrolled). Sponsored placements are always labeled "Sponsored".</p>
<p>"Was" prices are the retailer's own listed compare-at / retail price at the time we checked. Prices and stock change; always confirm at checkout.</p></div>""")
page("about/index.html", fit(["About ScentDealsDaily: How Prices Are Checked", "About ScentDealsDaily"]),
 fit([
    "ScentDealsDaily is an independent deal site. We read prices on Perfumania, FragranceShop, FragranceNet, and HottPerfume pages, and from the eCosmetics catalog. Affiliate commissions do not change the price, and we do not invent one.",
    "Independent deal site. Prices are read on the retailers' own pages. We may earn an affiliate commission and we do not invent a price.",
 ], 160),
 f"""<h1>About ScentDealsDaily</h1>
<div class='box'><p>ScentDealsDaily is an independent deal site. We are not a fragrance house and we do not sell the bottles ourselves.</p>
<p>Each price is read on the retailer's own product page at Perfumania, FragranceShop, FragranceNet, or HottPerfume, or from the eCosmetics catalog for a bottle already listed here. If that source does not show a price, we do not invent one, and the bottle is left off the deal list. A HottPerfume catalog older than three days is not shown as a current price.</p>
<p>Some links are affiliate links. If you buy through one, we may earn a commission at no extra cost to you. That commission does not change the price on the retailer's page, and it does not add a price we did not read there.</p>
<p>The date on a deal is the last time that price was checked. Stock and prices change. Confirm the amount at checkout.</p>
<p><a href='{PREFIX}/how-we-check-prices/'>How we check prices</a> names the stores, the daily schedule, the sellers left out, and what the compare-at price means. <a href='{PREFIX}/guides/fragranceshop-vs-fragrancenet-vs-perfumania/'>FragranceShop, FragranceNet, and Perfumania</a> compares the shipping, returns, and authenticity pages those three stores publish.</p></div>""")
page("privacy/index.html", fit(["Privacy Policy | ScentDealsDaily", "Privacy at ScentDealsDaily"]),
 fit([
    "Email signup goes to Brevo. Analytics use Cloudflare and Google Analytics 4. Affiliate links may set a cookie at the retailer.",
    "How ScentDealsDaily handles email, analytics, and affiliate cookies. Signup uses Brevo. Analytics use Cloudflare and Google Analytics 4.",
 ], 160),
 """<h1>Privacy</h1>
<div class='box'><p>The Friday email signup form is provided by Brevo. The address you submit is sent to Brevo so they can send the confirmation and the weekly note. We do not run that mailing list on this server.</p>
<p>A bottle page can also take a free price-drop alert. That form sends the email, the bottle, and the target price to Brevo. Brevo sends the confirmation, then a note when that bottle is at or below the target. We do not run that list on this server.</p>
<p>Page analytics are provided by Cloudflare Web Analytics and Google Analytics 4. Cloudflare receives the usual request data for that beacon. Google Analytics 4 measures page views and outbound retailer clicks, and may set analytics cookies.</p>
<p>A buy button leaves this site for a retailer. That retailer, and the affiliate network in front of it, may set a cookie so a purchase can be credited. Those cookies are theirs. We do not sell personal information.</p>
<p>Questions: <a href="mailto:hello@scentdealsdaily.com">hello@scentdealsdaily.com</a>.</p></div>""")
open(f"{OUT}/style.css","w").write(CSS)
if CUSTOM_DOMAIN: open(f"{OUT}/CNAME","w").write(CUSTOM_DOMAIN+"\n")
open(f"{OUT}/robots.txt","w").write(
    "User-agent: *\nAllow: /\n"
    "Disallow: /go/\nDisallow: /out/\nDisallow: /redirect/\nDisallow: /r/\n\n"
    f"Sitemap: {BASE}{PREFIX}/sitemap.xml\n")
write_sitemap()
use_sid("llms")
def plain_url(url):
    """Retailer or citation URL safe to publish where a bot will fetch every link."""
    return links.retailer_url(url) or url
llms=[f"# {NAME}",f"> Daily-checked discounts on authentic designer fragrances at reputable retailers, plus a cited dupes directory. Last updated {D['updated']}.","",
 "## Late December hubs",
 f"- New Year's Eve fragrance deals: {BASE}{PREFIX}/new-years-eve-fragrance-deals/",
 f"- After-Christmas fragrance deals: {BASE}{PREFIX}/after-christmas-fragrance-deals/",
 f"- Boxing Day fragrance deals: {BASE}{PREFIX}/boxing-day-fragrance-deals/",
 f"- Best sellers: {BASE}{PREFIX}/best-sellers/",
 "",
 "## Today's deals (price USD, size, retailer, % off listed compare-at)"]+[f"- {d['brand']} {d['name']} {d['size']}: ${d['price']:.2f}"+(f" ({unit_pair(d)})" if unit_pair(d) else "")+f" (was ${d['was']:.2f}, -{d['pct_off']}%) at {d['retailer']}: {plain_url(d['url'])}" for d in deals]+["","## Dupes (designer original -> alternative)"]+[f"- {d['original']} -> {d['dupe']}"+(f": ${d['price']:.2f} {d['size']} at {d['retailer']} {plain_url(d['url'])}" if d['price'] else "")+f" (sources: {', '.join(plain_url(s) for s in d['sources'])})" for d in D['dupes']]+["","## Pages",f"- Deals: {BASE}{PREFIX}/",f"- Best sellers: {BASE}{PREFIX}/best-sellers/",f"- Dupes: {BASE}{PREFIX}/dupes/",f"- Fragrance Discount Index: {BASE}{PREFIX}/fragrance-price-index/",f"- Fragrance Discount Index CSV: {BASE}{PREFIX}/fragrance-price-index/fragrance-price-index.csv",f"- Raw data (JSON): {BASE}{PREFIX}/deals.json"]
open(f"{OUT}/llms.txt","w").write("\n".join(llms)+"\n")
json.dump(D,open(f"{OUT}/deals.json","w"))
open(f"{OUT}/.nojekyll","w").write("")
print(len(PAGES),"pages ->",OUT)

def comprows(d):
    """Comparison rows. A missing price is skipped.

    When two approved merchants are within 5%, the higher-commission store is
    first. A wider gap keeps the lower price first. The lowest badge stays on
    the lowest price.
    """
    raw=d.get("comps") if isinstance(d, dict) else None
    if not raw:
        price=_price_of(d) if isinstance(d, dict) else None
        if price is None or not d.get("retailer") or not d.get("url"): return ""
        raw=[{"retailer":d.get("retailer"),"price":price,"url":d.get("url"),"checked":d.get("checked")}]
    cs=[]
    for c in raw:
        if not isinstance(c, dict): continue
        price=c.get("price")
        if isinstance(price, bool) or not isinstance(price, (int, float)) or not c.get("url") or not c.get("retailer"):
            continue
        if not price_is_current(c.get("checked") or d.get("checked")): continue
        cs.append(c)
    if not cs: return ""
    low=min(float(c["price"]) for c in cs)
    preferred=merchants.prefer(cs)
    def rank(c):
        if preferred and c.get("retailer")==preferred.get("retailer") and abs(float(c["price"])-float(preferred["price"]))<0.009:
            return (0, float(c["price"]), c.get("retailer") or "")
        return (1, float(c["price"]), c.get("retailer") or "")
    cs.sort(key=rank)
    def _checked_cell(c):
        cell=e(checked_h(c.get("checked")))
        if row_freshness(c.get("checked") or d.get("checked"))=="note":
            cell+=f"<div class='fresh-note'>last checked {e(checked_date(c.get('checked') or d.get('checked')))}</div>"
        return cell
    return "".join(f"<tr><td>{ext_a(c['url'], e(c['retailer']), placement='table')}{' <span class=badge>lowest</span>' if abs(float(c['price'])-low)<0.009 else ''}</td><td>{e(c.get('size') or d.get('size') or '')}</td><td><b>${float(c['price']):.2f}</b></td><td class=meta>{_checked_cell(c)}</td></tr>" for c in cs)
# ---------- SEO landing pages: one per fragrance deal + one per dupe pair ----------
import hashlib
def faqld(qs): return {"@context":"https://schema.org","@type":"FAQPage","mainEntity":[{"@type":"Question","name":q,"acceptedAnswer":{"@type":"Answer","text":a}} for q,a in qs]}
def faqhtml(qs): return "<section class='box'><h2 style='margin-top:0'>FAQ</h2>"+"".join(f"<h3>{e(q)}</h3><p>{e(a)}</p>" for q,a in qs)+"</section>"
def buy(url,ret, product=""): return ext_a(url, f"Buy at {e(ret)} →", cls="btn", style="max-width:340px", placement="cta", product=product)
# Bottles that already sold at FragranceShop. Names and sizes only; prices stay on the deal.
# La Vie Est Belle is listed in two sizes, and Good Girl Blush is a different bottle,
# so those two pins require the exact name and the size that sold.
_CONVERTER_SPECS=(
    {"brand": "calvin klein", "name_is": "free cologne"},
    {"brand": "jean paul gaultier", "name": "le male le parfum"},
    {"brand": "jean paul gaultier", "name_is": "le male elixir cologne"},
    {"brand": "maison margiela", "name": "afternoon delight"},
    {"brand": "lanc", "name_is": "la vie est belle perfume", "size": "3.4"},
    {"brand": "carolina", "name_is": "good girl perfume", "size": "2.7"},
    {"brand": "maison margiela", "name": "bubble bath"},
    {"brand": "paco", "name": "1 million lucky", "size": "3.4"},
    {"brand": "margiela", "name": "jazz club", "size": "3.4"},
    {"brand": "jean paul gaultier", "name_is": "ultra male cologne"},
    {"brand": "azzaro", "name": "most wanted parfum", "size": "1.7"},
    {"sku": "FS1191490"},
    {"sku": "FS190074"},
    {"brand": "carolina", "name_is": "good girl blush perfume", "size": "2.7"},
    {"sku": "FS42082"},
    {"brand": "juicy", "name": "peace love"},
    {"brand": "burberry", "name_is": "london perfume", "size": "1.0"},
    {"brand": "calvin klein", "name_is": "beauty perfume"},
)
def converter_deals():
    """The proven FragranceShop bottles still in this price check. One row each.

    A bottle that leaves the price check is skipped. Two rows for one spec is a
    bad match and stops the build, so the also-popular links cannot pick the wrong size.
    """
    found=[]
    for spec in _CONVERTER_SPECS:
        hits=[d for d in deals if d.get("retailer")=="FragranceShop" and _fold_match(d, spec) and isinstance(d.get("price"), (int, float)) and not isinstance(d.get("price"), bool)]
        label=spec.get("name_is") or spec.get("name") or spec.get("brand")
        if len(hits)>1:
            raise SystemExit(f"proven FragranceShop bottle {label}: {len(hits)} rows, need one")
        if not hits:
            print(f"converter not in today's FragranceShop deals: {label}")
            continue
        found.append(hits[0])
    return found
_CONVERTERS=converter_deals()
# Top-commission pages that should link the other proven sellers even when this bottle is not the FragranceShop button.
_SID_ALSO=frozenset({
    "fs-armani-acqua-di-gio-profondo-edp-6-7",
    "giorgio-armani-acqua-di-gio-eau-de-toilette-cologne-for-men",
    "valentino-donna-born-in-roma-perfume-eau-de-parfum-for-women",
    "fs-ch-good-girl-blush-edp-2-7",
    "fs-ch-good-girl-edp-5-1",
    "fs-ch-good-girl-edp-2-7",
    "fs-jpg-le-male-elixir-parfum-4-2",
})
def _kept_proven_offers():
    """Proven bottles priced only from the HottPerfume catalog. A missing catalog is an empty list."""
    cached=getattr(_kept_proven_offers, "_rows", None)
    if cached is not None:
        return cached
    rows=[]
    try:
        import hottperfume
        live={frag_slug(d) for d in deals if d.get("brand") and d.get("name")}
        for spec, offer in hottperfume.page_fills(deals, live):
            if not isinstance(spec, dict) or spec.get("id") not in PROVEN_IDS:
                continue
            price=offer.get("price") if isinstance(offer, dict) else None
            if isinstance(price, bool) or not isinstance(price, (int, float)) or price<=0 or not offer.get("url"):
                continue
            rows.append({
                "id": spec.get("id") or "",
                "slug": spec.get("slug") or "",
                "brand": spec.get("brand") or "",
                "name": spec.get("name") or "",
                "size": spec.get("size") or offer.get("size") or "",
                "type": spec.get("type") or "",
                "gender": spec.get("gender") if spec.get("gender") in ("men","women","unisex") else "",
                "price": round(float(price), 2),
                "retailer": "HottPerfume",
                "url": offer.get("url"),
                "checked": offer.get("checked") or "",
            })
    except Exception as exc:
        print(f"also popular: kept prices skipped: {exc}")
    _kept_proven_offers._rows=rows
    return rows
def _also_targets():
    """Proven sellers still priced. A bottle whose button moved off FragranceShop stays on the list."""
    rows=list(_CONVERTERS)
    seen={d.get("id") for d in rows}
    for d in deals:
        if d.get("id") in seen or d.get("id") not in PROVEN_IDS:
            continue
        if d.get("in_stock") is False or not price_is_current(d.get("checked")):
            continue
        price=d.get("price")
        if isinstance(price, bool) or not isinstance(price, (int, float)) or price<=0:
            continue
        rows.append(d)
        seen.add(d.get("id"))
    for d in _kept_proven_offers():
        if d.get("id") not in seen:
            rows.append(d)
            seen.add(d.get("id"))
    return rows
def _also_href(other):
    slug_s=other.get("slug") if isinstance(other.get("slug"), str) and other.get("slug") else ""
    if not slug_s and other.get("brand") and other.get("name"):
        slug_s=frag_slug(other)
    if not slug_s:
        return ""
    return f"{PREFIX}/fragrance/{slug_s}/"
def also_popular(d):
    """Deal-page links to the other bottles that already sold. Internal pages only."""
    try:
        targets=_also_targets()
    except Exception as exc:
        print(f"also popular skipped: {exc}")
        return ""
    if d.get("id") not in {x.get("id") for x in targets} and d.get("id") not in _SID_ALSO:
        return ""
    bits=[]
    for other in targets:
        if other.get("id")==d.get("id"): continue
        price=other.get("price")
        if isinstance(price, bool) or not isinstance(price, (int, float)): continue
        href=_also_href(other)
        if not href: continue
        bits.append(f"<a href='{href}'>{e(fullname(other))}</a> · ${float(price):.2f}")
    hub = {
        "fs-mm-jazz-club-edt-3-4": ("/maison-margiela-replica-jazz-club-deals/", "All Jazz Club deals"),
        "fs-mm-afternoon-delight-edt-3-4": ("/maison-margiela-replica-afternoon-delight-deals/", "All Afternoon Delight deals"),
        "the-most-wanted-parfum-cologne": ("/azzaro-the-most-wanted-deals/", "All Most Wanted deals"),
        "fs-azzaro-most-wanted-parfum-3-4": ("/azzaro-the-most-wanted-deals/", "All Most Wanted deals"),
        "fs-azzaro-most-wanted-intense-edp-3-4": ("/azzaro-the-most-wanted-deals/", "All Most Wanted deals"),
        "fs-paco-1-million-lucky-edt-3-4": ("/paco-rabanne-1-million-lucky-deals/", "All 1 Million Lucky deals"),
        "fs-ch-good-girl-blush-edp-2-7": ("/carolina-herrera-good-girl-deals/", "All Good Girl deals"),
        "fs-ch-good-girl-edp-5-1": ("/carolina-herrera-good-girl-deals/", "All Good Girl deals"),
        "fs-ch-good-girl-edp-2-7": ("/carolina-herrera-good-girl-deals/", "All Good Girl deals"),
        "fs-jpg-le-male-elixir-parfum-4-2": ("/jean-paul-gaultier-le-male-deals/", "All Le Male deals"),
        "fs-montblanc-legend-edt-6-7": ("/montblanc-legend-deals/", "All Montblanc Legend deals"),
        "fs-montblanc-legend-blue-edp-1": ("/montblanc-legend-deals/", "All Montblanc Legend deals"),
        "legend-spirit-eau-de-toilette-spray-for-men-by-montblanc": ("/montblanc-legend-deals/", "All Montblanc Legend deals"),
        "fs-paco-invictus-edt-3-4": ("/paco-rabanne-invictus-deals/", "All Invictus deals"),
        "giorgio-armani-acqua-di-gio-eau-de-toilette-cologne-for-men": ("/best/acqua-di-gio-deal/", "Acqua di Gio deal"),
        "fs-armani-acqua-di-gio-profondo-edp-6-7": ("/best/acqua-di-gio-deal/", "Acqua di Gio deal"),
    }.get(d.get("id"))
    built_best={r["slug"] for r in ROUNDUPS}
    if hub and hub[0].startswith("/best/") and hub[0].strip("/").split("/")[-1] not in built_best:
        hub=None
    if hub and (hub[0].startswith("/best/") or hub[0]=="/jean-paul-gaultier-le-male-deals/" or _winner_line_priced(hub[0])):
        bits.append(f"<a href='{PREFIX}{hub[0]}'>{e(hub[1])}</a>")
    if not bits: return ""
    return "<div class='also'>also popular: "+" · ".join(bits)+"</div>"
def proven_also_html():
    """Every bottle that has sold, at the price in deals.json. Internal links only."""
    if len(_CONVERTERS)<2: return ""
    bits=[f"<a href='{PREFIX}/fragrance/{frag_slug(other)}/'>{e(fullname(other))}</a> · ${other['price']:.2f}" for other in _CONVERTERS]
    return "<div class='also'>also popular: "+" · ".join(bits)+"</div>"
def splice_proven_also():
    """Brand and gender pages: the also-popular row sits under the lead Buy and above the first photo."""
    row=proven_also_html()
    if not row:
        raise SystemExit("also popular: the proven bottles are not in today's deals")
    targets=[f"brands/{bslug(b)}/index.html" for b in sorted(_PROVEN_BRANDS)]
    targets += ["men/index.html","women/index.html","unisex/index.html"]
    for rel in targets:
        fp=f"{OUT}/{rel}"
        if not os.path.isfile(fp):
            print(f"also popular: {rel} was not built, skipped")
            continue
        text=open(fp, encoding="utf-8").read()
        if text.count("<!--proven-also-->")!=1:
            raise SystemExit(f"{rel}: expected one also-popular marker")
        text=text.replace("<!--proven-also-->", row, 1)
        lead_at=text.find("class='lead-offer'")
        row_at=text.find("also popular:")
        img_at=_photo_at(text, lead_at)
        if lead_at<0 or row_at<lead_at or img_at<0 or row_at>img_at:
            raise SystemExit(f"{rel}: also popular is not between the Buy button and the photo")
        for other in _CONVERTERS:
            href=f"{PREFIX}/fragrance/{frag_slug(other)}/"
            block=text[row_at:row_at+4000]
            if href not in block or f"${other['price']:.2f}" not in block:
                raise SystemExit(f"{rel}: also popular is missing {other['id']} at ${other['price']:.2f}")
        open(fp, "w", encoding="utf-8").write(text)
        print(f"also popular: {rel}")
splice_proven_also()
def seller_line(d):
    """Proven FragranceShop sellers and the closest bottles still in the price check.

    Le Beau is a different Jean Paul Gaultier line, so it stays off the Le Male row.
    Every Lancôme and Carolina Herrera deal page uses the same price-and-Buy fold,
    including the sizes that have not sold yet. A bottle that leaves deals.json
    leaves this row on the next rebuild.
    """
    brand, name, _size=_fold_blob(d)
    if brand=="calvin klein": return "ck"
    if brand=="maison margiela" and "replica" in name: return "replica"
    if brand=="jean paul gaultier" and ("le male" in name or "ultra male" in name): return "le-male"
    if brand=="azzaro" and "most wanted" in name: return "azzaro-wanted"
    if "black opium" in name: return "ysl-black-opium"
    if brand=="lancome": return "lancome"
    if brand=="carolina herrera": return "carolina"
    if brand=="paco rabanne": return "paco"
    if d.get("id")=="peace-love-juicy-couture-by-juicy-couture-for-women-edp-spray": return "juicy-peace"
    if d.get("id")=="burberry-london-perfume-eau-de-parfum-for-women": return "burberry-london"
    return ""
def seller_short(d):
    full=fullname(d)
    for prefix in ("Calvin Klein ", "Jean Paul Gaultier ", "Maison Margiela ", "Lancôme ", "Lancome ", "Carolina Herrera ", "Paco Rabanne "):
        if full.startswith(prefix): return full[len(prefix):]
    return full
def seller_label(d):
    short=seller_short(d)
    exact={
        "peace-love-juicy-couture-by-juicy-couture-for-women-edp-spray": "Peace Love Perfume",
        "burberry-london-perfume-eau-de-parfum-for-women": "Burberry London",
        "the-most-wanted-parfum-cologne": "Most Wanted Parfum",
        "fs-azzaro-most-wanted-parfum-3-4": "Most Wanted Parfum 3.4 oz",
        "fs-azzaro-most-wanted-intense-edp-3-4": "Most Wanted Intense",
        "fs-ch-good-girl-blush-edp-2-7": "Good Girl Blush",
        "fs-ysl-black-opium-edp-1-6": "Black Opium",
        "fs-ysl-black-opium-edp-3-0": "Black Opium 3.0 oz",
        "calvin-klein-beauty-perfume-eau-de-parfum-for-women": "CK Beauty Perfume",
        "fs-jpg-ultra-male-edt-4-2": "Ultra Male",
    }
    if d.get("id") in exact: return exact[d["id"]]
    if seller_line(d)=="ck" and not short.lower().startswith("ck"): return "CK "+short
    return short
# Deal pages that have already sold. Extra FAQ copy stays on these ids.
# Notes in PROVEN_COPY are the brand-guide lines already stored in this repo.
PROVEN_IDS=frozenset({
    "calvin-klein-free-mens-eau-de-toilette-spray",
    "fs-jpg-le-male-le-parfum-4-2",
    "fs-jpg-le-male-elixir-parfum-4-2",
    "fs-mm-afternoon-delight-edt-3-4",
    "fs-lancome-la-vie-est-belle-edp-3-4",
    "fs-ch-good-girl-edp-2-7",
    "fs-mm-bubble-bath-edt-3-4",
    "fs-paco-1-million-lucky-edt-3-4",
    "fs-mm-jazz-club-edt-3-4",
    "fs-jpg-ultra-male-edt-4-2",
    "the-most-wanted-parfum-cologne",
    "fs-azzaro-most-wanted-parfum-3-4",
    "fs-azzaro-most-wanted-intense-edp-3-4",
    "fs-ch-good-girl-blush-edp-2-7",
    "fs-ysl-black-opium-edp-1-6",
    "fs-ysl-black-opium-edp-3-0",
    "peace-love-juicy-couture-by-juicy-couture-for-women-edp-spray",
    "burberry-london-perfume-eau-de-parfum-for-women",
    "calvin-klein-beauty-perfume-eau-de-parfum-for-women",
})
PROVEN_COPY={
    "fs-jpg-le-male-le-parfum-4-2": {
        "short": "Le Male Le Parfum",
        "size_note": "The original Le Male eau de toilette is not in this price check, so this page does not price it. Ultra Male is the sweeter eau de toilette in the line. Elixir is the parfum.",
        "smell": "The stored brand copy calls Le Male mint and vanilla, and it calls Le Male Le Parfum and Le Male Elixir the stronger versions of that line. Ultra Male is the sweeter flanker. That copy does not split a separate note pyramid for Le Parfum versus Elixir.",
        "occasion": "Buy this when the gift is the stronger Le Male, not Le Beau. Le Beau is coconut and tonka and stays off the Le Male list. A boxed Jean Paul Gaultier set is not this 4.2 oz bottle.",
        "set_q": "Is there a Le Male Le Parfum gift set on this page?",
        "set_a": "No. This page is the 4.2 oz bottle. A boxed Jean Paul Gaultier set stays on the gift-set guides, and it is not automatically Le Male Le Parfum.",
        "links": (
            ("/best/le-male-le-parfum-alternatives/", "Le Male Le Parfum alternatives"),
            ("/vs/le-male-le-parfum-vs-elixir/", "Le Male Le Parfum vs Elixir"),
            ("/best/mens-fragrances-under-100/", "Men's fragrances under $100"),
            ("/best/long-lasting-cologne-deals/", "Long-lasting men's cologne deals"),
            ("/best/le-male-le-parfum-deal/", "Le Male Le Parfum deal"),
            ("/best/le-male-elixir-deal/", "Le Male Elixir deal"),
            ("/gifts/le-male-le-parfum-or-elixir/", "Le Male Le Parfum or Elixir"),
            ("/best/jazz-club-deal/", "Jazz Club deal"),
            ("/best/cyber-monday-cologne-deal/", "Cyber Monday cologne deal"),
            ("/gifts/christmas-cologne-gifts-for-dad-under-100/", "Christmas cologne for dad under $100"),
            ("/gifts/best-selling-mens-cologne-black-friday/", "Best-selling men's cologne for Black Friday"),
            ("/gifts/cologne-gifts-for-him-under-100/", "Cologne gifts for him under $100"),
            ("/best/ultra-male-deal/", "Ultra Male deal"),
            ("/gifts/cyber-monday-famous-fragrance-deals/", "Cyber Monday famous fragrance deals"),
            ("/gifts/le-male-christmas-gifts/", "Le Male cologne gifts"),
            ("/gifts/cologne-gifts-for-husband-under-100/", "Cologne gifts for husband under $100"),
            ("/gifts/best-selling-fragrance-deals-this-week/", "Best-selling fragrance deals this week"),
            ("/jean-paul-gaultier-le-male-deals/", "All Le Male deals"),
            ("/black-friday/jean-paul-gaultier/", "Jean Paul Gaultier Black Friday deals"),
        ),
    },
    "fs-jpg-le-male-elixir-parfum-4-2": {
        "short": "Le Male Elixir",
        "size_note": "The retailer lists this bottle as a 4.2 oz parfum. Le Male Le Parfum is the eau de parfum intense. Ultra Male is the sweeter eau de toilette. The original Le Male eau de toilette is not in this price check.",
        "smell": "The stored brand copy calls Le Male mint and vanilla, and it calls Le Male Le Parfum and Le Male Elixir the stronger versions of that line. Ultra Male is the sweeter flanker. That copy does not split a separate note pyramid for Elixir versus Le Parfum.",
        "occasion": "Buy this when the gift is the Elixir parfum, not Le Beau. Le Beau is coconut and tonka and stays off the Le Male list. A boxed Jean Paul Gaultier set is not this 4.2 oz bottle.",
        "set_q": "Is there a Le Male Elixir gift set on this page?",
        "set_a": "No. This page is the 4.2 oz bottle. A boxed Jean Paul Gaultier set stays on the gift-set guides, and it is not automatically Le Male Elixir.",
        "links": (
            ("/best/le-male-elixir-deal/", "Le Male Elixir deal"),
            ("/best/le-male-le-parfum-deal/", "Le Male Le Parfum deal"),
            ("/vs/le-male-le-parfum-vs-elixir/", "Le Male Le Parfum vs Elixir"),
            ("/gifts/le-male-le-parfum-or-elixir/", "Le Male Le Parfum or Elixir"),
            ("/best/ultra-male-deal/", "Ultra Male deal"),
            ("/best/acqua-di-gio-deal/", "Acqua di Gio deal"),
            ("/jean-paul-gaultier-le-male-deals/", "All Le Male deals"),
            ("/black-friday/jean-paul-gaultier/", "Jean Paul Gaultier Black Friday deals"),
            ("/cyber-monday-fragrance-deals/", "Cyber Monday fragrance deals"),
        ),
    },
    "fs-lancome-la-vie-est-belle-edp-3-4": {
        "short": "La Vie Est Belle",
        "size_note": "The 1.0 oz is the same eau de parfum when it is in the check. Poeme and Idôle are other Lancôme perfumes, not other sizes of this one.",
        "smell": "Pear, iris, jasmine, and orange blossom, with praline, vanilla, and tonka. A sweet floral gourmand. Poeme is a fuller floral and less of a dessert. Donna Born in Roma and Eilish are other sweet perfumes in the check, not the same smell.",
        "occasion": "The stored copy calls this the safer famous gift for someone who likes sweet perfume. A boxed La Vie Est Belle set is a different product and stays on the gift-set guides.",
        "set_q": "Is the La Vie Est Belle gift set the same as this 3.4 oz bottle?",
        "set_a": "No. A boxed set is a different product. This page is the 3.4 oz eau de parfum. Boxed sets stay on the gift-set guides.",
        "links": (
            ("/lancome-la-vie-est-belle-deals/", "All La Vie Est Belle deals"),
            ("/best/la-vie-est-belle-alternatives/", "La Vie Est Belle alternatives"),
            ("/best/womens-perfumes-under-100/", "Women's perfumes under $100"),
            ("/vs/la-vie-est-belle-vs-donna-born-in-roma/", "La Vie Est Belle vs Donna Born in Roma"),
            ("/vs/eilish-vs-la-vie-est-belle/", "Eilish vs La Vie Est Belle"),
            ("/best/la-vie-est-belle-deal/", "La Vie Est Belle deal"),
            ("/gifts/la-vie-est-belle-black-friday-deal/", "La Vie Est Belle Black Friday deal"),
            ("/vs/la-vie-est-belle-vs-good-girl/", "Good Girl vs La Vie Est Belle"),
            ("/gifts/cyber-monday-womens-perfume-under-100/", "Cyber Monday women's perfume under $100"),
            ("/best/good-girl-deal/", "Good Girl deal"),
            ("/best/black-opium-deal/", "Black Opium deal"),
            ("/gifts/best-selling-perfume-deals-black-friday/", "Best-selling perfume deals this Black Friday"),
            ("/gifts/la-vie-est-belle-christmas-gifts/", "La Vie Est Belle Christmas gift deals"),
            ("/gifts/perfume-gifts-for-wife-under-100/", "Perfume gifts for wife under $100"),
            ("/gifts/best-selling-fragrance-deals-this-week/", "Best-selling fragrance deals this week"),
            ("/black-friday/lancome/", "Lancôme Black Friday deals"),
        ),
    },
    "fs-ch-good-girl-edp-2-7": {
        "short": "Good Girl",
        "size_note": "Very Good Girl and Good Girl Blush are flankers, not other sizes of this bottle. Bad Boy is a men's cologne and stays off this page.",
        "smell": "Almond, jasmine, tonka, and cocoa. The stiletto-bottle original. Blush is the lighter, fruitier flanker. Very Good Girl is the red-berry floral flanker. They are not the same perfume.",
        "occasion": "Give this when the person wants the original cocoa-and-jasmine perfume. Give Blush or Very Good Girl only when they named that flanker. A Good Girl mini set is a boxed set, not this bottle.",
        "set_q": "Is the Good Girl mini set on this page?",
        "set_a": "No. A boxed mini set stays on the gift-set guides. This page is the 2.7 oz eau de parfum.",
        "links": (
            ("/carolina-herrera-good-girl-deals/", "All Good Girl deals"),
            ("/best/good-girl-deal/", "Good Girl deal"),
            ("/best/good-girl-blush-deal/", "Good Girl Blush deal"),
            ("/vs/la-vie-est-belle-vs-good-girl/", "Good Girl vs La Vie Est Belle"),
            ("/gifts/cyber-monday-womens-perfume-under-100/", "Cyber Monday women's perfume under $100"),
            ("/best/good-girl-alternatives/", "Good Girl alternatives"),
            ("/best/womens-perfumes-under-100/", "Women's perfumes under $100"),
            ("/best/la-vie-est-belle-alternatives/", "La Vie Est Belle alternatives"),
            ("/best/black-opium-deal/", "Black Opium deal"),
            ("/gifts/best-selling-perfume-deals-black-friday/", "Best-selling perfume deals this Black Friday"),
            ("/gifts/good-girl-black-friday-deal/", "Good Girl Black Friday deal"),
            ("/gifts/good-girl-perfume-gift-deals/", "Good Girl perfume sale deals"),
            ("/gifts/perfume-gifts-for-wife-under-100/", "Perfume gifts for wife under $100"),
            ("/gifts/best-selling-fragrance-deals-this-week/", "Best-selling fragrance deals this week"),
            ("/black-friday/carolina-herrera/", "Carolina Herrera Black Friday deals"),
        ),
    },
    "fs-mm-bubble-bath-edt-3-4": {
        "short": "Replica Bubble Bath",
        "size_note": "The retailer lists this bottle as a 3.4 oz eau de toilette, unisex. Afternoon Delight and Jazz Club are other Replica scents, not other sizes.",
        "smell": "Soap, lavender, and clean musk, meant to smell like a warm bath. It is not Jazz Club, which is tobacco, rum, and vanilla. It is not Afternoon Delight, which is madeleine and vanilla.",
        "occasion": "Give this to someone who wants clean and soapy. Give Afternoon Delight for vanilla and a bakery note. Give Jazz Club for a smoky evening scent.",
        "set_q": "Is Replica Bubble Bath an eau de parfum?",
        "set_a": "No. The retailer lists Bubble Bath, Afternoon Delight, and Jazz Club as eau de toilette. This page is the 3.4 oz Bubble Bath bottle.",
        "links": (
            ("/best/afternoon-delight-deal/", "Afternoon Delight deal"),
            ("/best/maison-margiela-replica-scents/", "Best Replica scents"),
            ("/gifts/replica-christmas-gifts/", "Replica Christmas fragrance deals"),
            ("/gifts/best-selling-fragrance-deals-this-week/", "Best-selling fragrance deals this week"),
            ("/black-friday/maison-margiela/", "Maison Margiela Black Friday deals"),
        ),
    },
    "fs-mm-afternoon-delight-edt-3-4": {
        "short": "Replica Afternoon Delight",
        "size_note": "The retailer lists this bottle as a 3.4 oz eau de toilette, unisex. Bubble Bath and Jazz Club are other Replica scents, not flankers of this one.",
        "smell": "Maison Margiela's Afternoon Delight page describes the uplifting aroma of warm madeleines, the creamy and woody notes of sandalwood, and Madagascan vanilla pod. It is not Jazz Club, and it is not Bubble Bath.",
        "occasion": "Give this to someone who wants vanilla and a bakery note. Bubble Bath is the clean soapy one. Jazz Club is tobacco and rum.",
        "set_q": "Does Afternoon Delight smell like Bubble Bath?",
        "set_a": "No. Maison Margiela describes Afternoon Delight as warm madeleines, sandalwood, and Madagascan vanilla pod. Bubble Bath is a different Replica eau de toilette. This page does not copy Bubble Bath's notes onto Afternoon Delight.",
        "links": (
            ("/maison-margiela-replica-afternoon-delight-deals/", "All Afternoon Delight deals"),
            ("/best/afternoon-delight-deal/", "Afternoon Delight deal"),
            ("/gifts/afternoon-delight-good-girl-gift/", "Afternoon Delight, Good Girl, and La Vie Est Belle"),
            ("/best/maison-margiela-replica-scents/", "Best Replica scents"),
            ("/best/la-vie-est-belle-alternatives/", "La Vie Est Belle alternatives"),
            ("/gifts/replica-christmas-gifts/", "Replica Christmas fragrance deals"),
            ("/gifts/best-selling-fragrance-deals-this-week/", "Best-selling fragrance deals this week"),
            ("/black-friday/maison-margiela/", "Maison Margiela Black Friday deals"),
        ),
    },
    "fs-paco-1-million-lucky-edt-3-4": {
        "short": "1 Million Lucky",
        "size_note": "The retailer lists this bottle as a 3.4 oz eau de toilette. 1 Million Royal is the parfum flanker in the same family. Invictus is the fresh sporty cologne. Olympéa is the women's perfume. The original 1 Million eau de toilette is a different bottle and is not this page. A boxed mini set stays on the gift-set guides.",
        "smell": "The stored brand copy calls 1 Million sweet, warm, and a little leathery, and it calls 1 Million Lucky and 1 Million Royal flankers in that family. It does not publish a separate note pyramid for Lucky versus Royal. Invictus is the fresh, sporty, aquatic cologne. Olympéa is the salty vanilla women's perfume.",
        "occasion": "Give this when the gift is the sweet 1 Million family. Give Invictus when they want the fresh sporty cologne. Olympéa is the women's perfume and stays off a men's cologne gift.",
        "set_q": "Is the Paco Rabanne mini set the same as this 3.4 oz bottle?",
        "set_a": "No. A boxed mini set stays on the gift-set guides. This page is the 3.4 oz 1 Million Lucky eau de toilette.",
        "links": (
            ("/paco-rabanne-1-million-lucky-deals/", "All 1 Million Lucky deals"),
            ("/best/1-million-lucky-deal/", "1 Million Lucky deal"),
            ("/best/invictus-deal/", "Invictus deal"),
            ("/best/cyber-monday-cologne-deal/", "Cyber Monday cologne deal"),
            ("/gifts/christmas-cologne-gifts-for-dad-under-100/", "Christmas cologne for dad under $100"),
            ("/gifts/paco-rabanne-christmas-gifts/", "Paco Rabanne Christmas gifts"),
            ("/gifts/1-million-christmas-cologne-deals/", "1 Million Christmas cologne deals"),
            ("/gifts/best-selling-cologne-gifts-black-friday/", "Best-selling cologne gifts for Black Friday"),
            ("/gifts/cologne-gifts-for-husband-under-100/", "Cologne gifts for husband under $100"),
            ("/gifts/cologne-gifts-for-boyfriend-under-100/", "Cologne gifts for boyfriend under $100"),
            ("/gifts/best-selling-fragrance-deals-this-week/", "Best-selling fragrance deals this week"),
            ("/black-friday-cologne-deals/", "Black Friday cologne deals"),
            ("/brands/paco-rabanne/", "Paco Rabanne deals"),
            ("/black-friday/paco-rabanne/", "Paco Rabanne Black Friday deals"),
        ),
    },
    "fs-mm-jazz-club-edt-3-4": {
        "short": "Replica Jazz Club",
        "size_note": "The retailer lists this bottle as a 3.4 oz eau de toilette, unisex. Afternoon Delight and Bubble Bath are other Replica scents, not other sizes.",
        "smell": "Maison Margiela's Jazz Club page lists pink pepper essence, primofiore lemon oil, and neroli oil; rum absolute, clary sage oil, and java vetiver oil; and styrax resin, tobacco leaf absolute, and vanilla bean CO2. It is not Afternoon Delight, and it is not Bubble Bath.",
        "occasion": "Give this to someone who wants a smoky evening scent. Give Afternoon Delight for vanilla and a bakery note. Give Bubble Bath for clean and soapy.",
        "set_q": "Is Replica Jazz Club an eau de parfum?",
        "set_a": "No. The retailer lists Jazz Club, Afternoon Delight, and Bubble Bath as eau de toilette. This page is the 3.4 oz Jazz Club bottle.",
        "links": (
            ("/maison-margiela-replica-jazz-club-deals/", "All Jazz Club deals"),
            ("/best/jazz-club-deal/", "Jazz Club deal"),
            ("/best/afternoon-delight-deal/", "Afternoon Delight deal"),
            ("/best/cyber-monday-cologne-deal/", "Cyber Monday cologne deal"),
            ("/vs/jazz-club-vs-bubble-bath/", "Jazz Club vs Bubble Bath"),
            ("/best/maison-margiela-replica-scents/", "Best Replica scents"),
            ("/gifts/replica-christmas-gifts/", "Replica Christmas fragrance deals"),
            ("/gifts/best-selling-cologne-gifts-black-friday/", "Best-selling cologne gifts for Black Friday"),
            ("/gifts/black-friday-best-selling-perfume-gifts/", "Black Friday perfume gifts shoppers bought"),
            ("/gifts/cologne-gifts-for-boyfriend-under-100/", "Cologne gifts for boyfriend under $100"),
            ("/gifts/best-selling-fragrance-deals-this-week/", "Best-selling fragrance deals this week"),
            ("/black-friday/maison-margiela/", "Maison Margiela Black Friday deals"),
        ),
    },
    "calvin-klein-free-mens-eau-de-toilette-spray": {
        "short": "CK Free",
        "size_note": "The retailer lists this bottle as a 3.4 oz eau de toilette. Defy is a different Calvin Klein cologne. CK One is the unisex citrus.",
        "smell": "Juniper, star anise, coffee, Virginia cedar, oak, and patchouli. An aromatic woody men's cologne, not a sweet vanilla.",
        "occasion": "The stored comparison calls it a darker coffee-and-wood cologne for evenings. Defy is the cleaner everyday Calvin Klein. This page is not a gift set.",
        "set_q": "Is CK Free the same as CK One?",
        "set_a": "No. CK Free is a woody men's eau de toilette. CK One is the citrus unisex. Both can be in the same price check, and they are different bottles.",
        "links": (
            ("/best/ck-free-deal/", "CK Free deal"),
            ("/best/cyber-monday-cologne-deal/", "Cyber Monday cologne deal"),
            ("/gifts/christmas-cologne-gifts-for-dad-under-100/", "Christmas cologne for dad under $100"),
            ("/best/mens-fragrances-under-100/", "Men's fragrances under $100"),
            ("/vs/ck-defy-vs-ck-free/", "CK Defy vs CK Free"),
            ("/gifts/calvin-klein-christmas-fragrance-deals/", "Calvin Klein Christmas fragrance deals"),
            ("/black-friday/calvin-klein/", "Calvin Klein Black Friday deals"),
        ),
    },
    "fs-jpg-ultra-male-edt-4-2": {
        "short": "Ultra Male",
        "size_note": "The retailer lists this bottle as a 4.2 oz eau de toilette. Le Male Le Parfum is the eau de parfum intense. Elixir is the parfum. Le Beau is coconut and tonka and stays off this page.",
        "smell": "The stored brand copy calls Ultra Male the sweeter eau de toilette in the Le Male line. It calls Le Male mint and vanilla, and it calls Le Male Le Parfum and Elixir the stronger versions. It does not publish a separate note pyramid for Ultra Male.",
        "occasion": "Buy this when the gift is the sweeter Le Male, not Le Beau. A boxed Jean Paul Gaultier set is not this 4.2 oz bottle.",
        "set_q": "Is there an Ultra Male gift set on this page?",
        "set_a": "No. This page is the 4.2 oz bottle. A boxed set stays on the gift-set guides.",
        "links": (
            ("/best/ultra-male-deal/", "Ultra Male deal"),
            ("/best/le-male-elixir-deal/", "Le Male Elixir deal"),
            ("/best/le-male-le-parfum-deal/", "Le Male Le Parfum deal"),
            ("/gifts/le-male-christmas-gifts/", "Le Male cologne gifts"),
            ("/gifts/cyber-monday-famous-fragrance-deals/", "Cyber Monday famous fragrance deals"),
            ("/jean-paul-gaultier-le-male-deals/", "All Le Male deals"),
            ("/black-friday/jean-paul-gaultier/", "Jean Paul Gaultier Black Friday deals"),
        ),
    },
    "the-most-wanted-parfum-cologne": {
        "short": "The Most Wanted Parfum",
        "size_note": "The retailer lists this bottle as a 1.7 oz parfum. Wanted by Night is a different Azzaro cologne. Stronger With You Intensely is a different house.",
        "smell": "The stored comparison calls The Most Wanted Parfum a three-note parfum of ginger, woods, and bourbon vanilla. It is denser than a citrus opening. Stronger With You Intensely is toffee, cinnamon, and vanilla.",
        "occasion": "Give this when the gift is a warm evening cologne and the person named The Most Wanted. It is not a gift set.",
        "set_q": "Is The Most Wanted Parfum the same as Wanted by Night?",
        "set_a": "No. This page is The Most Wanted Parfum, 1.7 oz. Wanted by Night is a different Azzaro bottle when it is in the price check.",
        "links": (
            ("/azzaro-the-most-wanted-deals/", "All Most Wanted deals"),
            ("/best/most-wanted-parfum-deal/", "The Most Wanted Parfum deal"),
            ("/vs/most-wanted-vs-stronger-with-you/", "Most Wanted vs Stronger With You Intensely"),
            ("/vs/eros-flame-vs-the-most-wanted-parfum/", "Eros Flame vs The Most Wanted Parfum"),
            ("/gifts/christmas-cologne-gifts-for-dad-under-100/", "Christmas cologne for dad under $100"),
            ("/brands/azzaro/", "Azzaro deals"),
        ),
    },
    "peace-love-juicy-couture-by-juicy-couture-for-women-edp-spray": {
        "short": "Peace Love & Juicy Couture",
        "size_note": "The retailer lists this bottle as a 3.4 oz eau de parfum. Viva La Juicy is a different perfume and is not this page.",
        "smell": "The stored gift copy calls it red apple, cassis, and jasmine. A fruity floral. It is not a vanilla gourmand.",
        "occasion": "Give this when the person wants a fruity floral at the checked price. A boxed Juicy Couture set is a different product.",
        "set_q": "Is Viva La Juicy on this page?",
        "set_a": "No. This page is Peace Love & Juicy Couture, the 3.4 oz eau de parfum in the price check.",
        "links": (
            ("/gifts/best-selling-perfume-deals-black-friday/", "Best-selling perfume deals this Black Friday"),
            ("/brands/juicy-couture/", "Juicy Couture deals"),
            ("/women/", "Women's perfume deals"),
        ),
    },
    "burberry-london-perfume-eau-de-parfum-for-women": {
        "short": "Burberry London",
        "size_note": "The retailer lists this bottle as a 1.0 oz eau de parfum. The commission export named a larger London bottle at a different price. This page shows the 1.0 oz price in the daily check, not that other size.",
        "smell": "The stored gift copy calls Burberry London honeysuckle, rose, and jasmine. A floral. It is not CK Beauty, which is jasmine and cedar.",
        "occasion": "Give this when the gift is the floral London bottle at the size on the card. It is not a gift set.",
        "set_q": "Is this the 3.3 oz Burberry London?",
        "set_a": "No. The bottle in this price check is 1.0 oz. The page does not invent a price for a larger size.",
        "links": (
            ("/brands/burberry/", "Burberry deals"),
            ("/black-friday/burberry/", "Burberry Black Friday deals"),
            ("/women/", "Women's perfume deals"),
        ),
    },
    "calvin-klein-beauty-perfume-eau-de-parfum-for-women": {
        "short": "CK Beauty",
        "size_note": "The retailer lists this bottle as a 3.4 oz eau de parfum. CK Free is the men's woody cologne. Eternity for women is a different floral.",
        "smell": "The stored gift copy calls CK Beauty jasmine and Virginia cedar, a soft musk. It is not CK Free.",
        "occasion": "Give this when the person wants the soft musk. CK Free is the men's cologne and stays on its own page.",
        "set_q": "Is CK Beauty the same as CK Free?",
        "set_a": "No. CK Beauty is a women's eau de parfum. CK Free is a men's eau de toilette. Both can be in the same price check.",
        "links": (
            ("/best/ck-free-deal/", "CK Free deal"),
            ("/gifts/calvin-klein-christmas-fragrance-deals/", "Calvin Klein Christmas fragrance deals"),
            ("/brands/calvin-klein/", "Calvin Klein deals"),
            ("/black-friday/calvin-klein/", "Calvin Klein Black Friday deals"),
        ),
    },
    "fs-azzaro-most-wanted-parfum-3-4": {
        "short": "Most Wanted Parfum 3.4 oz",
        "size_note": "The retailer lists this bottle as a 3.4 oz parfum. The 1.7 oz is a different size of the same name and stays on its own page.",
        "smell": "The stored brand copy calls The Most Wanted Parfum ginger, woods, and bourbon vanilla. That line is for this fragrance, not for The Most Wanted Intense.",
        "occasion": "Buy this when the gift is the 3.4 oz Most Wanted Parfum. Intense is a different bottle.",
        "set_q": "Is the 3.4 oz the same bottle as the 1.7 oz?",
        "set_a": "No. Both are The Most Wanted Parfum, and each page keeps the size in this price check. The prices are not combined.",
        "links": (
            ("/azzaro-the-most-wanted-deals/", "All Most Wanted deals"),
            ("/best/most-wanted-parfum-deal/", "The Most Wanted Parfum deal"),
            ("/fragrance/azzaro-the-most-wanted-parfum-cologne/", "Most Wanted Parfum 1.7 oz"),
            ("/brands/azzaro/", "Azzaro deals"),
            ("/cyber-monday-fragrance-deals/", "Cyber Monday fragrance deals"),
        ),
    },
    "fs-azzaro-most-wanted-intense-edp-3-4": {
        "short": "Most Wanted Intense",
        "size_note": "The retailer lists this bottle as a 3.4 oz eau de parfum. The Most Wanted Parfum is a different concentration and stays on its own page.",
        "smell": "The stored brand copy does not give The Most Wanted Intense its own note line. This page does not add one. The Most Wanted Parfum line, ginger, woods, and bourbon vanilla, is not copied onto Intense.",
        "occasion": "Buy this when the person named Intense. The Parfum pages are the other Most Wanted bottles in this check.",
        "set_q": "Is Intense the same as The Most Wanted Parfum?",
        "set_a": "No. Intense is the eau de parfum in this check. The Parfum is a separate bottle, in 1.7 oz and 3.4 oz, when those sizes are priced.",
        "links": (
            ("/azzaro-the-most-wanted-deals/", "All Most Wanted deals"),
            ("/best/most-wanted-parfum-deal/", "The Most Wanted Parfum deal"),
            ("/brands/azzaro/", "Azzaro deals"),
            ("/men/", "Men's cologne deals"),
            ("/cyber-monday-fragrance-deals/", "Cyber Monday fragrance deals"),
        ),
    },
    "fs-ch-good-girl-blush-edp-2-7": {
        "short": "Good Girl Blush",
        "size_note": "The retailer lists this bottle as a 2.7 oz eau de parfum. Good Girl and Very Good Girl are other bottles, not other sizes of Blush.",
        "smell": "The stored brand copy calls Good Girl Blush a lighter, fruitier flanker of Good Girl. It is not the original and it is not Very Good Girl.",
        "occasion": "Buy this when the person named Blush. The original Good Girl is the cocoa and jasmine bottle.",
        "set_q": "Is Good Girl Blush the same as Good Girl?",
        "set_a": "No. Blush is the lighter flanker. Good Girl is the original. Very Good Girl is a third bottle. Each keeps its own price.",
        "links": (
            ("/carolina-herrera-good-girl-deals/", "All Good Girl deals"),
            ("/best/good-girl-blush-deal/", "Good Girl Blush deal"),
            ("/best/good-girl-deal/", "Good Girl deal"),
            ("/brands/carolina-herrera/", "Carolina Herrera deals"),
            ("/women/", "Women's perfume deals"),
        ),
    },
    "fs-ysl-black-opium-edp-1-6": {
        "short": "Black Opium",
        "size_note": "The retailer lists this bottle as a 1.6 oz eau de parfum. The 3.0 oz is a different size and stays on its own page. Libre is a different perfume.",
        "smell": "The stored brand copy calls Black Opium coffee, pear, vanilla, and white flowers. It calls the perfume sweet coffee and vanilla, and it says Black Opium is not Libre.",
        "occasion": "Buy this when the gift is the 1.6 oz Black Opium. The 3.0 oz is the other size in this check.",
        "set_q": "Is Black Opium the same as Libre?",
        "set_a": "No. The stored brand copy separates them. Libre is lavender and orange blossom. This page is Black Opium, 1.6 oz.",
        "links": (
            ("/best/black-opium-deal/", "Black Opium deal"),
            ("/brands/yves-saint-laurent/", "Yves Saint Laurent deals"),
            ("/women/", "Women's perfume deals"),
            ("/cyber-monday-fragrance-deals/", "Cyber Monday fragrance deals"),
        ),
    },
    "fs-ysl-black-opium-edp-3-0": {
        "short": "Black Opium 3.0 oz",
        "size_note": "The retailer lists this bottle as a 3.0 oz eau de parfum. The 1.6 oz is a different size and stays on its own page.",
        "smell": "The stored brand copy calls Black Opium coffee, pear, vanilla, and white flowers. It calls the perfume sweet coffee and vanilla, and it says Black Opium is not Libre.",
        "occasion": "Buy this when the gift is the 3.0 oz Black Opium. The 1.6 oz is the other size in this check.",
        "set_q": "Is the 3.0 oz the same price as the 1.6 oz?",
        "set_a": "No. Each size keeps the price in this check. This page is the 3.0 oz.",
        "links": (
            ("/best/black-opium-deal/", "Black Opium deal"),
            ("/brands/yves-saint-laurent/", "Yves Saint Laurent deals"),
            ("/women/", "Women's perfume deals"),
            ("/cyber-monday-fragrance-deals/", "Cyber Monday fragrance deals"),
        ),
    },
}
def _winner_line_priced(href):
    """True when this price check still has a sealed bottle for that winner hub.

    A dropped SKU leaves the chip off. The hub URL is still written, without a price.
    """
    def ok(d):
        if d.get("in_stock") is False or not d.get("url"): return False
        if not price_is_current(d.get("checked")): return False
        price=d.get("price")
        if isinstance(price, bool) or not isinstance(price, (int, float)): return False
        blob=f"{d.get('brand') or ''} {d.get('name') or ''} {d.get('type') or ''}".lower()
        if any(x in blob for x in ("gift set","mini set","coffret","tester")): return False
        return blob
    if href=="/carolina-herrera-good-girl-deals/":
        return any("good girl" in (ok(d) or "") and "bad boy" not in (ok(d) or "") for d in deals)
    if href=="/lancome-la-vie-est-belle-deals/":
        return any("vie est belle" in (ok(d) or "") for d in deals)
    if href=="/maison-margiela-replica-jazz-club-deals/":
        return any("jazz club" in (ok(d) or "") for d in deals)
    if href=="/maison-margiela-replica-afternoon-delight-deals/":
        return any("afternoon delight" in (ok(d) or "") for d in deals)
    if href=="/azzaro-the-most-wanted-deals/":
        return any("most wanted" in (ok(d) or "") for d in deals)
    if href=="/paco-rabanne-1-million-lucky-deals/":
        return any("million lucky" in (ok(d) or "") for d in deals)
    if href=="/versace-dylan-blue-pour-femme-deals/":
        return any("dylan blue" in (ok(d) or "") and "pour femme" in (ok(d) or "") for d in deals)
    if href=="/montblanc-legend-deals/":
        return any(("montblanc" in (ok(d) or "") or "mont blanc" in (ok(d) or "")) and "legend" in (ok(d) or "") for d in deals)
    if href=="/paco-rabanne-invictus-deals/":
        return any("invictus" in (ok(d) or "") for d in deals)
    return False
def _present_chips(pairs):
    """Internal links only. A guide that did not render this build is left off."""
    best={r["slug"] for r in ROUNDUPS}
    vs_slugs={v["slug"] for v in VS}
    gifts={g["slug"] for g in GIFT_GUIDES}
    bits=[]
    for href, label in pairs:
        slug_s=href.strip("/").split("/")[-1]
        if href.startswith("/best/") and slug_s not in best: continue
        if href.startswith("/vs/") and slug_s not in vs_slugs: continue
        if href.startswith("/gifts/") and slug_s not in gifts: continue
        if href.startswith("/fragrance/") and slug_s not in {frag_slug(d) for d in deals}: continue
        if href.startswith("/brands/") and href.strip("/")!="brands" and slug_s not in {bslug(b) for b in brands}: continue
        if href in ("/carolina-herrera-good-girl-deals/","/lancome-la-vie-est-belle-deals/","/maison-margiela-replica-jazz-club-deals/","/maison-margiela-replica-afternoon-delight-deals/","/azzaro-the-most-wanted-deals/","/paco-rabanne-1-million-lucky-deals/","/versace-dylan-blue-pour-femme-deals/","/montblanc-legend-deals/","/paco-rabanne-invictus-deals/") and not _winner_line_priced(href): continue
        bits.append(f"<a href='{PREFIX}{href}'>{e(label)}</a>")
    return "".join(bits)
def proven_help(d):
    """Size, smell, and occasion for a bottle that has sold. Notes are the stored brand copy."""
    copy=PROVEN_COPY.get(d.get("id"))
    if not copy: return "", []
    size_p=(f"This bottle is {sz(d.get('size') or '')} {d.get('type') or 'fragrance'} at ${d['price']:.2f}.")
    if copy.get("size_note"):
        size_p+=" "+copy["size_note"]
    occasion=[(f"/best/{slug}/", label) for slug, label in OCCASION_PAGES if any(r["slug"]==slug and d in r["items"] for r in ROUNDUPS)]
    chips=_present_chips(tuple(copy["links"])+tuple(occasion))
    html=(f"<section class='box'><h2 style='margin-top:0'>Size and concentration</h2><p>{e(size_p)}</p>"
          f"<h2>How it smells</h2><p>{e(copy['smell'])}</p><p>{e(copy['occasion'])}</p>"
          +(f"<p class='chips'>{chips}</p>" if chips else "")+"</section>")
    short=copy["short"]
    faqs=[
        (f"What size is the {short} deal?", size_p),
        (f"What does {short} smell like?", copy["smell"]),
        (f"When is {short} a good gift?", copy["occasion"]),
        (copy["set_q"], copy["set_a"]),
        ((f"Is {short} a Christmas gift in December 2026?",
          f"The price on this page is the daily check, ${d['price']:.2f} at {d['retailer']} as of {upd_h}. Black Friday 2026 ended November 27 and Cyber Monday 2026 ended November 30. Those archive pages use this same check. They do not add a second price.")
         if holiday_gift_on() and seller_line(d)=="le-male" else
         (f"Is {short} on sale for Black Friday?",
          f"The price on this page is the daily check, ${d['price']:.2f} at {d['retailer']} as of {upd_h}. The Black Friday pages use that same check. They do not add a second price.")),
    ]
    return html, faqs
# Holiday search phrases for the bottles shoppers ask about by name. The price
# stays the checked price. A size is in the phrase only for that size's page.
_SALE_PHRASE={
    "fs-ch-good-girl-edp-2-7": "Good Girl Perfume Sale 2.7 oz",
    "fs-ch-good-girl-edp-5-1": "Good Girl Perfume Sale 5.1 oz",
    "fs-ch-good-girl-blush-edp-2-7": "Good Girl Blush Sale",
    "fs-ch-very-good-girl-edp-1-7": "Very Good Girl Sale",
    "fs-lancome-la-vie-est-belle-edp-3-4": "La Vie Est Belle Sale 3.4 oz",
    "lancome-la-vie-est-belle-perfume-eau-de-parfum-for-women": "La Vie Est Belle Sale 1.0 oz",
}
_SALE_H2={
    "fs-ch-good-girl-edp-2-7": "Good Girl perfume sale",
    "fs-ch-good-girl-edp-5-1": "Good Girl perfume sale",
    "fs-ch-good-girl-blush-edp-2-7": "Good Girl Blush sale",
    "fs-ch-very-good-girl-edp-1-7": "Very Good Girl sale",
    "fs-lancome-la-vie-est-belle-edp-3-4": "La Vie Est Belle sale, 3.4 oz",
    "lancome-la-vie-est-belle-perfume-eau-de-parfum-for-women": "La Vie Est Belle sale",
}
# Rising search wording from Dec 10, 2026 demand: "deals" and "sale". The price stays the checked price.
_SEARCH_TITLE={
    "fs-azzaro-most-wanted-parfum-3-4": "Buy Most Wanted Parfum 100ml Sale: {P}",
    "fs-jpg-le-male-elixir-parfum-4-2": "Buy Le Male Elixir 125ml Sale: {P}",
    "fs-jpg-le-male-le-parfum-4-2": "Buy Le Male Le Parfum 125ml Sale: {P}",
    "fs-lancome-la-vie-est-belle-edp-3-4": "Buy La Vie Est Belle 100ml Sale: {P}",
    "fs-ch-good-girl-edp-2-7": "Buy Good Girl 80ml Sale: {P}",
    "fs-lattafa-yara-edp-3-4": "Buy Lattafa Yara Sale: {P}",
    "versace-eros-cologne-eau-de-toilette-for-men": "Buy Versace Eros Sale: {P}",
    "fs-lancome-idole-edp-3-4": "Buy Lancome Idole 100ml Sale: {P}",
    "fs-prada-paradoxe-edp-3": "Buy Prada Paradoxe Sale 3.0 oz: {P}",
    "le-beau-eau-de-toilette-spray-for-men-by-jean-paul-gaultier": "Buy Jean Paul Gaultier Le Beau Sale: {P}",
    "fs-azzaro-most-wanted-intense-edp-3-4": "Buy Most Wanted Intense Deals: {P}",
    "fs-ch-good-girl-blush-edp-2-7": "Buy Good Girl Blush Sale: {P}",
    "fs-ysl-black-opium-edp-3-0": "Buy Black Opium 3.0 oz Deals: {P}",
    "fs-jpg-ultra-male-edt-4-2": "Buy Ultra Male Sale: {P}",
    "fs-paco-1-million-lucky-edt-3-4": "Buy 1 Million Lucky Sale: {P}",
    "fs-paco-1-million-lucky-edt-6-7": "Buy 1 Million Lucky 6.7 oz Sale: {P}",
    "fs-montblanc-legend-edt-6-7": "Buy Montblanc Legend Sale: {P}",
    "fs-montblanc-legend-blue-edp-1": "Buy Legend Blue Sale: {P}",
    "legend-spirit-eau-de-toilette-spray-for-men-by-montblanc": "Buy Legend Spirit Sale: {P}",
    "fs-paco-invictus-edt-3-4": "Buy Invictus Cologne Sale: {P}",
}
_SEARCH_H1={
    "fs-azzaro-most-wanted-parfum-3-4": "Most Wanted Parfum 3.4 oz Deals: {P}",
    "fs-jpg-le-male-elixir-parfum-4-2": "Le Male Elixir Deals: {P}",
    "fs-azzaro-most-wanted-intense-edp-3-4": "Most Wanted Intense Deals: {P}",
    "fs-ch-good-girl-blush-edp-2-7": "Good Girl Blush Sale: {P}",
    "fs-ysl-black-opium-edp-3-0": "Black Opium 3.0 oz Deals: {P}",
    "fs-jpg-ultra-male-edt-4-2": "Ultra Male Sale: {P}",
    "fs-paco-1-million-lucky-edt-3-4": "1 Million Lucky Sale: {P}",
    "fs-paco-1-million-lucky-edt-6-7": "1 Million Lucky 6.7 oz Sale: {P}",
    "fs-montblanc-legend-edt-6-7": "Montblanc Legend Sale: {P}",
    "fs-montblanc-legend-blue-edp-1": "Legend Blue Sale: {P}",
    "legend-spirit-eau-de-toilette-spray-for-men-by-montblanc": "Legend Spirit Sale: {P}",
    "fs-paco-invictus-edt-3-4": "Invictus Cologne Sale: {P}",
    "fs-prada-paradoxe-edp-3": "Prada Paradoxe Sale 3.0 oz: {P}",
    "le-beau-eau-de-toilette-spray-for-men-by-jean-paul-gaultier": "JPG Le Beau Sale 4.2 oz: {P}",
}
_SEARCH_META={
    "fs-azzaro-most-wanted-parfum-3-4": "Buy Most Wanted Parfum 100ml sale for {P} at {retailer}, {pct}% off. Late December 2026. Prices checked {when}.",
    "fs-jpg-le-male-elixir-parfum-4-2": "Buy Le Male Elixir 125ml sale for {P} at {retailer}, {pct}% off. Christmas 2026. Prices checked {when}.",
    "fs-jpg-le-male-le-parfum-4-2": "Buy Le Male Le Parfum 125ml sale for {P} at {retailer}, {pct}% off. Late December 2026. Prices checked {when}.",
    "fs-lancome-la-vie-est-belle-edp-3-4": "Buy La Vie Est Belle 100ml sale for {P} at {retailer}. Christmas 2026 deals. Prices checked {when}.",
    "fs-ch-good-girl-edp-2-7": "Buy Good Girl 80ml sale for {P} at {retailer}. Late December 2026. Prices checked {when}.",
    "fs-lattafa-yara-edp-3-4": "Buy the Lattafa Yara sale for {P} at {retailer}, {pct}% off. Prices checked {when}.",
    "versace-eros-cologne-eau-de-toilette-for-men": "Buy the Versace Eros sale for {P} at {retailer}, {pct}% off. Late December 2026. Prices checked {when}.",
    "fs-lancome-idole-edp-3-4": "Buy Lancome Idole 100ml sale for {P} at {retailer}, {pct}% off. Prices checked {when}.",
    "fs-prada-paradoxe-edp-3": "Buy Prada Paradoxe sale, 3.0 oz / 90ml, for {P} at {retailer}, {pct}% off. Prices checked {when}.",
    "le-beau-eau-de-toilette-spray-for-men-by-jean-paul-gaultier": "Buy Jean Paul Gaultier Le Beau sale, 4.2 oz, for {P} at {retailer}, {pct}% off. Prices checked {when}.",
    "fs-azzaro-most-wanted-intense-edp-3-4": "Buy Most Wanted Intense deals for {P} at {retailer}, {pct}% off. Prices checked {when}.",
    "fs-ch-good-girl-blush-edp-2-7": "Buy the Good Girl Blush sale for {P} at {retailer}. Good Girl deals, prices checked {when}.",
    "fs-ysl-black-opium-edp-3-0": "Buy Black Opium 3.0 oz deals for {P} at {retailer}, {pct}% off. Prices checked {when}.",
    "fs-jpg-ultra-male-edt-4-2": "Buy the Jean Paul Gaultier Ultra Male sale for {P} at {retailer}, {pct}% off. Prices checked {when}.",
    "fs-paco-1-million-lucky-edt-3-4": "Buy the Paco Rabanne 1 Million Lucky sale for {P} at {retailer}, {pct}% off. Prices checked {when}.",
    "fs-paco-1-million-lucky-edt-6-7": "Buy the Paco Rabanne 1 Million Lucky 6.7 oz sale for {P} at {retailer}. Prices checked {when}.",
    "fs-montblanc-legend-edt-6-7": "Buy the Montblanc Legend sale for {P} at {retailer}, {pct}% off. Montblanc Legend deals, checked {when}.",
    "fs-montblanc-legend-blue-edp-1": "Buy the Montblanc Legend Blue sale for {P} at {retailer}. Legend deals, prices checked {when}.",
    "legend-spirit-eau-de-toilette-spray-for-men-by-montblanc": "Buy the Montblanc Legend Spirit sale for {P} at {retailer}. Legend deals, checked {when}.",
    "fs-paco-invictus-edt-3-4": "Buy the Paco Rabanne Invictus sale for {P} at {retailer}. Invictus deals. Prices checked {when}.",
}
def _sized(label, size):
    """Add the size once. Labels that already name the size stay as they are."""
    size=(size or "").strip()
    if size and size.lower() not in (label or "").lower():
        return f"{label} {size}".strip()
    return label
def seller_h1(d):
    Z=sz(d.get("size") or "")
    P=f"${d['price']:.2f}"
    label=seller_label(d)
    sized=_sized(label, Z)
    # Every candidate carries the buy-button price. fit() used to fall back to the
    # bare name once a candidate passed 60 characters, so the h1 could omit the
    # price the title and the Buy button still showed.
    cands=[f"{sized}: {P}", f"{label}: {P}"]
    phrase=_SALE_PHRASE.get(d.get("id"))
    if phrase:
        cands=[f"{phrase} Deal: {P}", f"Buy {phrase} Deal: {P}"]+cands
    if d.get("id") in PROVEN_IDS:
        cands=[f"{sized} Deal: {P}", f"{label} Deal: {P}"]+cands
    if le_male_christmas_titles_on() and seller_line(d)=="le-male":
        short_h1=label.replace(" Cologne","").replace(" Perfume","")
        cands=[f"{short_h1} Christmas Gift: {P}", f"{short_h1} December 2026: {P}"]+cands
    search=_SEARCH_H1.get(d.get("id"))
    if search:
        cands=[search.format(P=P)]+cands
    priced=[c for c in cands if P in c]
    return fit(priced or cands, 120)
def seller_title_meta(d):
    """Price-led title and meta for a bottle that has sold, or its closest sibling."""
    label=seller_label(d)
    full=fullname(d)
    Z=sz(d.get("size") or "")
    P=f"${d['price']:.2f}"
    when=checked_date(d.get("checked"))
    pct=d.get("pct_off") or 0
    proven=d.get("id") in PROVEN_IDS
    sized=_sized(label, Z)
    title_cands=[]
    search=_SEARCH_TITLE.get(d.get("id"))
    if search:
        title_cands.append(search.format(P=P))
    phrase=_SALE_PHRASE.get(d.get("id"))
    if phrase:
        title_cands.append(f"Buy {phrase} Deal: {P}")
    if proven and bf_week_on():
        title_cands += (
            f"Buy {label} Black Friday 2026 Deal: {P}",
            f"Buy {label} Black Friday Deal: {P}",
            f"Buy {label} {Z} Black Friday Deal: {P}",
        )
    elif proven and le_male_christmas_titles_on() and seller_line(d)=="le-male":
        title_cands += (
            f"Buy {label} Christmas 2026 Deal: {P}",
            f"Buy {label} December 2026 Deal: {P}",
        )
    if proven:
        title_cands += (
            f"Buy {sized} Deal: {P}",
            f"Buy {label} Deal: {P}",
        )
    title_cands += (
        f"Buy {label} {Z}: {P} ({pct}% Off)",
        f"Buy {label}: {P} ({pct}% Off)",
        f"Buy {label} {Z}: {P}",
        f"Buy {label}: {P}",
    )
    title=next((c for c in title_cands if c and len(c)<=60 and c.startswith("Buy ") and P in c), None)
    if not title:
        raise SystemExit(f"{d.get('id')}: seller title does not fit")
    meta_cands=[]
    search_meta=_SEARCH_META.get(d.get("id"))
    if search_meta:
        meta_cands.append(search_meta.format(P=P, retailer=d["retailer"], pct=pct, when=when))
    if phrase:
        meta_cands += (
            f"Buy the {phrase} for {P} at {d['retailer']}. Prices checked {when}.",
            f"Buy {phrase} at {P}, {pct}% off at {d['retailer']}. Prices checked {when}.",
        )
    if proven and bf_week_on() and cm_hook_on():
        meta_cands += (
            f"Buy {label} for Black Friday week and Cyber Monday at {P}, {pct}% off at {d['retailer']}. Prices checked {when}.",
            f"Buy {label} for Black Friday and Cyber Monday at {P}. Prices checked {when}.",
        )
    if proven and bf_week_on():
        meta_cands += (
            f"Buy {label} for Black Friday week at {P}, {pct}% off at {d['retailer']}. Prices checked {when}.",
            f"Buy the {label} {Z} deal for Black Friday week at {P}. Prices checked {when}.",
            f"Buy {label} for Black Friday week at {P}. Prices checked {when}.",
        )
    elif proven and le_male_christmas_titles_on() and seller_line(d)=="le-male":
        meta_cands += (
            f"Buy {label} for Christmas and December 2026 at {P}, {pct}% off at {d['retailer']}. Prices checked {when}.",
            f"Buy the {label} {Z} Christmas gift at {P}. Prices checked {when}.",
            f"Buy {label} for December 2026 at {P}. Prices checked {when}.",
        )
    if proven:
        meta_cands += (
            f"Buy the {label} {Z} deal for {P} at {d['retailer']}, {pct}% off. Cheapest price we checked. Prices checked {when}.",
            f"Buy {label} {Z} on sale for {P} at {d['retailer']}. {pct}% off. Prices checked {when}.",
            f"Buy the {label} deal for {P} at {d['retailer']}. Prices checked {when}.",
        )
    meta_cands += (
        f"Buy {full} {Z} for {P} at {d['retailer']}, {pct}% off. Prices checked {when}.",
        f"Buy {label} {Z} for {P} at {d['retailer']}, {pct}% off. Prices checked {when}.",
        f"Buy {label} for {P} at {d['retailer']}. {pct}% off. Prices checked {when}.",
        f"Buy {label} {Z} for {P}. {pct}% off. Prices checked {when}.",
    )
    meta=next((c for c in meta_cands if 70<=len(c)<=160 and c.startswith("Buy ") and P in c and "Prices checked" in c and when in c), None)
    if not meta:
        raise SystemExit(f"{d.get('id')}: seller meta does not fit")
    return title, meta
def seller_lead(d):
    """Sticky price and Buy button. The date is this bottle's checked time."""
    size=sz(d.get("size") or "")
    size_bit=f" · {e(size)}" if size else ""
    when=checked_h(d.get("checked"))
    label="Buy at "+e(d["retailer"])+" →"
    ship="<p class='meta'>Free U.S. shipping on orders over $50</p>" if d.get("retailer")=="FragranceShop" else ""
    week=""
    if d.get("id") in _SOLD_DEAL_IDS and bf_week_on():
        stamp=f"Black Friday week price, checked {e(when)}"
    else:
        stamp=f"Best price · Price checked {e(when)}" if row_is_fresh(d) else f"Price checked {e(when)} · stock not confirmed in the latest check"
        if d.get("id") in PROVEN_IDS and bf_week_on():
            week=" <span class='meta'>Black Friday week price</span>"
    if d.get("id") in PROVEN_IDS and cm_hook_on():
        week += " <span class='meta'>Cyber Monday is November 30</span>"
    thumb=bottle_thumb(d, True)
    deliver=christmas_delivery_line(d.get("retailer"))
    was=d.get("was")
    was_html=f" <span class='was'>${was:.2f}</span>" if isinstance(was,(int,float)) and not isinstance(was,bool) and d.get("retailer")!="HottPerfume" else ""
    off=d.get("pct_off")
    show_off=isinstance(off,(int,float)) and not isinstance(off,bool) and int(off)>0 and (d.get("retailer")!="HottPerfume" or mix_deal(d))
    off_html=f" <span class='badge'>-{int(off)}%</span>" if show_off else ""
    chip=f" {_hott_chip()}" if d.get("retailer")=="HottPerfume" and mix_deal(d) else ""
    price=_price_of(d)
    price_html=f"${price:.2f}" if price is not None else ""
    low=recorded_low_html(d)
    low_html=f" {low}" if low else ""
    return (f"<div class='lead-offer'><p class='meta'>{stamp}</p>{thumb}"
            f"<p class='lead-name'><b>{e(fullname(d))}</b>{size_bit}</p>"
            f"<p class='lead-price'><span class='price'>{price_html}</span>{week}{was_html}{off_html}{chip}{low_html} <span class='meta'>at {e(d.get('retailer') or '')}</span>{unit_bits(d, note=True)}</p>"
            f"{ext_a(d['url'], label, cls='btn', style='max-width:340px', placement='cta', product=frag_slug(d))}{ship}{deliver}</div>")
def seller_family_links(d):
    """Internal links to the other bottles in this line. Prices come from deals.json."""
    line=seller_line(d)
    if not line: return ""
    others=[x for x in deals if x.get("id")!=d.get("id") and seller_line(x)==line]
    others.sort(key=lambda x:(x["price"], x["id"]))
    if not others: return ""
    label={"ck":"Other Calvin Klein bottles","replica":"Other Replica scents","le-male":"Other Le Male colognes","lancome":"Other Lancôme perfumes","carolina":"Other Carolina Herrera bottles","paco":"Other Paco Rabanne bottles","juicy-peace":"Other Juicy Couture bottles","burberry-london":"Other Burberry bottles","azzaro-wanted":"Other Azzaro bottles","ysl-black-opium":"Other Black Opium sizes"}[line]
    bits=[f"<a href='{PREFIX}/fragrance/{frag_slug(x)}/'>{e(fullname(x))} · ${x['price']:.2f}</a>" for x in others]
    return f"<p class='chips'><span class='meta'>{e(label)}</span>{''.join(bits)}</p>"
def price_tracking_html(d):
    """Recorded range and sparkline under the Buy button. A missing SKU returns nothing."""
    try:
        return price_history_block(d)
    except Exception as exc:
        print(f"price history block skipped: {exc}")
        return ""
SELLER_PAGES=[]
KW=[]
KEPT_FRAG={"doc":None}
_ALT_STOP={"eau","de","toilette","parfum","perfume","cologne","spray","for","men","man","mens","women","woman","womens","the","and","with","pour","homme","femme","edt","edp","oz","of","a","la","du","des","no"}
def _plain_store_url(url):
    """Plain retailer product page. Tracking and internal redirect URLs are dropped."""
    if not isinstance(url, str) or not url.strip(): return ""
    plain=links.retailer_url(url) or ""
    if not isinstance(plain, str) or not plain.startswith(("http://","https://")): return ""
    if links.is_tracking_url(plain) or links.is_internal_redirect(plain): return ""
    return plain
def _load_published_fragrances():
    path=os.path.join(ROOT,"data","published_fragrances.json")
    if not os.path.isfile(path):
        raise SystemExit("data/published_fragrances.json is missing")
    doc=json.load(open(path, encoding="utf-8"))
    pages=doc.get("pages")
    aliases=doc.get("aliases") or []
    if not isinstance(pages, list) or not pages:
        raise SystemExit("data/published_fragrances.json needs a pages list")
    slugs=[]
    for row in pages:
        if not isinstance(row, dict) or not re.fullmatch(r"[a-z0-9-]+", row.get("slug") or ""):
            raise SystemExit("published fragrance row is missing a slug")
        if not row.get("brand") or not row.get("name"):
            raise SystemExit(f"{row.get('slug')}: published fragrance needs a brand and name")
        slugs.append(row["slug"])
    if len(slugs)!=len(set(slugs)):
        raise SystemExit("published fragrance slugs are not unique")
    for alias in aliases:
        if not isinstance(alias, dict) or not re.fullmatch(r"[a-z0-9-]+", alias.get("slug") or ""):
            raise SystemExit("published fragrance alias is missing a slug")
        if alias.get("canonical_slug") not in set(slugs):
            raise SystemExit(f"{alias.get('slug')}: alias target was never published")
        if alias["slug"] in set(slugs):
            raise SystemExit(f"{alias['slug']}: alias reuses a published product slug")
    return doc
def _kept_row(spec):
    gender=spec.get("gender") if spec.get("gender") in ("men","women","unisex") else ""
    row={"id":spec.get("id") or "","brand":spec.get("brand") or "","name":spec.get("name") or "",
         "size":spec.get("size") or "","type":spec.get("type") or "","gender":gender,
         "retailer":spec.get("retailer") or "","url":_plain_store_url(spec.get("url")),
         "checked":spec.get("checked") or "","slug":spec.get("slug") or "","kept_missing":True}
    if row["brand"] and row["name"] and frag_slug(row)!=row["slug"]:
        row["url_size"]=True
    return row
def _name_words(text):
    return re.findall(r"[a-z0-9]+", (text or "").lower())
def closest_alternative(row):
    """In-stock bottle still in the price check, closest by brand and name."""
    self_slug=row.get("slug") or ""
    if not self_slug and row.get("brand") and row.get("name"):
        self_slug=frag_slug(row)
    brand=(row.get("brand") or "").strip().lower()
    words=_name_words(row.get("name") or "")
    bigrams={" ".join(words[i:i+2]) for i in range(len(words)-1)}
    tokens={w for w in words if w not in _ALT_STOP and len(w)>1}
    line=seller_line(row) if row.get("brand") and row.get("name") else ""
    best=None
    best_key=None
    for d in deals:
        if d.get("in_stock") is False or not price_is_current(d.get("checked")): continue
        if not d.get("brand") or not d.get("name"): continue
        slug_d=frag_slug(d)
        if self_slug and slug_d==self_slug: continue
        if row.get("id") and d.get("id")==row.get("id"): continue
        score=0
        if brand and (d.get("brand") or "").strip().lower()==brand: score+=5
        if line and seller_line(d)==line: score+=8
        dw=_name_words(d.get("name") or "")
        db={" ".join(dw[i:i+2]) for i in range(len(dw)-1)}
        dt={w for w in dw if w not in _ALT_STOP and len(w)>1}
        score+=3*len(bigrams & db)
        score+=2*len(tokens & dt)
        if row.get("gender") and d.get("gender")==row.get("gender"): score+=1
        if score<5: continue
        # Same name beats a flanker that only adds a word (Good Girl before Very Good Girl).
        extra=len(dt-tokens)
        missing=len(tokens-dt)
        key=(score, -extra, -missing, len(bigrams & db), len(tokens & dt))
        if best_key is None or key>best_key:
            best_key=key
            best=d
    return best
def alternative_link_html(row):
    """Same-line bottle that is still priced, with its live price and a tracked Buy button."""
    alt=closest_alternative(row)
    if not alt: return ""
    href=f"{PREFIX}/fragrance/{frag_slug(alt)}/"
    price=_price_of(alt)
    retailer=alt.get("retailer") or ""
    if price is not None:
        price_bit=f", {money(price)} at {e(retailer)}."
    else:
        price_bit="."
    bits=f"<p>In stock from the same line: <a href='{href}'>{e(fullname(alt))}</a>{price_bit}</p>"
    if price is not None and alt.get("url"):
        bits+=buy(alt["url"], retailer, frag_slug(alt))
    return bits
def missing_price_links(row):
    """Tracked check-price CTA plus a same-line Buy button. No plain merchant href."""
    return out_of_stock_note(row.get("url"))+check_today_link(row.get("url"))+alternative_link_html(row)
def _kept_label(d):
    """Short name for the title. Size stays out so a long name still fits 60 characters."""
    full=fullname(d)
    return re.sub(r"( Spray)? (Cologne|Perfume|Unisex Fragrance)$","",full)
def _kept_desc_name(d):
    """Full name plus size. Two missing sizes stay distinct, and two spellings of one name stay distinct."""
    full=fullname(d)
    size_bit=sz(d.get("size") or "")
    if size_bit and size_bit not in full:
        return f"{full} {size_bit}".strip()
    return full
def kept_fragrance_parts(d):
    """Same no-price page the 72-hour rule uses, including when the row is simply gone."""
    full=fullname(d)
    short=_kept_desc_name(d)
    title=fit([f"Check Today's Price: {_kept_label(d)}", f"{_kept_label(d)}: Check Today's Price", _kept_label(d)])
    if d.get("id")=="fs-ch-good-girl-blush-edp-2-7":
        title=fit([
            "Good Girl Blush Sale: Check Today's Price",
            "Good Girl Blush Deals: Check Today's Price",
            title,
        ])
    when=checked_dt(d.get("checked"))
    old=when is not None and (_FRESH_NOW-when).total_seconds()/3600.0>FRESH_HIDE_H
    size_bit=sz(d.get("size") or "")
    h1=" ".join(bit for bit in (full, size_bit) if bit)
    if old:
        when_day=checked_date(d.get("checked"))
        desc_cands=[
            f"{short} was last checked {when_day}. That price is not listed. Open the store page for today's price.",
            f"{short} last checked {when_day}. Check the store page for today's price.",
        ]
        if d.get("id")=="fs-ch-good-girl-blush-edp-2-7":
            desc_cands=[
                f"Good Girl Blush sale: last checked {when_day}. That price is not listed. Open the store for Good Girl deals.",
                f"Good Girl deals: Blush was last checked {when_day}. Check the store page for today's price.",
            ]+desc_cands
        desc=fit(desc_cands,160)
        faqs=[(f"Why is there no price for {short}?",
            f"The last check was {when_day}, more than 72 hours ago. This page does not keep that price. The store page has today's price.")]
        note=f"<p class='meta fresh-note'>last checked {e(when_day)}</p>"
        lead="<p>This checked price is more than 72 hours old, so it is not listed here.</p>"
    else:
        desc_cands=[
            f"{short} is not in today's price check, so this page did not list a price. Open the store page for today's price.",
            f"{short} did not list a price. Check the store page for today's price.",
        ]
        if d.get("id")=="fs-ch-good-girl-blush-edp-2-7":
            title=fit([
                "Good Girl Blush Sale: Check Today's Price",
                "Good Girl Blush Deals: Check Today's Price",
                f"Check Today's Price: {_kept_label(d)}",
            ])
            desc_cands=[
                "Good Girl Blush sale: this page did not list a price. It is not in today's check. Open the store for Good Girl deals.",
                "Good Girl deals: Good Girl Blush did not list a price today. Open the store page for today's price.",
            ]+desc_cands
        desc=fit(desc_cands,160)
        faqs=[(f"Why is there no price for {short}?",
            "This bottle is not in today's price check, so this page did not list a price. The store page has today's price.")]
        note=f"<p class='meta fresh-note'>last checked {e(checked_date(d.get('checked')))}</p>" if when else ""
        lead="<p>This bottle is not in today's price check, so this page did not list a price.</p>"
    return title, desc, h1, note, lead, faqs
def write_hottperfume_kept(spec, offer):
    """Price a published page from HottPerfume when no other store has a current row.

    No suggested retail price. A missing offer is not passed here; the caller
    keeps the no-price page instead.
    """
    price=offer.get("price")
    if isinstance(price, bool) or not isinstance(price, (int, float)) or price<=0 or not offer.get("url"):
        return False
    if links.is_tracking_url(offer.get("url")) or not is_hottperfume(offer.get("url")):
        return False
    row={"id":spec.get("id") or "","brand":spec.get("brand") or "","name":spec.get("name") or "",
         "size":spec.get("size") or offer.get("size") or "","type":spec.get("type") or "",
         "gender":spec.get("gender") if spec.get("gender") in ("men","women","unisex") else "",
         "retailer":"HottPerfume","price":round(float(price),2),"url":offer["url"],
         "checked":offer.get("checked") or "","in_stock":True}
    full=fullname(row)
    short=_kept_label(row)
    P=f"${row['price']:.2f}"
    Z=sz(row["size"])
    when=checked_h(row["checked"])
    if row["id"]=="fs-ch-good-girl-blush-edp-2-7":
        title=fit([f"Buy Good Girl Blush Sale: {P}", f"Good Girl Blush Sale: {P}", f"Good Girl Blush: {P}"])
        desc=fit([
            f"Good Girl Blush sale: {P} at HottPerfume for {Z}. Sealed bottle, checked {upd:%b %-d, %Y}.",
            f"Good Girl Blush is {P} at HottPerfume. Checked {upd:%b %-d, %Y}.",
        ],160)
    else:
        title=fit([f"Buy {short}: {P}", f"{short} {Z}: {P}", f"{short}: {P}", f"{full}: {P}"])
        desc=fit([
            f"{full} {Z} is {P} at HottPerfume. Sealed bottle, checked {upd:%b %-d, %Y}.",
            f"{full} is {P} at HottPerfume. Checked {upd:%b %-d, %Y}.",
            f"{short} is {P} at HottPerfume. Checked {upd:%b %-d, %Y}.",
        ],160)
    h1=(" ".join(bit for bit in (full, Z) if bit) + f": {P}").strip()
    faqs=[
        (f"What does {short} cost?", f"The checked price is {P} for {Z or 'this size'} at HottPerfume. Checked {when}."),
        (f"Is {short} in stock?", "HottPerfume had this sealed bottle in stock when its product page was checked."),
        ("Is this a tester or an open-box bottle?", "No. Open-box bottles and testers are left out. This is the sealed retail size."),
    ]
    photo_html=""
    src=hosted_photo(row)
    if src:
        photo_html=(f"<img src='{e(src)}' alt='{e(product_alt(row))}' width='220' height='220' "
                    "fetchpriority='high' decoding='async' style='object-fit:contain'>")
    use_sid("deal", spec["slug"])
    body=(f"<h1>{e(h1)}</h1>"
          f"<p class='sub'>Checked price: <b class='price'>{P}</b> at HottPerfume · checked {e(when)}</p>"
          +unknown_note_html(row)
          +price_unit_note(row)
          +buy(row["url"], "HottPerfume", spec["slug"])
          +christmas_delivery_line("HottPerfume")
          +(out_of_stock_note(spec.get("url"))+check_today_link(spec.get("url")) if is_fragranceshop(spec.get("url")) else "")
          +also_popular(row)
          +photo_html
          +f"<p>{e(full)} is {P} at HottPerfume. This page does not show a suggested retail price.</p>"
          +price_tracking_html(row)
          +price_alert_form(row, priced=True)
          +FRAGRANCE_GIFT_MARK
          +faqhtml(faqs))
    product_ld={"@context":"https://schema.org","@type":"Product","name":f"{full} {Z}".strip(),
                "description":product_description(row),
                "brand":{"@type":"Brand","name":canon(row["brand"]) if row["brand"] else ""},
                "offers":{"@type":"Offer","price":f"{row['price']:.2f}","priceCurrency":"USD",
                          "availability":"https://schema.org/InStock","url":row["url"],
                          "seller":{"@type":"Organization","name":"HottPerfume"},
                          "priceValidUntil":PRICE_UNTIL,"validFrom":check_day(row["checked"])}}
    if not row_is_fresh(row):
        product_ld.pop("offers", None)
    if not product_ld["brand"]["name"]:
        product_ld.pop("brand")
    rel=f"fragrance/{spec['slug']}/index.html"
    kwargs=share_kwargs(row)
    photo=existing_product_jpg(spec["slug"])
    if photo:
        kwargs["image"]=photo
    if row_is_fresh(row):
        kwargs["price"]=row["price"]
        kwargs["in_stock"]=True
    page(rel, title, desc, body, [itemlist([row], f"{full} {Z}".strip()), product_ld, faqld(faqs)], **kwargs)
    FRAGRANCE_PAGES.append((rel, row))
    print(f"hottperfume kept /fragrance/{spec['slug']}/ at {P}")
    HP_ONLY_PAGES.append(spec["slug"])
    return True
def write_kept_fragrance_pages():
    """Keep a /fragrance/ URL after its price row leaves the daily check."""
    doc=_load_published_fragrances()
    KEPT_FRAG["doc"]=doc
    live={}
    for d in deals:
        if d.get("brand") and d.get("name"):
            live[frag_slug(d)]=d
    hp_fills={}
    try:
        for spec, offer in hottperfume.page_fills(deals, set(live)):
            hp_fills[spec["slug"]]=(spec, offer)
    except Exception as exc:
        print(f"hottperfume kept pages skipped: {exc}")
    kept=0
    for spec in doc["pages"]:
        slug_s=spec["slug"]
        if slug_s in live: continue
        if slug_s in hp_fills and write_hottperfume_kept(*hp_fills[slug_s]):
            continue
        row=_kept_row(spec)
        title, desc, h1, note, lead, faqs=kept_fragrance_parts(row)
        rel=f"fragrance/{slug_s}/index.html"
        use_sid("deal", slug_s)
        body=(f"<h1>{e(h1)}</h1>{note}{lead}"
              +missing_price_links(row)
              +also_popular(row)
              +price_alert_form(row, priced=False)
              +FRAGRANCE_GIFT_MARK
              +faqhtml(faqs))
        kwargs=share_kwargs(row)
        photo=existing_product_jpg(slug_s)
        if photo: kwargs["image"]=photo
        page(rel, title, desc, body, [faqld(faqs)], feed=False, **kwargs)
        FRAGRANCE_PAGES.append((rel, row))
        kept+=1
        print(f"WARNING: kept /fragrance/{slug_s}/ without a price; it is not in today's price check")
    for alias in doc.get("aliases") or []:
        src=alias["canonical_slug"]
        target=f"{PREFIX}/fragrance/{src}/"
        canon=f"{BASE}{PREFIX}/fragrance/{src}/"
        if not os.path.isfile(f"{OUT}/fragrance/{src}/index.html"):
            raise SystemExit(f"/fragrance/{alias['slug']}/ cannot redirect; /fragrance/{src}/ was not built")
        rel=f"fragrance/{alias['slug']}/index.html"
        FRAG_ALIAS_RELS.add(rel)
        if src in live and price_is_current(live[src].get("checked")) and _price_of(live[src]) is not None:
            label=fullname(live[src])
            body=f"<h1>{e(label)}</h1><p>This page has moved. <a href='{target}'>{e(label)}</a>.</p>"
            desc=f"This page has moved. {label}."
            title=fit([label, f"{label} page"])
            page(rel, title, desc, body, index=False, feed=False, canonical=canon, robots="noindex,follow", refresh=canon)
        else:
            row=live[src] if src in live else _kept_row(next(p for p in doc["pages"] if p["slug"]==src))
            _title, desc, h1, note, lead, faqs=kept_fragrance_parts(row)
            title=fit([h1 or "Fragrance"])
            body=(f"<h1>{e(h1)}</h1>{note}{lead}"
                  +missing_price_links(row)
                  +f"<p><a href='{target}'>{e(h1)}</a></p>"
                  +faqhtml(faqs))
            page(rel, title, desc, body, [faqld(faqs)], index=False, feed=False, canonical=canon, robots="noindex,follow", refresh=canon)
        print(f"fragrance alias: /fragrance/{alias['slug']}/ -> /fragrance/{src}/")
    print(f"kept fragrance pages: {kept} previously published URLs had no price row")
for d in deals:
    full=fullname(d); s=frag_slug(d); use_sid("deal", s)
    frag_rel=f"fragrance/{s}/index.html"
    if not price_is_current(d.get("checked")) and d.get("price_kept")!="transient":
        when_day=checked_date(d.get("checked"))
        short=_kept_desc_name(d)
        stale_title=fit([f"Check Today's Price: {_kept_label(d)}", f"{_kept_label(d)}: Check Today's Price", _kept_label(d)])
        stale_desc=fit([
            f"{short} was last checked {when_day}. That price is not listed. Open the store page for today's price.",
            f"{short} last checked {when_day}. Check the store page for today's price.",
        ],160)
        stale_faqs=[(f"Why is there no price for {full}?",
            f"The last check was {when_day}, more than 72 hours ago. This page does not keep that price. The store page has today's price.")]
        stale_body=(f"<h1>{e(full)} {e(sz(d.get('size') or ''))}</h1>"
            f"<p class='meta fresh-note'>last checked {e(when_day)}</p>"
            "<p>This checked price is more than 72 hours old, so it is not listed here.</p>"
            +missing_price_links(d)
            +price_alert_form(d, priced=False)
            +FRAGRANCE_GIFT_MARK
            +faqhtml(stale_faqs))
        page(frag_rel, stale_title, stale_desc, stale_body, [faqld(stale_faqs)], feed=False, **share_kwargs(d))
        FRAGRANCE_PAGES.append((frag_rel, d))
        continue
    KW+= [f"{full.lower()} cheapest price",f"{full.lower()} sale",f"{full.lower()} {sz(d['size']).lower()} deal"]
    if d.get("id") in PROVEN_IDS:
        lab=seller_label(d).lower(); zbit=sz(d.get("size") or "").lower()
        KW+=[f"{lab} deal", f"{lab} sale", f"{lab} {zbit} price", f"{lab} gift set", f"{lab} black friday", f"cheapest {lab}", f"smells like {lab}"]
    gl={"men":"men's cologne","women":"women's perfume","unisex":"unisex fragrance"}[d['gender']]
    others=[x for x in deals if x['gender']==d['gender'] and x['id']!=d['id']]
    if d.get("id")=="stronger-with-you-intensely-cologne-for-men":
        others=sorted(others, key=lambda x:(x.get("in_stock") is False, x["price"], x["id"]))[:4]
    else:
        others=others[:4]
    shopper_row=proven_picks_html() if d.get("id") in {x.get("id") for x in shopper_picks()} or d.get("id")=="stronger-with-you-intensely-cologne-for-men" else ""
    _comp_raw=d.get("comps")
    if isinstance(_comp_raw, dict):
        _comp_raw=[_comp_raw]
    elif not isinstance(_comp_raw, list):
        _comp_raw=[]
    _lower=[]
    for c in _comp_raw:
        if not isinstance(c, dict): continue
        if c.get("retailer")==d.get("retailer") or c.get("retailer") not in merchants.AFFILIATE_COMMISSION: continue
        _cprice=c.get("price")
        if isinstance(_cprice, bool) or not isinstance(_cprice, (int, float)): continue
        if float(_cprice)+0.009<float(d["price"]):
            _lower.append(c)
    _hp_other=_other_live(d, {"retailer":d.get("retailer"),"price":d.get("price")}) if d.get("retailer")=="HottPerfume" else None
    if d.get("retailer")=="HottPerfume":
        if _hp_other:
            _price_q=f"As of {checked_h(d.get('checked'))}, HottPerfume is ${d['price']:.2f} for {d['size']}. {_hp_other['retailer']} is ${float(_hp_other['price']):.2f}."
            _sale_a=f"HottPerfume has this size at ${d['price']:.2f}. {_hp_other['retailer']}'s checked price is ${float(_hp_other['price']):.2f}."
        else:
            _price_q=f"As of {checked_h(d.get('checked'))}, the checked price is ${d['price']:.2f} for {d['size']} at HottPerfume."
            _sale_a=f"HottPerfume has this size at ${d['price']:.2f}. Checked {checked_h(d.get('checked'))}."
    elif _lower:
        _lo=min(_lower, key=lambda c: float(c["price"]))
        _price_q=(f"As of {checked_h(d.get('checked'))}, the buy button is ${d['price']:.2f} for {d['size']} at {d['retailer']}. {_lo['retailer']} is ${float(_lo['price']):.2f}. The two prices are within 5%, so the higher-commission store is the buy button.")
        _sale_a=f"{d['retailer']} has it at ${d['price']:.2f} versus ${d['was']:.2f} {('at '+d['was_label']) if d.get('was_label') else 'listed compare-at'}. We re-check daily and remove it when the deal ends."
    else:
        _price_q=f"As of {checked_h(d.get('checked'))}, the lowest price we verified is ${d['price']:.2f} for {d['size']} at {d['retailer']}, {d['pct_off']}% below {('the $%.2f at %s' % (d['was'],d['was_label'])) if d.get('was_label') else ('its listed $%.2f' % d['was'])}."
        _sale_a=f"{d['retailer']} has it at ${d['price']:.2f} versus ${d['was']:.2f} {('at '+d['was_label']) if d.get('was_label') else 'listed compare-at'}. We re-check daily and remove it when the deal ends."
    if d.get("retailer")=="HottPerfume":
        _auth="HottPerfume is the retailer on this price check for the sealed bottle. Marketplace sellers, open-box bottles, and tester listings are left out."
    elif d.get("retailer")=="eCosmetics":
        _auth="eCosmetics is the retailer on this price check for the sealed bottle. Marketplace sellers and tester listings are left out."
    else:
        _auth=f"{d['retailer']} is a long-established US fragrance chain selling genuine designer brands. We exclude marketplace sellers and tester listings."
    qs=[(f"What is the cheapest price for {full} right now?", _price_q),
        (f"Is {full} on sale?", _sale_a),
        (f"Is the {d['retailer']} {full} authentic?", _auth),
        (f"How much does {full} cost per ounce?",
         ((f"At ${d['price']:.2f} for {d['size']} it works out to ${per_oz(d):.2f} per ounce"
           +(f" (${per_ml(d):.2f} per ml)" if per_ml(d) else "")
           +f". {CHECKOUT_NOTE}")
          if per_oz(d) and d.get("retailer")=="HottPerfume"
          else (f"At ${d['price']:.2f} for {d['size']} it works out to ${per_oz(d):.2f} per ounce"
           +(f" (${per_ml(d):.2f} per ml)" if per_ml(d) else "")
           +f", and you save ${d['was']-d['price']:.2f} versus the ${d['was']:.2f} listed price. {CHECKOUT_NOTE}")
          if per_oz(d) and isinstance(d.get("was"), (int, float)) and not isinstance(d.get("was"), bool)
          else f"At ${d['price']:.2f} the size on this deal does not parse to a per-ounce price. {CHECKOUT_NOTE}"))]
    help_html, help_qs=proven_help(d)
    qs=qs+help_qs
    rus=roundups_of(d)
    line=seller_line(d)
    if d.get("id")=="stronger-with-you-intensely-cologne-for-men":
        when_row=checked_h(d.get("checked"))
        day=re.match(r"(.+?\d{4})", when_row)
        when_day=day.group(1) if day else f"{upd:%b %-d, %Y}"
        head=(f"<h1>{e(full)} {e(sz(d['size']))}: ${d['price']:.2f}</h1><p class='sub'>Prices checked {e(when_day)}. {season_links_text()}.</p>"
          +seller_lead(d)+shopper_row+also_line(d))
    elif line or _deal_orders(d)>0:
        when_row=checked_h(d.get("checked"))
        # Same figure as seller_lead's Buy button. A sold bottle outside a seller
        # line used to print the name only, so the h1 did not show that price.
        priced_h1=seller_h1(d) if line else f"{full} {sz(d.get('size') or '')}: ${d['price']:.2f}"
        search_h1=_SEARCH_H1.get(d.get("id"))
        if search_h1:
            priced_h1=search_h1.format(P=f"${d['price']:.2f}")
        head=(f"<h1>{e(priced_h1)}</h1><p class='sub'>Prices checked {e(when_row)}.</p>"
          +seller_lead(d)+shopper_row+seller_family_links(d)+also_popular(d)+also_line(d))
    else:
        was=d.get("was")
        was_html=f" <span class='was'>${was:.2f}</span>" if isinstance(was,(int,float)) and not isinstance(was,bool) and d.get("retailer")!="HottPerfume" else ""
        off=d.get("pct_off")
        show_off=isinstance(off,(int,float)) and not isinstance(off,bool) and int(off)>0 and (d.get("retailer")!="HottPerfume" or mix_deal(d))
        off_html=f" <span class='badge'>-{int(off)}%</span>" if show_off else ""
        chip=f" {_hott_chip()}" if d.get("retailer")=="HottPerfume" and mix_deal(d) else ""
        price=_price_of(d)
        price_html=f"${price:.2f}" if price is not None else ""
        _low=recorded_low_html(d)
        _low_html=f" {_low}" if _low else ""
        search_h1=_SEARCH_H1.get(d.get("id"))
        h1_text=search_h1.format(P=price_html) if search_h1 and price_html else f"{full} {sz(d.get('size') or '')}: {price_html}"
        head=(f"<h1>{e(h1_text)}</h1><p class='sub'>Lowest verified price: <b class='price'>{price_html}</b>{was_html}{off_html}{chip}{_low_html} at {e(d.get('retailer') or '')} · checked {checked_h(d.get('checked'))}</p>"
          +price_unit_note(d)+buy(d['url'],d.get('retailer') or '', frag_slug(d))+christmas_delivery_line(d.get("retailer"))+also_line(d)+also_popular(d))
    body=(head
      +price_tracking_html(d)
      +f"<div class='box price-shot' style='display:flex;gap:16px;flex-wrap:wrap'><img src='{e(hosted_photo(d) or PLACEHOLDER_SRC)}' alt='{e(full)}' width=220 height=220 fetchpriority=high decoding=async style='object-fit:contain'><div style='flex:1;min-width:220px'><h2 style='margin-top:0'>Price comparison</h2><table><thead><tr><th>Retailer</th><th>Size</th><th>Price</th><th>Checked</th></tr></thead><tbody>{comprows(d)}</tbody></table><p class=meta>More retailers are added as we verify them. We never list unverified prices.</p></div></div>"
      +price_alert_form(d, priced=True)
      +BREVO_FORM
      +(f"<p>{e(full)} is ${d['price']:.2f} at HottPerfume"
        +(f". {e(_hp_other['retailer'])} is ${float(_hp_other['price']):.2f} for this size" if _hp_other else "")
        +f". It is a {e((d.get('type') or 'fragrance').lower())} from {e(d['brand'])} (<a href='{PREFIX}/brands/{bslug(d['brand'])}/'>all {e(canon(d['brand']))} deals</a>{"".join(", <a href='"+PREFIX+"/best/"+ru['slug']+"/'>"+e(ru['title'].lower().replace('best ','more '))+"</a>" for ru in rus)}).</p>"
        if d.get("retailer")=="HottPerfume"
        else f"<p>{e(full)} is one of today's best {gl} deals: {d['pct_off']}% {('below the '+e(d['was_label'])+' price') if d.get('was_label') else 'off the listed price'}, a {d['type'].lower() or 'fragrance'} from {e(d['brand'])} (<a href='{PREFIX}/brands/{bslug(d['brand'])}/'>all {e(canon(d['brand']))} deals</a>{"".join(", <a href='"+PREFIX+"/best/"+ru['slug']+"/'>"+e(ru['title'].lower().replace('best ','more '))+"</a>" for ru in rus)}).</p>")
      +"".join(f"<p><b>Compare</b> <a href='{PREFIX}/vs/{v['slug']}/'>{e(v['title'])}</a></p>" for v in vs_of(d))
      +"".join(f"<p><b>Dupe comparison</b> <a href='{dupe_href(x)}'>{e(x['original'])} vs {e(x['dupe'])}</a> · {e(inspiration_label(x))}</p>" for x in D.get("dupes") or [] if dupe_priced(x) and (x.get("original_id")==d.get("id") or x.get("clone_deal_id")==d.get("id") or dupe_original_deal(x) is d))
      +(f"<h2>{e(_SALE_H2[d.get('id')])}</h2><p>The price on this page is ${d['price']:.2f} at {e(d['retailer'])}, checked {e(checked_h(d.get('checked')))}.</p>" if d.get("id") in _SALE_H2 else "")
      +help_html
      +youtube_short_html(d)
      +FRAGRANCE_GIFT_MARK
      +faqhtml(qs)+"<h2>Similar deals today</h2><div class='grid'>"+"".join(card(x) for x in others)+"</div>")
    if stock_state.state(d, upd, _FRESH_NOW)==stock_state.UNKNOWN:
        kept_note=(f"<p class='meta fresh-note'>last checked {e(checked_date(d.get('checked')))}. "
                   "Stock was not confirmed in the latest check, so this is the last verified price.</p>")
        body=body.replace("</h1>", "</h1>"+kept_note, 1)
    short=re.sub(r"( Spray)? (Cologne|Perfume|Unisex Fragrance)$","",full); P=f"${d['price']:.2f}"; Z=sz(d['size'])
    if d.get("retailer")=="HottPerfume":
        save=0
        was_bit=(f"{_hp_other['retailer']} is ${float(_hp_other['price']):.2f} for this size" if _hp_other else "checked at HottPerfume")
    else:
        save=d['was']-d['price']
        was_bit=(f"{d['pct_off']}% below the ${d['was']:.2f} {d['was_label']} price" if d.get('was_label') else f"{d['pct_off']}% off the ${d['was']:.2f} list price")
    if d.get("id")=="stronger-with-you-intensely-cologne-for-men":
        frag_title=holiday_ctr_title([d], [
            "Stronger With You Intensely Black Friday 2026: {price}",
            "SWY Intensely Black Friday 2026: {price} ({off}% Off)",
            "Buy SWY Intensely Black Friday 2026: {price}",
        ])
        frag_desc=holiday_ctr_meta("Giorgio Armani Stronger With You Intensely", [d])
    elif line:
        frag_title, frag_desc=seller_title_meta(d)
    else:
        if d.get("retailer")=="HottPerfume":
            frag_title=fit([f"Buy {short} {Z}: {P}", f"{short} {Z}: {P}", f"{short}: {P}", f"{full}: {P}"])
            frag_desc=fit([
                f"{full} {Z} is {P} at HottPerfume. {was_bit}. Sealed bottle, checked {checked_date(d.get('checked'))}.",
                f"{full} {Z} is {P} at HottPerfume. Checked {checked_date(d.get('checked'))}.",
                f"{short} {Z} is {P} at HottPerfume. Checked {checked_date(d.get('checked'))}.",
            ],160)
        else:
            frag_title=fit([f"{full} {Z} Sale: {P} ({d['pct_off']}% Off) – Cheapest Price {upd:%b %Y}",f"{full} {Z} Sale: {P} ({d['pct_off']}% Off)",f"{short} {Z} Sale: {P} ({d['pct_off']}% Off)",f"{short} {Z}: {P} ({d['pct_off']}% Off)",f"{short}: {P} ({d['pct_off']}% Off)",f"{short.replace(canon(d['brand'])+' ','',1).replace(d['brand']+' ','',1)} {Z}: {P} ({d['pct_off']}% Off)"])
            frag_desc=fit([f"{full} {Z} is {P} at {d['retailer']}, {was_bit} (save ${save:.2f}). Sealed bottle, checked {checked_date(d.get('checked'))}.",
               f"{full} {Z} is {P} at {d['retailer']}, {was_bit}. Sealed, checked {checked_date(d.get('checked'))}.",
               f"{full} {Z} for {P} at {d['retailer']} ({was_bit}). Checked {checked_date(d.get('checked'))}."],160)
        search_title=_SEARCH_TITLE.get(d.get("id"))
        if search_title:
            cand=search_title.format(P=P)
            if len(cand)<=60 and P in cand:
                frag_title=cand
        search_meta=_SEARCH_META.get(d.get("id"))
        if search_meta:
            cand=search_meta.format(P=P, retailer=d["retailer"], pct=d.get("pct_off") or 0, when=checked_date(d.get("checked")))
            if 70<=len(cand)<=160 and P in cand:
                frag_desc=cand
    video_ld=youtube_short_ld(d)
    frag_ld=[itemlist([d], f"{full} {sz(d['size'])}"), prod_ld(d, name=f"{full} {d['size']}", brand=d['brand']), faqld(qs)]
    if video_ld:
        frag_ld.append(video_ld)
    page(frag_rel, frag_title, frag_desc, body, frag_ld, **share_kwargs(d))
    FRAGRANCE_PAGES.append((frag_rel, d))
    if line: SELLER_PAGES.append((frag_rel, d))
write_kept_fragrance_pages()
def nohouse(n):
    """Name without the house prefix (Armaf/Lattafa/MFK/YSL...), for titles that would run past 60 chars."""
    w=re.sub(r' [(].*?[)]','',n).split(); k=2 if w[0] in ("Al","Ariana") else 1
    return " ".join(w[k:]) if len(w)>k else n
def house(name):
    w=(name or "").split()
    if not w: return ""
    return " ".join(w[:2]) if w[0] in ("Al","Ariana") else w[0]
def original_house(name):
    """Designer house of the fragrance being copied. Chanel is named mid-string on Bleu de Chanel."""
    n=(name or "").lower()
    if "chanel" in n: return "chanel"
    if n.startswith("ysl"): return "ysl"
    if n.startswith("mfk"): return "mfk"
    if n.startswith("jean paul"): return "jean paul gaultier"
    return (n.split() or [""])[0]
def dupe_original_price_html(d):
    live=dupe_original_deal(d)
    if live:
        unit=per_100ml(live)
        unit_bit=f" · ${unit:.2f}/100ml" if unit else ""
        href=f"{PREFIX}/fragrance/{frag_slug(live)}/"
        return (f"<a href='{href}'>{e(fullname(live))}</a> ${live['price']:.2f} "
                f"({e(live.get('size') or '')}) at {e(live.get('retailer') or '')}{unit_bit}")
    return e(designer_price_text(d))
def related_dupe_picks(d, limit=6):
    """Same original, then the same hub or designer house, then the dupe's own house, then the rest."""
    others=[x for x in D["dupes"] if x is not d and dupe_indexable(x)]
    hb=hub_of(d)
    in_hub={id(x) for x in (hb["items"] if hb else [])}
    oh=original_house(d.get("original") or "")
    dh=house(d.get("dupe") or "").lower()
    def tier(x):
        if x.get("original")==d.get("original"): return 0
        if id(x) in in_hub: return 1
        if oh and original_house(x.get("original") or "")==oh: return 2
        if dh and house(x.get("dupe") or "").lower()==dh: return 3
        return 4
    return sorted(others, key=lambda x:(tier(x), D["dupes"].index(x)))[:limit]
def chip_section(heading, pairs):
    links="".join(f"<a href='{href}'>{e(label)}</a>" for href, label in pairs)
    return f"<section class='box'><h2 style='margin-top:0'>{e(heading)}</h2><div class='chips'>{links}</div></section>"
def related_dupes_section(d):
    pairs=[]
    hb=hub_of(d)
    if hb: pairs.append((f"{PREFIX}/dupes/{hb['slug']}/", hb["title"]))
    for x in related_dupe_picks(d, 6):
        pairs.append((dupe_href(x), f"{x['original']} → {x['dupe']}"))
    pairs.append((f"{PREFIX}/dupes/", "All dupes"))
    return chip_section("Related dupes", pairs)+DUPE_GIFT_MARK
def _dupe_words(s):
    return re.sub(r"[^a-z0-9]+"," ", str(s or "").lower())
def dupe_audience(d):
    """men / women / unisex from the product name, the priced URL, or the retailer handle.

    A cited cologne roundup is used only when those fields say nothing.
    """
    def hit(text):
        if re.search(r"\b(for women|woman|women|mademoiselle)\b", text): return "women"
        if re.search(r"\b(for men|homme|male|man)\b", text): return "men"
        if re.search(r"\bunisex\b", text): return "unisex"
        return None
    named=hit(_dupe_words(f"{d.get('dupe') or ''} {d.get('original') or ''}"))
    if named in ("men","women"): return named
    url_hit=hit(_dupe_words(d.get("url")))
    handle_hit=hit(_dupe_words(d.get("handle")))
    if "unisex" in (url_hit, handle_hit) and "women" not in (url_hit, handle_hit):
        return "unisex"
    if url_hit: return url_hit
    if handle_hit: return handle_hit
    gender=str(d.get("gender") or "").strip().lower()
    if gender in ("men","women","unisex"): return gender
    if named: return named
    if re.search(r"\bcologne\b", _dupe_words(" ".join(d.get("sources") or []))): return "men"
    return None
# Scent families are the note roundups already in config. Price roundups are not families.
_SCENT_FAMILY_SLUGS=(
    "fresh-citrus-cologne-deals","vanilla-sweet-fragrance-deals","floral-perfume-deals",
    "woody-amber-cologne-deals","warm-spicy-cologne-deals","fresh-perfume-deals-under-50",
)
_NOTE_STOP=frozenset("""
with from that this into over under than then and the for notes note base accord accords
scent scents listed range checked overall scored altscent scentfile dupenote per adds closer
read twist playful office polished spray eau parfum toilette cologne perfume fragrance
unisex women woman price today bottle more most other their they have been were which while
where about after before black white green pink blue down softer airy rich clean cool warm
play widely original alternative community dry aroma aromas smell smells like very just
only also each both same your our not but can may
""".split())
def _note_tokens(text):
    text=re.sub(r"https?://\S+"," ", str(text or ""))
    text=re.sub(r"\$\d[\d.,]*"," ", text)
    return {w for w in re.findall(r"[a-z]{4,}", text.lower()) if w not in _NOTE_STOP}
def _build_scent_index():
    known={r["slug"]: r for r in CFG.get("roundups") or []}
    vocab={}; members={}
    for slug in _SCENT_FAMILY_SLUGS:
        row=known.get(slug)
        if not row: continue
        words=set(); ids=set()
        for it in row.get("items") or []:
            if it.get("id"): ids.add(it["id"])
            words |= _note_tokens(it.get("notes"))
        if words:
            vocab[slug]=words
            members[slug]=ids
    return vocab, members
_FAMILY_VOCAB,_FAMILY_MEMBERS=_build_scent_index()
_DEAL_FAMILIES={}
for _slug,_ids in _FAMILY_MEMBERS.items():
    for _i in _ids: _DEAL_FAMILIES.setdefault(_i, set()).add(_slug)
_FAMILY_WORDS=set().union(*_FAMILY_VOCAB.values()) if _FAMILY_VOCAB else set()
DUPE_DEAL_TARGET=6
DUPE_DEAL_PICKS={}
def _card_deal_ok(d):
    """A deals.json row the shared card can render. No price is filled in here."""
    if d.get("in_stock") is False: return False
    if isinstance(d.get("price"), bool) or not isinstance(d.get("price"), (int, float)): return False
    if isinstance(d.get("was"), bool) or not isinstance(d.get("was"), (int, float)): return False
    if isinstance(d.get("pct_off"), bool) or not isinstance(d.get("pct_off"), (int, float)): return False
    return bool(d.get("url") and d.get("retailer") and d.get("brand") and d.get("name") and d.get("id"))
def _is_exact_deal(dupe, deal):
    """True when this deals.json row is the dupe or the original, not a neighbor."""
    handle=dupe.get("handle")
    if handle and handle==deal.get("id"): return True
    blob=_dupe_words(f"{deal.get('brand') or ''} {deal.get('name') or ''}").strip()
    if not blob: return False
    for raw in (dupe.get("dupe"), dupe.get("original")):
        phrase=_dupe_words(raw).strip()
        if len(phrase)>=8 and phrase in blob: return True
    return False
def _scent_blob(dupe):
    """This pair's notes. When they name no family, borrow a closer original's notes."""
    blob=dupe.get("notes") or ""
    if _note_tokens(blob) & _FAMILY_WORDS: return blob
    orig=dupe.get("original") or ""
    extra=[]
    for other in D["dupes"]:
        if other is dupe: continue
        oth=other.get("original") or ""
        if oth and oth!=orig and (orig.startswith(oth) or oth.startswith(orig)):
            extra.append(other.get("notes") or "")
    return " ".join([blob]+extra)
def _house_keys(dupe):
    keys=set()
    for key in (house(dupe.get("dupe") or "").lower().strip(), original_house(dupe.get("original") or "").lower().strip()):
        if len(key)>=3: keys.add(key)
    return keys
def _brand_match(deal, keys):
    b=(deal.get("brand") or "").lower().strip()
    if len(b)<3: return False
    return any(b==k or b.startswith(k+" ") or k.startswith(b+" ") for k in keys)
def _dupe_families(tokens):
    return {slug for slug, words in _FAMILY_VOCAB.items() if tokens & words}
def _score_deal(dupe, deal, tokens, families, keys, aud):
    score=0; why=set()
    if _brand_match(deal, keys):
        score+=6; why.add("brand")
    g=deal.get("gender")
    if aud in ("men","women") and g==aud:
        score+=3; why.add("gender")
    elif aud in ("men","women") and g=="unisex":
        score+=1; why.add("gender")
    elif aud=="unisex" and g=="unisex":
        score+=2; why.add("gender")
    overlap=tokens & _note_tokens(NOTE_BY_ID.get(deal.get("id"), ""))
    if overlap:
        score+=2*len(overlap); why.add("scent")
    if families and (_DEAL_FAMILIES.get(deal.get("id"), set()) & families):
        score+=2; why.add("scent")
    return score, why
def pick_dupe_deals(dupe):
    """Exact deals.json rows, then similar rows until the page has a full card grid.

    Similar rows stay inside the dupe's gender when that pool is large enough.
    Rank is shared brand, then gender, then scent-family notes already stored on the deal.
    """
    feed=[d for d in deals if _card_deal_ok(d)]
    exact=[d for d in feed if _is_exact_deal(dupe, d)]
    exact.sort(key=lambda d:(-(d.get("pct_off") or 0), d["price"], d["id"]))
    used={d["id"] for d in exact}
    rest=[d for d in feed if d["id"] not in used]
    need=max(0, DUPE_DEAL_TARGET-len(exact))
    if not exact: need=DUPE_DEAL_TARGET
    tokens=_note_tokens(_scent_blob(dupe))
    families=_dupe_families(tokens)
    keys=_house_keys(dupe)
    aud=dupe_audience(dupe)
    pool=rest
    if aud in ("men","women"):
        pref=[d for d in rest if d.get("gender") in (aud, "unisex")]
        if len(pref)>=need: pool=pref
    def ranked(rows):
        scored=[(*_score_deal(dupe, d, tokens, families, keys, aud), d) for d in rows]
        scored.sort(key=lambda row:(-row[0], -(row[2].get("pct_off") or 0), row[2]["price"], row[2]["id"]))
        return scored
    chosen=ranked(pool)[:need]
    similar=[row[2] for row in chosen]
    reasons=set().union(*(row[1] for row in chosen)) if chosen else set()
    if len(exact)+len(similar)<DUPE_DEAL_TARGET:
        have={d["id"] for d in similar}
        for score, why, d in ranked([d for d in rest if d["id"] not in have]):
            if len(exact)+len(similar)>=DUPE_DEAL_TARGET: break
            similar.append(d); reasons |= why
    if len(exact)+len(similar)<DUPE_DEAL_TARGET:
        raise SystemExit(f"dupe page for {dupe.get('dupe')}: {len(exact)+len(similar)} deal cards, need {DUPE_DEAL_TARGET}")
    return exact, similar, reasons
def dupe_deals_html(d):
    """Deal cards for one dupe page. Prices come only from the deals passed to card()."""
    exact, similar, reasons=pick_dupe_deals(d)
    DUPE_DEAL_PICKS[id(d)]={"exact":exact,"similar":similar,"reasons":reasons}
    parts=[]
    if exact:
        lead="These match the dupe or the original in today's deals. Prices are the ones we already checked."
        if "$" in lead: raise SystemExit("dupe deal copy contains a price")
        parts.append("<section class='box'><h2 style='margin-top:0'>Matching deals in stock now</h2>"
            f"<p>{e(lead)}</p><div class='grid'>"+"".join(card(x) for x in exact)+"</div></section>")
    if similar:
        if exact:
            lead="These bottles are from the deals we already checked, ranked by shared gender, scent family, or brand. They are not the dupe or the original."
        else:
            lead="The exact dupe and the original are not in today's deals. These bottles are from the deals we already checked, ranked by shared gender, scent family, or brand."
        if "$" in lead: raise SystemExit("dupe deal copy contains a price")
        parts.append("<section class='box'><h2 style='margin-top:0'>Similar deals in stock now</h2>"
            f"<p>{e(lead)}</p><div class='grid'>"+"".join(card(x) for x in similar)+"</div></section>")
    print(f"dupe deals: {d.get('dupe')} exact={len(exact)} similar={len(similar)} ({','.join(sorted(reasons)) or 'feed'})")
    return "".join(parts)
DUPE_PAGES=[]
for d in D["dupes"]:
    s=slug(f"{d['original']} dupe {d['dupe']}"); use_sid("dupe", s); o=d['original']
    KW+=[f"{o.lower()} dupe",f"best cheap {o.lower()} dupe {upd.year}",f"{d['dupe'].lower()} vs {o.lower()}"]
    priced=dupe_priced(d)
    indexed=dupe_indexable(d)
    pr=f"${d['price']:.2f} for {d['size']} at {d['retailer']}" if priced else "not yet price-verified by us"
    unit=per_100ml(d) if priced else None
    unit_bit=(f" ${unit:.2f}/100ml." if unit else "")
    label=inspiration_label(d)
    live=dupe_original_deal(d)
    clone_cell=(f"${d['price']:.2f} ({e(d['size'])})"+(f" · ${unit:.2f}/100ml" if unit else "") if priced else "Not in this check")
    qs=[(f"What is the best cheap {o} dupe in {upd.year}?",f"{d['dupe']} is a {label} alternative to {o}: {d['notes']}. Today: {pr}."),
        (f"Does {d['dupe']} smell like {o}?",f"This is a {label} comparison ({d['notes']}). It is an original fragrance sold under its own name, not a counterfeit; expect differences in the dry-down."),
        (f"Where can I buy {d['dupe']} cheapest?",f"The lowest price we verified is {pr}" + (f" (checked {checked_h(d.get('checked'))})." if priced else ". Check back; we add prices only after verifying them.")),
        (f"What does {d['dupe']} cost per 100 ml?", (f"${unit:.2f} per 100 ml at ${d['price']:.2f} for {d['size']}." if unit else "The checked size does not parse to a per-100 ml price."))]
    lead=""
    if priced:
        stamp=checked_h(d.get("checked"))
        lead=(f"<div class='lead-offer'><p class='meta'>Best clone price · Price checked {e(stamp)}</p>"
              f"<p class='lead-name'><b>{e(d['dupe'])}</b> · {e(d.get('size') or '')}</p>"
              f"<p class='lead-price'><span class='price'>${d['price']:.2f}</span> <span class='meta'>at {e(d.get('retailer') or '')}</span>"
              +(f" <span class='unit'>${unit:.2f}/100ml</span>" if unit else "")
              +"</p>"
              +buy(d['url'], d['retailer'])
              +also_line(d)
              +"</div>")
    compare_copy=d.get("compare") or f"{d['dupe']} is listed here as a {label} alternative to {o}. Prices are only the ones already checked."
    orig_link=""
    if live:
        orig_link=f"<p>Designer bottle in today's check: <a href='{PREFIX}/fragrance/{frag_slug(live)}/'>{e(fullname(live))}</a> · ${live['price']:.2f}.</p>"
    clone_deal=BYID.get(d.get("clone_deal_id") or "")
    clone_link=""
    if clone_deal and _vs_live(clone_deal):
        clone_link=f"<p>Clone bottle in today's deals: <a href='{PREFIX}/fragrance/{frag_slug(clone_deal)}/'>{e(fullname(clone_deal))}</a> · ${clone_deal['price']:.2f}.</p>"
    body=(f"<h1>Best {e(o)} dupe: {e(d['dupe'])}</h1><p class='sub'>{e(d['notes'])} · {('<b class=price>$%.2f</b> today at %s' % (d['price'],e(d['retailer']))) if priced else 'price not verified yet'}{(' · checked '+e(checked_h(d.get('checked')))) if priced else ''}</p>"
      +lead
      +inspiration_html(d)
      +f"<p>{e(compare_copy)}</p>"
      +orig_link+clone_link
      +f"<div class='box'><h2 style='margin-top:0'>{e(o)} vs {e(d['dupe'])}</h2><table><thead><tr><th></th><th>{e(o)}</th><th>{e(d['dupe'])}</th></tr></thead><tbody><tr><td>Designer price</td><td>{dupe_original_price_html(d)}</td><td>{clone_cell}</td></tr><tr><td>Inspiration</td><td colspan=2>{e(label)}</td></tr><tr><td>Profile</td><td colspan=2>{e(d['notes'])}</td></tr><tr><td>Sources</td><td colspan=2>{' '.join(source_link(x, i) for i,x in enumerate(d.get('sources') or [])) or 'None stored'}</td></tr></tbody></table></div>"
      +((f"<div class='box'><h2 style='margin-top:0'>Where to buy {e(d['dupe'])} cheapest</h2><table><thead><tr><th>Retailer</th><th>Size</th><th>Price</th><th>Checked</th></tr></thead><tbody>{comprows(d)}</tbody></table></div>") if d.get('comps') else "")+dupe_deals_html(d)+faqhtml(qs)+related_dupes_section(d))
    DUPE_PAGES.append((f"dupe/{s}/index.html", d))
    lds=[faqld(qs)]+([prod_ld(d, name=d['dupe'], brand=d['dupe'].split()[0])] if priced else [])
    PR=(f" ${d['price']:.2f}" if priced else "")
    bare=re.sub(r' [(].*?[)]','',o)
    note=d['notes'].rstrip('.')
    if priced:
        dmeta=f"{d['dupe']} vs {o}: {note.split(';')[0].rstrip('.')}. ${d['price']:.2f} for {d['size']} at {d['retailer']} today.{unit_bit} {label.capitalize()} comparison. Cited sources."
        dmeta=clip(dmeta, 160)
    else:
        dmeta=fit([f"{d['dupe']} vs {o}: {note}. No live retailer price verified yet. Cited sources, authentic bottles only.",
                   f"{d['dupe']} vs {o}: {note.split(';')[0].rstrip('.')}. No live price verified yet. Cited sources only."],160)
    # Creed Aventus's full "Best … Dupe" line is over 60 characters, so the old
    # fallback dropped Best. Keep Best, the dupe name, and the checked price.
    aventus_title=(f"Best Aventus Dupe: {d['dupe']}{PR}" if o=="Creed Aventus" and priced else "")
    page(f"dupe/{s}/index.html",fit([f"Best {o} Dupe {upd.year}: {d['dupe']}{PR}",f"Best {o} Dupe: {d['dupe']}{PR}",aventus_title,f"{o} Dupe: {d['dupe']}{PR}",f"{bare} Dupe: {nohouse(d['dupe'])}{PR}" if priced else "",f"{nohouse(o)} Dupe: {nohouse(d['dupe'])}{PR}" if priced else "",f"{nohouse(d['dupe'])}{PR}" if priced else "",f"From{PR}: {nohouse(d['dupe'])}" if priced else "",f"{o} Dupe: {d['dupe']}",f"{bare} Dupe: {re.sub(r' [(].*?[)]','',d['dupe'])}",f"{o} Dupe: {nohouse(d['dupe'])}",f"{nohouse(o)} Dupe: {nohouse(d['dupe'])}"]),
      dmeta,body,lds,index=indexed,feed=indexed,robots=None if indexed else "noindex,follow")
    if not indexed:
        print(f"dupe page /dupe/{s}/: noindex,follow ({'no priced clone' if not priced else 'thin pair'})")
def picks(cheap,val,big,lead=None):
    """Quick-pick bullets; merges labels when one bottle wins several, so the list never repeats itself.

    A lead-anchored page (config lead_anchor) puts its named bottle first as
    the top pick, so the cheapest alternative no longer leads the list."""
    out=[]
    entries=[("Lowest price",cheap,f"{cheap['size']} at ${cheap['price']:.2f}"),("best value per ounce",val,(f"${per_oz(val):.2f}/oz" if per_oz(val) else None)),("biggest discount",big,f"-{big['pct_off']}%")]
    if lead is not None:
        entries.insert(0,("Top pick",lead,f"{lead['size']} at ${lead['price']:.2f} at {lead['retailer']}"))
    for lab,d,extra in entries:
        if not extra: continue
        hit=next((o for o in out if o[1] is d),None)
        if hit: hit[0].append(lab); hit[2].append(extra)
        else: out.append(([lab],d,[extra]))
    return "".join(f"<li><b>{e(' + '.join(l).capitalize())}:</b> <a href='{PREFIX}/fragrance/{frag_slug(d)}/'>{e(fullname(d))}</a> ({e(', '.join(x))})</li>" for l,d,x in out)
# ---------- buying-guide roundups (/best/<slug>/) ----------
def offer_item(d, name, brand):
    x=prod_ld(d, name=name, brand=brand); x.pop("@context",None); return x
for r in ROUNDUPS:
    use_sid("best", r["slug"])
    ds=sorted([d for d in r["items"] if price_is_current(d.get("checked"))],key=lambda d:(per_oz(d) or 999,d['price']))
    if len(ds)<3:
        print(f"SKIP /best/{r.get('slug')}/: fewer than 3 prices checked within 72 hours")
        continue
    n=len(ds); N=r['noun']
    cheap=lowest_confirmed(ds); val=ds[0]; big=max(ds,key=lambda d:d['pct_off'])
    SC=r['scope']; KW+=[r['title'].lower().replace('best ','best cheap ').replace(' deals',''),r['title'].lower(),f"designer {N} {SC}"]
    others=[x for x in ROUNDUPS if x is not r]
    NT=r.get('notes') or {}
    rows="".join(f"<tr><td><a href='{PREFIX}/fragrance/{frag_slug(d)}/'>{e(fullname(d))}</a><div class=meta>{e(d['type'] or '')}{(' · '+e(NT[d['id']])) if d['id'] in NT else ''}</div></td><td>{e(d['size'])}</td><td><b>${d['price']:.2f}</b>{'' if d.get('retailer')=='HottPerfume' else ' <span class=was>$%.2f</span>' % d['was']}</td><td>{('$%.2f' % per_oz(d)) if per_oz(d) else '—'}</td><td>{'' if (d.get('retailer')=='HottPerfume' and not mix_deal(d)) or not isinstance(d.get('pct_off'), (int, float)) or isinstance(d.get('pct_off'), bool) or int(d.get('pct_off') or 0)<=0 else '<span class=badge>-%s%%</span>' % int(d['pct_off'])}</td><td>{ext_a(d['url'], 'Buy at '+e(d['retailer']), placement='table', product=frag_slug(d))}</td></tr>" for d in ds)
    qs=[(f"What is the cheapest {N} deal {SC} today?",f"As of {upd_h}, the lowest verified price is {fullname(cheap)} {cheap['size']} at ${cheap['price']:.2f} from {cheap['retailer']} ({cheap['pct_off']}% off ${cheap['was']:.2f})."),
        (f"Which {N} {SC} is the best value per ounce?",f"{fullname(val)} at ${per_oz(val):.2f} per ounce (${val['price']:.2f} for {val['size']})." if per_oz(val) else f"{fullname(val)} at ${val['price']:.2f}."),
        (f"Which {N} {SC} has the biggest discount?",f"{fullname(big)}: {big['pct_off']}% off, ${big['price']:.2f} versus ${big['was']:.2f} {('at '+big['was_label']) if big.get('was_label') else 'listed compare-at'}."),
        (f"Are these {N} deals authentic?","Yes. We list Perfumania, FragranceShop, FragranceNet, and eCosmetics, and exclude marketplace sellers, testers and unboxed bottles."),
        ("How often are these prices updated?",f"Every day. Each price, compare-at price and stock status is re-checked from the retailer's live product data; anything that drops below 15% off or sells out is removed automatically. Last check: {upd_h}.")]+[tuple(x) for x in r.get('faq',[])]
    gift_split=""
    if r["slug"]=="luxury-fragrance-deals":
        gift_split=(f"<p>Gift lists in this range: <a href='{PREFIX}/gifts/luxury-cologne-gifts-for-him/'>luxury cologne gifts for him</a>, "
                    f"<a href='{PREFIX}/gifts/luxury-perfume-gifts-for-her/'>luxury perfume gifts for her</a>, and "
                    f"<a href='{PREFIX}/gifts/luxury-fragrance-gifts/'>luxury fragrance gifts</a>. "
                    f"The bottles here whose checked price is under $100 are on "
                    f"<a href='{PREFIX}/gifts/luxury-fragrance-gifts-under-100/'>luxury fragrance gifts under $100</a>.</p>")
    link_html=""
    if r.get("links"):
        built_vs={v["slug"] for v in VS}
        built_gifts={g["slug"] for g in GIFT_GUIDES}
        chips=[]
        for l in r["links"]:
            if not isinstance(l, dict) or not l.get("href") or not l.get("label"):
                continue
            href=l["href"]
            slug_s=href.strip("/").split("/")[-1]
            if href.startswith("/vs/") and slug_s not in built_vs:
                continue
            if href.startswith("/best/") and slug_s not in {r["slug"] for r in ROUNDUPS}:
                continue
            if href.startswith("/gifts/") and href.strip("/")!="gifts" and slug_s not in built_gifts:
                continue
            if href.startswith("/fragrance/") and slug_s not in {frag_slug(d) for d in deals}:
                continue
            if href.startswith("/brands/") and href.strip("/")!="brands" and slug_s not in {bslug(b) for b in brands}:
                continue
            chips.append(f"<a href='{PREFIX}{href}'>{e(l['label'])}</a>")
        link_html=("<p class='chips'>"+"".join(chips)+"</p>") if chips else ""
    lead_html=""
    lead_row=next((d for d in ds if d.get("id")==r.get("lead_id")), None) if r.get("lead_id") else None
    if lead_row is None and r.get("lead_soft"):
        live={d.get("id") for d in ds}
        lead_row=next((d for d in r["items"] if d.get("id") in live), None)
    if lead_row:
        lead_others=[d for d in ds if d is not lead_row]
        also_rows=[]
        seen=set()
        if r.get("also_ids"):
            pool=[]
            for also_id in r["also_ids"]:
                other=BYID.get(also_id)
                if other and other.get("id")!=lead_row.get("id"):
                    pool.append(other)
            if not pool:
                pool=lead_others
        else:
            pool=list(_CONVERTERS) if r.get("proven_also") else []
            pool=pool+lead_others
        for other in pool:
            if other.get("id")==lead_row.get("id") or other.get("id") in seen: continue
            seen.add(other.get("id"))
            also_rows.append(other)
        also=("<p class='also'>also popular: "+" · ".join(
            f"<a href='{PREFIX}/fragrance/{frag_slug(d)}/'>{e(fullname(d))}</a> · ${d['price']:.2f}" for d in also_rows)+"</p>") if also_rows else ""
        lead_html=lead_offer([lead_row], week_row=lead_row if lead_row.get("id") in _SOLD_DEAL_IDS else None)+also
    lead_anchor=bool(r.get("lead_anchor") and lead_row)
    h1_price=f": ${lead_row['price']:.2f}" if lead_anchor else ""
    body=(f"<h1>{e(r['title'])}{h1_price} ({upd:%b %-d, %Y})</h1><p class='sub'>{n} authentic {r['who']} fragrances {SC}, each at least 15% below its listed price · checked {upd_h}</p>"
      +lead_html
      +(f"<p>{e(r['lead'])}</p>" if r.get('lead') else "")
      +link_html
      +gift_split
      +"<div class='box'><h2 style='margin-top:0'>Quick picks</h2><ul>"+picks(cheap,val,big,lead=lead_row if lead_anchor else None)+"</ul>"
      +"<p class='meta'>How we pick: "+e(r['rule'])+", at least 15% below the retailer's listed compare-at price (or another authorized retailer's price, where shown), in stock, and sold by an authorized retailer. Sorted by price per ounce so bigger bottles get credit for real value, not just a low sticker.</p></div>"
      +f"<table><thead><tr><th>Fragrance</th><th>Size</th><th>Price</th><th>Per oz</th><th>Off</th><th></th></tr></thead><tbody>{rows}</tbody></table>"
      +BREVO_FORM
      +f"<h2>All {n} picks</h2><div class='grid'>{''.join(card(d) for d in ds)}</div>"+faqhtml(qs)
      +"<p class='chips'>"+"".join(f"<a href='{PREFIX}/best/{x['slug']}/'>{e(x['title'])}</a>" for x in others)+"".join(f"<a href='{PREFIX}/gifts/{g['slug']}/'>{e(g.get('chip') or g['title'])}</a>" for g in GIFT_GUIDES if any(d in g['picks'] for d in ds))+f"<a href='{PREFIX}/men/'>All men's deals</a><a href='{PREFIX}/women/'>All women's deals</a><a href='{PREFIX}/dupes/'>Designer dupes</a></p>")
    _il_items=[x for d in ds if (x:=offer_item(d, f"{fullname(d)} {d['size']}", d['brand'])).get("offers")]
    il={"@context":"https://schema.org","@type":"ItemList","name":r['title'],"numberOfItems":len(_il_items),"itemListElement":[{"@type":"ListItem","position":i+1,"item":x} for i,x in enumerate(_il_items)]}
    CP=f"${cheap['price']:.2f}"
    lead=(r.get("meta_lead") or "").strip()
    meta_cands=[]
    if lead_anchor:
        # Lead-anchored page: the meta leads with the named bottle's own
        # price, not the cheapest alternative's.
        meta_cands.append(f"{fullname(lead_row)} {lead_row['size']} is ${lead_row['price']:.2f} at {lead_row['retailer']}. {n} picks, all 15%+ off, checked {upd:%b %-d, %Y}.")
    if lead:
        meta_cands.append(f"{lead} {n} picks from {CP} ({fullname(cheap)}), all 15%+ off. Checked {upd:%b %-d, %Y}.")
    meta_cands+=[f"{n} authentic {r['who']} {N}s {SC}, all 15%+ off, from ${cheap['price']:.2f} ({fullname(cheap)}). Ranked by price per ounce, checked {upd:%b %-d, %Y}.",
           f"{n} authentic {r['who']} {N}s {SC}, all 15%+ off, from {CP} ({fullname(cheap)}). Checked {upd:%b %-d}.",
           f"{n} authentic {r['who']} {N}s {SC}, all 15%+ off at authorized retailers, from {CP}. Ranked by price per ounce, checked {upd:%b %-d}."]
    head=r["title"]
    tag=(str(r.get("title_tag") or "").strip() or head)
    title_cands=[]
    if str(r.get("title_tag") or "").strip():
        title_cands += [f"{tag}: {n} Picks From {CP}", f"{tag} From {CP}", f"From {CP}: {tag}"]
    title_cands += [f"{head} Today ({upd:%b %-d}): {n} Authentic Picks | {NAME}", f"{head} Today: {n} Picks From {CP}", f"{head}: {n} Picks From {CP}", f"{n} Picks From {CP}: {head}", f"From {CP}: {head}", f"{head} ({upd:%b %Y})"]
    if lead_anchor:
        # Lead-anchored page: the title leads with the named bottle's own
        # price, not the cheapest alternative's from-price.
        LP=f"${lead_row['price']:.2f}"
        title_cands=[f"{tag}: {LP}", f"{tag} From {LP}", f"{tag}: {fullname(lead_row)} {LP}"]+title_cands
    _best_rel=f"best/{r['slug']}/index.html"
    _best_archive=sale_archive_noindex(_best_rel)
    page(_best_rel,fit(title_cands),
      fit(meta_cands,160),body,[il,faqld(qs)],
      index=not _best_archive, feed=not _best_archive,
      robots="noindex,follow" if _best_archive else None,
      **share_kwargs(lead_row or cheap))
def srclinks(srcs): return " ".join(source_link(u, i) for i,u in enumerate(srcs))
def hubrow(x):
    link=f"{PREFIX}/dupe/{slug(x['original']+' dupe '+x['dupe'])}/"
    op=f"<div class=meta>{e(x['original_price'])}</div>" if x.get('original_price') else ""
    if x.get('price'):
        price=f"<b>${x['price']:.2f}</b> ({e(x['size'])}) "+ext_a(x['url'],e(x['retailer']), placement="table"); po=per_oz(x); pz=f"${po:.2f}" if po else "—"
    else: price="<span class=meta>not price-verified yet</span>"; pz="—"
    return f"<tr><td><b>{e(x['original'])}</b>{op}</td><td><b><a href='{link}'>{e(x['dupe'])}</a></b><div class=meta>{e(x['notes'])}</div></td><td>{price}</td><td>{pz}</td><td class=meta>{srclinks(x['sources'])}</td></tr>"
# ---------- dupe hubs (/dupes/<slug>/) ----------
for h in HUBS:
    use_sid("hub", h["slug"])
    ms=h["items"]; T=h["topic"]; pr=[x for x in ms if x.get('price')]
    rows="".join(hubrow(x) for x in ms)
    cheapest=min(pr,key=lambda x:x['price']) if pr else None
    houses=", ".join(dict.fromkeys(house(x['dupe']) for x in ms))
    KW+=[f"best {T.lower()} dupes",f"{T.lower()} dupes {upd.year}",f"cheapest {T.lower()} dupe"]
    qs=[(f"What is the cheapest {T} dupe right now?",(f"{cheapest['dupe']} at ${cheapest['price']:.2f} for {cheapest['size']} from {cheapest['retailer']}, verified {upd_h}." if cheapest else "We haven't verified a live price for these dupes yet; we only show prices we have checked.")),
        (f"What are the most-cited {T} dupes?","; ".join(f"{x['dupe']} for {x['original']} ({x['notes'].rstrip('.')}; {len(x['sources'])} cited source{'s' if len(x['sources'])>1 else ''})" for x in ms)+"."),
        (f"Are {T} dupes counterfeits?",f"No. These are original fragrances sold under their own brand names ({houses}) that fragrance communities compare to the designer scent. Counterfeits copy a designer's name and bottle; we never list those."),
        ("Where do the prices come from?",f"Dupe prices are pulled from the retailer's live product data and re-checked daily (last check {upd_h}). Designer-original prices come from the cited source and date shown next to them.")]
    body=(f"<h1>{e(h['title'])} {upd.year}: {len(ms)} alternatives compared</h1><p class='sub'>{e(h['intro'])}</p>"
      +(f"<p><b>Cheapest verified today:</b> <a href='{PREFIX}/dupe/{slug(cheapest['original']+' dupe '+cheapest['dupe'])}/'>{e(cheapest['dupe'])}</a> at ${cheapest['price']:.2f} ({e(cheapest['size'])}) · checked {upd_h}</p>"+buy(cheapest['url'],cheapest['retailer']) if cheapest else "")
      +f"<table><thead><tr><th>Designer original</th><th>Dupe &amp; profile</th><th>Today's price</th><th>Per oz</th><th>Sources</th></tr></thead><tbody>{rows}</tbody></table>"
      +BREVO_FORM
      +"<p class='meta'>Profiles summarize the cited community clone lists; how close a dupe smells is subjective and dry-downs differ. Prices are shown only after we verify them live.</p>"
      +faqhtml(qs)+"<p class='chips'>"+"".join(f"<a href='{PREFIX}/dupes/{x['slug']}/'>{e(x['title'])}</a>" for x in HUBS if x is not h)+f"<a href='{PREFIX}/dupes/'>All dupes</a></p>")
    il={"@context":"https://schema.org","@type":"ItemList","name":h['title'],"numberOfItems":len(pr),"itemListElement":[{"@type":"ListItem","position":i+1,"item":offer_item(x, x['dupe'], x['dupe'].split()[0])} for i,x in enumerate(pr)]}
    FR=(f" From ${cheapest['price']:.2f}" if cheapest else "")
    names=", ".join(nohouse(x['dupe']) for x in ms)
    note_bits=[f"{nohouse(x['dupe'])} ({x['notes'].split(';')[0].rstrip('.')})" for x in ms]
    priced=(f" Prices from ${cheapest['price']:.2f}." if cheapest else " No live price verified yet.")
    # Longest note list that still fits 160. A names-only line is the fallback.
    note_cands=[f"{len(ms)} {T} dupes: {'; '.join(note_bits[:k])}.{priced} Checked {upd:%b %-d, %Y}." for k in range(len(note_bits),0,-1)]
    page(f"dupes/{h['slug']}/index.html",fit([f"{h['title']} {upd.year}: {len(ms)} Clones Compared{FR} | {NAME}",f"{h['title']} {upd.year}: {len(ms)} Clones Compared{FR}",f"{h['title']} {upd.year}: {len(ms)} Clones{FR}",f"{h['title']} {upd.year}"]),
      fit(note_cands+[
           f"{len(ms)} {T} dupes: {names}.{priced} Checked {upd:%b %-d, %Y}.",
           f"{len(ms)} {T} dupes from {houses}.{priced} Profiles and cited sources, checked {upd:%b %-d, %Y}.",
           f"{len(ms)} {T} dupes from {houses} compared: scent profiles, cited sources and verified prices"+(f" from ${cheapest['price']:.2f}" if cheapest else "")+"."],160),body,([il] if pr else [])+[faqld(qs)])
# ---------- head-to-head comparisons (/vs/<slug>/) ----------
_VS_CONC=(
    ("eau de parfum intense","Eau de Parfum Intense"),
    ("parfum intense","Eau de Parfum Intense"),
    ("eau de parfum","Eau de Parfum"),
    ("eau de toilette","Eau de Toilette"),
    ("parfum","Parfum"),
)
_NOTE_HOSTS=(
    "fragranceshop.com","perfumania.com","fragrancenet.com","ecosmetics.com","hottperfume.com",
    "yslbeauty.com","yslbeautyus.com","ysl.com","dior.com","chanel.com","armanibeauty.com","giorgioarmani.com","giorgioarmanibeauty-usa.com",
    "jeanpaulgaultier.com","carolinaherrera.com","lancome.com","lancomeusa.com","lancome-usa.com",
    "maisonmargiela.com","rabanne.com","pacorabanne.com","calvinklein.com",
    "versace.com","valentino.com","gucci.com","prada.com","montblanc.com",
    "hugoboss.com","clinique.com","elizabetharden.com","dolcegabbana.com",
    "burberry.com","azzaroparis.com","azzaro.com","davidoff.com",
)
def _vs_conc(d):
    """EDT, EDP, or Parfum from the product name or the stored type. Nothing else."""
    if not isinstance(d, dict): return ""
    blob=f"{d.get('name') or ''} {d.get('type') or ''}".lower()
    for needle, label in _VS_CONC:
        if needle in blob: return label
    return ""
def vs_list_order(A, B):
    """Left column and the first Buy. Within $2, FragranceShop is first. A wider gap keeps the lower price first."""
    if not A or not B: return A, B
    if float(A["price"])<=float(B["price"]):
        cheaper, dearer=A, B
    else:
        cheaper, dearer=B, A
    gap=abs(float(A["price"])-float(B["price"]))
    if gap<=2.0+1e-9 and dearer.get("retailer")=="FragranceShop" and cheaper.get("retailer")!="FragranceShop":
        return dearer, cheaper
    return cheaper, dearer
def _vs_join(bits):
    bits=[b for b in bits if b]
    if not bits: return ""
    if len(bits)==1: return bits[0]
    return ", ".join(bits[:-1])+" and "+bits[-1]
def _band(cands, lo=70, hi=160):
    """A sentence that fits the meta length. Never raises."""
    cands=[c.strip() for c in cands if c and c.strip()]
    for c in cands:
        if lo<=len(c)<=hi: return c
    text=cands[0] if cands else "Prices compared from today's price check at authorized retailers."
    if len(text)>hi: text=clip(text, hi)
    pad=" Prices are the ones in today's price check."
    while len(text)<lo and len(text+pad)<=hi:
        text=(text+pad).strip()
    if len(text)<lo:
        text=(text+" Checked at authorized retailers.")[:hi]
    if len(text)>hi: text=clip(text, hi)
    return text
def _vs_title(query, first=None, second=None):
    """Title starts with the query wording and stays within 60 characters."""
    query=(query or "Fragrance vs Fragrance").strip()
    cands=[query]
    if first and second:
        cands=[
            f"{query}: ${first['price']:.2f} vs ${second['price']:.2f}",
            f"{query} From ${min(first['price'], second['price']):.2f}",
            f"{query}: Which to Buy?",
            query,
        ]
    for c in cands:
        if c.startswith(query) and len(c)<=60: return c
    if len(query)<=60: return query
    return query[:60].rstrip()
def _note_url(url):
    """A brand or retailer https page. Tracking links and other hosts are not a source."""
    if not isinstance(url, str) or not url.startswith("https://"): return ""
    if links.is_tracking_url(url) or links.is_internal_redirect(url): return ""
    host=(urllib.parse.urlparse(url).hostname or "").lower()
    if host.startswith("www."): host=host[4:]
    if host in _NOTE_HOSTS or any(host.endswith("."+item) for item in _NOTE_HOSTS): return url
    return ""
def _cited_notes(v):
    """Official notes only when both sides cite a brand or retailer page. Otherwise the row is omitted."""
    out=[]
    for side in ("a","b"):
        text=str(v.get(f"{side}_notes") or "").strip()
        url=_note_url(v.get(f"{side}_notes_url"))
        if not text or not url: return None
        out.append((text, url))
    return out
def _vs_labels(v):
    parts=str(v.get("title") or "").split(" vs ", 1)
    if len(parts)==2 and parts[0].strip() and parts[1].strip():
        return parts[0].strip(), parts[1].strip()
    title=str(v.get("title") or "This bottle").strip()
    return title, "The other bottle"
def _vs_buy(d):
    if not d or not d.get("url") or not d.get("retailer"): return ""
    return ext_a(d["url"], f"Buy {e(d.get('name') or fullname(d))} at {e(d['retailer'])}", cls="btn", style="max-width:340px", placement="cta", product=frag_slug(d))
def _vs_table_buy(d):
    if not d or not d.get("url") or not d.get("retailer"): return "—"
    return ext_a(d["url"], f"Buy {e(d.get('name') or fullname(d))} at {e(d['retailer'])}", cls="btn", placement="table", product=frag_slug(d))
def _vs_price_cell(d):
    if not d: return "Not in today's price check"
    price=_price_of(d)
    if price is None: return "Not in today's price check"
    bits=f"<b>${price:.2f}</b>"
    was=d.get("was")
    if d.get("retailer")!="HottPerfume" and isinstance(was,(int,float)) and not isinstance(was,bool) and was>price:
        bits+=f" <span class=was>${was:.2f}</span>"
        off=d.get("pct_off")
        if isinstance(off,(int,float)) and not isinstance(off,bool):
            bits+=f" <span class=badge>-{int(off)}%</span>"
    return bits
def _vs_head(d, label):
    if not d: return e(label)
    return f"<a href='{PREFIX}/fragrance/{frag_slug(d)}/'>{e(fullname(d))}</a>"
def _vs_choose(d, other, label):
    if not d:
        return f"{label} is not in today's price check, so this page does not show a price or a purchase link for it."
    bits=[]
    if other and float(d["price"])+0.009<float(other["price"]):
        bits.append(f"the lower price, ${d['price']:.2f}")
    po, qo=per_oz(d), (per_oz(other) if other else None)
    if po and qo and po+0.009<qo:
        bits.append(f"the lower price per ounce, ${po:.2f}/oz")
    mine, theirs=oz(d.get("size")), (oz(other.get("size")) if other else None)
    if mine and theirs and mine>theirs+0.05:
        bits.append(f"the larger bottle, {sz(d.get('size') or '')}")
    mine_c, their_c=_vs_conc(d), (_vs_conc(other) if other else "")
    if mine_c and mine_c!=their_c:
        bits.append(mine_c)
    if other and d.get("retailer") and d.get("retailer")!=other.get("retailer"):
        bits.append(f"buying it at {d['retailer']}")
    if recorded_low_html(d):
        bits.append(f"the lowest price we've recorded at {d['retailer']}")
    if not bits:
        extra=[b for b in (mine_c, f"{sz(d.get('size') or '')} at {d['retailer']}".strip()) if b]
        bits.append(f"this bottle at ${d['price']:.2f}"+(f", {', '.join(extra)}" if extra else ""))
    return f"Choose {label} if you want {_vs_join(bits)}."
def _vs_offer(d, best):
    if not d: return ""
    link=f"<a href='{PREFIX}/fragrance/{frag_slug(d)}/'>{e(fullname(d))}</a>"
    size=sz(d.get("size") or "")
    po=per_oz(d)
    ozbit=f" · ${po:.2f}/oz" if po else ""
    conc=_vs_conc(d)
    concbit=f" · {e(conc)}" if conc else ""
    tag="Best price" if best else e(d.get("retailer") or "Price")
    low=recorded_low_html(d)
    lowbit=f" {low}" if low else ""
    return (f"<div class='lead-offer'><p class='meta'>{tag} · Price checked {e(upd_h)}</p>"
        f"<p class='lead-name'><b>{link}</b> · {e(size)}{concbit}</p>"
        f"<p class='lead-price'><span class='price'>${d['price']:.2f}</span>{lowbit} <span class='meta'>at {e(d['retailer'])}</span>{ozbit}</p>"
        f"{_vs_buy(d)}</div>")
def _vs_page(v):
    """One comparison. A missing price is rendered without that price or Buy button, and the page is noindex."""
    A, B=v.get("A"), v.get("B")
    left, right=vs_list_order(A, B)
    la, lb=_vs_labels(v)
    swapped=left is B and B is not None
    left_label, right_label=(lb, la) if swapped else (la, lb)
    query=str(v.get("title") or f"{la} vs {lb}").strip()
    indexed=bool(left and right)
    cheaper=None
    if left and right:
        cheaper=left if float(left["price"])<=float(right["price"]) else right
    elif left or right:
        cheaper=left or right
    offers=_vs_offer(left, best=bool(cheaper is left))+_vs_offer(right, best=bool(cheaper is right))
    pa, pb=(per_oz(left) if left else None), (per_oz(right) if right else None)
    delta=""
    if pa and pb:
        low_side=left if pa<=pb else right
        low_name=fullname(low_side)
        delta=f"<tr><td>Per-ounce difference</td><td colspan='2'>${abs(pa-pb):.2f}/oz lower for {e(low_name)}</td></tr>"
    ca, cb=_vs_conc(left), _vs_conc(right)
    low_a, low_b=(recorded_low_html(left) if left else ""), (recorded_low_html(right) if right else "")
    low_row=""
    if low_a or low_b:
        low_row=f"<tr><td>Recorded low</td><td>{low_a or '—'}</td><td>{low_b or '—'}</td></tr>"
    notes=_cited_notes(v)
    note_row=""
    if notes:
        cells=[]
        for text, url in notes:
            host=(urllib.parse.urlparse(url).hostname or "").lower()
            cells.append(f"{e(text)} <a href='{e(url)}' rel='noopener'>Source, {e(host)}</a>")
        if swapped:
            cells=cells[::-1]
        note_row=f"<tr><td>Official notes</td><td>{cells[0]}</td><td>{cells[1]}</td></tr>"
    def _money(d, rate):
        if not d: return "—"
        return f"${rate:.2f}" if rate else "—"
    rows=(f"<tr><td>Price today</td><td>{_vs_price_cell(left)}</td><td>{_vs_price_cell(right)}</td></tr>"
        f"<tr><td>Size</td><td>{e(sz(left.get('size') or '')) if left else '—'}</td><td>{e(sz(right.get('size') or '')) if right else '—'}</td></tr>"
        f"<tr><td>Price per ounce</td><td>{_money(left, pa)}</td><td>{_money(right, pb)}</td></tr>"
        +delta
        +f"<tr><td>Concentration</td><td>{e(ca) if ca else '—'}</td><td>{e(cb) if cb else '—'}</td></tr>"
        +note_row
        +f"<tr><td>Store</td><td>{e(left['retailer']) if left else '—'}</td><td>{e(right['retailer']) if right else '—'}</td></tr>"
        +low_row
        +f"<tr><td>Deal page</td><td>{_vs_head(left, left_label)}</td><td>{_vs_head(right, right_label)}</td></tr>"
        +f"<tr><td></td><td>{_vs_table_buy(left)}</td><td>{_vs_table_buy(right)}</td></tr>")
    left_line=_vs_choose(left, right, left_label)
    right_line=_vs_choose(right, left, right_label)
    def _choose_html(line):
        if " if " in line and line.startswith("Choose "):
            head, tail=line.split(" if ", 1)
            return f"<p><b>{e(head)} if</b> {e(tail)}</p>"
        return f"<p>{e(line)}</p>"
    choose=(f"<div class='box'><h2 style='margin-top:0'>Choose A if / Choose B if</h2>"
        +_choose_html(left_line)+_choose_html(right_line)+"</div>")
    qs=[]
    if left and right:
        cheap_name=fullname(cheaper)
        qs.append((f"Which costs less, {fullname(left)} or {fullname(right)}?",
            f"As of {upd_h}, {cheap_name} is ${cheaper['price']:.2f} for {sz(cheaper.get('size') or '')} at {cheaper['retailer']}."))
        if pa and pb:
            val=left if pa<=pb else right
            qs.append(("Which has the lower price per ounce?",
                f"{fullname(val)} is ${per_oz(val):.2f} per ounce. The two prices per ounce differ by ${abs(pa-pb):.2f}."))
        qs.append(("What size and concentration is each?",
            f"{fullname(left)} is {sz(left.get('size') or '')}"+(f", {ca}" if ca else ", and the product name does not state a concentration")
            +f". {fullname(right)} is {sz(right.get('size') or '')}"+(f", {cb}" if cb else ", and the product name does not state a concentration")+"."))
        qs.append(("Which store has each bottle?",
            f"{fullname(left)} is at {left['retailer']}. {fullname(right)} is at {right['retailer']}."))
    else:
        qs.append(("Why is a price missing?",
            "One or both bottles are not in today's price check, so this page does not show that price or a purchase link."))
        qs.append(("Where do the prices on this page come from?",
            f"A price is shown only when that bottle is in today's price check. Checked {upd_h}."))
    when=f"{upd:%b %-d, %Y}"
    if left and right:
        metas=[
            f"{query}: {fullname(left)} is ${left['price']:.2f} for {sz(left.get('size') or '')} at {left['retailer']}. {fullname(right)} is ${right['price']:.2f} for {sz(right.get('size') or '')} at {right['retailer']}. Checked {when}.",
            f"{query}. ${left['price']:.2f} ({sz(left.get('size') or '')}) at {left['retailer']} versus ${right['price']:.2f} ({sz(right.get('size') or '')}) at {right['retailer']}. Price per ounce compared. Checked {when}.",
            f"{query}: compare ${left['price']:.2f} and ${right['price']:.2f}, the size, the concentration, and the store. Checked {when}.",
        ]
    else:
        metas=[
            f"{query}. One bottle is not in today's price check, so this page does not show that price or a purchase link. Checked {when}.",
            f"{query}. A missing price is left off this page. No purchase link is added for a bottle that is not in today's check. Checked {when}.",
        ]
    title=_vs_title(query, left, right)
    desc=_band(metas)
    sub="Prices checked "+e(upd_h) if indexed else "One bottle is not in today's price check"
    priced=[d for d in (left, right) if d]
    cards="".join(card(d) for d in priced)
    card_html=""
    if cards:
        card_html=f"<h2>{'Both deals' if len(priced)==2 else 'Deal'}</h2><div class='grid'>{cards}</div>"
    chips=[f"<a href='{PREFIX}/vs/'>All comparisons</a>"]
    for d in priced:
        for x in ROUNDUPS:
            if d in (x.get("items") or []):
                chips.append(f"<a href='{PREFIX}/best/{x['slug']}/'>{e(x['title'])}</a>")
    who=next((d for d in priced if d.get("gender")), None)
    if who:
        chips.append(f"<a href='{PREFIX}/{who['gender']}/'>All {who['gender']}'s deals</a>")
    branded=next((d for d in priced if d.get("brand")), None)
    if branded:
        chips.append(f"<a href='{PREFIX}/brands/{bslug(branded['brand'])}/'>All {e(canon(branded['brand']))} deals</a>")
    # de-dupe chips while keeping order
    seen=set(); chip_html=[]
    for bit in chips:
        if bit in seen: continue
        seen.add(bit); chip_html.append(bit)
    lead=str(v.get("lead") or "").strip()
    lead_html=f"<p>{e(lead)}</p>" if lead else ""
    body=(f"<h1>{e(query)}</h1><p class='sub'>{sub}</p>{lead_html}{offers}"
        f"<div class='box'><h2 style='margin-top:0'>Side by side</h2><table><thead><tr><th></th><th>{_vs_head(left, left_label)}</th><th>{_vs_head(right, right_label)}</th></tr></thead><tbody>{rows}</tbody></table>"
        "<p class='meta'>Prices are the ones in today's price check. Official notes appear only with a brand or retailer source. How a scent wears is not measured here.</p></div>"
        +BREVO_FORM+choose+faqhtml(qs)+card_html
        +(VS_GIFT_MARK if indexed else "")
        +"<p class='chips'>"+"".join(chip_html)+"</p>")
    ld=[]
    for d in priced:
        ld.append(prod_ld(d, name=f"{fullname(d)} {sz(d.get('size') or '')}".strip(), brand=canon(d.get("brand") or "")))
    ld.append(faqld(qs))
    return {"body":body,"title":title,"desc":desc,"indexed":indexed,"ld":ld,"query":query}
def _check_vs_template():
    """Ordering and a missing bottle. This does not write a page and does not fetch a URL."""
    fs={"price":20.95,"retailer":"FragranceShop","size":"3.4 oz.","type":"Eau de Toilette","name":"Sample One","brand":"Sample","url":"https://www.fragranceshop.com/product/sample","id":"vs-check-fs","in_stock":True}
    pm={"price":19.95,"retailer":"Perfumania","size":"3.4 oz.","type":"Eau de Parfum","name":"Sample Two","brand":"Sample","url":"https://www.perfumania.com/products/sample","id":"vs-check-pm","in_stock":True}
    first, second=vs_list_order(fs, pm)
    if first.get("retailer")!="FragranceShop":
        raise SystemExit("within $2, FragranceShop should be listed first")
    far=dict(fs, price=30.0)
    first, second=vs_list_order(far, pm)
    if first.get("retailer")!="Perfumania":
        raise SystemExit("a gap over $2 should list the lower price first")
    same=dict(pm, price=19.0, retailer="FragranceShop", url="https://www.fragranceshop.com/product/sample-b")
    first, second=vs_list_order(dict(fs, price=20.0), same)
    if abs(first["price"]-19.0)>0.001:
        raise SystemExit("two FragranceShop prices within $2 should still lead with the lower price")
    blank=_vs_page({"slug":"missing-vs-missing","title":"Missing vs Missing","A":None,"B":None})
    if blank["indexed"] or "$" in blank["body"] or "class=\"btn\"" in blank["body"] or "class='btn'" in blank["body"]:
        raise SystemExit("a pair with no prices rendered a price or a buy button")
    if not blank["title"].startswith("Missing vs Missing") or len(blank["title"])>60:
        raise SystemExit(f"missing-pair title {blank['title']!r}")
    if not (70<=len(blank["desc"])<=160):
        raise SystemExit(f"missing-pair meta is {len(blank['desc'])} chars")
    one=_vs_page({"slug":"sample-vs-missing","title":"Sample vs Missing","A":fs,"B":None})
    if one["indexed"] or "class=\"btn\"" not in one["body"] and "class='btn'" not in one["body"]:
        raise SystemExit("a one-sided pair should keep the priced bottle's buy button and noindex the page")
    if "Not in today's price check" not in one["body"]:
        raise SystemExit("a missing bottle did not say the price is absent")
    if _cited_notes({"a_notes":"Vanilla","b_notes":"Iris"}) is not None:
        raise SystemExit("notes without a source URL were kept")
    print("vs template: missing price noindexes, FragranceShop leads within $2, notes need a source")
_check_vs_template()
for v in VS_ALL:
    use_sid("cmp", v["slug"])
    built=_vs_page(v)
    rel=f"vs/{v['slug']}/index.html"
    page(rel, built["title"], built["desc"], built["body"], built["ld"], index=built["indexed"], feed=built["indexed"],
         robots=None if built["indexed"] else "noindex,follow")
    if built["indexed"]:
        VS_PAGES.append((rel, v))
        print(f"vs {v['slug']}: {built['title']} ({len(built['title'])}) / meta {len(built['desc'])}")
    else:
        print(f"vs {v['slug']}: noindex, a bottle has no price today")
def _write_vs_hub():
    rows=[]
    for v in VS:
        left, right=vs_list_order(v["A"], v["B"])
        rows.append(f"<li><a href='{PREFIX}/vs/{v['slug']}/'>{e(v['title'])}</a> · ${left['price']:.2f} at {e(left['retailer'])} vs ${right['price']:.2f} at {e(right['retailer'])}</li>")
    indexed=bool(rows)
    title=_vs_title("Fragrance vs Fragrance")
    desc=_band([
        f"Fragrance vs fragrance comparisons with today's checked price, size, concentration, and price per ounce. {len(rows)} pairs. Checked {upd:%b %-d, %Y}.",
        f"Side-by-side fragrance comparisons using the prices checked {upd:%b %-d, %Y}. Each pair links both deal pages.",
    ])
    hott_vs=any(
        (isinstance(v.get("A"), dict) and v["A"].get("retailer")=="HottPerfume")
        or (isinstance(v.get("B"), dict) and v["B"].get("retailer")=="HottPerfume")
        for v in VS
    )
    body=(f"<h1>Fragrance vs Fragrance</h1><p class='sub'>{len(rows)} priced comparisons · checked {e(upd_h)}</p>"
        +(_hott_note_html() if hott_vs else "")
        +("<ul>"+"".join(rows)+"</ul>" if rows else "<p>No pair has two checked prices today.</p>")
        +f"<p><a href='{PREFIX}/gifts/'>Holiday gift guides</a></p>")
    faqs=[("Where do these comparison prices come from?",
           f"Each price is the one in today's price check. Checked {upd_h}. A bottle with no price is left off this list.")]
    page("vs/index.html", title, desc, body, [faqld(faqs)], index=indexed, feed=indexed, robots=None if indexed else "noindex,follow")
    print(f"vs hub: {title} ({len(title)}) / meta {len(desc)} / {len(rows)} pairs")
_write_vs_hub()
# ---------- holiday gift guides (/gifts/...) ----------
def _sha256_file(path):
    h=hashlib.sha256()
    with open(path,"rb") as f:
        for chunk in iter(lambda: f.read(1<<16), b""):
            h.update(chunk)
    return h.hexdigest()
def _snapshot_media(root):
    found={}
    if not root or not os.path.isdir(root): return found
    for dirpath,_,files in os.walk(root):
        for fn in files:
            fp=os.path.join(dirpath,fn)
            rel=os.path.relpath(fp,root).replace(os.sep,"/")
            found[rel]=_sha256_file(fp)
    return found
_MEDIA_BEFORE=_snapshot_media(f"{_media_tmp}/media" if _media_tmp else "")
_GIFT_PINS_WRITTEN=set()
def write_gift_pin(slug, title):
    """One 1000x1500 pin for this guide. Never replaces the five legacy pins."""
    fn=f"{slug}.png"
    if fn in giftpins.LEGACY:
        raise SystemExit(f"gift pin {fn} would replace a legacy pin")
    root=f"{_media_tmp}/media/pins" if _media_tmp else f"{OUT}/media/pins"
    os.makedirs(root, exist_ok=True)
    template=os.path.join(root,"holiday-fragrance-gifts.png")
    if not os.path.isfile(template):
        raise SystemExit(f"pin template missing: {template}")
    giftpins.render(os.path.join(root,fn), template, slug, title, site_host=CUSTOM_DOMAIN)
    _GIFT_PINS_WRITTEN.add(f"pins/{fn}")
    return f"/media/pins/{fn}"
def gift_blob(d):
    return " ".join(str(d.get(k) or "") for k in ("name","brand","type","size","retailer","url")).lower()
def gift_ok(d):
    """A checked bottle we can recommend. Testers, decants, and Amazon stay out.

    A row older than 72 hours is not a current price. Leaving it in a card list
    while ItemList skips it fails the build, so the card is omitted too.
    """
    if d.get("in_stock") is False: return False
    if not price_is_current(d.get("checked")): return False
    if isinstance(d.get("price"), bool) or not isinstance(d.get("price"), (int, float)): return False
    if not d.get("url") or not d.get("retailer"): return False
    blob=gift_blob(d)
    if re.search(r"\b(tester|testers|decant|decants)\b", blob): return False
    host=(urllib.parse.urlparse(d.get("url") or "").hostname or "").lower()
    if "amazon" in blob or "amazon." in host or host.endswith("amazon.com"): return False
    return True
def is_gift_set(d):
    if d.get("kind")=="mini": return False
    if d.get("kind")=="set": return True
    blob=gift_blob(d)
    if any(s in blob for s in ("gift set","gift-set","coffret","discovery set","mini set")): return True
    return bool(re.search(r"\b\d+\s*-?\s*(pc|piece|pcs)\b", blob) and "set" in blob)
def is_mini_or_travel(d):
    """Travel spray, mini, or rollerball from about 0.3 oz through 1.0 oz. A 1.7 oz bottle is not one."""
    if is_gift_set(d): return False
    if d.get("kind")=="mini": return True
    blob=gift_blob(d)
    o=oz(d.get("size") or "")
    named=bool(re.search(r"\b(mini|minis|miniature|travel(?:\s*|-)?size|travelsize|roller-?ball)\b", blob))
    if o is not None:
        return 0.3<=o<=1.0
    return named
def gift_line(d):
    """One plain line from concentration, size, and who it is for. No scent claims."""
    who={"men":"for men","women":"for women","unisex":"for men and women"}.get(d.get("gender"),"")
    bits=[b for b in (conc_name(d.get("type")), sz(d.get("size") or ""), who) if b]
    return ", ".join(bits)+"." if bits else "Price checked at an authorized retailer."
def gift_detail(d):
    if d.get("contents"):
        return str(d["contents"]).strip().rstrip(".")+"."
    return gift_line(d)
def brand_link(d):
    b=canon(d["brand"])
    if b in brands:
        return f"<a href='{PREFIX}/brands/{bslug(b)}/'>{e(b)}</a>"
    return e(b)
def fragrance_href(d):
    """Deal page only when that page is the same bottle size. A 1 oz row must not point at a 3.4 oz deal."""
    base=slug(d["brand"]+" "+d["name"])
    cands=[x for x in deals if slug(x["brand"]+" "+x["name"])==base]
    if d.get("id"):
        exact=next((x for x in cands if x.get("id")==d.get("id")), None)
        if exact: return f"{PREFIX}/fragrance/{frag_slug(exact)}/"
    do=oz(d.get("size"))
    match=next((x for x in cands if do and oz(x.get("size")) and abs(oz(x.get("size"))-do)<=0.05), None)
    if not match: return None
    return f"{PREFIX}/fragrance/{frag_slug(match)}/"
def gift_card(d, notes=None):
    """Roundup card markup, plus the set contents line gift guides already show."""
    notes=notes or {}
    href=fragrance_href(d)
    name=e(d["name"])
    title=f"<a href='{href}'>{name}</a>" if href else name
    size=sz(d.get("size") or "")
    size_bit=f" · {e(size)}" if size else ""
    was=""
    if isinstance(d.get("was"), (int, float)) and not isinstance(d.get("was"), bool) and d["was"]>d["price"]:
        was=f'<span class="was">${d["was"]:.2f}</span>'
    pills=mix_pills(d)
    badge="" if "badge" in pills else (f'<div><span class="badge">-{d["pct_off"]}%</span></div>' if d.get("pct_off") else "")
    label=(f"<div class=meta>compare-at price at {e(d['was_label'])}</div>" if d.get("was_label") else "")
    note=(f"<div class=meta>{e(notes[d['id']])}</div>" if d.get("id") in notes else "")
    return f"""<article class="card">{pills}{card_img(d)}
{badge}<div class="brand">{brand_link(d)}</div><div class="nm">{title}{size_bit}</div>
<div class="meta">{e(gift_detail(d))}</div>{note}
<div><span class="price">${d['price']:.2f}</span>{was}</div>
{unit_price_html(d)}
{label}<div class="meta">at {e(d['retailer'])} · checked {checked_h(d.get('checked'))}</div>{unknown_note_html(d)}
{also_line(d)}
{ext_a(d['url'], f"Buy at {e(d['retailer'])}", cls="btn", placement="grid", product=frag_slug(d) if d.get("brand") and d.get("name") else "")}</article>"""
def gift_table(ds, notes=None, more=False):
    notes=notes or {}
    if not ds: return ""
    inner="".join(gift_card(d, notes) for d in ds)
    if more: return more_grid(inner)
    return "<div class='grid'>"+inner+"</div>"
def gift_sections(ds):
    groups={}; order=[]
    for d in sorted(ds, key=lambda d:(canon(d["brand"]).lower(), d["price"], d["id"])):
        b=canon(d["brand"])
        if b not in groups:
            groups[b]=[]; order.append(b)
        groups[b].append(d)
    parts=[]
    for b in order:
        heading=f"<a href='{PREFIX}/brands/{bslug(b)}/'>{e(b)}</a>" if b in brands else e(b)
        parts.append(f"<h2>{heading}</h2>"+gift_table(groups[b]))
    return "".join(parts)
def brand_chips(rows):
    seen=[]
    for d in rows:
        b=canon(d["brand"])
        if b in brands and b not in seen: seen.append(b)
    if not seen: return ""
    return "<p class='chips'>"+"".join(f"<a href='{PREFIX}/brands/{bslug(b)}/'>{e(b)} deals</a>" for b in seen)+"</p>"
GIFT_LINKS=[("","Holiday gifts"),("for-him","For him"),("for-her","For her"),("under-50","Under $50"),("gift-sets","Gift sets")]+SEO_GIFTS
BF_PATH="/black-friday-fragrance-deals/"
BF_HUB_PATH="/black-friday/"
BF_COLOGNE_PATH="/black-friday-cologne-deals/"
BF_PERFUME_PATH="/black-friday-perfume-deals/"
BF_MIN_BOTTLES=6
CM_PATH="/cyber-monday-fragrance-deals/"
CM_MIN_BOTTLES=6
# Proven bottles first on the Cyber Monday list. A bottle that leaves the check is skipped.
_CM_LEAD_PINS=(
    "le male le parfum",
    "le male elixir",
    "ultra male",
    {"sku":"FS1191490"},
    {"sku":"FS190074"},
    {"brand":"carolina","name_is":"good girl perfume","size":"2.7"},
    {"brand":"carolina","name_is":"good girl blush perfume","size":"2.7"},
    {"sku":"FS42082"},
    {"brand":"lanc","name_is":"la vie est belle perfume","size":"3.4"},
    {"brand":"armani","name_is":"acqua di gio cologne","size":"3.4"},
    {"brand":"montblanc","name_is":"legend cologne","size":"6.7"},
    # Later orders. Exact deals.json sku only. A missing sku is skipped.
    {"sku":"FS36327"},
    {"sku":"FS16013"},
    {"sku":"FS191812"},
    {"sku":"FS190074"},
    {"sku":"FS23395"},
    {"sku":"FS190162"},
    {"sku":"FS254"},
    {"sku":"FS190120"},
    {"sku":"FS1719"},
    {"sku":"FS89601"},
    {"sku":"FS88837"},
    {"sku":"FS190011"},
    {"sku":"FS90358"},
    {"sku":"FS192138"},
    {"sku":"FS90297"},
    {"sku":"FS90529"},
    {"sku":"FS2119"},
    {"sku":"FS9668"},
    {"sku":"FS89509"},
    {"sku":"FS90184"},
    {"sku":"FS190082"},
    {"sku":"FS1191403"},
)
BF_U30_PATH="/black-friday-fragrance-deals-under-30/"
# _PROVEN_GRID is defined with the homepage. Good Girl is the exact name, so Blush and Very Good Girl stay in discount order.
def pin_proven(rows):
    """Move bottles that have already sold to the front. The rest keep their order."""
    pinned=_fold_pins(list(rows), _PROVEN_GRID)
    if not pinned: return list(rows)
    return pinned+[d for d in rows if d not in pinned]
def cm_bottle_rows():
    """Single bottles already in the price check. Sets stay on the Black Friday page.

    Bottles that have sold lead the list. The rest stay largest discount first.
    """
    rows=[]
    for d in deals:
        if not gift_ok(d) or is_gift_set(d): continue
        if not retailer_image(d): continue
        if isinstance(d.get("price"), bool) or not isinstance(d.get("price"), (int, float)): continue
        rows.append(d)
    rows.sort(key=lambda d:(-(d.get("pct_off") or 0), d["price"], d["id"]))
    pinned=_fold_pins(rows, _CM_LEAD_PINS)
    return pinned+[d for d in rows if d not in pinned]
CM_ROWS=cm_bottle_rows()
BF_U30=sorted([d for d in deals if gift_ok(d) and not is_gift_set(d) and isinstance(d.get("price"), (int, float)) and not isinstance(d.get("price"), bool) and d["price"]<30 and retailer_image(d)], key=lambda d:(-(d.get("pct_off") or 0), d["price"], d["id"]))
if len(BF_U30)<BF_MIN_BOTTLES:
    print(f"SKIP black friday under $30 {BF_U30_PATH}: only {len(BF_U30)} bottles, need {BF_MIN_BOTTLES}.")
    BF_U30=[]
else:
    print(f"black friday under $30 {BF_U30_PATH}: {len(BF_U30)} bottles, will build")
if len(CM_ROWS)<CM_MIN_BOTTLES:
    print(f"SKIP cyber monday page {CM_PATH}: only {len(CM_ROWS)} bottles, need {CM_MIN_BOTTLES}. Page was not generated.")
    CM_ROWS=[]
else:
    print(f"cyber monday page {CM_PATH}: {len(CM_ROWS)} bottles, will build")
CM_COLOGNE_PATH="/cyber-monday-cologne-deals/"
CM_PERFUME_PATH="/cyber-monday-perfume-deals/"
CM_BUDGET=50
def cm_gender_rows(gender):
    """One gender, under the Cyber Monday budget. Sets and the other gender stay off."""
    rows=[]
    for d in deals:
        if not gift_ok(d) or is_gift_set(d) or d.get("gender")!=gender: continue
        if not retailer_image(d): continue
        price=d.get("price")
        if isinstance(price, bool) or not isinstance(price, (int, float)) or price>=CM_BUDGET: continue
        rows.append(d)
    return sorted(rows, key=lambda d:(-(d.get("pct_off") or 0), d["price"], d["id"]))
CM_COLOGNE=cm_gender_rows("men")
CM_PERFUME=cm_gender_rows("women")
if len(CM_COLOGNE)<CM_MIN_BOTTLES:
    print(f"SKIP cyber monday cologne {CM_COLOGNE_PATH}: only {len(CM_COLOGNE)} bottles, need {CM_MIN_BOTTLES}.")
    CM_COLOGNE=[]
else:
    print(f"cyber monday cologne {CM_COLOGNE_PATH}: {len(CM_COLOGNE)} bottles, will build")
if len(CM_PERFUME)<CM_MIN_BOTTLES:
    print(f"SKIP cyber monday perfume {CM_PERFUME_PATH}: only {len(CM_PERFUME)} bottles, need {CM_MIN_BOTTLES}.")
    CM_PERFUME=[]
else:
    print(f"cyber monday perfume {CM_PERFUME_PATH}: {len(CM_PERFUME)} bottles, will build")
_COLOGNE_LEAD=("le male le parfum", _LUCKY_PIN)
def bf_gender_rows(gender):
    """Single bottles already in the price check. Sets and the other gender stay off.

    Men's cologne leads with Le Male Le Parfum, then 1 Million Lucky.
    A bottle shoppers have bought from this site leads the other gender.
    The rest stay largest discount first.
    """
    rows=[d for d in deals if gift_ok(d) and not is_gift_set(d) and d.get("gender")==gender]
    rows.sort(key=lambda d:(-(d.get("pct_off") or 0), d["price"], d["id"]))
    if gender=="men":
        lead=_fold_pins(rows, _COLOGNE_LEAD)
        rest=_fold_pins([d for d in rows if d not in lead], _PROVEN_GRID)
        pinned=lead+rest
        return pinned+[d for d in rows if d not in pinned]
    return pin_proven(rows)
def _bf_landing(path, sid, h1, title_lead, phrase, noun, who, rows, gift_slugs, chip):
    return {"path":path,"sid":sid,"h1":h1,"title_lead":title_lead,"phrase":phrase,"noun":noun,"who":who,"rows":rows,"gift_slugs":gift_slugs,"chip":chip}
if holiday_gift_on():
    _BF_CANDIDATES=[
     _bf_landing(BF_COLOGNE_PATH,"cologne-deals","Christmas cologne gifts for December 2026","Christmas Cologne Deals December 2026","christmas cologne deals","men's colognes","men's cologne",bf_gender_rows("men"),("christmas-cologne-gifts-for-husband","luxury-cologne-gifts-for-him","cologne-gifts-for-husband","for-him","winter-cologne-gifts","christmas-cologne-gifts-for-son"),"Christmas cologne deals"),
     _bf_landing(BF_PERFUME_PATH,"perfume-deals","Christmas perfume gifts for December 2026","Christmas Perfume Deals December 2026","christmas perfume deals","women's perfumes","women's perfume",bf_gender_rows("women"),("christmas-perfume-gifts-for-wife","luxury-perfume-gifts-for-her","perfume-gifts-for-wife","for-her","christmas-perfume-gifts-for-sister"),"Christmas perfume deals"),
    ]
else:
    _BF_CANDIDATES=[
     _bf_landing(BF_COLOGNE_PATH,"cologne-deals","Black Friday cologne deals","Black Friday Cologne Deals 2026 Now","black friday cologne deals","men's colognes","men's cologne",bf_gender_rows("men"),("christmas-cologne-gifts-for-husband","luxury-cologne-gifts-for-him","cologne-gifts-for-husband","for-him","winter-cologne-gifts","christmas-cologne-gifts-for-son"),"Black Friday cologne deals"),
     _bf_landing(BF_PERFUME_PATH,"perfume-deals","Black Friday perfume deals","Black Friday Perfume Deals 2026 Now","black friday perfume deals","women's perfumes","women's perfume",bf_gender_rows("women"),("christmas-perfume-gifts-for-wife","luxury-perfume-gifts-for-her","perfume-gifts-for-wife","for-her","christmas-perfume-gifts-for-sister"),"Black Friday perfume deals"),
    ]
# Extra gift links on the gender landings. A skipped guide adds no link, so a thin day does not fail the build.
_BF_OPTIONAL_GIFTS={
 BF_COLOGNE_PATH:("cologne-gifts-for-husband-under-100","cologne-gifts-for-boyfriend-under-100","best-selling-fragrance-deals-this-week","paco-rabanne-christmas-gifts","1-million-christmas-cologne-deals","best-selling-cologne-gifts-black-friday","famous-fragrance-gifts-under-100","christmas-cologne-gifts-under-50","christmas-gift-sets-for-men-under-100","black-friday-designer-cologne","christmas-cologne-gifts-under-100","stocking-stuffers-for-men","early-black-friday-fragrance-deals","black-friday-cologne-under-40","veterans-day-cologne-gifts","cyber-monday-cologne-under-40"),
 BF_PERFUME_PATH:("perfume-gifts-for-wife-under-100","best-selling-fragrance-deals-this-week","black-friday-best-selling-perfume-gifts","la-vie-est-belle-christmas-gifts","good-girl-perfume-gift-deals","best-selling-womens-perfume-gifts-under-100","famous-fragrance-gifts-under-100","christmas-perfume-gifts-under-50","christmas-gift-sets-for-her-under-50","black-friday-luxury-perfume","perfume-gifts-for-her-under-25","christmas-perfume-gifts-under-100","stocking-stuffers-for-her","cyber-monday-perfume-gift-sets","early-black-friday-fragrance-deals","black-friday-perfume-under-40","black-friday-perfume-under-30","thanksgiving-fragrance-gifts","cyber-monday-perfume-under-30","friendsgiving-fragrance-gifts"),
}
BF_LANDINGS=[]
for _spec in _BF_CANDIDATES:
    _n=len(_spec["rows"])
    if _n<BF_MIN_BOTTLES:
        print(f"SKIP black friday page {_spec['path']}: only {_n} bottles, need {BF_MIN_BOTTLES}. Page was not generated.")
        continue
    BF_LANDINGS.append(_spec)
    print(f"black friday page {_spec['path']}: {_n} bottles, will build")
def gift_nav(skip_hub=False):
    """Gift-page chips, plus the Black Friday hub and the seasonal pages this build is publishing."""
    chips="" if skip_hub else f"<a href='{PREFIX}{BF_HUB_PATH}'>Black Friday hub</a>"
    chips+="".join(f"<a href='{PREFIX}/gifts/{slug+'/' if slug else ''}'>{e(label)}</a>" for slug,label in GIFT_LINKS if not gift_noindex(slug))
    chips+=f"<a href='{PREFIX}{BF_PATH}'>{e('Black Friday & Cyber Monday')}</a>"
    for spec in BF_LANDINGS:
        chips+=f"<a href='{PREFIX}{spec['path']}'>{e(spec['chip'])}</a>"
    if CM_ROWS:
        chips+=f"<a href='{PREFIX}{CM_PATH}'>{e('Cyber Monday fragrance deals')}</a>"
    if CM_COLOGNE:
        chips+=f"<a href='{PREFIX}{CM_COLOGNE_PATH}'>{e('Cyber Monday cologne deals')}</a>"
    if CM_PERFUME:
        chips+=f"<a href='{PREFIX}{CM_PERFUME_PATH}'>{e('Cyber Monday perfume deals')}</a>"
    if BF_U30:
        chips+=f"<a href='{PREFIX}{BF_U30_PATH}'>{e('Black Friday deals under $30')}</a>"
    return f"<p class='chips'>{chips}</p>"
def bf_seasonal_note():
    """Where the site already points at the mixed Black Friday page, also point at the split pages."""
    bits=[f"<a href='{PREFIX}{s['path']}'>{e(s['chip'])}</a>" for s in BF_LANDINGS]
    if BF_U30:
        bits.append(f"<a href='{PREFIX}{BF_U30_PATH}'>{e('Black Friday deals under $30')}</a>")
    if CM_COLOGNE:
        bits.append(f"<a href='{PREFIX}{CM_COLOGNE_PATH}'>{e('Cyber Monday cologne deals')}</a>")
    if CM_PERFUME:
        bits.append(f"<a href='{PREFIX}{CM_PERFUME_PATH}'>{e('Cyber Monday perfume deals')}</a>")
    if not bits: return ""
    return ("<p>Separate lists: "+", ".join(bits)+". Each card uses a price we already checked. "
            "Prices are current and checked daily, and Black Friday prices may change.</p>")
# Guides that list checked bottles. Empty pages point here instead of at each other.
FILLED_GIFT_SLUGS={"","for-him","for-her","under-50","perfume-gifts-for-her-under-50","best-mens-cologne-under-40"} | {g["slug"] for g in GIFT_GUIDES if g["picks"]}
def check_back_note(sentence):
    """Calm empty state. No table, no invented price, links only to guides that have bottles."""
    links="".join(f"<a href='{PREFIX}/gifts/{slug+'/' if slug else ''}'>{e(label)}</a>" for slug,label in GIFT_LINKS if slug in FILLED_GIFT_SLUGS and not gift_noindex(slug))
    return f"<div class='box'><h2 style='margin-top:0'>Check back soon</h2><p>{e(sentence)}</p><p class='chips'>{links}</p></div>"
GIFT_DISC="<p>Affiliate disclosure: some links on this page earn us a commission if you buy, at no extra cost to you. Prices are the ones we checked at authorized retailers.</p>"
eligible=[d for d in deals if gift_ok(d)]
by_off=sorted(eligible, key=lambda d:(-(d.get("pct_off") or 0), d["price"], d["id"]))
def _filled_guide_link(slug):
    """Anchor for a gift guide this build is keeping. Empty when the page was skipped or noindexed."""
    if gift_noindex(slug): return ""
    g=next((x for x in GIFT_GUIDES if x["slug"]==slug and x.get("picks")), None)
    if not g: return ""
    return f"<a href='{PREFIX}/gifts/{slug}/'>{e(g['title'])}</a>"
def _gender_set_sentence():
    men=_filled_guide_link("christmas-cologne-gift-sets")
    women=_filled_guide_link("christmas-perfume-gift-sets")
    bits=[]
    if men: bits.append(f"Men's cologne sets are on {men}.")
    if women: bits.append(f"Women's perfume sets are on {women}.")
    return (" "+" ".join(bits)) if bits else ""
def _bf_set_sentence():
    bits=[]
    bf=_filled_guide_link("black-friday-gift-sets")
    cm=_filled_guide_link("cyber-monday-gift-sets")
    if bf: bits.append(f"Every boxed set under $100, for Black Friday, is on {bf}.")
    if cm: bits.append(f"The Cyber Monday list of those boxed sets is on {cm}.")
    return (" "+" ".join(bits)) if bits else ""
def split_first_sentence(text):
    """First sentence, then the rest. A price like $17.95 does not count as a break."""
    text=re.sub(r"\s+", " ", (text or "").strip())
    if not text: return "", ""
    for m in re.finditer(r"\.(?=\s|$)", text):
        i=m.start()
        before=text[i-1] if i else ""
        after=text[i+1] if i+1<len(text) else ""
        if before.isdigit() and after.isdigit(): continue
        return text[:i+1].strip(), text[i+1:].strip()
    return text, ""
def fold_offer(lead, intro, listing):
    """Lead Buy, one sentence, then the cards. The rest of the intro is returned for after the cards."""
    short, rest=split_first_sentence(intro)
    top=(lead or "")+(f"<p>{e(short)}</p>" if short else "")+(listing or "")
    rest_html=f"<p>{e(rest)}</p>" if rest else ""
    return top, rest_html
gift_pages=[
 ("gifts/index.html","","Holiday fragrance gifts","Fragrance gifts from checked deals",
  "Single bottles on sale now, for November and December. Largest checked discount first.",
  by_off[:12],"Holiday fragrance gifts"),
 ("gifts/for-him/index.html","for-him","Fragrance gifts for him","Men's cologne gifts",
  "Men's colognes from today's checked deals, largest discount first.",
  [d for d in by_off if d["gender"]=="men"][:12],"Fragrance gifts for him"),
 ("gifts/for-her/index.html","for-her","Fragrance gifts for her","Women's perfume gifts",
  "Women's perfumes from today's checked deals, largest discount first.",
  [d for d in by_off if d["gender"]=="women"][:12],"Fragrance gifts for her"),
 ("gifts/under-50/index.html","under-50","Fragrance gifts under $50","Gifts under $50",
  "The lowest prices we checked that are still under $50.",
  sorted([d for d in eligible if d["price"]<50], key=lambda d:(d["price"], -(d.get("pct_off") or 0), d["id"]))[:12],"Fragrance gifts under $50"),
]
for path,sid_slug,title,short,intro,picks,list_name in gift_pages:
    image=write_gift_pin(sid_slug or "gifts", title)
    use_sid("gifts", sid_slug)
    if picks:
        lo=lowest_confirmed(picks)
        hi=max(d.get("pct_off") or 0 for d in picks)
        P=f"${lo['price']:.2f}"
        desc=f"{len(picks)} {title.lower()} from {P} ({fullname(lo)}), up to {hi}% off at authorized retailers. Checked {upd:%b %-d, %Y}."
        listing=gift_table(picks)
        ld=[itemlist(picks, list_name)]
        titles=fit([f"{title}: From {P} ({upd:%b %Y}) | {NAME}", f"{title}: From {P} | {NAME}", f"{title}: From {P}", title])
        if path=="gifts/index.html":
            _gift_titles=[]
            if cm_title_on():
                _gift_titles+=[
                    f"Buy Fragrance Gifts Cyber Monday 2026: From {P}",
                    f"Buy Cyber Monday Fragrance Gifts 2026: From {P}",
                ]
            if bf_week_on():
                _gift_titles+=[
                    f"Buy Fragrance Gifts Black Friday 2026: From {P}",
                    f"Buy Black Friday Fragrance Gifts 2026: From {P}",
                ]
            elif holiday_gift_on():
                _gift_titles+=[
                    f"Buy Christmas Fragrance Gifts December 2026: From {P}",
                    f"Buy December 2026 Fragrance Gifts: From {P}",
                ]
            _gift_titles+=[
                f"Buy Holiday Fragrance Gifts 2026: From {P}",
                f"{title}: From {P}",
            ]
            titles=fit(_gift_titles)
            _gift_hub=proven_bottle(deals)
            _gift_lead=f" Lead ${_gift_hub['price']:.2f}." if _gift_hub else ""
            _gift_desc=[]
            if holiday_gift_on():
                _gift_desc.append(f"Buy Christmas fragrance gifts for December 2026 from {P}.{_gift_lead} {len(picks)} bottles. Prices checked {upd:%b %-d, %Y}.")
            if cm_hook_on():
                _gift_desc.append(f"Buy fragrance gifts for Black Friday 2026 and Cyber Monday from {P}.{_gift_lead} {len(picks)} bottles. Prices checked {upd:%b %-d, %Y}.")
            if bf_week_on():
                _gift_desc+=[
                    f"Buy Black Friday 2026 fragrance gifts from {P}.{_gift_lead} Up to {hi}% off. Prices checked {upd:%b %-d, %Y}.",
                    f"Buy Black Friday 2026 fragrance gifts from {P} ({fullname(lo)}), up to {hi}% off. Prices checked {upd:%b %-d, %Y}.",
                    f"Buy holiday fragrance gifts for Black Friday 2026 from {P}. {len(picks)} bottles, up to {hi}% off. Prices checked {upd:%b %-d, %Y}.",
                ]
            _gift_desc+=[
                f"Buy December 2026 fragrance gifts from {P}.{_gift_lead} Up to {hi}% off. Prices checked {upd:%b %-d, %Y}.",
                desc,
            ]
            desc=fit([c for c in _gift_desc if c],160)
            if holiday_gift_on():
                _gift_hook="December 2026"
                if _gift_hook not in titles or "Christmas" not in desc or "December" not in desc:
                    raise SystemExit(f"gifts hub title or meta missed Christmas/December ({titles} / {desc})")
            else:
                _gift_hook="Cyber Monday 2026" if cm_title_on() else "Black Friday 2026"
                if _gift_hook not in titles or "Black Friday 2026" not in desc:
                    raise SystemExit(f"gifts hub title or meta missed {_gift_hook} ({titles} / {desc})")
            if cm_hook_on() and "Cyber Monday" not in desc:
                raise SystemExit(f"gifts hub meta missed Cyber Monday ({desc})")
        elif sid_slug=="for-him":
            titles=fit([
                f"2026 Holiday Cologne Gift Deals for Him: From {P}",
                f"Holiday Cologne Gifts for Him: From {P}",
                f"{title}: From {P} | {NAME}",
                f"{title}: From {P}",
            ])
            desc=fit([
                f"Shop holiday 2026 cologne gifts for him from {P} ({fullname(lo)}), up to {hi}% off. Buy now. Checked {upd:%b %-d, %Y}.",
                f"Buy men's cologne gifts for him from {P}, up to {hi}% off. Holiday 2026. Checked {upd:%b %-d, %Y}.",
                f"Shop cologne gifts for him from {P}. Buy now. Holiday 2026. Checked {upd:%b %-d, %Y}.",
            ],160)
        elif sid_slug=="for-her":
            titles=fit([
                f"2026 Holiday Perfume Gift Deals for Her: From {P}",
                f"Holiday Perfume Gifts for Her: From {P}",
                f"{title}: From {P} | {NAME}",
                f"{title}: From {P}",
            ])
            desc=fit([
                f"Shop holiday 2026 perfume gifts for her from {P} ({fullname(lo)}), up to {hi}% off. Buy now. Checked {upd:%b %-d, %Y}.",
                f"Buy women's perfume gifts for her from {P}, up to {hi}% off. Holiday 2026. Checked {upd:%b %-d, %Y}.",
                f"Shop perfume gifts for her from {P}. Buy now. Holiday 2026. Checked {upd:%b %-d, %Y}.",
            ],160)
        elif sid_slug=="under-50":
            titles=fit([
                f"Fragrance Gift Deals Under $50 (2026): From {P}",
                f"Holiday Fragrance Gifts Under $50: From {P}",
                f"{title}: From {P} | {NAME}",
                f"{title}: From {P}",
            ])
            desc=fit([
                f"Shop holiday 2026 fragrance gifts under $50 from {P} ({fullname(lo)}), up to {hi}% off. Buy now. Checked {upd:%b %-d, %Y}.",
                f"Buy fragrance gifts under $50 from {P}, up to {hi}% off. Holiday 2026. Checked {upd:%b %-d, %Y}.",
                f"Shop fragrance gifts under $50 from {P}. Buy now. Holiday 2026. Checked {upd:%b %-d, %Y}.",
            ],160)
    else:
        desc="Check back soon. No boxed fragrance gift set is in today's checked deals. Single bottles are on the other gift guides."
        listing=check_back_note("No boxed fragrance gift set is in today's checked deals, so this page has no list. These guides have bottles we priced.")
        ld=None
        titles=fit([f"{title} ({upd:%b %Y}) | {NAME}", f"{title} | {NAME}", title])
    hub_extra=""
    who_extra=""
    top_mark=""
    bot_mark=""
    if path=="gifts/index.html":
        cm_bit=""
        if CM_ROWS:
            cm_bit=f" <a href='{PREFIX}{CM_PATH}'>Cyber Monday fragrance deals</a> is the November 30 list from that same price check."
        hub_extra=f"<p>For the long weekend, <a href='{PREFIX}{BF_PATH}'>Black Friday and Cyber Monday fragrance deals</a> rebuilds from the same daily price check.{cm_bit}</p>{bf_seasonal_note()}"
        top_mark=GIFT_HUB_MARK
    else:
        register_gift_subpage(sid_slug, title)
        GIFT_PAGE_PICKS.append((sid_slug, title, list(picks)))
        bot_mark=GIFT_MORE_MARK
    if sid_slug=="for-him":
        who_extra=f"<p>Higher compare-at bottles for him are on <a href='{PREFIX}/gifts/luxury-cologne-gifts-for-him/'>luxury cologne gifts for him</a>.</p>"
        if any(g["slug"]=="christmas-cologne-gifts-for-him" for g in GIFT_GUIDES):
            who_extra+=f"<p>Every men's cologne we checked for Christmas is on <a href='{PREFIX}/gifts/christmas-cologne-gifts-for-him/'>Christmas cologne gifts for him</a>.</p>"
        _him_new=[_filled_guide_link(s) for s in ("christmas-cologne-gifts-for-him-under-100","best-selling-fragrance-gifts-december-2026","christmas-fragrance-gifts-for-him","best-fragrance-gifts-under-100","cyber-monday-famous-fragrance-deals","le-male-le-parfum-or-elixir","christmas-cologne-gifts-for-dad-under-100","cologne-gifts-for-husband-under-100","cologne-gifts-for-boyfriend-under-100","best-selling-fragrance-deals-this-week","paco-rabanne-christmas-gifts","1-million-christmas-cologne-deals","best-selling-cologne-gifts-black-friday","famous-fragrance-gifts-under-100","christmas-cologne-gifts-under-50","christmas-gift-sets-for-men-under-100","stocking-stuffers-for-men","black-friday-designer-cologne","christmas-cologne-gifts-under-100","cyber-monday-luxury-fragrance-deals","veterans-day-cologne-gifts","cyber-monday-cologne-under-40","christmas-fragrance-gifts-under-30","early-black-friday-fragrance-deals","last-minute-christmas-fragrance-gifts","christmas-vanilla-fragrance-gifts","christmas-minis-under-40","black-friday-cologne-under-40","christmas-cologne-gifts-for-son","christmas-cologne-gifts-for-brother","winter-cologne-gifts","black-friday-gift-sets","fragrance-gifts-for-him-under-25","christmas-cologne-gift-sets")]
        _him_new=[x for x in _him_new if x]
        if _him_new:
            who_extra+="<p>"+" ".join(_him_new)+".</p>"
    elif sid_slug=="for-her":
        who_extra=f"<p>Higher compare-at bottles for her are on <a href='{PREFIX}/gifts/luxury-perfume-gifts-for-her/'>luxury perfume gifts for her</a>.</p>"
        if any(g["slug"]=="christmas-perfume-gifts-for-her" for g in GIFT_GUIDES):
            who_extra+=f"<p>Every women's perfume we checked for Christmas is on <a href='{PREFIX}/gifts/christmas-perfume-gifts-for-her/'>Christmas perfume gifts for her</a>.</p>"
        _her_new=[_filled_guide_link(s) for s in ("christmas-perfume-gifts-for-her-under-100","best-selling-fragrance-gifts-december-2026","christmas-fragrance-gifts-for-her","best-fragrance-gifts-under-100","best-selling-perfume-deals-black-friday","cyber-monday-famous-fragrance-deals","la-vie-est-belle-black-friday-deal","good-girl-vs-la-vie-est-belle","cyber-monday-womens-perfume-under-100","afternoon-delight-good-girl-gift","perfume-gifts-for-wife-under-100","best-selling-fragrance-deals-this-week","black-friday-best-selling-perfume-gifts","paco-rabanne-christmas-gifts","la-vie-est-belle-christmas-gifts","good-girl-perfume-gift-deals","best-selling-womens-perfume-gifts-under-100","famous-fragrance-gifts-under-100","christmas-perfume-gifts-under-50","christmas-gift-sets-for-her-under-50","stocking-stuffers-for-her","perfume-gifts-for-her-under-25","christmas-perfume-gifts-under-100","black-friday-luxury-perfume","cyber-monday-luxury-fragrance-deals","cyber-monday-perfume-gift-sets","friendsgiving-fragrance-gifts","black-friday-perfume-under-30","christmas-fragrance-gifts-under-30","early-black-friday-fragrance-deals","last-minute-christmas-fragrance-gifts","christmas-vanilla-fragrance-gifts","christmas-minis-under-40","black-friday-perfume-under-40","thanksgiving-fragrance-gifts","cyber-monday-perfume-under-30","christmas-perfume-gifts-for-sister","christmas-perfume-gift-sets","black-friday-gift-sets")]
        _her_new=[x for x in _her_new if x]
        if _her_new:
            who_extra+="<p>"+" ".join(_her_new)+".</p>"
    gift_lead=proven_bottle(deals) if path=="gifts/index.html" else None
    top, rest_html=fold_offer(lead_offer(picks, prefer=gift_lead, gift=True), intro, listing)
    mark=NEW_HOLIDAY_MARK if path=="gifts/index.html" else ""
    form=BREVO_FORM if picks else ""
    _hub_sale=""
    if path=="gifts/index.html" and cm_title_on() and CM_ROWS:
        _hub_sale=f" <a href='{PREFIX}{CM_PATH}'>Cyber Monday fragrance deals</a>."
    _index=not gift_noindex(sid_slug)
    page(path, titles,
      desc,
      f"<h1>{e(title)}</h1><p class='sub'>Prices checked {e(f'{upd:%b %-d, %Y}')}.{_hub_sale}</p>{top}{mark}{gift_nav()}{rest_html}{hub_extra}{who_extra}{top_mark}{GIFT_DISC}{form}{bot_mark}<p class='meta'>Each name links to that bottle's price comparison. We do not list testers, decants, or Amazon.</p>",
      ld, image=image, feed=bool(picks), index=_index, robots=None if _index else "noindex,follow")
    extra=short.lower()
    KW+=[title.lower(), extra if "fragrance" in extra else f"fragrance {extra}"]
def by_price(rows):
    return sorted(rows, key=lambda d:(d["price"], -(d.get("pct_off") or 0), d["id"]))
def lowest_deal(rows):
    return lowest_confirmed(rows)
def seo_title(h1, picks, title_tag=None):
    if not picks: return fit([f"{h1} | {NAME}", h1])
    price=f"${lowest_deal(picks)['price']:.2f}"
    tag=(title_tag or "").strip()
    if tag:
        return fit([f"{tag}: From {price}", f"{h1}: From {price} | {NAME}", f"{h1}: From {price}", h1])
    return fit([f"{h1}: From {price} | {NAME}", f"{h1}: From {price}", h1])
def buy_intent_meta(h1, picks):
    """Search snippet that leads with Buy and the lowest checked price. No price is typed in."""
    lo=lowest_deal(picks)
    price=f"${lo['price']:.2f}"
    when=f"{upd:%b %-d, %Y}"
    off=max((d.get("pct_off") or 0) for d in picks)
    n=len(picks)
    name=fullname(lo)
    store=lo["retailer"]
    size=sz(lo.get("size") or "")
    size_bit=f" {size}" if size else ""
    off_bit=f" Up to {off}% off." if off else ""
    label=h1.lower()
    cands=[
        f"Buy {label} from {price}. {n} checked bottles, {name}{size_bit} at {store}.{off_bit} Price checked {when}.",
        f"Buy {label} from {price}. {n} bottles, {name} at {store}.{off_bit} Price checked {when}.",
        f"Buy {label} from {price}. {n} sealed bottles.{off_bit} Price checked {when}.",
        f"Buy {label} from {price}. {n} bottles. Price checked {when}.",
    ]
    desc=next((c for c in cands if 70<=len(c)<=160 and c.startswith("Buy ") and f"from {price}" in c), None)
    if not desc:
        raise SystemExit(f"buy meta for {h1} does not fit ({[len(c) for c in cands]})")
    return desc
def seo_meta_filled(n_label, picks, tail="Sealed bottles only."):
    lo=lowest_deal(picks)
    price=f"${lo['price']:.2f}"
    when=f"{upd:%b %-d, %Y}"
    size_bit=f" ({sz(lo['size'])})" if lo.get("size") and not lo.get("contents") else ""
    off=max((d.get("pct_off") or 0) for d in picks)
    off_bit=f" Up to {off}% off." if off else ""
    who=f"{fullname(lo)}{size_bit} at {lo['retailer']}"
    desc=fit([
        f"Shop {len(picks)} {n_label} from {price} for {who}.{off_bit} Buy now. Checked {when}. {tail}",
        f"Shop {len(picks)} {n_label} from {price} for {who}.{off_bit} Buy now. Checked {when}.",
        f"Buy {n_label} from {price}. {len(picks)} bottles at {lo['retailer']}.{off_bit} Checked {when}.",
        f"Shop {n_label} from {price} at {lo['retailer']}. {len(picks)} checked bottles. Buy now. Checked {when}.",
        f"Buy {n_label} from {price}. Checked {when}.",
    ],160)
    if not (70<=len(desc)<=160) or price not in desc or not re.search(r"\b(Buy|Shop)\b", desc):
        raise SystemExit(f"seo meta for {n_label} missed the price or a call to action ({len(desc)}): {desc}")
    return desc
def render_seo_gift(slug_s, h1, intro, picks, faqs, empty_html, empty_desc, filled_label, notes=None, extra_html="", extra="", group_by_brand=False, tail="Sealed bottles only.", title_tag=None, desc_override=None, title_full=None, prefer=None):
    use_sid("gifts", slug_s)
    image=write_gift_pin(slug_s, h1)
    register_gift_subpage(slug_s, h1)
    GIFT_PAGE_PICKS.append((slug_s, h1, list(picks or [])))
    title=title_full or seo_title(h1, picks, title_tag)
    if desc_override:
        desc=desc_override
    else:
        desc=seo_meta_filled(filled_label, picks, tail) if picks else empty_desc
    if picks:
        listing=(gift_sections(picks) if group_by_brand else gift_table(picks, notes))+brand_chips(picks)
    else:
        listing=empty_html
    ld=([itemlist(picks, h1)] if picks else [])+[faqld(faqs)]
    row=proven_picks_html() if slug_s in ("veterans-day-cologne-gifts","stocking-stuffer-minis","perfume-gifts-for-mother-in-law") else ""
    banner=veterans_banner() if slug_s=="veterans-day-cologne-gifts" else ""
    also=""
    if slug_s=="christmas-cologne-gifts-for-dad-under-100" and picks:
        also=proven_also_html()
    elif slug_s in _NOV26_GIFTS and picks:
        also=proven_also_html()
    elif slug_s in ("cologne-gifts-for-him-under-100","best-selling-mens-cologne-black-friday","good-girl-black-friday-deal")+_NOV23_GIFTS and picks:
        also="<p class='also'>also popular: "+" · ".join(
            f"<a href='{PREFIX}/fragrance/{frag_slug(d)}/'>{e(fullname(d))}</a> · ${d['price']:.2f}" for d in picks)+"</p>"
    top, rest_html=fold_offer((lead_offer(picks, prefer=prefer, gift=True) if picks else "")+also+row+banner, intro, listing)
    sub_extra=(f" {season_links_text()}." if slug_s in ("stocking-stuffer-minis","perfume-gifts-for-mother-in-law","veterans-day-cologne-gifts") else "")
    _index=not gift_noindex(slug_s)
    _canon=GIFT_CANONICAL_OVERRIDES.get(slug_s)
    if _canon: _index=False
    page(f"gifts/{slug_s}/index.html", title, desc,
      f"<h1>{e(h1)}</h1><p class='sub'>Prices checked {e(f'{upd:%b %-d, %Y}')}.{sub_extra}</p>{top}{gift_nav()}{rest_html}{GIFT_DISC}{extra}{extra_html}{faqhtml(faqs)}{BREVO_FORM}{GIFT_MORE_MARK}<p class='meta'>Prices are the ones we checked. A name links to a price comparison only when that same size already has a deal page. We do not invent a price, and we do not list testers, decants, or Amazon.</p>",
      ld, image=image, feed=bool(picks) and _index, index=_index, robots=None if _index else "noindex,follow",
      canonical=f"{BASE}{PREFIX}{_canon}" if _canon else None)
    KW.append(h1.lower())
her_under_50=by_price([d for d in eligible if d["gender"]=="women" and d["price"]<50])
men_under_40=by_price([d for d in eligible if d["gender"]=="men" and d["price"]<40])
catalog=[d for d in (D.get("gifts") or []) if gift_ok(d)]
catalog_ids={d["id"] for d in catalog}
travel=[d for d in catalog if d.get("kind")=="mini"]
travel+=[d for d in eligible if d["id"] not in catalog_ids and is_mini_or_travel(d)]
boxed=[d for d in catalog if d.get("kind")=="set"]
boxed+=[d for d in eligible if d["id"] not in catalog_ids and is_gift_set(d)]
mini_picks=by_price(travel)[:12]
holiday_picks=by_price([d for d in boxed if d["price"]<75])[:12]
brand_picks=by_price([d for d in boxed if d["price"]>=75])[:12]
if mini_picks: FILLED_GIFT_SLUGS.add("stocking-stuffer-minis")
if holiday_picks: FILLED_GIFT_SLUGS.add("holiday-gift-sets")
if brand_picks: FILLED_GIFT_SLUGS.add("gift-sets")
her_lo=lowest_deal(her_under_50) if her_under_50 else None
men_lo=lowest_deal(men_under_40) if men_under_40 else None
render_seo_gift("perfume-gifts-for-her-under-50","Perfume gifts for her under $50",
  (f"{len(her_under_50)} women's perfumes from the deals we checked are under $50. Lowest price first." if her_under_50
   else "A perfume is listed here only when we checked a women's bottle under $50."),
  her_under_50,([
    ("What perfume gifts for her are under $50?",
     f"The lowest price we checked is ${her_lo['price']:.2f} for {fullname(her_lo)} ({sz(her_lo['size'])}) at {her_lo['retailer']}. {len(her_under_50)} women's perfumes on this page are under $50."),
    ("Are these prices estimated?",
     f"No. Each price is the price we checked at that row's retailer. Checked {upd_h}."),
    ("Do you include testers?",
     "No. These are sealed bottles at Perfumania, FragranceShop, FragranceNet, eCosmetics, or HottPerfume. Testers, decants, and Amazon are left out."),
  ] if her_under_50 else [
    ("Are there perfume gifts for her under $50 today?",
     "Not in the deals we checked. No women's perfume we priced today is under $50."),
    ("Will you estimate a price?",
     "No. A bottle is listed only after we check its price."),
    ("Where else can I look?",
     "The other gift guides list bottles we did check, including ones at $50 and above."),
  ]),
  "<p>None of the women's perfumes we checked today are under $50, so this page has no prices to show.</p>",
  "Perfume gifts for her under $50: none of today's checked women's perfumes is under $50. Other gift guides list bottles we did price.",
  "women's perfumes under $50")
render_seo_gift("best-mens-cologne-under-40","Best men's cologne under $40",
  (f"{len(men_under_40)} men's colognes from the deals we checked are under $40. Lowest price first. Unisex bottles are not listed here." if men_under_40
   else "A cologne is listed here only when we checked a men's bottle under $40. Unisex bottles are not listed here."),
  men_under_40,([
    ("What is the lowest men's cologne under $40 you checked?",
     f"{fullname(men_lo)} is ${men_lo['price']:.2f} for {sz(men_lo['size'])} at {men_lo['retailer']}. {len(men_under_40)} men's colognes on this page are under $40."),
    ("Why are some colognes missing?",
     "A bottle is listed only when today's checked price is under $40 and the product is a men's cologne. Unisex bottles stay off this page."),
    ("Are these prices estimated?",
     f"No. The prices were checked {upd_h} at authorized retailers. The store can change a price before you buy."),
  ] if men_under_40 else [
    ("Is there a men's cologne under $40 today?",
     "Not in the deals we checked. No men's cologne we priced today is under $40."),
    ("Are unisex bottles included?",
     "No. This page is men's cologne only."),
    ("Will you estimate a price?",
     "No. A bottle is listed only after we check its price."),
  ]),
  "<p>None of the men's colognes we checked today are under $40, so this page has no prices to show.</p>",
  "Best men's cologne under $40: none of today's checked men's colognes is under $40. Unisex bottles are not listed here.",
  "men's colognes under $40")
mini_lo=lowest_deal(mini_picks) if mini_picks else None
holiday_lo=lowest_deal(holiday_picks) if holiday_picks else None
brand_lo=lowest_deal(brand_picks) if brand_picks else None
roller_on_page=any(re.search(r"roller", gift_blob(d)) for d in mini_picks)
roller_line=(" This page includes a rollerball we checked." if roller_on_page else " No in-stock rollerball turned up in the catalog we checked, so the rows are travel sprays.")
mini_title=holiday_ctr_title(mini_picks, [
    "Buy Fragrance Minis Black Friday 2026: {price} ({off}% Off)",
    "Buy Fragrance Minis Black Friday 2026: From {price}",
]) if mini_picks else None
mini_desc=holiday_ctr_meta("fragrance minis and travel sizes", mini_picks) if mini_picks else None
render_seo_gift("stocking-stuffer-minis","Fragrance minis and travel sizes",
  "Travel sprays and minis from 0.3 oz to 1.0 oz for a stocking, lowest price first. A 1.7 oz bottle stays on the other gift guides.",
  mini_picks,([
    ("What counts as a stocking stuffer here?",
     "A travel spray, mini, or rollerball from about 0.3 oz to 1.0 oz, priced at Perfumania, FragranceShop, FragranceNet, eCosmetics, or HottPerfume. Bottles of 1.7 oz and larger stay on the other gift guides."+roller_line),
    ("What is the lowest travel size you checked?",
     f"{fullname(mini_lo)} is ${mini_lo['price']:.2f} for {sz(mini_lo['size'])} at {mini_lo['retailer']}. {len(mini_picks)} travel sizes are on this page, from ${mini_lo['price']:.2f} to ${max(d['price'] for d in mini_picks):.2f}."),
    ("Are these prices estimated?",
     f"No. Each price is the price we checked at that row's retailer. Checked {upd_h}."),
  ] if mini_picks else [
    ("Are there fragrance minis or travel sizes today?",
     "Not in the products we checked. Nothing in stock is a 0.3 to 1.0 oz travel spray, mini, or rollerball."),
    ("Is a 1.7 oz bottle a stocking stuffer here?",
     "No. This page is 0.3 oz to 1.0 oz. Larger bottles stay on the perfume and cologne gift guides."),
    ("Where should I look instead?",
     "Holiday gift sets and the gift sets by brand list boxed sets we did price."),
  ]),
  check_back_note("No fragrance mini or travel size is in the products we checked, so this page has no list. A 1.7 oz bottle stays on the other guides. These guides have products we priced."),
  "Check back soon. No 0.3 to 1.0 oz fragrance mini or travel spray is in the products we checked.",
  "fragrance minis and travel sizes",
  extra="<p>Boxed coffrets under $75 are on <a href='/gifts/holiday-gift-sets/'>holiday gift sets</a>. Sets at $75 and up are grouped by brand on <a href='/gifts/gift-sets/'>gift sets</a>.</p>",
  title_full=mini_title, desc_override=mini_desc)
render_seo_gift("holiday-gift-sets","Holiday fragrance gift sets",
  "Boxed sets we checked under $75 for late December 2026, through December 25: miniature coffrets and other multi-piece sets. Lowest price first. A single bottle is not listed as a set.",
  holiday_picks,([
    ("Which holiday gift set is the lowest price?",
     f"The lowest set on this page is ${holiday_lo['price']:.2f} for {fullname(holiday_lo)} at {holiday_lo['retailer']}. {len(holiday_picks)} sets here are under $75, up to ${max(d['price'] for d in holiday_picks):.2f}."),
    ("Why isn't every gift set on this page?",
     "This page is seasonal coffrets and other boxed sets under $75. Christmas gift sets under $50 is the tighter cut of that list. Sets at $75 and up are grouped by brand on the gift sets page. This page and the $75 page do not share a product."),
    ("Do you guess a set price?",
     f"No. A set is listed only after we check its price and that the retailer calls it a set. Checked {upd_h}."),
  ] if holiday_picks else [
    ("Do you have fragrance gift sets under $75?",
     "Not today. None of the boxed sets we checked is under $75."),
    ("Will you guess a set price?",
     "No. A set is listed only after we check its price and that it is in stock."),
    ("Where are the other sets?",
     "Sets at $75 and up are on the gift sets page, grouped by brand. Single bottles are on the other gift guides."),
  ]),
  check_back_note("No fragrance gift set under $75 is in the products we checked, so this page has no list. These guides have products we priced."),
  "Check back soon. No fragrance gift set under $75 is in the products we checked.",
  "boxed fragrance sets under $75",
  extra=(("<p>Sets under $50 are on <a href='/gifts/christmas-gift-sets-under-50/'>Christmas gift sets under $50</a>. " if len([d for d in boxed if d["price"]<50])>=3 else "<p>")+"Sets at $75 and up, grouped by brand, are on <a href='/gifts/gift-sets/'>gift sets</a>. Travel sprays are on <a href='/gifts/stocking-stuffer-minis/'>stocking stuffer minis</a>."+_gender_set_sentence()+_bf_set_sentence()+"</p>"),
  tail="Boxed sets only.",
  title_tag="Buy Holiday Gift Sets Christmas 2026 Sale")
set_under_50=by_price([d for d in boxed if d["price"]<50])
if len(set_under_50)>=3:
    FILLED_GIFT_SLUGS.add("christmas-gift-sets-under-50")
    set_lo=lowest_deal(set_under_50)
    render_seo_gift("christmas-gift-sets-under-50","Christmas gift sets under $50",
      "Boxed sets we checked under $50, lowest price first. Holiday gift sets keeps every boxed set under $75, including these. Sets at $75 and up stay on the gift sets page. A single bottle is not listed as a set. For holiday shopping through December 20, 2026.",
      set_under_50,([
        ("Which Christmas gift set under $50 costs the least?",
         f"The lowest set on this page is ${set_lo['price']:.2f} for {fullname(set_lo)} at {set_lo['retailer']}. {len(set_under_50)} sets here are under $50, up to ${max(d['price'] for d in set_under_50):.2f}."),
        ("How is this different from holiday gift sets?",
         "Holiday gift sets lists boxed sets under $75. This page stops under $50. A set on this page is also on that page. A set from $50 up to $75 stays only on the holiday page."),
        ("Do you guess a set price?",
         f"No. A set is listed only after we check its price and that the retailer calls it a set. Checked {upd_h}."),
      ]),
      check_back_note("No fragrance gift set under $50 is in the products we checked, so this page has no list. These guides have products we priced."),
      "Check back soon. No fragrance gift set under $50 is in the products we checked.",
      "boxed fragrance sets under $50",
      extra="<p>Every boxed set under $75, including these, is on <a href='/gifts/holiday-gift-sets/'>holiday gift sets</a>. Sets at $75 and up are on <a href='/gifts/gift-sets/'>gift sets</a>."+_gender_set_sentence()+_bf_set_sentence()+"</p>",
      tail="Boxed sets only.",
      title_tag="Buy Christmas Gift Sets Under $50")
    print(f"gift guide christmas-gift-sets-under-50: {len(set_under_50)} sets, from ${set_lo['price']:.2f}")
else:
    print(f"SKIP /gifts/christmas-gift-sets-under-50/: only {len(set_under_50)} sets")
render_seo_gift("gift-sets","Designer fragrance gift sets",
  "Boxed sets at $75 and up, grouped by brand. A single bottle is not listed as a set.",
  brand_picks,([
    ("How is this different from holiday gift sets?",
     "Holiday gift sets are the boxed sets we checked under $75. This page lists sets at $75 and up and groups them by brand. The same set is not on both pages."),
    ("Which set on this page costs the least?",
     f"The lowest set here is ${brand_lo['price']:.2f} for {fullname(brand_lo)} at {brand_lo['retailer']}. {len(brand_picks)} sets are listed, up to ${max(d['price'] for d in brand_picks):.2f}."),
    ("Are single bottles included?",
     f"No. Each row is a multi-piece set the retailer sells as a gift set. Checked {upd_h}."),
  ] if brand_picks else [
    ("Do you have fragrance gift sets at $75 and up?",
     "Not today. None of the boxed sets we checked is $75 or more."),
    ("Where are the sets under $75?",
     "On the holiday gift sets page."),
    ("Will you guess a set price?",
     "No. A set is listed only after we check its price and that it is in stock."),
  ]),
  check_back_note("No fragrance gift set at $75 or more is in the products we checked, so this page has no list. These guides have products we priced."),
  "Check back soon. No fragrance gift set at $75 or more is in the products we checked.",
  "boxed fragrance sets at $75 and up",
  extra="<p>Coffrets under $75 are on <a href='/gifts/holiday-gift-sets/'>holiday gift sets</a>. Travel sprays are on <a href='/gifts/stocking-stuffer-minis/'>stocking stuffer minis</a>."+_gender_set_sentence()+"</p>",
  group_by_brand=True, tail="Boxed sets only.")
def _prepend_gift_link(slug, href, label):
    """Point an existing guide at a hub this build is publishing. A skipped hub adds no link."""
    spec=next((g for g in GIFT_GUIDES if g["slug"]==slug), None)
    if not spec: return
    links_l=spec.setdefault("links", [])
    if any((l.get("href") or "")==href for l in links_l): return
    links_l.insert(0, {"href": href, "label": label})
if any(g["slug"]=="christmas-cologne-gifts-for-him" for g in GIFT_GUIDES):
    for _slug in ("christmas-cologne-gifts-for-dad","christmas-cologne-gifts-for-husband","christmas-cologne-gifts-for-boyfriend"):
        _prepend_gift_link(_slug, "/gifts/christmas-cologne-gifts-for-him/", "Christmas cologne gifts for him")
if any(g["slug"]=="christmas-perfume-gifts-for-her" for g in GIFT_GUIDES):
    for _slug in ("christmas-perfume-gifts-for-mom","christmas-perfume-gifts-for-wife","christmas-perfume-gifts-for-girlfriend"):
        _prepend_gift_link(_slug, "/gifts/christmas-perfume-gifts-for-her/", "Christmas perfume gifts for her")
if any(g["slug"]=="best-selling-colognes-2026" for g in GIFT_GUIDES):
    for _slug in ("classic-cologne-gifts","christmas-cologne-gifts-for-him","cologne-gifts-for-husband","christmas-cologne-gifts-for-husband"):
        _prepend_gift_link(_slug, "/gifts/best-selling-colognes-2026/", "Best-selling colognes 2026")
if any(g["slug"]=="best-selling-perfumes-2026" for g in GIFT_GUIDES):
    for _slug in ("christmas-perfume-gifts-for-her","perfume-gifts-for-girlfriend","christmas-perfume-gifts-for-girlfriend","perfume-gifts-for-wife"):
        _prepend_gift_link(_slug, "/gifts/best-selling-perfumes-2026/", "Best-selling perfumes 2026")
if any(g["slug"]=="cologne-gifts-for-brother-in-law" for g in GIFT_GUIDES):
    for _slug in ("cologne-gifts-for-brother","cologne-gifts-for-uncle","cologne-gifts-for-father-in-law","christmas-cologne-gifts-for-boyfriend"):
        _prepend_gift_link(_slug, "/gifts/cologne-gifts-for-brother-in-law/", "Cologne gifts for brother-in-law")
if any(g["slug"]=="perfume-gifts-for-sister-in-law" for g in GIFT_GUIDES):
    for _slug in ("perfume-gifts-for-sister","perfume-gifts-for-aunt","perfume-gifts-for-mother-in-law","perfume-gifts-for-teen-girls","christmas-perfume-gifts-for-girlfriend","perfume-gifts-for-hostess"):
        _prepend_gift_link(_slug, "/gifts/perfume-gifts-for-sister-in-law/", "Perfume gifts for sister-in-law")
if any(g["slug"]=="perfume-gifts-for-hostess" for g in GIFT_GUIDES):
    for _slug in ("christmas-perfume-gifts-for-girlfriend","perfume-gifts-for-wife","fragrance-gifts-for-coworkers-under-40","fragrance-gifts-for-boss","perfume-gifts-for-sister-in-law"):
        _prepend_gift_link(_slug, "/gifts/perfume-gifts-for-hostess/", "Perfume gifts for a hostess")
if any(g["slug"]=="christmas-cologne-gift-sets" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("cologne-gifts-for-him-under-50","cologne-gifts-for-husband","christmas-cologne-gifts-for-him","christmas-cologne-gifts-for-dad","classic-cologne-gifts","best-selling-colognes-2026","cologne-gifts-for-boyfriend"):
        _prepend_gift_link(_slug, "/gifts/christmas-cologne-gift-sets/", "Christmas cologne gift sets for men")
if any(g["slug"]=="christmas-perfume-gift-sets" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("christmas-perfume-gifts-for-her","perfume-gifts-for-wife","christmas-perfume-gifts-for-girlfriend","perfume-gifts-for-mom-under-50","best-selling-perfumes-2026","perfume-gifts-for-girlfriend"):
        _prepend_gift_link(_slug, "/gifts/christmas-perfume-gift-sets/", "Christmas perfume gift sets for her")
if any(g["slug"]=="white-elephant-fragrances-under-25" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("stocking-stuffer-fragrances","secret-santa-fragrances-under-30","fragrance-gifts-for-teens","fragrance-gifts-for-coworkers-under-40","fragrance-gifts-for-college-students"):
        _prepend_gift_link(_slug, "/gifts/white-elephant-fragrances-under-25/", "White elephant fragrance gifts under $25")
if any(g["slug"]=="fragrance-gifts-for-him-under-25" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("cologne-gifts-for-him-under-50","cologne-gifts-for-teen-boys","stocking-stuffer-fragrances","secret-santa-fragrances-under-30","christmas-cologne-gifts-for-boyfriend","cologne-gifts-for-son"):
        _prepend_gift_link(_slug, "/gifts/fragrance-gifts-for-him-under-25/", "Fragrance gifts for him under $25")
if any(g["slug"]=="christmas-cologne-gifts-for-son" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("cologne-gifts-for-son","cologne-gifts-for-teen-boys","christmas-cologne-gifts-for-him","cologne-gifts-for-brother"):
        _prepend_gift_link(_slug, "/gifts/christmas-cologne-gifts-for-son/", "Christmas cologne gifts for son")
if any(g["slug"]=="christmas-cologne-gifts-for-brother" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("cologne-gifts-for-brother","christmas-cologne-gifts-for-boyfriend","christmas-cologne-gifts-for-husband","christmas-cologne-gifts-for-dad","cologne-gifts-for-son"):
        _prepend_gift_link(_slug, "/gifts/christmas-cologne-gifts-for-brother/", "Christmas cologne gifts for brother")
if any(g["slug"]=="christmas-perfume-gifts-for-sister" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("perfume-gifts-for-sister","christmas-perfume-gifts-for-girlfriend","christmas-perfume-gifts-for-wife","christmas-perfume-gifts-for-mom","perfume-gifts-for-daughter"):
        _prepend_gift_link(_slug, "/gifts/christmas-perfume-gifts-for-sister/", "Christmas perfume gifts for sister")
if any(g["slug"]=="winter-cologne-gifts" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("cologne-gifts-for-husband","classic-cologne-gifts","christmas-cologne-gifts-for-him","christmas-cologne-gifts-for-husband"):
        _prepend_gift_link(_slug, "/gifts/winter-cologne-gifts/", "Winter cologne gifts")
if any(g["slug"]=="black-friday-gift-sets" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("christmas-cologne-gift-sets","christmas-perfume-gift-sets","white-elephant-fragrances-under-25"):
        _prepend_gift_link(_slug, "/gifts/black-friday-gift-sets/", "Black Friday fragrance gift sets")
if any(g["slug"]=="black-friday-cologne-under-40" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("cologne-gifts-for-him-under-50","fragrance-gifts-for-him-under-25","winter-cologne-gifts","christmas-cologne-gifts-for-son","cologne-gifts-for-boyfriend"):
        _prepend_gift_link(_slug, "/gifts/black-friday-cologne-under-40/", "Black Friday cologne under $40")
if any(g["slug"]=="black-friday-perfume-under-40" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("perfume-gifts-for-her-under-40","perfume-gifts-for-her-under-30","christmas-perfume-gifts-for-sister","perfume-gifts-for-girlfriend"):
        _prepend_gift_link(_slug, "/gifts/black-friday-perfume-under-40/", "Black Friday perfume under $40")
if any(g["slug"]=="thanksgiving-fragrance-gifts" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("perfume-gifts-for-hostess","christmas-perfume-gifts-for-girlfriend","perfume-gifts-for-wife","fragrance-gifts-for-coworkers-under-40"):
        _prepend_gift_link(_slug, "/gifts/thanksgiving-fragrance-gifts/", "Thanksgiving fragrance gifts")
if any(g["slug"]=="cyber-monday-gift-sets" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("black-friday-gift-sets","christmas-cologne-gift-sets","christmas-perfume-gift-sets","christmas-gift-sets-under-50"):
        _prepend_gift_link(_slug, "/gifts/cyber-monday-gift-sets/", "Cyber Monday fragrance gift sets")
if any(g["slug"]=="cyber-monday-perfume-under-30" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("perfume-gifts-for-her-under-30","perfume-gifts-for-her-under-40","secret-santa-fragrances-under-30","black-friday-perfume-under-40"):
        _prepend_gift_link(_slug, "/gifts/cyber-monday-perfume-under-30/", "Cyber Monday perfume under $30")
if any(g["slug"]=="early-black-friday-fragrance-deals" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("black-friday-cologne-under-40","black-friday-perfume-under-40","black-friday-gift-sets","best-selling-colognes-2026","best-selling-perfumes-2026"):
        _prepend_gift_link(_slug, "/gifts/early-black-friday-fragrance-deals/", "Early Black Friday fragrance deals")
if any(g["slug"]=="last-minute-christmas-fragrance-gifts" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("white-elephant-fragrances-under-25","secret-santa-fragrances-under-30","stocking-stuffer-fragrances","christmas-cologne-gifts-for-him","christmas-perfume-gifts-for-her"):
        _prepend_gift_link(_slug, "/gifts/last-minute-christmas-fragrance-gifts/", "Last-minute Christmas fragrance gifts")
if any(g["slug"]=="christmas-vanilla-fragrance-gifts" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("winter-cologne-gifts","best-selling-perfumes-2026","best-selling-colognes-2026","christmas-perfume-gifts-for-wife","christmas-cologne-gifts-for-husband"):
        _prepend_gift_link(_slug, "/gifts/christmas-vanilla-fragrance-gifts/", "Christmas vanilla fragrance gifts")
if any(g["slug"]=="christmas-minis-under-40" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("stocking-stuffer-minis","stocking-stuffer-fragrances","white-elephant-fragrances-under-25","christmas-gift-sets-under-50"):
        _prepend_gift_link(_slug, "/gifts/christmas-minis-under-40/", "Christmas fragrance minis under $40")
if any(g["slug"]=="veterans-day-cologne-gifts" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("christmas-cologne-gifts-for-him","cologne-gifts-for-dad","cologne-gifts-for-him-under-50","black-friday-cologne-under-40","classic-cologne-gifts","best-selling-colognes-2026","cologne-gifts-for-husband"):
        _prepend_gift_link(_slug, "/gifts/veterans-day-cologne-gifts/", "Veterans Day cologne gifts")
if any(g["slug"]=="cyber-monday-cologne-under-40" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("black-friday-cologne-under-40","fragrance-gifts-for-him-under-25","cologne-gifts-for-him-under-50","best-selling-colognes-2026","veterans-day-cologne-gifts"):
        _prepend_gift_link(_slug, "/gifts/cyber-monday-cologne-under-40/", "Cyber Monday cologne under $40")
if any(g["slug"]=="christmas-fragrance-gifts-under-30" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("secret-santa-fragrances-under-30","white-elephant-fragrances-under-25","last-minute-christmas-fragrance-gifts","stocking-stuffer-fragrances","fragrance-gifts-for-teens"):
        _prepend_gift_link(_slug, "/gifts/christmas-fragrance-gifts-under-30/", "Christmas fragrance gifts under $30")
if any(g["slug"]=="black-friday-perfume-under-30" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("black-friday-perfume-under-40","cyber-monday-perfume-under-30","perfume-gifts-for-her-under-30","secret-santa-fragrances-under-30"):
        _prepend_gift_link(_slug, "/gifts/black-friday-perfume-under-30/", "Black Friday perfume under $30")
if any(g["slug"]=="friendsgiving-fragrance-gifts" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("thanksgiving-fragrance-gifts","perfume-gifts-for-hostess","fragrance-gifts-for-coworkers-under-40","fragrance-gifts-for-boss"):
        _prepend_gift_link(_slug, "/gifts/friendsgiving-fragrance-gifts/", "Friendsgiving fragrance gifts")
if any(g["slug"]=="stocking-stuffers-for-men" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("stocking-stuffer-fragrances","stocking-stuffer-minis","fragrance-gifts-for-him-under-25","cologne-gifts-for-him-under-50","best-mens-cologne-under-40","black-friday-cologne-under-40"):
        _prepend_gift_link(_slug, "/gifts/stocking-stuffers-for-men/", "Stocking stuffers for men")
if any(g["slug"]=="stocking-stuffers-for-her" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("stocking-stuffer-fragrances","stocking-stuffer-minis","perfume-gifts-for-her-under-30","black-friday-perfume-under-30","cyber-monday-perfume-under-30","perfume-gifts-for-teen-girls"):
        _prepend_gift_link(_slug, "/gifts/stocking-stuffers-for-her/", "Stocking stuffers for her")
if any(g["slug"]=="black-friday-designer-cologne" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("black-friday-cologne-under-40","luxury-cologne-gifts-for-him","cologne-gifts-for-him-under-50","best-mens-cologne-under-40","best-selling-colognes-2026"):
        _prepend_gift_link(_slug, "/gifts/black-friday-designer-cologne/", "Black Friday designer cologne deals")
if any(g["slug"]=="black-friday-luxury-perfume" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("luxury-perfume-gifts-for-her","luxury-fragrance-gifts","black-friday-perfume-under-40","best-selling-perfumes-2026"):
        _prepend_gift_link(_slug, "/gifts/black-friday-luxury-perfume/", "Black Friday luxury perfume deals")
if any(g["slug"]=="cyber-monday-perfume-gift-sets" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("cyber-monday-gift-sets","christmas-perfume-gift-sets","black-friday-gift-sets","holiday-gift-sets"):
        _prepend_gift_link(_slug, "/gifts/cyber-monday-perfume-gift-sets/", "Cyber Monday perfume gift sets for her")
if any(g["slug"]=="perfume-gifts-for-her-under-25" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("perfume-gifts-for-her-under-30","perfume-gifts-for-her-under-40","stocking-stuffers-for-her","black-friday-perfume-under-30","fragrance-gifts-for-him-under-25"):
        _prepend_gift_link(_slug, "/gifts/perfume-gifts-for-her-under-25/", "Perfume gifts for her under $25")
if any(g["slug"]=="christmas-cologne-gifts-under-100" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("cologne-gifts-for-dad","christmas-cologne-gifts-for-dad","christmas-cologne-gifts-for-him","black-friday-designer-cologne","luxury-cologne-gifts-for-him"):
        _prepend_gift_link(_slug, "/gifts/christmas-cologne-gifts-under-100/", "Christmas cologne gifts under $100")
if any(g["slug"]=="christmas-perfume-gifts-under-100" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("christmas-perfume-gifts-for-mom","christmas-perfume-gifts-for-her","luxury-perfume-gifts-for-her","black-friday-luxury-perfume"):
        _prepend_gift_link(_slug, "/gifts/christmas-perfume-gifts-under-100/", "Christmas perfume gifts under $100")
if any(g["slug"]=="black-friday-unisex-fragrance-deals" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("luxury-cologne-gifts-for-him","luxury-perfume-gifts-for-her","luxury-fragrance-gifts"):
        _prepend_gift_link(_slug, "/gifts/black-friday-unisex-fragrance-deals/", "Black Friday unisex fragrance deals")
if any(g["slug"]=="christmas-gift-sets-for-her-under-50" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("christmas-perfume-gift-sets","cyber-monday-perfume-gift-sets","christmas-perfume-gifts-for-her","perfume-gifts-for-her-under-50","black-friday-gift-sets"):
        _prepend_gift_link(_slug, "/gifts/christmas-gift-sets-for-her-under-50/", "Christmas gift sets for her under $50")
if any(g["slug"]=="christmas-gift-sets-for-men-under-100" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("christmas-cologne-gift-sets","christmas-cologne-gifts-for-dad","christmas-cologne-gifts-for-him","black-friday-gift-sets","cologne-gifts-for-him-under-50"):
        _prepend_gift_link(_slug, "/gifts/christmas-gift-sets-for-men-under-100/", "Christmas gift sets for men under $100")
if any(g["slug"]=="christmas-cologne-gifts-under-50" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("cologne-gifts-for-him-under-50","christmas-cologne-gifts-for-dad","christmas-cologne-gifts-under-100","christmas-cologne-gifts-for-him","best-selling-colognes-2026"):
        _prepend_gift_link(_slug, "/gifts/christmas-cologne-gifts-under-50/", "Christmas cologne gifts under $50")
if any(g["slug"]=="christmas-perfume-gifts-under-50" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("perfume-gifts-for-her-under-50","christmas-perfume-gifts-under-100","christmas-perfume-gifts-for-her","best-selling-perfumes-2026","perfume-gifts-for-her-under-25"):
        _prepend_gift_link(_slug, "/gifts/christmas-perfume-gifts-under-50/", "Christmas perfume gifts under $50")
if any(g["slug"]=="cyber-monday-luxury-fragrance-deals" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("luxury-fragrance-gifts","luxury-fragrance-gifts-under-100","luxury-cologne-gifts-for-him","luxury-perfume-gifts-for-her","black-friday-luxury-perfume"):
        _prepend_gift_link(_slug, "/gifts/cyber-monday-luxury-fragrance-deals/", "Cyber Monday luxury fragrance deals")
if any(g["slug"]=="le-male-christmas-gifts" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("christmas-cologne-gifts-under-100","christmas-cologne-gifts-for-him","best-selling-colognes-2026","cologne-gifts-for-husband","christmas-cologne-gifts-for-dad"):
        _prepend_gift_link(_slug, "/gifts/le-male-christmas-gifts/", "Le Male cologne gifts")
if any(g["slug"]=="replica-christmas-gifts" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("luxury-fragrance-gifts","luxury-fragrance-gifts-under-100","cyber-monday-luxury-fragrance-deals","christmas-cologne-gifts-for-him","for-him"):
        _prepend_gift_link(_slug, "/gifts/replica-christmas-gifts/", "Replica Christmas gifts")
if any(g["slug"]=="calvin-klein-christmas-fragrance-deals" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("christmas-cologne-gifts-under-50","christmas-perfume-gifts-under-50","best-selling-perfumes-2026","christmas-cologne-gifts-for-boyfriend","christmas-fragrance-gifts-under-30"):
        _prepend_gift_link(_slug, "/gifts/calvin-klein-christmas-fragrance-deals/", "Calvin Klein Christmas fragrance deals")
if any(g["slug"]=="black-friday-calvin-klein-under-30" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("calvin-klein-christmas-fragrance-deals","christmas-fragrance-gifts-under-30","black-friday-perfume-under-30","christmas-cologne-gifts-under-50","black-friday-unisex-fragrance-deals"):
        _prepend_gift_link(_slug, "/gifts/black-friday-calvin-klein-under-30/", "Black Friday Calvin Klein under $30")
if any(g["slug"]=="perfume-gifts-for-wife-under-100" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("perfume-gifts-for-wife","christmas-perfume-gifts-for-wife","best-selling-womens-perfume-gifts-under-100","famous-fragrance-gifts-under-100","la-vie-est-belle-christmas-gifts","good-girl-perfume-gift-deals","christmas-perfume-gifts-under-100"):
        _prepend_gift_link(_slug, "/gifts/perfume-gifts-for-wife-under-100/", "Perfume gifts for wife under $100")
if any(g["slug"]=="cologne-gifts-for-husband-under-100" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("cologne-gifts-for-husband","christmas-cologne-gifts-for-husband","best-selling-cologne-gifts-black-friday","le-male-christmas-gifts","famous-fragrance-gifts-under-100","christmas-cologne-gifts-under-100","1-million-christmas-cologne-deals"):
        _prepend_gift_link(_slug, "/gifts/cologne-gifts-for-husband-under-100/", "Cologne gifts for husband under $100")
if any(g["slug"]=="cologne-gifts-for-boyfriend-under-100" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("cologne-gifts-for-boyfriend","christmas-cologne-gifts-for-boyfriend","best-selling-cologne-gifts-black-friday","1-million-christmas-cologne-deals","replica-christmas-gifts","cologne-gifts-for-husband"):
        _prepend_gift_link(_slug, "/gifts/cologne-gifts-for-boyfriend-under-100/", "Cologne gifts for boyfriend under $100")
if any(g["slug"]=="christmas-cologne-gifts-for-dad-under-100" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("christmas-cologne-gifts-for-dad","cologne-gifts-for-dad","cologne-gifts-for-him-under-100","best-selling-mens-cologne-black-friday","cologne-gifts-for-husband-under-100","le-male-christmas-gifts","1-million-christmas-cologne-deals","christmas-cologne-gifts-under-100"):
        _prepend_gift_link(_slug, "/gifts/christmas-cologne-gifts-for-dad-under-100/", "Christmas cologne for dad under $100")
if any(g["slug"]=="la-vie-est-belle-black-friday-deal" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("la-vie-est-belle-christmas-gifts","perfume-gifts-for-wife-under-100","best-selling-womens-perfume-gifts-under-100","black-friday-best-selling-perfume-gifts","famous-fragrance-gifts-under-100"):
        _prepend_gift_link(_slug, "/gifts/la-vie-est-belle-black-friday-deal/", "La Vie Est Belle Black Friday deal")
if not gift_noindex("good-girl-vs-la-vie-est-belle") and any(g["slug"]=="good-girl-vs-la-vie-est-belle" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("good-girl-black-friday-deal","good-girl-perfume-gift-deals","la-vie-est-belle-christmas-gifts","perfume-gifts-for-wife-under-100","black-friday-best-selling-perfume-gifts"):
        _prepend_gift_link(_slug, "/gifts/good-girl-vs-la-vie-est-belle/", "Good Girl vs La Vie Est Belle")
if any(g["slug"]=="cyber-monday-womens-perfume-under-100" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("best-selling-womens-perfume-gifts-under-100","black-friday-best-selling-perfume-gifts","la-vie-est-belle-christmas-gifts","good-girl-perfume-gift-deals","perfume-gifts-for-wife-under-100"):
        _prepend_gift_link(_slug, "/gifts/cyber-monday-womens-perfume-under-100/", "Cyber Monday women's perfume under $100")
if any(g["slug"]=="le-male-le-parfum-or-elixir" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("le-male-christmas-gifts","best-selling-mens-cologne-black-friday","cologne-gifts-for-him-under-100","cologne-gifts-for-husband-under-100","best-selling-cologne-gifts-black-friday"):
        _prepend_gift_link(_slug, "/gifts/le-male-le-parfum-or-elixir/", "Le Male Le Parfum or Elixir")
if any(g["slug"]=="afternoon-delight-good-girl-gift" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("replica-christmas-gifts","black-friday-best-selling-perfume-gifts","famous-fragrance-gifts-under-100","best-selling-fragrance-deals-this-week","good-girl-perfume-gift-deals"):
        _prepend_gift_link(_slug, "/gifts/afternoon-delight-good-girl-gift/", "Afternoon Delight, Good Girl, and La Vie Est Belle")
if any(g["slug"]=="cyber-monday-famous-fragrance-deals" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("cyber-monday-womens-perfume-under-100","best-selling-fragrance-deals-this-week","cologne-gifts-for-husband-under-100","best-selling-cologne-gifts-black-friday","le-male-christmas-gifts","black-friday-best-selling-perfume-gifts"):
        _prepend_gift_link(_slug, "/gifts/cyber-monday-famous-fragrance-deals/", "Cyber Monday famous fragrance deals")
if any(g["slug"]=="best-selling-perfume-deals-black-friday" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("black-friday-best-selling-perfume-gifts","best-selling-womens-perfume-gifts-under-100","good-girl-black-friday-deal","la-vie-est-belle-black-friday-deal","perfume-gifts-for-wife-under-100","good-girl-vs-la-vie-est-belle"):
        _prepend_gift_link(_slug, "/gifts/best-selling-perfume-deals-black-friday/", "Best-selling perfume deals this Black Friday")
if any(g["slug"]=="best-selling-fragrance-deals-this-week" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("best-selling-perfumes-2026","best-selling-colognes-2026","famous-fragrance-gifts-under-100","black-friday-best-selling-perfume-gifts","best-selling-cologne-gifts-black-friday","best-selling-womens-perfume-gifts-under-100"):
        _prepend_gift_link(_slug, "/gifts/best-selling-fragrance-deals-this-week/", "Best-selling fragrance deals this week")
if any(g["slug"]=="christmas-cologne-gifts-for-him-under-100" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("christmas-fragrance-gifts-for-him","le-male-christmas-gifts","christmas-cologne-gifts-for-him","christmas-cologne-gifts-under-100","best-fragrance-gifts-under-100","best-selling-colognes-2026"):
        _prepend_gift_link(_slug, "/gifts/christmas-cologne-gifts-for-him-under-100/", "Christmas cologne gifts for him under $100")
if any(g["slug"]=="christmas-perfume-gifts-for-her-under-100" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("christmas-fragrance-gifts-for-her","la-vie-est-belle-christmas-gifts","good-girl-perfume-gift-deals","christmas-perfume-gifts-for-her","christmas-perfume-gifts-under-100","best-fragrance-gifts-under-100"):
        _prepend_gift_link(_slug, "/gifts/christmas-perfume-gifts-for-her-under-100/", "Christmas perfume gifts for her under $100")
if any(g["slug"]=="best-selling-cologne-gifts-under-100-december-2026" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("christmas-cologne-gifts-for-him-under-100","christmas-fragrance-gifts-for-him","best-selling-fragrance-gifts-december-2026","best-fragrance-gifts-under-100","le-male-christmas-gifts"):
        _prepend_gift_link(_slug, "/gifts/best-selling-cologne-gifts-under-100-december-2026/", "Best-selling cologne gifts under $100 December 2026")
if any(g["slug"]=="best-selling-perfume-gifts-under-100-december-2026" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("christmas-perfume-gifts-for-her-under-100","christmas-fragrance-gifts-for-her","best-selling-fragrance-gifts-december-2026","best-fragrance-gifts-under-100","la-vie-est-belle-christmas-gifts","good-girl-perfume-gift-deals"):
        _prepend_gift_link(_slug, "/gifts/best-selling-perfume-gifts-under-100-december-2026/", "Best-selling perfume gifts under $100 December 2026")
if any(g["slug"]=="replica-gifts-december-2026" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("best-selling-fragrance-gifts-december-2026","afternoon-delight-good-girl-gift","famous-fragrance-gifts-under-100"):
        _prepend_gift_link(_slug, "/gifts/replica-gifts-december-2026/", "Replica gifts December 2026")
if any(g["slug"]=="best-selling-fragrance-gifts-december-2026" and g.get("picks") for g in GIFT_GUIDES):
    for _slug in ("best-fragrance-gifts-under-100","christmas-fragrance-gifts-for-him","christmas-fragrance-gifts-for-her","le-male-christmas-gifts","la-vie-est-belle-christmas-gifts","good-girl-perfume-gift-deals","afternoon-delight-good-girl-gift"):
        _prepend_gift_link(_slug, "/gifts/best-selling-fragrance-gifts-december-2026/", "Best-selling fragrance gifts December 2026")
# Indexed luxury guides. /gifts/luxury-unisex-fragrance-gifts/ is not one of them:
# the deals file does not have six unisex bottles at the luxury compare-at, and this pass adds no page.
LUXURY_GIFT_SLUGS=frozenset({
    "luxury-fragrance-gifts",
    "luxury-cologne-gifts-for-him",
    "luxury-perfume-gifts-for-her",
    "luxury-fragrance-gifts-under-100",
})
def luxury_ctr_meta(h1, picks):
    """Search snippet for a luxury gift guide. Price, count, and store come from the picks."""
    lo=lowest_deal(picks)
    price=f"${lo['price']:.2f}"
    when=f"{upd:%b %-d, %Y}"
    year=upd.year
    off=max((d.get("pct_off") or 0) for d in picks)
    n=len(picks)
    name=fullname(lo)
    store=lo["retailer"]
    size=sz(lo.get("size") or "")
    size_bit=f" ({size})" if size else ""
    off_bit=f" Up to {off}% off." if off else ""
    label=h1.lower()
    cands=[
        f"{year} {label} from {price}. {n} bottles, {name}{size_bit} at {store}.{off_bit} Checked {when}.",
        f"{year} {label} from {price}. {n} bottles, {name} at {store}.{off_bit} Checked {when}.",
        f"{year} {label} from {price}. {n} bottles at {store}.{off_bit} Checked {when}.",
        f"Buy {year} {label} from {price}. {n} bottles.{off_bit} Checked {when}.",
    ]
    desc=next((c for c in cands if 70<=len(c)<=160), None)
    if not desc or "gift" not in desc.lower() or str(year) not in desc or f"from {price}" not in desc:
        raise SystemExit(f"luxury meta for {h1} does not fit ({[len(c) for c in cands]})")
    return desc
for spec in GIFT_GUIDES:
    picks=spec["picks"]
    h1="Holiday cologne gifts, 3 oz and up" if spec["slug"]=="veterans-day-cologne-gifts" else spec["title"]
    cap=spec.get("max_price")
    floor=spec.get("min_was")
    bits=[spec["intro"]]
    if isinstance(cap,(int,float)) and not isinstance(cap,bool):
        if spec.get("max_price_inclusive"):
            bits.append(f"Price cap: ${cap:g} or less. A checked price above ${cap:g} is left off on the next rebuild.")
        else:
            bits.append(f"Price cap: under ${cap:g}. A checked price of ${cap:g} or more is left off on the next rebuild.")
    floor_price=spec.get("min_price")
    if isinstance(floor_price,(int,float)) and not isinstance(floor_price,bool):
        bits.append(f"Price floor: ${floor_price:g} or more. A checked price under ${floor_price:g} stays on the lower-budget guide.")
    if isinstance(floor,(int,float)) and not isinstance(floor,bool):
        bits.append(f"Included only when the checked compare-at price is ${floor:g} or higher.")
    min_oz=spec.get("min_oz")
    if isinstance(min_oz,(int,float)) and not isinstance(min_oz,bool):
        bits.append(f"Size floor: {min_oz:g} oz or larger. A smaller bottle stays off this page.")
    min_pct=spec.get("min_pct")
    if isinstance(min_pct,(int,float)) and not isinstance(min_pct,bool):
        bits.append(f"Discount floor: {min_pct:g}% off or more. A smaller discount stays off this page.")
    if spec.get("travel_only"):
        bits.append("Travel sprays and minis only. A full-size bottle stays on the other gift guides.")
    if spec.get("sets_only"):
        bits.append("Boxed sets only. A single bottle is not listed here.")
    noted=[(d, NOTE_BY_ID[d["id"]]) for d in picks if d["id"] in NOTE_BY_ID]
    if noted:
        sample=noted[:3]
        bits.append("Retailer note lines include "+"; ".join(f"{fullname(d)} ({n})" for d,n in sample)+".")
    intro=" ".join(bits)
    notes={d["id"]: NOTE_BY_ID[d["id"]] for d in picks if d["id"] in NOTE_BY_ID}
    faqs=[]
    if picks:
        lo=lowest_deal(picks)
        faqs.append((f"What is the lowest price for {h1.lower()}?",
            f"The lowest price we checked is ${lo['price']:.2f} for {fullname(lo)} ({sz(lo['size'])}) at {lo['retailer']}. {len(picks)} bottles are on this page. Checked {upd_h}."))
        faqs.append(("Are these prices estimated?",
            f"No. Every price is copied from a deal we checked. Checked {upd_h}. We do not invent a price."))
        faqs.append(("Do you list testers, decants, or Amazon?",
            "No. These are sealed bottles at Perfumania, FragranceShop, FragranceNet, eCosmetics, or HottPerfume. Testers, decants, and Amazon are left out."))
    else:
        faqs.append((f"Do you have {h1.lower()} today?",
            "Not in the deals we checked. This page stays up so the address does not disappear, and it fills in when a matching bottle is on sale."))
        faqs.append(("Will you estimate a price?",
            "No. A bottle is listed only after we check its price."))
    for pair in spec.get("faq") or []:
        faqs.append((pair[0], pair[1]))
    extra=""
    if spec.get("links"):
        built_vs={v["slug"] for v in VS}
        built_best={r["slug"] for r in ROUNDUPS}
        built_gifts={g["slug"] for g in GIFT_GUIDES}
        chips=[]
        for l in spec["links"]:
            if not isinstance(l, dict) or not l.get("href") or not l.get("label"):
                continue
            href=l["href"]
            slug_s=href.strip("/").split("/")[-1]
            if href.startswith("/vs/") and slug_s not in built_vs:
                continue
            if href.startswith("/best/") and slug_s not in built_best:
                continue
            if href.startswith("/gifts/") and href.strip("/")!="gifts" and slug_s not in built_gifts:
                continue
            if href.startswith("/fragrance/") and slug_s not in {frag_slug(d) for d in deals}:
                continue
            if href.startswith("/brands/") and href.strip("/")!="brands" and slug_s not in {bslug(b) for b in brands}:
                print(f"gift link skipped, brand not in this price check: {href}")
                continue
            chips.append(f"<a href='{PREFIX}{href}'>{e(l['label'])}</a>")
        if chips:
            extra="<p class='chips'>"+"".join(chips)+"</p>"
    choose=spec.get("choose") or []
    if isinstance(choose, str): choose=[choose]
    choose_html=""
    if choose:
        choose_html="<section class='box'><h2 style='margin-top:0'>How to choose</h2>"+"".join(f"<p>{e(p)}</p>" for p in choose if isinstance(p, str) and p.strip())+"</section>"
    for sec in spec.get("sections") or []:
        if isinstance(sec, dict) and str(sec.get("h") or "").strip() and str(sec.get("p") or "").strip():
            choose_html += f"<section class='box'><h2 style='margin-top:0'>{e(str(sec['h']).strip())}</h2><p>{e(str(sec['p']).strip())}</p></section>"
    if spec["slug"]=="good-girl-perfume-gift-deals" and picks:
        choose_html += "<section class='box'><h2 style='margin-top:0'>Good Girl perfume sale</h2><p>These are the Good Girl perfumes in this price check.</p></section>"
        if any("blush" in (d.get("name") or "").lower() for d in picks):
            choose_html += "<section class='box'><h2 style='margin-top:0'>Good Girl Blush sale</h2><p>Good Girl Blush is one of the bottles in this price check.</p></section>"
    for phrase in spec.get("keywords") or []:
        if isinstance(phrase, str) and phrase.strip():
            KW.append(phrase.strip().lower())
    desc_override=luxury_ctr_meta(h1, picks) if spec["slug"] in LUXURY_GIFT_SLUGS and picks else None
    if spec.get("buy_meta") and picks:
        desc_override=buy_intent_meta(h1, picks)
    title_full=None
    if spec["slug"]=="perfume-gifts-for-mother-in-law" and picks:
        title_full=holiday_ctr_title(picks, [
            "Buy Mother-in-Law Perfume Black Friday 2026: From {price} ({off}% Off)",
            "Buy Mother-in-Law Perfume Black Friday 2026: From {price}",
        ])
        desc_override=holiday_ctr_meta("perfume for a mother-in-law", picks)
    if spec["slug"] in ("best-selling-mens-cologne-black-friday","good-girl-black-friday-deal") and picks:
        blurb="best-selling men's cologne" if spec["slug"]=="best-selling-mens-cologne-black-friday" else "the Good Girl deal"
        title_full=holiday_ctr_title(picks, [
            "Buy Best-Selling Men's Cologne 2026: From {price}" if spec["slug"]=="best-selling-mens-cologne-black-friday" else "Buy Good Girl Black Friday 2026: From {price}",
            "Buy Men's Cologne Black Friday 2026: From {price}" if spec["slug"]=="best-selling-mens-cologne-black-friday" else "Buy the Good Girl Deal: From {price}",
        ])
        desc_override=holiday_ctr_meta(blurb, picks)
    if spec["slug"]=="veterans-day-cologne-gifts" and picks:
        title_full=holiday_ctr_title(picks, [
            "Buy Holiday Cologne Black Friday 2026: From {price}",
            "Buy Christmas Cologne Black Friday 2026: From {price}",
        ])
        desc_override=holiday_ctr_meta("holiday cologne gifts, 3 oz and up", picks)
    _prefer=None
    _lead_id=spec.get("lead_id")
    _id_order=spec.get("ids") if isinstance(spec.get("ids"), list) else []
    _have={d.get("id") for d in picks}
    for _want in ([_lead_id] if _lead_id else [])+_id_order:
        if _want in _have:
            _prefer=next(d for d in picks if d.get("id")==_want)
            break
    render_seo_gift(spec["slug"], h1, intro, picks, faqs,
        check_back_note(spec["empty"]), spec["empty_desc"], spec["filled_label"], notes=notes, extra_html=extra, extra=choose_html, title_tag=spec.get("title_tag"), desc_override=desc_override, title_full=title_full, prefer=_prefer)
write_winner_gift_pages()
def write_gift_aliases():
    """Keep an old gift URL, but send search and readers to the guide that replaced it.

    The file stays so an existing pin or link does not 404. It is noindex, its
    canonical is the surviving guide, and nothing else on the site links here.
    """
    by_slug=dict(GIFT_SUBPAGES)
    for spec in GIFT_ALIASES:
        slug_s=spec["slug"]
        target=spec["canonical_slug"]
        if target not in by_slug:
            raise SystemExit(f"gift alias {slug_s}: /gifts/{target}/ was not built")
        label=by_slug[target]
        href=f"{PREFIX}/gifts/{target}/"
        canon_url=f"{BASE}{PREFIX}/gifts/{target}/"
        h1=str(spec.get("title") or label).strip()
        if not h1:
            raise SystemExit(f"gift alias {slug_s}: missing a title")
        rel=f"gifts/{slug_s}/index.html"
        ALIAS_RELS.add(rel)
        note="This page has moved. The checked list is"
        also_href=str(spec.get("also_href") or "").strip()
        also_label=str(spec.get("also_label") or "").strip()
        also=""
        if also_href or also_label:
            if not also_href.startswith("/") or not also_label:
                raise SystemExit(f"gift alias {slug_s}: also_href and also_label must both be set")
            also=f" The bottle price is on <a href='{PREFIX}{also_href}'>{e(also_label)}</a>."
        body=(f"<h1>{e(h1)}</h1>"
              f"<div class='box'><p>{e(note)} <a href='{href}'>{e(label)}</a>.{also}</p></div>"
              f"{gift_nav()}")
        desc=f"This page has moved. The checked list is {label}, with the prices we checked."
        page(rel, h1, desc, body, index=False, feed=False, canonical=canon_url,
             robots="noindex,follow", image=f"/media/pins/{target}.png")
        text=open(f"{OUT}/{rel}", encoding="utf-8").read()
        if f'<link rel="canonical" href="{canon_url}">' not in text:
            raise SystemExit(f"{rel}: canonical is not {canon_url}")
        if '<meta name="robots" content="noindex,follow">' not in text:
            raise SystemExit(f"{rel}: missing noindex,follow")
        if f"<a href='{href}'>{e(label)}</a>" not in text:
            raise SystemExit(f"{rel}: missing the link to /gifts/{target}/")
        if also_href and f"<a href='{PREFIX}{also_href}'>{e(also_label)}</a>" not in text:
            raise SystemExit(f"{rel}: missing the extra link to {also_href}")
        if slug_s in text.split("<main>",1)[-1]:
            raise SystemExit(f"{rel}: body still names its own slug")
        print(f"gift alias: /gifts/{slug_s}/ -> /gifts/{target}/ (noindex,follow)")
write_gift_aliases()
def gift_guide_section(heading, pairs, extra=()):
    """Labeled chip block. Anchor text is the guide's page title (its h1)."""
    links="".join(f"<a href='{PREFIX}/gifts/{slug}/'>{e(title)}</a>" for slug, title in pairs)
    links+="".join(f"<a href='{href}'>{e(label)}</a>" for href, label in extra)
    return f"<section class='box'><h2 style='margin-top:0'>{e(heading)}</h2><div class='chips'>{links}</div></section>"
def _page_h1(rel):
    text=open(f"{OUT}/{rel}", encoding="utf-8").read()
    m=re.search(r"<h1>(.*?)</h1>", text, re.S)
    if not m: raise SystemExit(f"{rel}: no h1")
    return html.unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip()
def _splice_mark(rel, mark, html_block):
    fp=f"{OUT}/{rel}"
    text=open(fp, encoding="utf-8").read()
    n=text.count(mark)
    if n!=1: raise SystemExit(f"{rel}: expected one {mark}, found {n}")
    open(fp,"w", encoding="utf-8").write(text.replace(mark, html_block, 1))
def _section_anchors(rel, heading):
    text=open(f"{OUT}/{rel}", encoding="utf-8").read()
    m=re.search(rf"<section class='box'><h2 style='margin-top:0'>{re.escape(e(heading))}</h2><div class='chips'>(.*?)</div></section>", text, re.S)
    if not m: raise SystemExit(f"{rel}: missing {heading} section")
    return [(html.unescape(href), html.unescape(label)) for href, label in re.findall(r"<a href='([^']*)'>(.*?)</a>", m.group(1), re.S)]
def _price_under(d, cap):
    p=d.get("price")
    return isinstance(p,(int,float)) and not isinstance(p,bool) and p<cap
def general_gift_guides(ds, by_slug, picks_by):
    """3 or 4 broad for-him / for-her / under-$50 guides.

    Used only when none of this brand's deals is on a gift page. Titles are the
    pages this build registered. A guide with no bottles is skipped.
    """
    genders={d.get("gender") for d in ds}
    has_men="men" in genders
    has_women="women" in genders
    unisex_only=not has_men and not has_women
    order=[]
    def add(slug):
        if gift_noindex(slug): return False
        if slug in order or slug not in by_slug: return False
        if not picks_by.get(slug): return False
        order.append(slug)
        return True
    if has_men or unisex_only: add("for-him")
    if has_women or unisex_only: add("for-her")
    add("under-50")
    if has_men and has_women:
        men_n=sum(1 for d in ds if d.get("gender")=="men" and _price_under(d, 50))
        women_n=sum(1 for d in ds if d.get("gender")=="women" and _price_under(d, 50))
        add("perfume-gifts-for-her-under-50" if women_n>men_n else "cologne-gifts-for-him-under-50")
    elif has_men:
        add("cologne-gifts-for-him-under-50")
        if any(d.get("gender")=="men" and _price_under(d, 40) for d in ds):
            add("best-mens-cologne-under-40")
    elif has_women:
        add("perfume-gifts-for-her-under-50")
        if any(d.get("gender")=="women" and _price_under(d, 40) for d in ds):
            add("perfume-gifts-for-her-under-40")
    fillers=("for-him","for-her","under-50","holiday-gift-sets","gift-sets","stocking-stuffer-minis",
             "luxury-fragrance-gifts","cologne-gifts-for-him-under-50",
             "perfume-gifts-for-her-under-50","best-mens-cologne-under-40","perfume-gifts-for-her-under-40")
    for slug in fillers:
        if len(order)>=3: break
        add(slug)
    if len(order)>4: order=order[:4]
    if not (3<=len(order)<=4):
        raise SystemExit("general gift guides: expected 3 or 4 available guides, got "+", ".join(order) or "(none)")
    return [(slug, by_slug[slug]) for slug in order]
def _deal_key(d):
    """Identity of a checked deal. Gift-catalog rows can reuse a retailer handle as id for a different size."""
    price=d.get("price")
    if isinstance(price, bool) or not isinstance(price, (int, float)): price=None
    return (d.get("id"), sz(d.get("size") or ""), price)
def _guides_featuring(brand_deals):
    """Gift pages whose rendered list includes at least one of this brand's deals."""
    keys={_deal_key(d) for d in brand_deals}
    found=[]
    for slug, title, picks in GIFT_PAGE_PICKS:
        if gift_noindex(slug): continue
        if any(_deal_key(p) in keys for p in picks):
            found.append((slug, title))
    return found
def apply_brand_gift_guides():
    """Splice 'Gift guides featuring <Brand>' onto each brand page from the gift-page picks."""
    registered=[slug for slug,_ in GIFT_SUBPAGES]
    recorded=[slug for slug,_,_ in GIFT_PAGE_PICKS]
    if recorded!=registered:
        raise SystemExit("brand gift guides: recorded pages drifted from registered gift guides")
    by_slug=dict(GIFT_SUBPAGES)
    for slug, title, _picks in GIFT_PAGE_PICKS:
        if by_slug[slug]!=title:
            raise SystemExit(f"brand gift guides: {slug} title {title!r} != registered {by_slug[slug]!r}")
        if _page_h1(f"gifts/{slug}/index.html")!=title:
            raise SystemExit(f"brand gift guides: {slug} title is not the page h1")
    picks_by={slug: picks for slug, _title, picks in GIFT_PAGE_PICKS}
    for b in brands:
        ds=[d for d in deals if canon(d["brand"])==b]
        featured=_guides_featuring(ds)
        mode="featured"
        if not featured:
            pairs=general_gift_guides(ds, by_slug, picks_by)
            mode="fallback"
        elif len(featured)<2:
            pairs=list(featured)
            for slug, title in general_gift_guides(ds, by_slug, picks_by):
                if slug not in {s for s,_ in pairs}:
                    pairs.append((slug, title))
                    break
            mode="topup"
        else:
            pairs=featured
        if len(pairs)<2:
            raise SystemExit(f"{b}: brand page has {len(pairs)} gift-guide links")
        if mode=="fallback" and not (3<=len(pairs)<=4):
            raise SystemExit(f"{b}: fallback linked {len(pairs)} guides, expected 3 or 4")
        featured_slugs={s for s,_ in featured}
        linked_slugs={s for s,_ in pairs}
        if mode!="fallback" and not featured_slugs<=linked_slugs:
            raise SystemExit(f"{b}: dropped a gift guide that includes this brand's deals")
        if mode=="featured" and linked_slugs!=featured_slugs:
            raise SystemExit(f"{b}: linked a gift guide that does not include this brand's deals")
        heading=f"Gift guides featuring {b}"
        rel=f"brands/{bslug(b)}/index.html"
        _splice_mark(rel, BRAND_GIFT_MARK, gift_guide_section(heading, pairs))
        got=_section_anchors(rel, heading)
        expect=[(f"{PREFIX}/gifts/{slug}/", title) for slug, title in pairs]
        if got!=expect:
            raise SystemExit(f"{b}: gift guide section links drifted")
        for href, label in got:
            slug=href[len(f"{PREFIX}/gifts/"):].strip("/")
            if slug not in by_slug:
                raise SystemExit(f"{b}: {href} is not a gift guide page")
            if not os.path.isfile(f"{OUT}/gifts/{slug}/index.html"):
                raise SystemExit(f"{b}: {href} was not built")
            if label!=by_slug[slug]:
                raise SystemExit(f"{b}: anchor {label!r} is not the gift guide title")
        print(f"brand gift guides: {b} -> {len(pairs)} ({mode}): {', '.join(s for s,_ in pairs)}")
    hub_rel="brands/index.html"
    hub=open(f"{OUT}/{hub_rel}", encoding="utf-8").read()
    if BRAND_GIFT_MARK in hub or "Gift guides featuring" in hub:
        raise SystemExit("brands hub should not list per-brand gift guides")
    brand_rels=[]
    for dirpath, _, files in os.walk(f"{OUT}/brands"):
        for fn in files:
            if fn.endswith(".html"):
                brand_rels.append(os.path.relpath(os.path.join(dirpath, fn), OUT).replace(os.sep, "/"))
    pages=[r for r in brand_rels if r!="brands/index.html"]
    if len(pages)!=len(brands):
        raise SystemExit(f"brand gift guides: {len(pages)} brand pages for {len(brands)} brands")
    for rel in pages:
        text=open(f"{OUT}/{rel}", encoding="utf-8").read()
        if BRAND_GIFT_MARK in text:
            raise SystemExit(f"{rel}: still contains {BRAND_GIFT_MARK}")
        if text.count("Gift guides featuring ")!=1:
            raise SystemExit(f"{rel}: expected one Gift guides featuring section")
_OCCASION_GIFT_SLUGS={
    "fragrance-gifts-for-teens","secret-santa-fragrances-under-30",
    "stocking-stuffer-fragrances",
    "fragrance-gifts-for-coworkers-under-40","fragrance-gifts-for-college-students",
}
_GIFT_HUB_SLUGS={"for-him","for-her"}
def dupe_price(d):
    p=d.get("price")
    if isinstance(p, bool) or not isinstance(p, (int, float)): return None
    return p
def _gift_rule_rows():
    """Guides a dupe page may link. Roundup-gated and compare-at guides stay out of the first pass."""
    rows=[]; seen=set()
    static=[
        ("for-him","men",None,None,False,False,False),
        ("for-her","women",None,None,False,False,False),
        ("under-50",None,50,None,False,False,False),
        ("perfume-gifts-for-her-under-50","women",50,None,False,False,False),
        ("best-mens-cologne-under-40","men",40,None,False,False,False),
    ]
    def add(slug, gender, max_price, min_price, inclusive, roundup, occasion, prefer=0):
        if slug in seen: return
        seen.add(slug)
        rows.append({"slug":slug,"gender":gender,"max_price":max_price,"min_price":min_price,
                     "inclusive":bool(inclusive),"roundup":bool(roundup),
                     "occasion":bool(occasion) or slug in _OCCASION_GIFT_SLUGS,"prefer":prefer})
    for row in static: add(*row)
    for spec in GIFT_GUIDES:
        # Curated id lists are not a gender or price bucket, so this dupe picker
        # leaves them out. Brand, fragrance, and vs pages still link a guide when
        # its rendered picks include the bottle.
        if spec.get("min_was") or spec.get("ids") or spec.get("sets_only") or spec.get("min_oz"): continue
        add(spec["slug"], spec.get("gender"), spec.get("max_price"), spec.get("min_price"),
            spec.get("max_price_inclusive"), spec.get("roundups"), spec.get("include_travel"),
            1 if spec.get("include_travel") else 0)
    return rows
def _price_fits(price, rule, allow_missing):
    max_price, min_price=rule.get("max_price"), rule.get("min_price")
    if max_price is None and min_price is None: return True
    if price is None: return allow_missing
    if max_price is not None:
        if rule.get("inclusive"):
            if price>max_price: return False
        elif price>=max_price: return False
    if min_price is not None and price<min_price: return False
    return True
def _audience_fits(aud, rule):
    gender=rule.get("gender")
    if not gender: return True
    if aud==gender: return True
    if aud=="unisex" and rule["slug"] in _GIFT_HUB_SLUGS: return True
    return False
def gift_links_for_dupe(d, by_slug):
    """2–4 gift guides. Gender from the dupe record; a price cap only when today's price is under it."""
    aud, price=dupe_audience(d), dupe_price(d)
    filled={slug for slug, _title, picks in GIFT_PAGE_PICKS if picks}
    rules=[r for r in _gift_rule_rows() if r["slug"] in by_slug and r["slug"] in filled and not gift_noindex(r["slug"]) and _audience_fits(aud, r)]
    def ok(r, allow_missing=False):
        return _price_fits(price, r, allow_missing)
    hubs=[r for r in rules if r["slug"] in _GIFT_HUB_SLUGS and ok(r)]
    gender_caps=sorted([r for r in rules if r["gender"] and r["max_price"] is not None and not r["roundup"] and ok(r)],
                       key=lambda r:(r["max_price"], r["slug"]))
    ungendered=sorted([r for r in rules if not r["gender"] and r["max_price"] is not None and not r["roundup"] and not r["occasion"] and ok(r)],
                      key=lambda r:(r["max_price"], r["slug"]))
    occasion=sorted([r for r in rules if r["occasion"] and not r["roundup"] and r["max_price"] is not None and ok(r)],
                    key=lambda r:(r["max_price"], r["prefer"], r["slug"]))
    floors=sorted([r for r in rules if r["gender"] and r["min_price"] is not None and not r["roundup"] and ok(r)],
                  key=lambda r:(-(r["min_price"] or 0), r["slug"]))
    chosen=[]
    def take(group):
        for r in group:
            if len(chosen)>=4: return
            if r["slug"] in chosen: continue
            chosen.append(r["slug"])
    take(hubs)
    take(gender_caps)
    tight=min((r["max_price"] for r in gender_caps), default=None)
    # A $25 or $30 guide is the matching under-$X page. The under-$40 teen list is only a filler
    # when the page would otherwise have a single link (no gender on the dupe record).
    if occasion and (tight is None or occasion[0]["max_price"]<tight):
        if occasion[0]["max_price"]<=30 or len(chosen)<2:
            take(occasion[:1])
    take(ungendered[:1])
    take(floors)
    if len(chosen)<2:
        fillers=sorted([r for r in rules if r["roundup"] and not r["occasion"] and ok(r, price is None)],
                       key=lambda r:(r["max_price"] if r["max_price"] is not None else 10**9, r["slug"]))
        take(fillers)
    if not 2<=len(chosen)<=4:
        raise SystemExit(f"dupe gift guides for {d.get('dupe')}: expected 2–4, got {chosen} (audience={aud}, price={price})")
    return [(slug, by_slug[slug]) for slug in chosen]
def apply_dupe_gift_guides():
    """Splice gift-guide chips onto each dupe page from guides this build registered."""
    by_slug=dict(GIFT_SUBPAGES)
    if len(DUPE_PAGES)!=len(D["dupes"]):
        raise SystemExit(f"dupe pages recorded {len(DUPE_PAGES)} for {len(D['dupes'])} dupes")
    for rel, d in DUPE_PAGES:
        pairs=gift_links_for_dupe(d, by_slug)
        _splice_mark(rel, DUPE_GIFT_MARK, gift_guide_section("Gift guides", pairs))
        got=_section_anchors(rel, "Gift guides")
        expect=[(f"{PREFIX}/gifts/{slug}/", title) for slug, title in pairs]
        if got!=expect:
            raise SystemExit(f"{rel}: gift guide section drifted")
        print(f"dupe gift guides: {d['dupe']} ({dupe_audience(d) or 'unspecified'}, {('$' + format(dupe_price(d), '.2f')) if dupe_price(d) is not None else 'no price'}) -> {', '.join(s for s,_ in pairs)}")
FRAGRANCE_GIFT_HEADING="Featured in these gift guides"
FRAGRANCE_GIFT_LINKS=[]
# Audience and price filters for the gift pages that are not config specs.
# These are the same filters the page builders use. Not a list of products.
_STRUCTURAL_GIFT_RULES=(
    {"slug":"for-him","gender":"men"},
    {"slug":"for-her","gender":"women"},
    {"slug":"under-50","max_price":50},
    {"slug":"perfume-gifts-for-her-under-50","gender":"women","max_price":50},
    {"slug":"best-mens-cologne-under-40","gender":"men","max_price":40},
)
def fragrance_gift_section(heading, pairs, extra=()):
    """Chip block. hrefs are double-quoted so they match the rest of the page chrome."""
    def anchor(href, label):
        return f'<a href="{e(href)}">{e(label)}</a>'
    links="".join(anchor(f"{PREFIX}/gifts/{slug}/", title) for slug, title in pairs)
    links+="".join(anchor(href, label) for href, label in extra)
    return f"<section class='box'><h2 style='margin-top:0'>{e(heading)}</h2><div class='chips'>{links}</div></section>"
def _chip_anchors(blob):
    out=[]
    for m in re.finditer(r"<a href=(?:\"([^\"]*)\"|'([^']*)')>(.*?)</a>", blob, re.S):
        href=m.group(1) if m.group(1) is not None else m.group(2)
        label=re.sub(r"<[^>]+>", "", m.group(3))
        out.append((html.unescape(href), html.unescape(label)))
    return out
def _section_chip_anchors(rel, heading):
    text=open(f"{OUT}/{rel}", encoding="utf-8").read()
    m=re.search(rf"<section class='box'><h2 style='margin-top:0'>{re.escape(e(heading))}</h2><div class='chips'>(.*?)</div></section>", text, re.S)
    if not m: raise SystemExit(f"{rel}: missing {heading} section")
    return _chip_anchors(m.group(1))
def _pick_features_deal(pick, deal):
    """True when this rendered row is the fragrance page's bottle."""
    if _deal_key(pick)==_deal_key(deal): return True
    if slug((pick.get("brand") or "")+" "+(pick.get("name") or ""))!=slug(deal["brand"]+" "+deal["name"]):
        return False
    po, do=oz(pick.get("size")), oz(deal.get("size"))
    return bool(po and do and abs(po-do)<=0.05)
def guides_featuring_deal(deal):
    """Gift pages whose rendered list includes this bottle, in the order the pages were built."""
    found=[]
    for gslug, _title, picks in GIFT_PAGE_PICKS:
        if gift_noindex(gslug): continue
        if picks and any(_pick_features_deal(p, deal) for p in picks):
            found.append(gslug)
    return found
def _guide_rule_fits(rule, d):
    """Gender and checked price only. Roundup, compare-at, and travel-mix guides are not a fallback."""
    if rule.get("roundups") or rule.get("include_travel") or rule.get("min_was") or rule.get("ids"): return False
    g=rule.get("gender")
    if g and d.get("gender")!=g: return False
    price=d.get("price")
    if isinstance(price, bool) or not isinstance(price, (int, float)): return False
    cap=rule.get("max_price")
    if isinstance(cap,(int,float)) and not isinstance(cap,bool):
        if rule.get("max_price_inclusive"):
            if price>cap: return False
        elif price>=cap: return False
    floor=rule.get("min_price")
    if isinstance(floor,(int,float)) and not isinstance(floor,bool) and price<floor: return False
    min_oz=rule.get("min_oz")
    if isinstance(min_oz,(int,float)) and not isinstance(min_oz,bool):
        size_oz=oz(d.get("size") or "")
        if size_oz is None or size_oz<min_oz: return False
    return True
def _gender_price_guides(d, by_slug, picks_by):
    rules=[spec for spec in GIFT_GUIDES if spec.get("slug") in by_slug]
    rules+=[r for r in _STRUCTURAL_GIFT_RULES if r["slug"] in by_slug]
    def sort_key(rule):
        cap=rule.get("max_price")
        floor=rule.get("min_price") or 0
        gendered=0 if rule.get("gender") else 1
        cap_v=cap if isinstance(cap,(int,float)) and not isinstance(cap,bool) else 10**6
        floor_v=floor if isinstance(floor,(int,float)) and not isinstance(floor,bool) else 0
        return (gendered, cap_v, -floor_v, rule["slug"])
    seen=set(); ranked=[]
    for rule in sorted(rules, key=sort_key):
        gslug=rule["slug"]
        if gift_noindex(gslug) or gslug in seen or not picks_by.get(gslug): continue
        if not _guide_rule_fits(rule, d): continue
        seen.add(gslug)
        ranked.append((gslug, by_slug[gslug]))
    return ranked
def fragrance_fallback_pairs(d, by_slug, picks_by):
    """2 or 3 filled guides that match this bottle's gender and checked price.

    Used only when no rendered gift list contains the bottle. A short list is
    padded from the same broad guides brand pages use.
    """
    pairs=_gender_price_guides(d, by_slug, picks_by)
    if len(pairs)>3: pairs=pairs[:3]
    if len(pairs)>=2: return pairs
    for gslug, title in general_gift_guides([d], by_slug, picks_by):
        if gslug not in {s for s,_ in pairs} and picks_by.get(gslug):
            pairs.append((gslug, title))
        if len(pairs)>=3: break
    return pairs[:3]
def apply_fragrance_gift_guides():
    """Splice 'Featured in these gift guides' onto each fragrance page from the rendered gift lists."""
    global FRAGRANCE_GIFT_LINKS
    if not FRAGRANCE_PAGES:
        raise SystemExit("fragrance gift guides: no fragrance pages")
    if len(FRAGRANCE_PAGES)!=len({rel for rel,_ in FRAGRANCE_PAGES}):
        raise SystemExit("fragrance gift guides: two deals wrote the same page")
    by_slug=dict(GIFT_SUBPAGES)
    for gslug, title, _picks in GIFT_PAGE_PICKS:
        if by_slug.get(gslug)!=title:
            raise SystemExit(f"fragrance gift guides: {gslug} title {title!r} != registered {by_slug.get(gslug)!r}")
    picks_by={gslug: picks for gslug, _title, picks in GIFT_PAGE_PICKS}
    FRAGRANCE_GIFT_LINKS=[]
    counts=[]
    for rel, d in FRAGRANCE_PAGES:
        featured=[(gslug, by_slug[gslug]) for gslug in guides_featuring_deal(d)]
        if featured:
            pairs=featured
            mode="featured"
        else:
            pairs=fragrance_fallback_pairs(d, by_slug, picks_by)
            mode="fallback"
        if not pairs:
            raise SystemExit(f"{rel}: no gift guide for {d.get('id')} ({d.get('gender')}, {d.get('price')})")
        if mode=="fallback" and not (2<=len(pairs)<=3):
            raise SystemExit(f"{rel}: fallback linked {len(pairs)} guides, expected 2 or 3")
        if mode=="featured":
            want=guides_featuring_deal(d)
            if [s for s,_ in pairs]!=want:
                raise SystemExit(f"{rel}: featured guides drifted")
            for gslug, _title in pairs:
                if not any(_pick_features_deal(p, d) for p in picks_by.get(gslug) or []):
                    raise SystemExit(f"{rel}: {gslug} does not include this fragrance")
        b=canon(d["brand"])
        brand_href=f"{PREFIX}/brands/{bslug(b)}/"
        pre=open(f"{OUT}/{rel}", encoding="utf-8").read()
        extra=()
        if b in brands and brand_href not in pre:
            extra=((brand_href, f"More from {b}"),)
        _splice_mark(rel, FRAGRANCE_GIFT_MARK, fragrance_gift_section(FRAGRANCE_GIFT_HEADING, pairs, extra))
        got=_section_chip_anchors(rel, FRAGRANCE_GIFT_HEADING)
        expect=[(f"{PREFIX}/gifts/{gslug}/", title) for gslug, title in pairs]+[(href, label) for href, label in extra]
        if got!=expect:
            raise SystemExit(f"{rel}: gift guide section drifted")
        for href, label in got:
            path=_href_path(href)
            if path==brand_href:
                if label!=f"More from {b}":
                    raise SystemExit(f"{rel}: brand link label {label!r}")
                continue
            if path==f"{PREFIX}/gifts/":
                raise SystemExit(f"{rel}: gift section links the hub instead of a guide")
            gslug=path[len(f"{PREFIX}/gifts/"):].strip("/")
            if gslug not in by_slug or label!=by_slug[gslug]:
                raise SystemExit(f"{rel}: anchor {label!r} is not a built guide title")
            if not os.path.isfile(f"{OUT}/gifts/{gslug}/index.html"):
                raise SystemExit(f"{rel}: {path} was not built")
            if not picks_by.get(gslug):
                raise SystemExit(f"{rel}: {gslug} has no deals")
            if f'href="{path}"' not in open(f"{OUT}/{rel}", encoding="utf-8").read():
                raise SystemExit(f"{rel}: {path} is not a double-quoted href")
        text=open(f"{OUT}/{rel}", encoding="utf-8").read()
        if text.count(FRAGRANCE_GIFT_HEADING)!=1:
            raise SystemExit(f"{rel}: expected one {FRAGRANCE_GIFT_HEADING} section")
        if "<b>Holiday gift guides:</b>" in text:
            raise SystemExit(f"{rel}: old holiday gift line is still on the page")
        counts.append(len(pairs))
        FRAGRANCE_GIFT_LINKS.append((rel, list(pairs), mode))
        print(f"fragrance gift guides: {fullname(d)} -> {len(pairs)} ({mode}): {', '.join(s for s,_ in pairs)}")
    print(f"fragrance gift guides: {len(counts)} pages, min {min(counts)} max {max(counts)} specific guide links")
def audit_fragrance_gift_links():
    """Every sitemap /fragrance/ URL links to at least one specific /gifts/<guide>/ page."""
    paths=_sitemap_paths()
    frag=sorted(p for p in paths if p.startswith(f"{PREFIX}/fragrance/"))
    if not FRAGRANCE_GIFT_LINKS:
        raise SystemExit("fragrance gift guides: nothing was linked")
    want=[]
    for rel, _pairs, _mode in FRAGRANCE_GIFT_LINKS:
        folder=rel[:-len("index.html")] if rel.endswith("index.html") else rel
        if not folder.endswith("/"): folder+="/"
        want.append(f"{PREFIX}/{folder}" if not folder.startswith("/") else f"{PREFIX}{folder}")
    if sorted(want)!=frag:
        raise SystemExit(f"fragrance gift guides: sitemap fragrance urls drifted ({len(frag)} sitemap, {len(want)} linked)")
    counts=[]
    for rel, pairs, mode in FRAGRANCE_GIFT_LINKS:
        text=open(f"{OUT}/{rel}", encoding="utf-8").read()
        if FRAGRANCE_GIFT_MARK in text:
            raise SystemExit(f"{rel}: gift guide marker was not replaced")
        anchors=_section_chip_anchors(rel, FRAGRANCE_GIFT_HEADING)
        specific=[(href, label) for href, label in anchors if _href_path(href).startswith(f"{PREFIX}/gifts/") and _href_path(href)!=f"{PREFIX}/gifts/"]
        if [ (f"{PREFIX}/gifts/{gslug}/", title) for gslug, title in pairs ]!=specific:
            raise SystemExit(f"{rel}: sitemap audit gift links drifted")
        if len(specific)<1:
            raise SystemExit(f"{rel}: no specific gift guide link")
        if mode=="fallback" and not (2<=len(specific)<=3):
            raise SystemExit(f"{rel}: fallback should be 2 or 3 guides")
        for href, label in specific:
            path=_href_path(href)
            if path not in paths:
                raise SystemExit(f"{rel}: {href} is not in the sitemap")
            local=path[len(PREFIX):] if PREFIX and path.startswith(PREFIX) else path
            if not os.path.isfile(f"{OUT}{local}index.html"):
                raise SystemExit(f"{rel}: {href} has no built page")
        counts.append(len(specific))
    print(f"fragrance gift guides: {len(frag)} sitemap pages, min {min(counts)} max {max(counts)} specific guide links")
def audit_no_empty_sections():
    """A headed section with nothing under it is worse than no section.

    Populate-or-hide is enforced at build time: the two named sections the
    Dec 18 intent audit found empty ('Featured in these gift guides' and
    'Gift sets in stock'), plus any heading directly followed by an empty
    card grid, fail the build instead of shipping."""
    pats=(
        ("Gift sets in stock", re.compile(r"Gift sets in stock</h2><div class='grid'>\s*</div>")),
        (FRAGRANCE_GIFT_HEADING, re.compile(r"Featured in these gift guides</h2><div class='chips'>\s*</div>")),
        ("empty grid", re.compile(r"</h2><div class='grid'>\s*</div>")),
    )
    bad=[]
    for dirpath, _, files in os.walk(OUT):
        for fn in files:
            if not fn.endswith(".html"): continue
            rel=os.path.relpath(os.path.join(dirpath, fn), OUT)
            text=open(os.path.join(dirpath, fn), encoding="utf-8").read()
            for label, pat in pats:
                if pat.search(text):
                    bad.append(f"{rel}: empty {label} section")
    if bad:
        raise SystemExit("empty sections: "+", ".join(bad))
    print("empty sections: none")
VS_GIFT_HEADING="Gift guides featuring these fragrances"
VS_GIFT_LINKS=[]
def guides_featuring_either(ds):
    """Gift pages whose rendered list includes any of these bottles, in the order the pages were built."""
    hits=set()
    for d in ds:
        hits.update(guides_featuring_deal(d))
    return [gslug for gslug, _title, picks in GIFT_PAGE_PICKS if gslug in hits]
def guides_featuring_brands(names):
    """Gift pages that include a checked deal from these brands. Same inclusion rule as brand pages."""
    wanted={canon(b) for b in names if b}
    rows=[d for d in deals if canon(d.get("brand") or "") in wanted]
    seen=set(); out=[]
    for gslug, _title in _guides_featuring(rows):
        if gslug in seen: continue
        seen.add(gslug)
        out.append(gslug)
    return out
def apply_vs_gift_guides():
    """Splice 'Gift guides featuring these fragrances' onto each /vs/ page.

    A guide is linked when its rendered list includes either compared bottle.
    When neither bottle is on a guide, link guides that include another checked
    deal from the same brand. When neither brand is on a guide, link the /gifts/ hub.
    """
    global VS_GIFT_LINKS
    if not VS_PAGES:
        print("vs gift guides: no indexed comparison pages today")
        VS_GIFT_LINKS=[]
        return
    if len(VS_PAGES)!=len(VS):
        raise SystemExit(f"vs gift guides: {len(VS_PAGES)} pages for {len(VS)} comparisons")
    if len(VS_PAGES)!=len({rel for rel,_ in VS_PAGES}):
        raise SystemExit("vs gift guides: two comparisons wrote the same page")
    by_slug=dict(GIFT_SUBPAGES)
    for gslug, title, _picks in GIFT_PAGE_PICKS:
        if by_slug.get(gslug)!=title:
            raise SystemExit(f"vs gift guides: {gslug} title {title!r} != registered {by_slug.get(gslug)!r}")
    picks_by={gslug: picks for gslug, _title, picks in GIFT_PAGE_PICKS}
    hub_href=f"{PREFIX}/gifts/"
    hub_title=_page_h1("gifts/index.html")
    VS_GIFT_LINKS=[]
    counts=[]
    for rel, v in VS_PAGES:
        A,B=v["A"],v["B"]
        featured=guides_featuring_either([A,B])
        extra=()
        if featured:
            pairs=[(gslug, by_slug[gslug]) for gslug in featured]
            mode="featured"
        else:
            branded=guides_featuring_brands([A.get("brand"), B.get("brand")])
            if branded:
                pairs=[(gslug, by_slug[gslug]) for gslug in branded]
                mode="brand"
            else:
                pairs=[]
                mode="hub"
                extra=((hub_href, hub_title),)
        if mode!="hub" and not pairs:
            raise SystemExit(f"{rel}: no gift guide for {v.get('slug')}")
        if mode=="featured" and guides_featuring_either([A,B])!=[s for s,_ in pairs]:
            raise SystemExit(f"{rel}: featured guides drifted")
        if mode=="brand" and guides_featuring_either([A,B]):
            raise SystemExit(f"{rel}: brand fallback used although a compared fragrance is listed")
        if mode=="featured":
            for gslug, _title in pairs:
                if not any(_pick_features_deal(p, d) for d in (A,B) for p in (picks_by.get(gslug) or [])):
                    raise SystemExit(f"{rel}: {gslug} does not include either fragrance")
        if mode=="brand":
            wanted={canon(A.get("brand")), canon(B.get("brand"))}
            keys={_deal_key(d) for d in deals if canon(d.get("brand") or "") in wanted}
            for gslug, _title in pairs:
                if not any(_deal_key(p) in keys for p in (picks_by.get(gslug) or [])):
                    raise SystemExit(f"{rel}: {gslug} does not include either brand")
        _splice_mark(rel, VS_GIFT_MARK, gift_guide_section(VS_GIFT_HEADING, pairs, extra))
        got=_section_anchors(rel, VS_GIFT_HEADING)
        expect=[(f"{PREFIX}/gifts/{gslug}/", title) for gslug, title in pairs]+[(href, label) for href, label in extra]
        if got!=expect:
            raise SystemExit(f"{rel}: gift guide section drifted")
        text=open(f"{OUT}/{rel}", encoding="utf-8").read()
        if VS_GIFT_MARK in text:
            raise SystemExit(f"{rel}: gift guide marker was not replaced")
        if text.count(VS_GIFT_HEADING)!=1:
            raise SystemExit(f"{rel}: expected one {VS_GIFT_HEADING} section")
        if not got:
            raise SystemExit(f"{rel}: gift guide section is empty")
        for href, label in got:
            path=_href_path(href)
            if path==hub_href:
                if mode!="hub" or label!=hub_title:
                    raise SystemExit(f"{rel}: unexpected /gifts/ hub link")
                continue
            gslug=path[len(f"{PREFIX}/gifts/"):].strip("/")
            if "/" in gslug or gslug not in by_slug or label!=by_slug[gslug]:
                raise SystemExit(f"{rel}: anchor {label!r} is not a built guide title")
            if not os.path.isfile(f"{OUT}/gifts/{gslug}/index.html"):
                raise SystemExit(f"{rel}: {path} was not built")
            if not picks_by.get(gslug):
                raise SystemExit(f"{rel}: {gslug} has no deals")
        specific=len(pairs)
        if mode=="hub" and specific:
            raise SystemExit(f"{rel}: hub fallback still linked a guide")
        if mode!="hub" and specific<1:
            raise SystemExit(f"{rel}: no specific gift guide link")
        counts.append(specific)
        VS_GIFT_LINKS.append((rel, list(pairs), mode, list(extra)))
        shown=", ".join(s for s,_ in pairs) if pairs else hub_href
        print(f"vs gift guides: {v['slug']} -> {specific} ({mode}): {shown}")
    print(f"vs gift guides: {len(counts)} pages, min {min(counts)} max {max(counts)} specific guide links")
def _sitemap_paths():
    text=open(f"{OUT}/sitemap.xml", encoding="utf-8").read()
    out=set()
    for loc in re.findall(r"<loc>([^<]+)</loc>", text):
        path=urllib.parse.urlparse(html.unescape(loc)).path or "/"
        if not path.endswith("/"): path+="/"
        out.add(path)
    return out
def _href_path(href):
    path=html.unescape(href).split("?")[0].split("#")[0]
    if not path.startswith("/"):
        raise SystemExit(f"dupe link is not root-relative: {href}")
    if not path.endswith("/"): path+="/"
    return path
def audit_dupe_related():
    """Related-dupe and gift-guide chips on every /dupe/ page resolve to sitemap URLs."""
    paths=_sitemap_paths()
    by_slug=dict(GIFT_SUBPAGES)
    if not DUPE_PAGES:
        raise SystemExit("dupe related audit: no dupe pages")
    for rel, d in DUPE_PAGES:
        text=open(f"{OUT}/{rel}", encoding="utf-8").read()
        if DUPE_GIFT_MARK in text:
            raise SystemExit(f"{rel}: gift guide marker was not replaced")
        if "<h2>More dupes</h2>" in text:
            raise SystemExit(f"{rel}: old More dupes block is still on the page")
        related=_section_anchors(rel, "Related dupes")
        gifts=_section_anchors(rel, "Gift guides")
        if text.count(">Related dupes</h2>")!=1 or text.count(">Gift guides</h2>")!=1:
            raise SystemExit(f"{rel}: expected one Related dupes and one Gift guides section")
        indexed_page=dupe_indexable(d)
        for href, _label in related+gifts:
            path=_href_path(href)
            if indexed_page and path not in paths:
                raise SystemExit(f"{rel}: {href} is not in the sitemap")
            if not indexed_page:
                local=path[len(PREFIX):] if PREFIX and path.startswith(PREFIX) else path
                if not os.path.isfile(f"{OUT}{local.rstrip('/')}/index.html") and not os.path.isfile(f"{OUT}{local}index.html"):
                    raise SystemExit(f"{rel}: {href} has no built page")
            local=path[len(PREFIX):] if PREFIX and path.startswith(PREFIX) else path
            if not os.path.isfile(f"{OUT}{local.rstrip('/')}/index.html") and local.rstrip("/") not in ("",):
                # /dupes/ is dupes/index.html; a trailing-slash path maps to that directory.
                if not os.path.isfile(f"{OUT}{local}index.html"):
                    raise SystemExit(f"{rel}: {href} has no built page")
        hb=hub_of(d)
        dupe_links=[href for href, _label in related if _href_path(href).startswith(f"{PREFIX}/dupe/")]
        if hb:
            if not related or _href_path(related[0][0])!=f"{PREFIX}/dupes/{hb['slug']}/":
                raise SystemExit(f"{rel}: related dupes should lead with /dupes/{hb['slug']}/")
        elif any(_href_path(href).startswith(f"{PREFIX}/dupes/") and _href_path(href)!=f"{PREFIX}/dupes/" for href, _label in related):
            raise SystemExit(f"{rel}: linked a dupe hub this original does not belong to")
        if not 1<=len(dupe_links)<=6:
            raise SystemExit(f"{rel}: expected 1–6 sibling dupe links, got {len(dupe_links)}")
        if _href_path(related[-1][0])!=f"{PREFIX}/dupes/":
            raise SystemExit(f"{rel}: related dupes should keep the /dupes/ index link")
        self_path=_href_path(dupe_href(d))
        if self_path in {_href_path(href) for href, _label in related}:
            raise SystemExit(f"{rel}: related dupes links to itself")
        expect_sibs=[_href_path(dupe_href(x)) for x in related_dupe_picks(d, 6)]
        if [_href_path(href) for href in dupe_links]!=expect_sibs:
            raise SystemExit(f"{rel}: sibling order drifted from same-original / same-house ranking")
        for sib in D["dupes"]:
            if sib is d or sib.get("original")!=d.get("original"): continue
            if not dupe_indexable(sib): continue
            if _href_path(dupe_href(sib)) not in expect_sibs:
                raise SystemExit(f"{rel}: missing the other {sib['original']} dupe")
        if not 2<=len(gifts)<=4:
            raise SystemExit(f"{rel}: expected 2–4 gift guides, got {len(gifts)}")
        expect=[(f"{PREFIX}/gifts/{slug}/", title) for slug, title in gift_links_for_dupe(d, by_slug)]
        if gifts!=expect:
            raise SystemExit(f"{rel}: gift guides drifted")
        for href, label in gifts:
            path=_href_path(href)
            if path==f"{PREFIX}/gifts/":
                raise SystemExit(f"{rel}: gift block links the hub instead of a guide")
            slug=path[len(f"{PREFIX}/gifts/"):].strip("/")
            if slug not in by_slug or label!=by_slug[slug]:
                raise SystemExit(f"{rel}: gift anchor {label!r} is not a built guide title")
    print(f"dupe related links: {len(DUPE_PAGES)} pages, sibling and gift-guide hrefs are in the sitemap")
def audit_dupe_deal_cards():
    """Every dupe page renders at least 6 cards whose prices are deals.json rows."""
    card_re=re.compile(r'<article class="card">(.*?)</article>', re.S)
    price_re=re.compile(r'<span class="price">\$([0-9]+\.[0-9]{2})</span>')
    was_re=re.compile(r'<span class="was">\$([0-9]+\.[0-9]{2})</span>')
    if len(DUPE_PAGES)!=len(D["dupes"]):
        raise SystemExit(f"dupe deal cards: {len(DUPE_PAGES)} pages for {len(D['dupes'])} dupes")
    checked={(d["id"], f"{d['price']:.2f}", f"{d['was']:.2f}") for d in deals if _card_deal_ok(d)}
    for rel, d in DUPE_PAGES:
        text=open(f"{OUT}/{rel}", encoding="utf-8").read()
        picked=DUPE_DEAL_PICKS.get(id(d))
        if not picked:
            raise SystemExit(f"{rel}: no deal-card pick recorded")
        expect=picked["exact"]+picked["similar"]
        cards=card_re.findall(text)
        if len(cards)<DUPE_DEAL_TARGET or len(cards)!=len(expect):
            raise SystemExit(f"{rel}: {len(cards)} deal cards, expected {len(expect)}")
        if picked["exact"]:
            if text.count(">Matching deals in stock now</h2>")!=1:
                raise SystemExit(f"{rel}: missing the matching-deals heading")
        else:
            if text.count(">Similar deals in stock now</h2>")!=1:
                raise SystemExit(f"{rel}: missing the similar-deals heading")
            if "not in today" not in text:
                raise SystemExit(f"{rel}: fallback copy does not say the exact fragrance is absent")
        for body, deal in zip(cards, expect):
            key=(deal["id"], f"{deal['price']:.2f}", f"{deal['was']:.2f}")
            if key not in checked:
                raise SystemExit(f"{rel}: card {deal.get('id')} is not a checked deal")
            pm, wm=price_re.search(body), was_re.search(body)
            if not pm or pm.group(1)!=key[1] or not wm or wm.group(1)!=key[2]:
                raise SystemExit(f"{rel}: card price drifted from deals.json for {deal.get('id')}")
            frag=f"/fragrance/{frag_slug(deal)}/"
            if frag not in body or f"Buy at {e(deal['retailer'])}" not in body:
                raise SystemExit(f"{rel}: card for {deal.get('id')} is missing its deal link or button")
        if text.count(">Related dupes</h2>")!=1 or text.count(">Gift guides</h2>")!=1:
            raise SystemExit(f"{rel}: deal cards disturbed related dupes or gift guides")
    print(f"dupe deal cards: {len(DUPE_PAGES)} pages, each with at least {DUPE_DEAL_TARGET} priced cards from deals.json")
def apply_gift_guide_links():
    """Write hub, homepage, and sibling links from the guides this build just created."""
    root=f"{BASE}{PREFIX}/gifts/"
    sitemap_slugs=[]
    for u in PAGES:
        if u==root or not u.startswith(root): continue
        slug=u[len(root):].strip("/")
        if slug: sitemap_slugs.append(slug)
    registered=[slug for slug,_ in GIFT_SUBPAGES]
    indexed=[(slug, title) for slug, title in GIFT_SUBPAGES if not gift_noindex(slug) and slug not in GIFT_CANONICAL_OVERRIDES]
    indexed_slugs=[slug for slug,_ in indexed]
    if indexed_slugs!=sitemap_slugs:
        raise SystemExit("gift guide links drifted from the sitemap: indexed "+repr(indexed_slugs)+" sitemap "+repr(sitemap_slugs))
    if any(gift_noindex(slug) for slug in sitemap_slugs):
        raise SystemExit("a noindexed gift page is still in the sitemap")
    for slug, title in GIFT_SUBPAGES:
        h1=_page_h1(f"gifts/{slug}/index.html")
        if h1!=title:
            raise SystemExit(f"gift guide {slug}: link title {title!r} is not the page h1 {h1!r}")
    by_slug=dict(GIFT_SUBPAGES)
    hub_html=gift_guide_section("Gift guides", indexed)
    _splice_mark("gifts/index.html", GIFT_HUB_MARK, hub_html)
    def _gender_holiday_pairs(gender):
        pairs=[]; seen=set()
        by_slug=dict(GIFT_SUBPAGES)
        picks_by={slug: picks for slug, _title, picks in GIFT_PAGE_PICKS}
        def add(slug):
            if gift_noindex(slug) or slug in GIFT_CANONICAL_OVERRIDES: return
            if slug in seen or slug not in by_slug or not picks_by.get(slug): return
            seen.add(slug)
            pairs.append((slug, by_slug[slug]))
        if gender=="unisex":
            for slug, _title, picks in GIFT_PAGE_PICKS:
                if picks and any(d.get("gender")=="unisex" for d in picks): add(slug)
            for slug in ("under-50","holiday-gift-sets","stocking-stuffer-fragrances","stocking-stuffer-minis","black-friday-gift-sets","christmas-fragrance-gifts-under-30","cyber-monday-gift-sets","hanukkah-fragrance-gifts","secret-santa-fragrances-under-30","for-him","for-her"):
                add(slug)
        else:
            for slug, _title, picks in GIFT_PAGE_PICKS:
                if picks and any(d.get("gender")==gender for d in picks): add(slug)
        return pairs
    for _g in ("men","women","unisex"):
        _rel=f"{_g}/index.html"
        if not os.path.isfile(f"{OUT}/{_rel}"): continue
        _pairs=_gender_holiday_pairs(_g)
        if len(_pairs)<4:
            raise SystemExit(f"/{_g}/: Holiday gift guides block has {len(_pairs)} guides")
        _extra=((f"{PREFIX}/gifts/", "All holiday gift guides"), (f"{PREFIX}{BF_HUB_PATH}", "Black Friday hub"))
        _splice_mark(_rel, GENDER_GIFT_MARK, gift_guide_section("Holiday gift guides", _pairs, extra=_extra))
        print(f"/{_g}/ holiday gift guides: {len(_pairs)} guides")
    def gift_related_rail(slug):
        """8 to 12 indexed gift links. Proven and Search Console pages come first."""
        pairs=[]
        for s in GIFT_RELATED_RAIL:
            if s==slug or gift_noindex(s) or s in GIFT_CANONICAL_OVERRIDES or s not in by_slug: continue
            pairs.append((s, by_slug[s]))
            if len(pairs)>=10: break
        if len(pairs)<8:
            for s, t in indexed:
                if s==slug or any(s==x for x,_ in pairs): continue
                pairs.append((s, t))
                if len(pairs)>=8: break
        if not (8<=len(pairs)<=12):
            raise SystemExit(f"{slug}: related gift rail has {len(pairs)} links")
        return pairs
    rails={}
    for slug, title in GIFT_SUBPAGES:
        rails[slug]=gift_related_rail(slug)
        _splice_mark(f"gifts/{slug}/index.html", GIFT_MORE_MARK, gift_guide_section("More gift guides", rails[slug]))
    apply_brand_gift_guides()
    apply_dupe_gift_guides()
    apply_fragrance_gift_guides()
    apply_vs_gift_guides()
    for dirpath, _, files in os.walk(OUT):
        for fn in files:
            if not fn.endswith(".html"): continue
            path=os.path.join(dirpath, fn)
            text=open(path, encoding="utf-8").read()
            for mark in (GIFT_HUB_MARK, GIFT_HOME_MARK, GENDER_GIFT_MARK, GIFT_MORE_MARK, BRAND_GIFT_MARK, DUPE_GIFT_MARK, FRAGRANCE_GIFT_MARK, VS_GIFT_MARK):
                if mark in text:
                    raise SystemExit(f"{os.path.relpath(path, OUT)}: still contains {mark}")
    hub_links=_section_anchors("gifts/index.html", "Gift guides")
    expect=[(f"{PREFIX}/gifts/{slug}/", title) for slug, title in indexed]
    if hub_links!=expect:
        raise SystemExit("hub Gift guides section does not list every indexed gift page by its title")
    for href, _title in hub_links:
        slug=href.rstrip("/").split("/")[-1]
        if gift_noindex(slug):
            raise SystemExit(f"gifts hub links noindexed /gifts/{slug}/")
    home_text=open(f"{OUT}/index.html", encoding="utf-8").read()
    if ">Holiday gift guides</h2>" in home_text:
        raise SystemExit("homepage still has the duplicate Holiday gift guides block")
    home_text_nav=open(f"{OUT}/index.html", encoding="utf-8").read()
    for slug, title in GIFT_SUBPAGES:
        more=_section_anchors(f"gifts/{slug}/index.html", "More gift guides")
        more_expect=[(f"{PREFIX}/gifts/{s}/", t) for s, t in rails[slug]]
        if more!=more_expect:
            raise SystemExit(f"{slug}: More gift guides is not the curated rail")
        if not (8<=len(more)<=12):
            raise SystemExit(f"{slug}: More gift guides has {len(more)} links")
        for href, _label in more:
            other=href.rstrip("/").split("/")[-1]
            if gift_noindex(other):
                raise SystemExit(f"{slug}: related rail links noindexed /gifts/{other}/")
    nav=re.search(r"<nav>(.*?)</nav>", home_text_nav, re.S)
    if nav and "/gifts/" in nav.group(1):
        for slug in GIFT_NOINDEX:
            if f"/gifts/{slug}/" in nav.group(1):
                raise SystemExit(f"homepage nav links noindexed /gifts/{slug}/")
    print(f"gift guide links: {len(indexed)} indexed subpages on /gifts/; {len(GIFT_SUBPAGES)-len(indexed)} noindex,follow; related rails are 8-12")
apply_gift_guide_links()
# ---------- Black Friday & Cyber Monday (/black-friday-fragrance-deals/) ----------
# Generated from deals.json on every build, including the daily refresh, so the
# rows and the last-updated line move with the price check. No prices are invented.
def bf_require(rows):
    """A card on this page must already have a retailer image and a checked price."""
    bad=[]
    for d in rows:
        if not retailer_image(d) or isinstance(d.get("price"), bool) or not isinstance(d.get("price"), (int, float)):
            bad.append(d.get("id") or fullname(d))
    if bad:
        raise SystemExit("black friday page: card lacks an image or price: "+", ".join(bad[:20]))
    return rows
bf_singles=[d for d in deals if gift_ok(d) and not is_gift_set(d)]
bf_men=bf_require(bf_gender_rows("men"))
bf_women=bf_require(bf_gender_rows("women"))
bf_sets=bf_require(by_price(list(boxed)))
bf_u50=bf_require(sorted([d for d in bf_singles if d["price"]<50], key=lambda d:(d["price"], -(d.get("pct_off") or 0), d["id"])))
bf_sections=[
 ("mens","Men's cologne","Men's colognes from the deals we checked. Le Male Le Parfum leads, then 1 Million Lucky, when both are still in the price check. Shoppers have bought both here. The rest are largest discount first. Unisex bottles are not listed in this section.",
  bf_men,"Men's Black Friday cologne deals"),
 ("womens","Women's perfume","Women's perfumes from the deals we checked. La Vie Est Belle 3.4 oz and Good Girl lead when they are still in the price check, because shoppers have bought them here. The rest are largest discount first.",
  bf_women,"Women's Black Friday perfume deals"),
 ("gift-sets","Gift sets","Boxed sets we checked. A single bottle is not listed in this section. Lowest price first.",
  bf_sets,"Black Friday fragrance gift sets"),
 ("under-50","Under $50","Single bottles under $50, lowest price first, including unisex. A bottle already shown under men's or women's can appear here again. Boxed sets stay in the gift sets section.",
  bf_u50,"Fragrance deals under $50"),
]
bf_parts=[]
bf_ld=[]
for anchor,heading,blurb,rows,list_name in bf_sections:
    block=f"<h2 id='{anchor}'>{e(heading)}</h2><p>{e(blurb)}</p>"
    if rows:
        block+=gift_table(rows, more=True)
        bf_ld.append(itemlist(rows, list_name))
    else:
        block+="<div class='box'><p>None of the deals we checked today fit this section.</p></div>"
    bf_parts.append(block)
bf_ids=[]
for _,_,_,rows,_ in bf_sections:
    for d in rows:
        if d["id"] not in bf_ids: bf_ids.append(d["id"])
bf_cards=sum(len(rows) for _,_,_,rows,_ in bf_sections)
bf_when=f"{upd:%b %-d, %Y}"
bf_noun="checked pick" if len(bf_ids)==1 else "checked picks"
bf_rows=[d for d in deals if d["id"] in set(bf_ids)]
bf_lo=lowest_confirmed(bf_rows)
bf_mx=max(d["pct_off"] for d in bf_rows)
_bf_proven=proven_bottle(bf_singles)
_bf_lead_bit=f" Lead ${_bf_proven['price']:.2f}." if _bf_proven else ""
if holiday_gift_on():
    bf_h1="Christmas fragrance gifts for December 2026"
    bf_title=fit([
        f"Buy Christmas Fragrance Gifts 2026: From ${bf_lo['price']:.2f}",
        f"Christmas Fragrance Gifts December 2026: From ${bf_lo['price']:.2f}",
    ])
    bf_desc_cands=[
        f"Buy Christmas fragrance gifts for December 2026 from ${bf_lo['price']:.2f}.{_bf_lead_bit} Black Friday 2026 ended November 27. Prices checked {bf_when}.",
        f"Buy December 2026 Christmas gifts from ${bf_lo['price']:.2f}.{_bf_lead_bit} Prices checked {bf_when}.",
        f"Christmas fragrance gifts for December 2026: {len(bf_ids)} {bf_noun} from ${bf_lo['price']:.2f}. Prices checked {bf_when}.",
    ]
else:
    bf_h1="Black Friday perfume deals 2026"
    bf_title=fit([
        f"Buy Black Friday Perfume Deals 2026: From ${bf_lo['price']:.2f}",
        f"Black Friday Perfume Deals 2026: From ${bf_lo['price']:.2f}",
    ])
    bf_desc_cands=[
        f"Buy Black Friday perfume deals 2026 from ${bf_lo['price']:.2f}.{_bf_lead_bit} Cyber Monday cologne deals use this same check. Updated {bf_when}.",
        f"Buy Black Friday perfume deals 2026 and Cyber Monday cologne deals from ${bf_lo['price']:.2f}.{_bf_lead_bit} Updated {bf_when}.",
        f"Black Friday perfume deals 2026 and Cyber Monday cologne deals: {len(bf_ids)} {bf_noun} from ${bf_lo['price']:.2f}, up to {bf_mx}% off. Shop now for November 27. Updated {bf_when}.",
        f"Shop now for Nov 27, 2026. Black Friday perfume deals 2026 and Cyber Monday cologne deals from ${bf_lo['price']:.2f}, up to {bf_mx}% off. Updated {bf_when}.",
        f"Black Friday perfume deals 2026 and Cyber Monday cologne deals: {len(bf_ids)} {bf_noun} from ${bf_lo['price']:.2f}, up to {bf_mx}% off. Updated {bf_when}.",
    ]
bf_desc=next((c for c in bf_desc_cands if 70<=len(c)<=160), None)
if not bf_desc:
    raise SystemExit(f"black friday meta does not fit ({[len(c) for c in bf_desc_cands]})")
if holiday_gift_on():
    if len(bf_title)>60 or "christmas" not in bf_title.lower() or "2026" not in bf_title.lower():
        raise SystemExit(f"black friday archive title is {len(bf_title)} chars or misses Christmas ({bf_title})")
    if not (70<=len(bf_desc)<=160) or "christmas" not in bf_desc.lower() or "december" not in bf_desc.lower() or "prices checked" not in bf_desc.lower():
        raise SystemExit(f"black friday archive meta is {len(bf_desc)} chars or misses Christmas ({bf_desc})")
else:
    if len(bf_title)>60 or "black friday perfume deals 2026" not in bf_title.lower():
        raise SystemExit(f"black friday title is {len(bf_title)} chars or misses the target phrase")
    if not (70<=len(bf_desc)<=160) or "cyber monday cologne deals" not in bf_desc.lower() or "black friday perfume deals 2026" not in bf_desc.lower():
        raise SystemExit(f"black friday meta is {len(bf_desc)} chars or misses a target phrase")
if holiday_gift_on():
    bf_intro=("This is the dated archive of the Black Friday 2026 list. Black Friday ended November 27 and Cyber Monday ended November 30. "
     "The bottles below are Christmas and December gift deals at the prices we already checked. "
     "Current gift deals are on the homepage. "
     "Every card is a deal already in the price check, using that product's stored photo and price. "
     "This page rebuilds with the daily refresh.")
else:
    bf_intro=("Shop now for Black Friday 2026 on November 27. Cyber Monday 2026 is November 30. "
     "Cyber Monday cologne deals sit with the men's cologne and the under-$50 rows. "
     "Every card is a deal already in the price check, using that product's stored photo and price. "
     "This page rebuilds with the daily refresh.")
bf_faqs=[
 ("When is Black Friday 2026?",
  "Black Friday 2026 is Friday, November 27, 2026, the day after Thanksgiving."),
 ("When is Cyber Monday 2026?",
  "Cyber Monday 2026 is Monday, November 30, 2026."),
 ("Are these prices a separate Black Friday or Cyber Monday sale?",
  f"No. Each price is one we already checked at an authorized retailer, and each photo is the one stored for that product. Last updated {bf_when}. The page is rebuilt with the daily refresh, so a product drops off when it is no longer a checked deal."),
 ("Do gift sets and bottles under $50 have their own sections?",
  "Yes. Men's cologne, women's perfume, boxed gift sets, and single bottles under $50 are separate sections. A set is listed only when the deal data already calls it a set."),
]
bf_jumps="<p class='chips'>"+"".join(f"<a href='#{anchor}'>{e(heading)}</a>" for anchor,heading,_,_,_ in bf_sections)+"</p>"
cm_back=""
if CM_ROWS:
    cm_back=(f"<p><a href='{PREFIX}{CM_PATH}'>Cyber Monday fragrance deals</a> "
             "lists the checked bottles in one list, largest discount first, for November 30.</p>")
use_sid("bfcm", "fragrance-deals")
_bf_lead=(lead_offer(bf_singles, prefer=proven_bottle(bf_singles))+proven_picks_html()
    +fs_fold_html(bf_singles, ("le male le parfum", "le male elixir", "ultra male", {"sku":"FS1191490"}, {"sku":"FS190074"}, {"brand":"carolina","name_is":"good girl perfume","size":"2.7"}, {"brand":"carolina","name_is":"good girl blush perfume","size":"2.7"}, {"sku":"FS42082"}, {"brand":"lanc","name_is":"la vie est belle perfume","size":"3.4"}, {"brand":"margiela","name_is":"replica jazz club","size":"3.4"}))
    +fs_bf_section()+promo_upcoming())
_bf_top, _bf_rest=fold_offer(_bf_lead, bf_intro, "".join(bf_parts))
_bf_archive=sale_archive_noindex("black-friday-fragrance-deals/index.html")
page("black-friday-fragrance-deals/index.html", bf_title, bf_desc,
 f"{archive_note('bf')}<h1>{e(bf_h1)}</h1><p class='sub'>Last updated {e(bf_when)}. Checked {e(upd_h)}.</p>{promo_callout()}{_bf_top}{NEW_HOLIDAY_MARK}{gift_nav()}{bf_jumps}{_bf_rest}{bf_seasonal_note()}{cm_back}{GIFT_DISC}{faqhtml(bf_faqs)}{BREVO_FORM}<p class='meta'>Prices and photos come from the deals we already checked. We do not invent a price or a photo, and we do not list testers, decants, or Amazon.</p>",
 bf_ld+[faqld(bf_faqs)], image="/media/pins/holiday-fragrance-gifts.png", feed=bool(bf_ids) and not _bf_archive, index=not _bf_archive, robots="noindex,follow" if _bf_archive else None, canonical=archive_canonical("black-friday-fragrance-deals/index.html"))
KW+=["black friday perfume deals 2026","cyber monday cologne deals"]
print(f"black friday page: {len(bf_ids)} unique deals, {bf_cards} cards; men {len(bf_men)}, women {len(bf_women)}, sets {len(bf_sets)}, under $50 {len(bf_u50)}")
def bf_related_links(spec):
    """Fragrance page, the Cyber Monday roundup when it published, the other split page, and gift guides."""
    links=[(BF_PATH,"Black Friday fragrance deals")]
    if CM_ROWS:
        links.append((CM_PATH,"Cyber Monday fragrance deals"))
    for other in BF_LANDINGS:
        if other["path"]!=spec["path"]:
            links.append((other["path"], other["chip"]))
    by_slug=dict(GIFT_SUBPAGES)
    for slug_s in spec["gift_slugs"]:
        if slug_s not in by_slug:
            print(f"{spec['path']}: skip /gifts/{slug_s}/, that guide was not built today")
            continue
        links.append((f"/gifts/{slug_s}/", by_slug[slug_s]))
    for slug_s in _BF_OPTIONAL_GIFTS.get(spec["path"], ()):
        if slug_s in by_slug:
            links.append((f"/gifts/{slug_s}/", by_slug[slug_s]))
    if spec["path"]==BF_COLOGNE_PATH and CM_COLOGNE:
        links.append((CM_COLOGNE_PATH, "Cyber Monday cologne deals"))
    if spec["path"]==BF_PERFUME_PATH and CM_PERFUME:
        links.append((CM_PERFUME_PATH, "Cyber Monday perfume deals"))
    return links
def bf_landing_desc(spec, rows, lo, when):
    price=f"${lo['price']:.2f}"
    lead=spec["h1"]
    if holiday_gift_on():
        cands=[
            f"Buy {lead} from {price}. {len(rows)} {spec['noun']}. Prices checked {when}. Black Friday 2026 has ended.",
            f"Buy {lead} from {price}. {len(rows)} {spec['noun']}. Prices checked {when}.",
            f"Buy Christmas gifts for December 2026 from {price}. {len(rows)} {spec['noun']}. Prices checked {when}.",
        ]
    else:
        cands=[
            f"Buy {lead} from {price}. {len(rows)} {spec['noun']}. Checked daily. Black Friday prices may change. Updated {when}.",
            f"Buy {lead}: {len(rows)} {spec['noun']} from {price}. Checked daily. Black Friday prices may change.",
            f"{lead}: {len(rows)} {spec['noun']} from {price}. Checked daily. Black Friday prices may change. Updated {when}.",
            f"Shop {lead}: {len(rows)} {spec['noun']} from {price}. Checked daily. Black Friday prices may change. Updated {when}.",
            f"Buy {lead} from {price}. {len(rows)} {spec['noun']}. Checked daily. Black Friday prices may change.",
        ]
    desc=next((c for c in cands if 70<=len(c)<=160), None)
    if not desc:
        raise SystemExit(f"{spec['path']}: meta description does not fit ({[len(c) for c in cands]})")
    low=desc.lower()
    if holiday_gift_on():
        if "christmas" not in low or "december" not in low or "prices checked" not in low:
            raise SystemExit(f"{spec['path']}: meta missing Christmas, December, or the check date")
    elif spec["phrase"] not in low or "checked daily" not in low or "black friday prices may change" not in low:
        raise SystemExit(f"{spec['path']}: meta missing a required phrase")
    return desc
def render_bf_landing(spec):
    """One gender landing. Prices, photos, and buy links come from the same helpers as the other deal pages."""
    section=bf_men if spec["path"]==BF_COLOGNE_PATH else bf_women
    if [d["id"] for d in spec["rows"]]!=[d["id"] for d in section]:
        raise SystemExit(f"{spec['path']}: bottles drifted from the mixed Black Friday page")
    rows=bf_require(spec["rows"])
    if len(rows)<BF_MIN_BOTTLES:
        raise SystemExit(f"{spec['path']}: {len(rows)} bottles, need {BF_MIN_BOTTLES}")
    lo=lowest_deal(rows)
    title=fit([
        f"Buy {spec['title_lead']}: From ${lo['price']:.2f}",
        f"{spec['title_lead']}: From ${lo['price']:.2f}",
    ])
    if len(title)>60 or spec["phrase"] not in title.lower():
        raise SystemExit(f"{spec['path']}: title is {len(title)} chars or misses the target phrase ({title})")
    if title in TITLES:
        raise SystemExit(f"{spec['path']}: title collides with another page ({title})")
    desc=bf_landing_desc(spec, rows, lo, bf_when)
    if holiday_gift_on():
        intro=(f"Past event. Black Friday 2026 ended November 27 and Cyber Monday 2026 ended November 30. This page lists {spec['who']} only, as a dated archive. "
               "The same bottles are Christmas and December gift deals at the prices we checked. "
               "A bottle shoppers have bought from this site leads the grid when it is on this list. The rest stay largest discount first. "
               "Every card is a deal already in the price check, using that product's stored photo and price. "
               "This page rebuilds with the daily refresh.")
    else:
        intro=(f"Shop now for Black Friday 2026 on November 27. This page lists {spec['who']} only. "
               "A bottle shoppers have bought from this site leads the grid when it is on this list. The rest stay largest discount first. "
               "Cyber Monday 2026 is November 30. "
               "Prices are current and checked daily. Black Friday prices may change. "
               "Every card is a deal already in the price check, using that product's stored photo and price. "
               "This page rebuilds with the daily refresh.")
    faqs=[
     ("When is Black Friday 2026?",
      "Black Friday 2026 is Friday, November 27, 2026, the day after Thanksgiving."),
     ("Are these Black Friday sale prices?",
      f"No. Each price is the current price we checked at an authorized retailer. Prices are current and checked daily. Black Friday prices may change. Last updated {bf_when}."),
     (f"What is the lowest {spec['who']} on this page?",
      f"The lowest price we checked is ${lo['price']:.2f} for {fullname(lo)} ({sz(lo['size'])}) at {lo['retailer']}. {len(rows)} {spec['noun']} are on this page. That price is the one we checked, not a separate Black Friday price."),
     ("Are other bottles included?",
      f"No. This page is {spec['who']} only. Unisex bottles, the other gender, testers, decants, Amazon, and boxed gift sets are left off. The mixed list is on the Black Friday fragrance deals page."),
    ]
    use_sid("bfcm", spec["sid"])
    related="<p class='chips'>"+"".join(f"<a href='{PREFIX}{href}'>{e(label)}</a>" for href,label in bf_related_links(spec))+"</p>"
    top, rest_html=fold_offer(lead_offer(rows), intro, gift_table(rows))
    _bf_rel=spec["path"].strip("/")+"/index.html"
    _bf_archive=sale_archive_noindex(_bf_rel)
    page(_bf_rel, title, desc,
     f"{archive_note('bf')}<h1>{e(spec['h1'])}</h1><p class='sub'>Last updated {e(bf_when)}. Checked {e(upd_h)}.</p>{top}{related}{gift_nav()}{rest_html}{GIFT_DISC}{faqhtml(faqs)}{BREVO_FORM}<p class='meta'>Prices are current and checked daily. Black Friday prices may change. We do not invent a price or a photo, and we do not list testers, decants, or Amazon.</p>",
     [itemlist(rows, spec["h1"]), faqld(faqs)], image="/media/pins/holiday-fragrance-gifts.png", feed=not _bf_archive, index=not _bf_archive, robots="noindex,follow" if _bf_archive else None, canonical=archive_canonical(_bf_rel))
    KW.append(spec["phrase"])
    text=open(f"{OUT}/{spec['path'].strip('/')}/index.html", encoding="utf-8").read()
    if f"<h1>{e(spec['h1'])}</h1>" not in text:
        raise SystemExit(f"{spec['path']}: h1 missing")
    if text.count('<article class="card">')!=len(rows):
        raise SystemExit(f"{spec['path']}: card count is not {len(rows)}")
    for d in rows:
        if f"${d['price']:.2f}" not in text:
            raise SystemExit(f"{spec['path']}: missing the checked price for {d.get('id')}")
    if "Prices are current and checked daily." not in text or "Black Friday prices may change." not in text:
        raise SystemExit(f"{spec['path']}: missing the current-price note")
    blocks=[]
    for raw in re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, re.S):
        blocks.append(json.loads(raw))
    faqs_ld=[b for b in blocks if isinstance(b, dict) and b.get("@type")=="FAQPage"]
    lists_ld=[b for b in blocks if isinstance(b, dict) and b.get("@type")=="ItemList"]
    if len(faqs_ld)!=1 or len(lists_ld)!=1:
        raise SystemExit(f"{spec['path']}: expected one FAQPage and one ItemList")
    if len(lists_ld[0].get("itemListElement") or [])!=schema_count(rows):
        raise SystemExit(f"{spec['path']}: ItemList length is not the verified-offer count {schema_count(rows)}")
    shown=[(html.unescape(q), html.unescape(a)) for q,a in re.findall(r"<h3>(.*?)</h3><p>(.*?)</p>", text, re.S)]
    ld_pairs=[(q["name"], (q.get("acceptedAnswer") or {}).get("text")) for q in faqs_ld[0].get("mainEntity") or []]
    if shown!=ld_pairs:
        raise SystemExit(f"{spec['path']}: visible FAQ does not match FAQPage JSON-LD")
    for href,label in bf_related_links(spec):
        if f"<a href='{PREFIX}{href}'>{e(label)}</a>" not in text:
            raise SystemExit(f"{spec['path']}: missing link {label} {href}")
    print(f"black friday page {spec['path']}: {len(rows)} bottles, from ${lo['price']:.2f}")
for _spec in BF_LANDINGS:
    render_bf_landing(_spec)
def cm_related_links():
    """The three Black Friday pages. A split page that this build skipped is not linked."""
    built={spec["path"] for spec in BF_LANDINGS}
    links=[(BF_PATH,"Black Friday fragrance deals")]
    if BF_COLOGNE_PATH in built:
        links.append((BF_COLOGNE_PATH,"Black Friday cologne deals"))
    if BF_PERFUME_PATH in built:
        links.append((BF_PERFUME_PATH,"Black Friday perfume deals"))
    if CM_COLOGNE:
        links.append((CM_COLOGNE_PATH,"Cyber Monday cologne deals"))
    if CM_PERFUME:
        links.append((CM_PERFUME_PATH,"Cyber Monday perfume deals"))
    return links
def render_cyber_monday():
    """One Cyber Monday roundup. Prices, photos, and buy links come from the same helpers as Black Friday."""
    if not CM_ROWS:
        return
    rows=list(CM_ROWS)
    if len(rows)<CM_MIN_BOTTLES:
        raise SystemExit(f"{CM_PATH}: {len(rows)} bottles, need {CM_MIN_BOTTLES}")
    lo=lowest_deal(rows)
    if holiday_gift_on():
        cm_titles=[
            f"Buy December Fragrance Gifts 2026: From ${lo['price']:.2f}",
            f"Buy Christmas Gifts for December 2026: From ${lo['price']:.2f}",
        ]
    else:
        cm_titles=[
            f"Buy Cyber Monday Fragrance Deals 2026: From ${lo['price']:.2f}",
            f"Cyber Monday Fragrance Deals 2026: From ${lo['price']:.2f}",
        ]
        if not cm_title_on():
            cm_titles.append(f"Buy Fragrance Deals for November 30: From ${lo['price']:.2f}")
    title=fit(cm_titles)
    if holiday_gift_on():
        if len(title)>60 or "december" not in title.lower() or "2026" not in title.lower():
            raise SystemExit(f"{CM_PATH}: title is {len(title)} chars or misses December ({title})")
    elif len(title)>60 or "cyber monday fragrance deals 2026" not in title.lower():
        raise SystemExit(f"{CM_PATH}: title is {len(title)} chars or misses the target phrase ({title})")
    if title in TITLES:
        raise SystemExit(f"{CM_PATH}: title collides with another page ({title})")
    off=max((d.get("pct_off") or 0) for d in rows)
    price=f"${lo['price']:.2f}"
    lead_names=[]
    cm_prefer=None
    present_skus={d.get("sku") for d in rows}
    for spec in _CM_LEAD_PINS:
        if isinstance(spec, dict) and spec.get("sku") and spec["sku"] not in present_skus:
            print(f"cyber monday: skip sold sku {spec['sku']}, not an exact deals.json sku")
        hit=next((d for d in rows if _fold_match(d, spec)), None)
        if not hit: continue
        lead_names.append(_pick_label(hit) if hit.get("brand") else fullname(hit))
        if cm_prefer is None: cm_prefer=hit
    lead_price=f"${cm_prefer['price']:.2f}" if cm_prefer else price
    named_bit=""
    if cm_prefer:
        named_bit=f" {fullname(cm_prefer)} is {lead_price}."
    if holiday_gift_on():
        cands=[
            f"Buy Christmas fragrance gifts for December 2026 from {price}.{named_bit} Prices checked {bf_when}.",
            f"Buy December 2026 Christmas gifts from {price}. Lead {lead_price}. {len(rows)} bottles. Prices checked {bf_when}.",
            f"Buy December fragrance gifts from {price}. Lead {lead_price}. Prices checked {bf_when}.",
        ]
    else:
        cands=[
            f"Buy Cyber Monday fragrance deals from {price}.{named_bit} {len(rows)} bottles. Prices checked {bf_when}.",
            f"Buy Cyber Monday fragrance deals from {price}. Lead {lead_price}. {len(rows)} bottles. Updated {bf_when}.",
            f"Buy Cyber Monday deals from {price}. Lead bottle {lead_price}. {len(rows)} bottles. Updated {bf_when}.",
        ]
    desc=next((c for c in cands if 70<=len(c)<=160 and lead_price in c), None)
    if not desc:
        raise SystemExit(f"{CM_PATH}: meta description does not fit ({[len(c) for c in cands]})")
    if desc in {bf_desc} or "black friday perfume deals 2026" in desc.lower():
        raise SystemExit(f"{CM_PATH}: meta description is not unique")
    h1="December 2026 Christmas fragrance gifts" if holiday_gift_on() else "Cyber Monday fragrance deals 2026"
    named=", ".join(lead_names) if lead_names else "Bottles shoppers have bought"
    if holiday_gift_on():
        intro=("Past event. Cyber Monday 2026 ended November 30. This archive keeps the bottles we checked for Christmas and December gifts. "
               f"{named} lead when they are still in the price check. The rest stay largest discount first. "
               "Men's cologne, women's perfume, and unisex bottles are in one list. "
               "Boxed gift sets stay on the Black Friday fragrance deals page. "
               "Every card is a deal already in the price check, using that product's stored photo and price. "
               "Prices are the ones we checked. This page rebuilds with the daily refresh.")
    else:
        intro=("Cyber Monday 2026 is November 30, and this page lists the best current fragrance deals we already checked. "
           f"{named} lead when they are still in the price check. The rest stay largest discount first. "
           "Men's cologne, women's perfume, and unisex bottles are in one list. "
           "Boxed gift sets stay on the Black Friday fragrance deals page. "
           "Every card is a deal already in the price check, using that product's stored photo and price. "
           "Prices are current and checked daily. This page rebuilds with the daily refresh.")
    faqs=[
     ("When is Cyber Monday 2026?",
      "Cyber Monday 2026 is Monday, November 30, 2026."),
     ("Are these Cyber Monday sale prices?",
      f"No. Each price is the current price we checked at an authorized retailer. Prices are current and checked daily. Last updated {bf_when}. The page is rebuilt with the daily refresh, so a product drops off when it is no longer a checked deal."),
     ("How is this different from the Black Friday fragrance deals page?",
      "The Black Friday page splits men's cologne, women's perfume, boxed gift sets, and single bottles under $50. This page is one list for Cyber Monday. Bottles shoppers have bought lead it, and the rest stay largest discount first. Both pages use the same checked prices."),
     ("What is the lowest price on this page?",
      f"The lowest price we checked is ${lo['price']:.2f} for {fullname(lo)} ({sz(lo['size'])}) at {lo['retailer']}. {len(rows)} bottles are on this page. That price is the one we checked, not a separate Cyber Monday price."),
    ]
    use_sid("bfcm", "cyber-monday")
    related="<p class='chips'>"+"".join(f"<a href='{PREFIX}{href}'>{e(label)}</a>" for href,label in cm_related_links())+"</p>"
    blurb="Single bottles from the deals we checked. Bottles shoppers have bought lead. The rest are largest discount first. Men's, women's, and unisex bottles are together. A boxed set is not listed in this section."
    listing=f"<h2 id='best-current-deals'>{e('Best current deals')}</h2><p>{e(blurb)}</p>{gift_table(rows)}"
    top, rest_html=fold_offer(lead_offer(rows, prefer=cm_prefer) if cm_prefer else lead_offer(rows), intro, listing)
    _cm_archive=sale_archive_noindex(CM_PATH.strip("/")+"/index.html")
    page(CM_PATH.strip("/")+"/index.html", title, desc,
     f"{archive_note('cm')}<h1>{e(h1)}</h1><p class='sub'>Last updated {e(bf_when)}. Checked {e(upd_h)}.</p>{promo_callout()}{top}{NEW_HOLIDAY_MARK}{related}{gift_nav()}{rest_html}{GIFT_DISC}{faqhtml(faqs)}{BREVO_FORM}<p class='meta'>Prices are current and checked daily. We do not invent a price or a photo, and we do not list testers, decants, or Amazon.</p>",
     [itemlist(rows, h1), faqld(faqs)], image="/media/pins/holiday-fragrance-gifts.png", feed=not _cm_archive, index=not _cm_archive, robots="noindex,follow" if _cm_archive else None, canonical=archive_canonical(CM_PATH.strip("/")+"/index.html"))
    KW.append("cyber monday fragrance deals 2026")
    text=open(f"{OUT}/{CM_PATH.strip('/')}/index.html", encoding="utf-8").read()
    if f"<h1>{e(h1)}</h1>" not in text:
        raise SystemExit(f"{CM_PATH}: h1 missing")
    if text.count('<article class="card">')!=len(rows):
        raise SystemExit(f"{CM_PATH}: card count is not {len(rows)}")
    for d in rows:
        if f"${d['price']:.2f}" not in text:
            raise SystemExit(f"{CM_PATH}: missing the checked price for {d.get('id')}")
    blocks=[]
    for raw in re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, re.S):
        blocks.append(json.loads(raw))
    faqs_ld=[b for b in blocks if isinstance(b, dict) and b.get("@type")=="FAQPage"]
    lists_ld=[b for b in blocks if isinstance(b, dict) and b.get("@type")=="ItemList"]
    if len(faqs_ld)!=1 or len(lists_ld)!=1:
        raise SystemExit(f"{CM_PATH}: expected one FAQPage and one ItemList")
    if len(lists_ld[0].get("itemListElement") or [])!=schema_count(rows):
        raise SystemExit(f"{CM_PATH}: ItemList length is not the verified-offer count {schema_count(rows)}")
    shown=[(html.unescape(q), html.unescape(a)) for q,a in re.findall(r"<h3>(.*?)</h3><p>(.*?)</p>", text, re.S)]
    ld_pairs=[(q["name"], (q.get("acceptedAnswer") or {}).get("text")) for q in faqs_ld[0].get("mainEntity") or []]
    if shown!=ld_pairs:
        raise SystemExit(f"{CM_PATH}: visible FAQ does not match FAQPage JSON-LD")
    for href,label in cm_related_links():
        if f"<a href='{PREFIX}{href}'>{e(label)}</a>" not in text:
            raise SystemExit(f"{CM_PATH}: missing link {label} {href}")
    print(f"cyber monday page {CM_PATH}: {len(rows)} bottles, from ${lo['price']:.2f}")
render_cyber_monday()
def splice_cm_hub_links():
    """Men and women link the Cyber Monday page when this build published it."""
    if not CM_ROWS or not os.path.isfile(f"{OUT}/cyber-monday-fragrance-deals/index.html"):
        print("cyber monday hub links: page was not built")
        return
    href=f"{PREFIX}{CM_PATH}"
    chip=f"<p class='chips'><a href='{href}'>Cyber Monday fragrance deals</a></p>"
    for rel in ("men/index.html","women/index.html"):
        fp=f"{OUT}/{rel}"
        text=open(fp, encoding="utf-8").read()
        if href in text:
            print(f"cyber monday link already on {rel}")
            continue
        match=re.search(r"<p class='sub'>.*?</p>", text, re.S)
        if not match:
            raise SystemExit(f"{rel}: no sub line for the Cyber Monday link")
        text=text[:match.end()]+chip+text[match.end():]
        open(fp, "w", encoding="utf-8").write(text)
        print(f"cyber monday link: {rel}")
splice_cm_hub_links()
def _cm_budget_links(path):
    """Black Friday and Cyber Monday pages that this build published, plus the matching gift lists."""
    built={spec["path"] for spec in BF_LANDINGS}
    links=[(BF_PATH,"Black Friday fragrance deals")]
    if CM_ROWS:
        links.append((CM_PATH,"Cyber Monday fragrance deals"))
    if path==CM_COLOGNE_PATH:
        if BF_COLOGNE_PATH in built:
            links.append((BF_COLOGNE_PATH,"Black Friday cologne deals"))
        extras=(
            ("/gifts/cologne-gifts-for-him-under-50/","Cologne gifts for him under $50"),
            ("/gifts/best-mens-cologne-under-40/","Best men's cologne under $40"),
            ("/gifts/christmas-cologne-gifts-for-him/","Christmas cologne gifts for him"),
            ("/gifts/cologne-gifts-for-brother-in-law/","Cologne gifts for brother-in-law"),
            ("/gifts/fragrance-gifts-for-him-under-25/","Fragrance gifts for him under $25"),
            ("/gifts/christmas-cologne-gift-sets/","Christmas cologne gift sets for men"),
            ("/gifts/black-friday-cologne-under-40/","Black Friday cologne under $40"),
            ("/gifts/cyber-monday-cologne-under-40/","Cyber Monday cologne under $40"),
            ("/gifts/veterans-day-cologne-gifts/","Veterans Day cologne gifts"),
        )
    else:
        if BF_PERFUME_PATH in built:
            links.append((BF_PERFUME_PATH,"Black Friday perfume deals"))
        extras=(
            ("/gifts/perfume-gifts-for-her-under-50/","Perfume gifts for her under $50"),
            ("/gifts/perfume-gifts-for-her-under-40/","Perfume gifts for her under $40"),
            ("/gifts/christmas-perfume-gifts-for-her/","Christmas perfume gifts for her"),
            ("/gifts/perfume-gifts-for-sister-in-law/","Perfume gifts for sister-in-law"),
            ("/gifts/perfume-gifts-for-hostess/","Perfume gifts for a hostess"),
            ("/gifts/christmas-perfume-gift-sets/","Christmas perfume gift sets for her"),
            ("/gifts/white-elephant-fragrances-under-25/","White elephant fragrance gifts under $25"),
            ("/gifts/black-friday-perfume-under-40/","Black Friday perfume under $40"),
            ("/gifts/thanksgiving-fragrance-gifts/","Thanksgiving fragrance gifts"),
            ("/gifts/cyber-monday-perfume-under-30/","Cyber Monday perfume under $30"),
            ("/gifts/black-friday-perfume-under-30/","Black Friday perfume under $30"),
            ("/gifts/friendsgiving-fragrance-gifts/","Friendsgiving fragrance gifts"),
        )
    for href,label in extras:
        rel=href.strip("/")+"/index.html"
        if os.path.isfile(f"{OUT}/{rel}"):
            links.append((href,label))
    return links
def _home_chip(path, label):
    """The homepage chip row is capped. Extra landings stay linked from the sale pages."""
    return
def render_cm_budget(path, rows, h1, phrase, noun, who, sid):
    """Men's or women's bottles under $50 for Cyber Monday. Not a copy of the Black Friday gender page."""
    if not rows:
        return
    rows=bf_require(list(rows))
    if len(rows)<CM_MIN_BOTTLES:
        raise SystemExit(f"{path}: {len(rows)} bottles, need {CM_MIN_BOTTLES}")
    lo=lowest_deal(rows)
    price=f"${lo['price']:.2f}"
    title=fit([
        f"Buy {h1}: From {price}",
        f"{h1}: From {price}",
    ])
    if len(title)>60 or phrase not in title.lower():
        raise SystemExit(f"{path}: title is {len(title)} chars or misses the phrase ({title})")
    if title in TITLES:
        raise SystemExit(f"{path}: title collides ({title})")
    off=max((d.get("pct_off") or 0) for d in rows)
    if holiday_gift_on():
        cands=[
            f"Buy {h1} from {price} ({fullname(lo)}). {len(rows)} bottles. Prices checked {bf_when}.",
            f"Buy Christmas {noun} for December 2026 from {price}. {len(rows)} bottles. Prices checked {bf_when}.",
            f"Buy {h1} from {price}. {len(rows)} {noun}. Prices checked {bf_when}.",
        ]
    else:
        cands=[
            f"Buy Cyber Monday {noun} under $50 from {price} ({fullname(lo)}). {len(rows)} bottles. Prices checked {bf_when}.",
            f"Buy {h1} from {price}. {len(rows)} {noun}. Prices checked {bf_when}.",
            f"Buy Cyber Monday {noun} from {price}. {len(rows)} bottles under $50. Updated {bf_when}.",
        ]
    desc=next((c for c in cands if 70<=len(c)<=160), None)
    if not desc:
        raise SystemExit(f"{path}: meta description does not fit ({[len(c) for c in cands]})")
    if desc in TITLES or "black friday perfume deals 2026" in desc.lower():
        raise SystemExit(f"{path}: meta description is not unique")
    if path==CM_COLOGNE_PATH:
        intro=("Cyber Monday 2026 is November 30. This page is men's cologne under $50, largest discount first. "
               "Black Friday cologne deals lists every men's cologne we checked, including bottles at $50 and up. "
               "Cologne gifts for him under $50 is the same budget sorted by the lowest price, for a gift. "
               "Best men's cologne under $40 stops under $40. "
               "Unisex bottles and boxed sets stay off this page. "
               "Each price is one we already checked. This is not a separate Cyber Monday sale price. "
               "Prices are current and checked daily. This page rebuilds with the daily refresh.")
        other="Black Friday cologne deals is every men's cologne, including bottles at $50 and up. Cologne gifts for him under $50 sorts this budget by the lowest price. This page sorts men's cologne under $50 by the discount, for Cyber Monday."
    else:
        intro=("Cyber Monday 2026 is November 30. This page is women's perfume under $50, largest discount first. "
               "Black Friday perfume deals lists every women's perfume we checked, including bottles at $50 and up. "
               "Perfume gifts for her under $50 sorts that budget by the lowest price. "
               "Perfume gifts for her under $40 stops under $40. "
               "Unisex bottles and boxed sets stay off this page. "
               "Each price is one we already checked. This is not a separate Cyber Monday sale price. "
               "Prices are current and checked daily. This page rebuilds with the daily refresh.")
        other="Black Friday perfume deals is every women's perfume, including bottles at $50 and up. Perfume gifts for her under $50 sorts this budget by the lowest price. This page sorts women's perfume under $50 by the discount, for Cyber Monday."
    if holiday_gift_on():
        intro="Past event. Cyber Monday 2026 ended November 30. "+intro+" Current Christmas and December deals are on the homepage."
    faqs=[
     ("When is Cyber Monday 2026?",
      "Cyber Monday 2026 is Monday, November 30, 2026."),
     ("Are these separate Cyber Monday prices?",
      f"No. Each price is the current price we checked at an authorized retailer. A bottle at $50 or more drops off on the next rebuild. Last updated {bf_when}."),
     (f"How is this different from the Black Friday {noun} page?",
      other),
     ("What is the lowest price on this page?",
      f"The lowest price we checked is ${lo['price']:.2f} for {fullname(lo)} ({sz(lo['size'])}) at {lo['retailer']}. {len(rows)} {noun} are under $50. That price is the one we checked, not a separate Cyber Monday price."),
    ]
    use_sid("bfcm", sid)
    related="<p class='chips'>"+"".join(f"<a href='{PREFIX}{href}'>{e(label)}</a>" for href,label in _cm_budget_links(path))+"</p>"
    top, rest_html=fold_offer(lead_offer(rows), intro, gift_table(rows))
    _cm_rel=path.strip("/")+"/index.html"
    _cm_archive=sale_archive_noindex(_cm_rel)
    page(_cm_rel, title, desc,
     f"{archive_note('cm')}<h1>{e(h1)}</h1><p class='sub'>Last updated {e(bf_when)}. Checked {e(upd_h)}.</p>{top}{related}{gift_nav()}{rest_html}{GIFT_DISC}{faqhtml(faqs)}{BREVO_FORM}<p class='meta'>Prices are current and checked daily. We do not invent a price or a photo, and we do not list testers, decants, or Amazon.</p>",
     [itemlist(rows, h1), faqld(faqs)], image="/media/pins/holiday-fragrance-gifts.png", feed=not _cm_archive, index=not _cm_archive, robots="noindex,follow" if _cm_archive else None, canonical=archive_canonical(_cm_rel))
    KW.append(phrase)
    text=open(f"{OUT}/{path.strip('/')}/index.html", encoding="utf-8").read()
    if text.count('<article class="card">')!=len(rows):
        raise SystemExit(f"{path}: card count is not {len(rows)}")
    if "lead-offer" not in text:
        raise SystemExit(f"{path}: missing the above-the-fold buy block")
    for d in rows:
        if f"${d['price']:.2f}" not in text:
            raise SystemExit(f"{path}: missing the checked price for {d.get('id')}")
    blocks=[]
    for raw in re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, re.S):
        blocks.append(json.loads(raw))
    if not any(isinstance(b, dict) and b.get("@type")=="FAQPage" for b in blocks):
        raise SystemExit(f"{path}: missing FAQPage")
    lists_ld=[b for b in blocks if isinstance(b, dict) and b.get("@type")=="ItemList"]
    if len(lists_ld)!=1 or len(lists_ld[0].get("itemListElement") or [])!=schema_count(rows):
        raise SystemExit(f"{path}: ItemList length is not the verified-offer count {schema_count(rows)}")
    offers=0
    for el in lists_ld[0].get("itemListElement") or []:
        item=(el.get("item") if isinstance(el, dict) else None) or {}
        agg=item.get("offers") or {}
        offers+=len(agg.get("offers") or [])
    if offers<len(rows):
        raise SystemExit(f"{path}: Product JSON-LD is missing an Offer")
    shown=[(html.unescape(q), html.unescape(a)) for q,a in re.findall(r"<h3>(.*?)</h3><p>(.*?)</p>", text, re.S)]
    faqs_ld=[b for b in blocks if isinstance(b, dict) and b.get("@type")=="FAQPage"]
    ld_pairs=[(q["name"], (q.get("acceptedAnswer") or {}).get("text")) for q in faqs_ld[0].get("mainEntity") or []]
    if shown!=ld_pairs:
        raise SystemExit(f"{path}: visible FAQ does not match FAQPage JSON-LD")
    _home_chip(path, "Cyber Monday cologne deals" if path==CM_COLOGNE_PATH else "Cyber Monday perfume deals")
    print(f"cyber monday budget {path}: {len(rows)} bottles, from {price}")
if holiday_gift_on():
    render_cm_budget(CM_COLOGNE_PATH, CM_COLOGNE, "Christmas Cologne Gifts December 2026", "christmas cologne gifts", "men's colognes", "men's cologne", "cyber-monday-cologne")
    render_cm_budget(CM_PERFUME_PATH, CM_PERFUME, "Christmas Perfume Gifts December 2026", "christmas perfume gifts", "women's perfumes", "women's perfume", "cyber-monday-perfume")
else:
    render_cm_budget(CM_COLOGNE_PATH, CM_COLOGNE, "Cyber Monday Cologne Deals 2026", "cyber monday cologne deals", "men's colognes", "men's cologne", "cyber-monday-cologne")
    render_cm_budget(CM_PERFUME_PATH, CM_PERFUME, "Cyber Monday Perfume Deals 2026", "cyber monday perfume deals", "women's perfumes", "women's perfume", "cyber-monday-perfume")
def apply_top_holiday_links():
    """Four holiday hubs: the new pages sit directly under the lead Buy button."""
    by=dict(GIFT_SUBPAGES)
    pairs=[(slug, by[slug]) for slug in NEW_HOLIDAY_SLUGS if slug in by and not gift_noindex(slug)]
    block=("<p class='chips'>"+"".join(f"<a href='{PREFIX}/gifts/{slug}/'>{e(title)}</a>" for slug, title in pairs)+"</p>") if pairs else ""
    found=0
    for dirpath, _, files in os.walk(OUT):
        for fn in files:
            if not fn.endswith(".html"): continue
            fp=os.path.join(dirpath, fn)
            text=open(fp, encoding="utf-8").read()
            n=text.count(NEW_HOLIDAY_MARK)
            if not n: continue
            if n!=1:
                raise SystemExit(f"{fp}: expected one {NEW_HOLIDAY_MARK}, found {n}")
            lead_at=text.find("lead-offer")
            mark_at=text.find(NEW_HOLIDAY_MARK)
            if lead_at<0 or mark_at<lead_at:
                raise SystemExit(f"{fp}: new holiday links are not under the lead Buy button")
            rel=os.path.relpath(fp, OUT).replace(os.sep,"/")
            if rel=="index.html":
                today=[(slug, by[slug]) for slug in _DEC3_GIFTS+_NOV23_GIFTS+("christmas-cologne-gifts-for-dad-under-100","perfume-gifts-for-wife-under-100","cologne-gifts-for-husband-under-100","cologne-gifts-for-boyfriend-under-100","best-selling-fragrance-deals-this-week","paco-rabanne-christmas-gifts","1-million-christmas-cologne-deals","best-selling-cologne-gifts-black-friday","black-friday-best-selling-perfume-gifts") if slug in by and not gift_noindex(slug)]
                use=("<p class='chips'>"+"".join(f"<a href='{PREFIX}/gifts/{slug}/'>{e(title)}</a>" for slug, title in today)+"</p>") if today else ""
            else:
                use=block
            open(fp, "w", encoding="utf-8").write(text.replace(NEW_HOLIDAY_MARK, use, 1))
            found+=1
    if found!=4:
        raise SystemExit(f"new holiday links: expected the mark on 4 hubs, found {found}")
    if len(pairs)<3:
        raise SystemExit(f"new holiday links: only {len(pairs)} pages were built")
    print(f"new holiday links: {len(pairs)} pages under the lead Buy button on {found} hubs")
apply_top_holiday_links()
def render_bf_under_30():
    """Black Friday landing for checked bottles under $30. Not the Secret Santa gift list."""
    if not BF_U30:
        return
    rows=list(BF_U30)
    lo=lowest_deal(rows)
    if holiday_gift_on():
        title=fit([
            f"Buy Christmas Deals Under $30: From ${lo['price']:.2f}",
            f"Buy December Gifts Under $30: From ${lo['price']:.2f}",
        ])
        if len(title)>60 or "under $30" not in title.lower() or ("christmas" not in title.lower() and "december" not in title.lower()):
            raise SystemExit(f"{BF_U30_PATH}: title is {len(title)} chars or misses Christmas ({title})")
    else:
        title=fit([
            f"Buy Black Friday Deals Under $30 Now: From ${lo['price']:.2f}",
            f"Buy Black Friday Deals Under $30: From ${lo['price']:.2f}",
            f"Black Friday Deals Under $30: From ${lo['price']:.2f}",
        ])
        if len(title)>60 or "under $30" not in title.lower() or "black friday" not in title.lower():
            raise SystemExit(f"{BF_U30_PATH}: title is {len(title)} chars or misses a phrase ({title})")
    if title in TITLES:
        raise SystemExit(f"{BF_U30_PATH}: title collides ({title})")
    off=max((d.get("pct_off") or 0) for d in rows)
    price=f"${lo['price']:.2f}"
    when=f"{upd:%b %-d, %Y}"
    cands=[]
    if holiday_gift_on():
        cands+=[
            f"Buy Christmas fragrance gifts under $30 for December 2026 from {price}. {len(rows)} bottles. Prices checked {when}.",
            f"Buy December 2026 gifts under $30 from {price}. {len(rows)} bottles, up to {off}% off. Prices checked {when}.",
        ]
    cands+=[
        f"Shop now for Nov 27, 2026. Black Friday fragrance deals under $30: {len(rows)} bottles from {price}, up to {off}% off. Prices we already checked. Updated {when}.",
        f"Shop now for November 27, 2026. Black Friday deals under $30: {len(rows)} bottles from {price}, up to {off}% off. Buy now. Updated {when}.",
        f"Buy Black Friday fragrance deals under $30. {len(rows)} bottles from {price}, up to {off}% off. Updated {when}.",
        f"Shop Black Friday 2026 deals under $30: {len(rows)} bottles from {price}, up to {off}% off. Updated {when}.",
    ]
    desc=next((c for c in cands if 70<=len(c)<=160), None)
    if not desc:
        raise SystemExit(f"{BF_U30_PATH}: meta does not fit ({[len(c) for c in cands]})")
    h1="Christmas fragrance gifts under $30" if holiday_gift_on() else "Black Friday fragrance deals under $30"
    if holiday_gift_on():
        intro=("Past event. Black Friday 2026 ended November 27 and Cyber Monday 2026 ended November 30. This archive lists every single bottle we checked under $30, largest discount first. "
               "The same bottles are Christmas and December gifts. "
               "Men's cologne, women's perfume, and unisex bottles are in one list. ")
    else:
        intro=("Shop now for Black Friday 2026 on November 27. This page is every single bottle we checked under $30, largest discount first. "
           "Cyber Monday 2026 is November 30. "
           "Men's cologne, women's perfume, and unisex bottles are in one list. "
           "Secret Santa fragrances under $30 is the same budget sorted by the lowest price, for a gift exchange. "
           "Best fragrance deals under $30 ranks that budget by price per ounce. "
           "This page does not invent a Black Friday sale price. "
           "Prices are current and checked daily. Black Friday prices may change.")
    faqs=[
     ("When is Black Friday 2026?",
      "Black Friday 2026 is Friday, November 27, 2026, the day after Thanksgiving."),
     ("Are these separate Black Friday prices?",
      f"No. Each price is the current price we checked. A bottle at $30 or more drops off on the next rebuild. Last updated {bf_when}."),
     ("How is this different from Secret Santa fragrances under $30?",
      "Secret Santa fragrances under $30 lists the same kind of regular bottle, lowest price first, as a gift-exchange list. This page is the Black Friday list, largest discount first. Minis stay on the stocking-stuffer pages."),
     ("What is the lowest price on this page?",
      f"The lowest price we checked is ${lo['price']:.2f} for {fullname(lo)} ({sz(lo['size'])}) at {lo['retailer']}. {len(rows)} bottles are under $30. That price is the one we checked, not a separate Black Friday price."),
    ]
    use_sid("bfcm", "under-30")
    related_bits=[
        (BF_PATH, "Black Friday fragrance deals"),
        ("/gifts/secret-santa-fragrances-under-30/", "Secret Santa fragrances under $30"),
        ("/best/fragrance-deals-under-30/", "Best fragrance deals under $30"),
        ("/gifts/stocking-stuffer-fragrances/", "Fragrance stocking stuffers under $25"),
    ]
    if os.path.isfile(f"{OUT}/gifts/christmas-fragrance-gifts-under-30/index.html"):
        related_bits.append(("/gifts/christmas-fragrance-gifts-under-30/", "Christmas fragrance gifts under $30"))
    if CM_ROWS:
        related_bits.insert(1, (CM_PATH, "Cyber Monday fragrance deals"))
    related="<p class='chips'>"+"".join(f"<a href='{PREFIX}{href}'>{e(label)}</a>" for href, label in related_bits)+"</p>"
    top, rest_html=fold_offer(lead_offer(rows), intro, gift_table(rows))
    _u30_archive=sale_archive_noindex(BF_U30_PATH.strip("/")+"/index.html")
    page(BF_U30_PATH.strip("/")+"/index.html", title, desc,
     f"{archive_note('bf')}<h1>{e(h1)}</h1><p class='sub'>Last updated {e(bf_when)}. Checked {e(upd_h)}.</p>{top}{related}{gift_nav()}{rest_html}{GIFT_DISC}{faqhtml(faqs)}{BREVO_FORM}<p class='meta'>Prices are current and checked daily. Black Friday prices may change. We do not invent a price or a photo, and we do not list testers, decants, or Amazon.</p>",
     [itemlist(rows, h1), faqld(faqs)], image="/media/pins/holiday-fragrance-gifts.png", feed=not _u30_archive, index=not _u30_archive, robots="noindex,follow" if _u30_archive else None, canonical=archive_canonical(BF_U30_PATH.strip("/")+"/index.html"))
    KW.append("black friday fragrance deals under $30")
    text=open(f"{OUT}/{BF_U30_PATH.strip('/')}/index.html", encoding="utf-8").read()
    if text.count('<article class="card">')!=len(rows):
        raise SystemExit(f"{BF_U30_PATH}: card count is not {len(rows)}")
    if "lead-offer" not in text or f"checked {e(upd_h)}" not in text:
        raise SystemExit(f"{BF_U30_PATH}: missing the above-the-fold price or the checked stamp")
    blocks=[]
    for raw in re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, re.S):
        blocks.append(json.loads(raw))
    if not any(b.get("@type")=="FAQPage" for b in blocks if isinstance(b, dict)):
        raise SystemExit(f"{BF_U30_PATH}: missing FAQPage")
    if not any(b.get("@type")=="ItemList" for b in blocks if isinstance(b, dict)):
        raise SystemExit(f"{BF_U30_PATH}: missing ItemList")
    print(f"black friday under $30 {BF_U30_PATH}: {len(rows)} bottles, from ${lo['price']:.2f}")
render_bf_under_30()
def _seasonal_hub_links():
    """Every built black-friday, cyber-monday, christmas, stocking, and holiday gift page."""
    found=[]; seen=set()
    def add(href, label):
        href=href if href.endswith("/") else href+"/"
        if href in seen or href==BF_HUB_PATH: return
        rel=href.strip("/")
        fp=f"{OUT}/index.html" if rel=="" else f"{OUT}/{rel}/index.html"
        if not os.path.isfile(fp): return
        seen.add(href)
        found.append((href, label))
    add("/gifts/", "Holiday gift guides")
    root=[]
    for name in sorted(os.listdir(OUT)):
        if not os.path.isdir(f"{OUT}/{name}"): continue
        low=name.lower()
        if name=="black-friday": continue
        if "black-friday" in low or "cyber-monday" in low:
            root.append(name)
    for name in root:
        add(f"/{name}/", _page_h1(f"{name}/index.html"))
    keys=("black-friday","black friday","cyber-monday","cyber monday","christmas","stocking","holiday")
    for slug, title in GIFT_SUBPAGES:
        if gift_noindex(slug): continue
        blob=f"{slug} {title}".lower()
        if any(k in blob for k in keys):
            add(f"/gifts/{slug}/", title)
    return found
def _band_picks(rows, limit=8):
    """Bottles that have sold, then the steepest discounts. The lowest price in the band stays."""
    if not rows: return []
    by_off=sorted(rows, key=lambda d:(-(d.get("pct_off") or 0), d["price"], d["id"]))
    cheapest=min(rows, key=lambda d:(d["price"], -(d.get("pct_off") or 0), d["id"]))
    if len(rows)<=limit:
        return pin_proven(by_off)
    pinned=_fold_pins(by_off, _PROVEN_GRID)
    picked=[]
    seen=set()
    def add(d):
        key=(d.get("id"), d.get("size"))
        if key in seen or len(picked)>=limit: return
        seen.add(key)
        picked.append(d)
    for d in pinned: add(d)
    for d in by_off: add(d)
    cheap_key=(cheapest.get("id"), cheapest.get("size"))
    if cheap_key not in seen and picked:
        for i in range(len(picked)-1, -1, -1):
            if picked[i] not in pinned:
                picked[i]=cheapest
                break
    return picked
BF_BRAND_MIN=3
BF_BRAND_REGISTRY=f"{ROOT}/data/bf_brand_pages.json"
BF_BRAND_PAGES=[]
_BANNED_STORES=("amazon","ebay","walmart","nordstrom","sephora")
def bf_brand_visibility(count):
    """Index a brand page at 3 priced bottles. Below that, keep the URL and noindex it."""
    return "index" if isinstance(count, int) and not isinstance(count, bool) and count>=BF_BRAND_MIN else "noindex"
def bf_banned_store(d):
    blob=gift_blob(d)
    host=(urllib.parse.urlparse(d.get("url") or "").hostname or "").lower()
    return any(bad in blob or bad in host for bad in _BANNED_STORES)
def bf_priced_bottle(d):
    """One in-stock bottle priced at an approved store. Sets stay off."""
    if not gift_ok(d) or is_gift_set(d): return False
    if d.get("retailer") not in merchants.AFFILIATE_COMMISSION: return False
    if bf_banned_store(d): return False
    return True
def bf_collect_bottles():
    """Checked deals plus single-bottle minis. A gift set is not a bottle. One id is kept once."""
    rows=[]; seen=set()
    pool=list(deals)+[g for g in (D.get("gifts") or []) if g.get("kind")=="mini"]
    for d in pool:
        if not bf_priced_bottle(d): continue
        key=(d.get("id"), sz(d.get("size") or "")) if d.get("id") else (canon(d.get("brand") or ""), d.get("name"), sz(d.get("size") or ""), d.get("retailer"))
        if key in seen: continue
        seen.add(key)
        rows.append(d)
    grouped={}
    for d in rows:
        grouped.setdefault(canon(d["brand"]), []).append(d)
    for b in grouped:
        grouped[b]=by_price(grouped[b])
    return grouped
def _load_bf_brand_registry():
    if not os.path.isfile(BF_BRAND_REGISTRY): return []
    data=json.load(open(BF_BRAND_REGISTRY, encoding="utf-8"))
    pages=data.get("pages") if isinstance(data, dict) else None
    if not isinstance(pages, list):
        raise SystemExit(f"{BF_BRAND_REGISTRY}: expected a pages list")
    out=[]; seen=set()
    for item in pages:
        if not isinstance(item, dict): continue
        slug_s=(item.get("slug") or "").strip()
        brand=(item.get("brand") or "").strip()
        if not slug_s or not brand or slug_s in seen: continue
        seen.add(slug_s)
        out.append({"slug":slug_s,"brand":brand})
    return out
def _save_bf_brand_registry(pages):
    payload={"pages":sorted(pages, key=lambda item: item["slug"])}
    text=json.dumps(payload, indent=2)+"\n"
    prev=open(BF_BRAND_REGISTRY, encoding="utf-8").read() if os.path.isfile(BF_BRAND_REGISTRY) else ""
    if text!=prev:
        open(BF_BRAND_REGISTRY, "w", encoding="utf-8").write(text)
def _uniq_names(rows):
    seen=[]
    for d in rows:
        name=d.get("name") or fullname(d)
        if name not in seen: seen.append(name)
    return seen
def _join_names(names):
    names=[n for n in names if n]
    if not names: return ""
    if len(names)==1: return names[0]
    if len(names)==2: return f"{names[0]} and {names[1]}"
    return ", ".join(names[:-1])+", and "+names[-1]
def _size_at(d):
    size=sz(d.get("size") or "")
    return f"{size} at {d['retailer']}" if size else d["retailer"]
def _money_row(d):
    return f"${d['price']:.2f} for {d['name']} ({_size_at(d)})"
def _other_names(rows):
    ends={rows[0]["name"], rows[-1]["name"]}
    out=[]
    for d in rows:
        if d["name"] in ends or d["name"] in out: continue
        out.append(d["name"])
    return out
def _multi_size_sentence(rows):
    bits=[]
    for name in _uniq_names(rows):
        sizes=[sz(d.get("size") or "") for d in rows if d["name"]==name and sz(d.get("size") or "")]
        if len(sizes)>1:
            bits.append(f"{name} in {_join_names(sizes)}")
    if not bits: return ""
    verb="is" if len(bits)==1 else "are"
    return f"{_join_names(bits)} {verb} the same fragrance in more than one size."
def bf_brand_intro(brand, rows):
    """Names and the checked range, in a sentence shaped for this house. No price is typed in."""
    lo, hi=rows[0], rows[-1]
    others=_other_names(rows)
    men=_uniq_names([d for d in rows if d.get("gender")=="men"])
    women=_uniq_names([d for d in rows if d.get("gender")=="women"])
    if brand=="Versace" and men and women:
        first=(f"Versace's men's bottles are {_join_names(men)}, and the women's perfumes are {_join_names(women)}, "
               f"from {_money_row(lo)} to {_money_row(hi)}.")
    elif brand=="Burberry":
        mid=(f" In between are {_join_names(others)}." if others else "")
        first=(f"Burberry runs from {_money_row(lo)} to {_money_row(hi)}.{mid}")
        if any(d.get("gender")=="men" and "touch" in d["name"].lower() for d in rows) and any(d.get("gender")=="women" and "touch" in d["name"].lower() for d in rows):
            first=first+" Touch cologne and Touch perfume are both priced."
    elif brand=="Calvin Klein":
        first=(f"Calvin Klein runs from {_money_row(lo)} to {_money_row(hi)}, "
               f"across {_join_names(_uniq_names(rows))}.")
    elif brand=="Azzaro":
        mid=(f" {_join_names(others)} are the bottles between them." if others else "")
        first=(f"The house cologne is the Azzaro low, {_money_row(lo)}; {hi['name']} is the high, {_money_row(hi)}.{mid}")
    elif brand=="Hugo Boss":
        bits=[f"{d['name']} at ${d['price']:.2f} for {_size_at(d)}" for d in rows]
        first=f"Hugo Boss has {len(rows)} checked bottles: {_join_names(bits)}."
    elif brand=="Valentino":
        bits=[f"{d['name']} at ${d['price']:.2f} ({_size_at(d)})" for d in rows]
        first=f"Valentino's checked bottles are {_join_names(bits)}."
        if women and men:
            first=first+" "+f"{_join_names(women)} is the women's perfume, and {_join_names(men)} are the men's colognes."
    else:
        first=(f"{brand}'s checked bottles are {_join_names(_uniq_names(rows))}, "
               f"from {_money_row(lo)} to {_money_row(hi)}.")
    extra=_multi_size_sentence(rows)
    note="Prices are current and checked daily. Black Friday prices may change. This page rebuilds with the daily refresh."
    text=re.sub(r"\s+"," ", first).strip()
    if not text.endswith("."): text+="."
    if extra: text+=" "+extra
    return text+" "+note
def bf_brand_desc(brand, rows):
    lo, hi=rows[0], rows[-1]
    price=f"${lo['price']:.2f}"
    n=len(rows)
    cands=[
        f"Shop {brand} Black Friday deals from {price}. {n} checked bottles, {lo['name']} to {hi['name']}. Buy before November 27, 2026.",
        f"Buy {brand} Black Friday deals from {price}. {lo['name']} is the low of {n} bottles. Checked daily for November 27, 2026.",
        f"Shop {brand} Black Friday deals from {price}. {n} bottles through {hi['name']}. Buy before November 27, 2026.",
        f"Buy {brand} for Black Friday from {price}. {n} checked bottles. Prices may change. Updated {bf_when}.",
    ]
    desc=next((c for c in cands if 70<=len(c)<=160 and price in c and brand in c and "black friday" in c.lower()), None)
    if not desc:
        raise SystemExit(f"/black-friday/{bslug(brand)}/: meta does not fit ({[len(c) for c in cands]})")
    return desc
def bf_brand_intent_taken(brand, slug_s):
    """A different URL whose title or h1 already targets this brand's Black Friday query."""
    brand_l=brand.lower()
    own=f"black-friday/{slug_s}/index.html"
    for dirpath, _, files in os.walk(OUT):
        for fn in files:
            if not fn.endswith(".html"): continue
            rel=os.path.relpath(os.path.join(dirpath, fn), OUT).replace(os.sep, "/")
            if rel==own: continue
            text=open(os.path.join(dirpath, fn), encoding="utf-8").read()
            title_m=re.search(r"<title>(.*?)</title>", text, re.S)
            h1_m=re.search(r"<h1>(.*?)</h1>", text, re.S)
            blob=html.unescape(re.sub(r"<[^>]+>","", (title_m.group(1) if title_m else "")+" "+(h1_m.group(1) if h1_m else ""))).lower()
            if brand_l in blob and "black friday" in blob:
                return rel
    return None
def bf_brand_page_links(brand, rows):
    slug_s=bslug(brand)
    links=[(BF_HUB_PATH, "Black Friday hub")]
    if os.path.isfile(f"{OUT}/brands/{slug_s}/index.html"):
        links.append((f"/brands/{slug_s}/", f"{brand} deals"))
    seen=set()
    for d in rows:
        href=fragrance_href(d)
        if not href: continue
        path=href[len(PREFIX):] if PREFIX and href.startswith(PREFIX) else href
        if not path.startswith("/"): path="/"+path
        if path in seen: continue
        seen.add(path)
        links.append((path, fullname(d)))
    for href, label in {
        "Jean Paul Gaultier": (
            ("/gifts/le-male-le-parfum-or-elixir/", "Le Male Le Parfum or Elixir"),
            ("/best/le-male-le-parfum-deal/", "Le Male Le Parfum deal"),
            ("/best/jazz-club-deal/", "Jazz Club deal"),
            ("/jean-paul-gaultier-le-male-deals/", "Le Male deals"),
            ("/gifts/le-male-christmas-gifts/", "Le Male cologne gifts"),
            ("/gifts/cologne-gifts-for-husband-under-100/", "Cologne gifts for husband under $100"),
            ("/gifts/cologne-gifts-for-boyfriend-under-100/", "Cologne gifts for boyfriend under $100"),
            ("/gifts/best-selling-fragrance-deals-this-week/", "Best-selling fragrance deals this week"),
            ("/gifts/famous-fragrance-gifts-under-100/", "Famous fragrance gifts under $100"),
            ("/gifts/best-selling-cologne-gifts-black-friday/", "Best-selling cologne gifts for Black Friday"),
        ),
        "Maison Margiela": (
            ("/gifts/afternoon-delight-good-girl-gift/", "Afternoon Delight, Good Girl, and La Vie Est Belle"),
            ("/best/afternoon-delight-deal/", "Afternoon Delight deal"),
            ("/best/jazz-club-deal/", "Jazz Club deal"),
            ("/gifts/replica-christmas-gifts/", "Replica Christmas gifts"),
            ("/gifts/best-selling-fragrance-deals-this-week/", "Best-selling fragrance deals this week"),
            ("/gifts/cologne-gifts-for-boyfriend-under-100/", "Cologne gifts for boyfriend under $100"),
            ("/gifts/famous-fragrance-gifts-under-100/", "Famous fragrance gifts under $100"),
            ("/gifts/best-selling-cologne-gifts-black-friday/", "Best-selling cologne gifts for Black Friday"),
            ("/gifts/black-friday-best-selling-perfume-gifts/", "Black Friday perfume gifts shoppers bought"),
        ),
        "Lancôme": (
            ("/gifts/la-vie-est-belle-black-friday-deal/", "La Vie Est Belle Black Friday deal"),
            ("/vs/la-vie-est-belle-vs-good-girl/", "Good Girl vs La Vie Est Belle"),
            ("/gifts/cyber-monday-womens-perfume-under-100/", "Cyber Monday women's perfume under $100"),
            ("/best/la-vie-est-belle-deal/", "La Vie Est Belle deal"),
            ("/gifts/la-vie-est-belle-christmas-gifts/", "La Vie Est Belle Christmas gifts"),
            ("/gifts/perfume-gifts-for-wife-under-100/", "Perfume gifts for wife under $100"),
            ("/gifts/best-selling-fragrance-deals-this-week/", "Best-selling fragrance deals this week"),
            ("/gifts/best-selling-womens-perfume-gifts-under-100/", "Best-selling women's perfume gifts under $100"),
            ("/gifts/famous-fragrance-gifts-under-100/", "Famous fragrance gifts under $100"),
            ("/gifts/black-friday-best-selling-perfume-gifts/", "Black Friday perfume gifts shoppers bought"),
        ),
        "Carolina Herrera": (
            ("/vs/la-vie-est-belle-vs-good-girl/", "Good Girl vs La Vie Est Belle"),
            ("/gifts/cyber-monday-womens-perfume-under-100/", "Cyber Monday women's perfume under $100"),
            ("/gifts/afternoon-delight-good-girl-gift/", "Afternoon Delight, Good Girl, and La Vie Est Belle"),
            ("/best/good-girl-deal/", "Good Girl deal"),
            ("/gifts/good-girl-perfume-gift-deals/", "Good Girl perfume gift deals"),
            ("/gifts/perfume-gifts-for-wife-under-100/", "Perfume gifts for wife under $100"),
            ("/gifts/best-selling-fragrance-deals-this-week/", "Best-selling fragrance deals this week"),
            ("/gifts/cologne-gifts-for-boyfriend-under-100/", "Cologne gifts for boyfriend under $100"),
            ("/gifts/best-selling-womens-perfume-gifts-under-100/", "Best-selling women's perfume gifts under $100"),
            ("/gifts/famous-fragrance-gifts-under-100/", "Famous fragrance gifts under $100"),
            ("/gifts/black-friday-best-selling-perfume-gifts/", "Black Friday perfume gifts shoppers bought"),
        ),
        "Calvin Klein": (
            ("/best/ck-free-deal/", "CK Free deal"),
            ("/gifts/calvin-klein-christmas-fragrance-deals/", "Calvin Klein Christmas fragrance deals"),
            ("/gifts/black-friday-calvin-klein-under-30/", "Black Friday Calvin Klein under $30"),
        ),
        "Valentino": (
            ("/best/donna-born-in-roma-deal/", "Donna Born in Roma deal"),
        ),
        "Paco Rabanne": (
            ("/best/invictus-deal/", "Invictus deal"),
            ("/gifts/paco-rabanne-christmas-gifts/", "Paco Rabanne Christmas gifts"),
            ("/gifts/1-million-christmas-cologne-deals/", "1 Million Christmas cologne deals"),
            ("/gifts/cologne-gifts-for-husband-under-100/", "Cologne gifts for husband under $100"),
            ("/gifts/cologne-gifts-for-boyfriend-under-100/", "Cologne gifts for boyfriend under $100"),
            ("/gifts/best-selling-fragrance-deals-this-week/", "Best-selling fragrance deals this week"),
            ("/gifts/best-selling-cologne-gifts-black-friday/", "Best-selling cologne gifts for Black Friday"),
        ),
        "Giorgio Armani": (
            ("/best/acqua-di-gio-deal/", "Acqua di Gio deal"),
            ("/gifts/best-selling-cologne-gifts-black-friday/", "Best-selling cologne gifts for Black Friday"),
        ),
    }.get(brand, ()):
        rel=href.strip("/")+"/index.html"
        if os.path.isfile(f"{OUT}/{rel}") and href not in {h for h,_ in links}:
            links.append((href, label))
    html_s="<p class='chips'>"+"".join(f"<a href='{PREFIX}{href}'>{e(label)}</a>" for href, label in links)+"</p>"
    return html_s, links
def _link_brand_page_to_bf(brand, slug_s):
    """The evergreen brand page points at the Black Friday list while that list is indexable."""
    fp=f"{OUT}/brands/{slug_s}/index.html"
    if not os.path.isfile(fp): return
    text=open(fp, encoding="utf-8").read()
    needle=f"<h1>{e(brand)} deals</h1>"
    chip=f"<p class='chips'><a href='{PREFIX}/black-friday/{slug_s}/'>{e(brand)} Black Friday deals</a></p>"
    if needle not in text:
        raise SystemExit(f"brands/{slug_s}/: missing the h1 for the Black Friday link")
    if chip not in text:
        open(fp, "w", encoding="utf-8").write(text.replace(needle, needle+chip, 1))
def _rows_for_bf_entry(entry, grouped):
    brand=entry["brand"]
    if brand in grouped: return brand, grouped[brand]
    for b, rows in grouped.items():
        if bslug(b)==entry["slug"]: return b, rows
    return brand, []
def _check_bf_brand_copy(brand, rows, intro):
    prices={f"${d['price']:.2f}" for d in rows}
    mentioned=set(re.findall(r"\$\d+\.\d{2}", intro))
    if not mentioned or not mentioned<=prices:
        raise SystemExit(f"{brand}: intro uses a price that is not on the page ({mentioned-prices})")
    if f"${rows[0]['price']:.2f}" not in intro or f"${rows[-1]['price']:.2f}" not in intro:
        raise SystemExit(f"{brand}: intro is missing the low or high price")
    hits=[name for name in _uniq_names(rows) if name in intro]
    if len(_uniq_names(rows))>=2 and len(hits)<2:
        raise SystemExit(f"{brand}: intro names fewer than two bottles ({hits})")
def bf_brand_shop_html():
    shown=[p for p in BF_BRAND_PAGES if p["index"] and p.get("lo") is not None]
    if not shown: return ""
    tiles=[]
    for p in sorted(shown, key=lambda item: item["brand"].lower()):
        tiles.append(
            f"<a class='brand-tile' href='{PREFIX}/black-friday/{p['slug']}/'>"
            f"<div class='brand'>{e(p['brand'])}</div>"
            f"<div class='nm'>Black Friday deals</div>"
            f"<div class='price'>From ${p['lo']:.2f}</div>"
            f"<div class='meta'>{p['count']} bottles</div></a>")
    return ("<section class='box' id='shop-by-brand'><h2 style='margin-top:0'>Shop by brand</h2>"
            "<div class='brand-grid'>"+"".join(tiles)+"</div></section>")
def _render_one_bf_brand(spec):
    brand, slug_s, rows, index=spec["brand"], spec["slug"], spec["rows"], spec["index"]
    h1=f"{brand} Black Friday deals"
    link_rows=rows
    links_html, link_pairs=bf_brand_page_links(brand, link_rows)
    if not rows:
        title=f"{brand} Black Friday Deals 2026"
        if len(title)>60: raise SystemExit(f"/black-friday/{slug_s}/: empty title is {len(title)} chars")
        desc=(f"{brand} Black Friday deals. None of the bottles we checked today are this brand at "
              f"Perfumania, FragranceShop, FragranceNet, eCosmetics, or HottPerfume. See the Black Friday hub for priced bottles.")
        if not 70<=len(desc)<=160:
            desc=f"{brand} Black Friday deals. No checked bottle at those stores today. See the Black Friday hub."
        use_sid("bfcm", slug_s)
        page(f"black-friday/{slug_s}/index.html", title, desc,
             f"<h1>{e(h1)}</h1><p>None of the bottles we checked today are {e(brand)} at Perfumania, FragranceShop, FragranceNet, eCosmetics, or HottPerfume.</p>{links_html}{GIFT_DISC}",
             index=False, feed=False, robots="noindex,follow", image="/media/pins/holiday-fragrance-gifts.png")
        print(f"black friday brand /black-friday/{slug_s}/: 0 bottles, noindex")
        return
    for d in rows:
        if d.get("retailer") not in merchants.AFFILIATE_COMMISSION or is_gift_set(d):
            raise SystemExit(f"{brand}: {d.get('id')} is not an approved-store bottle")
    lo, hi=rows[0], rows[-1]
    title=f"{brand} Black Friday Deals 2026: From ${lo['price']:.2f}"
    if len(title)>60 or f"From ${lo['price']:.2f}" not in title or "Black Friday Deals 2026" not in title:
        raise SystemExit(f"/black-friday/{slug_s}/: title is {len(title)} chars ({title})")
    if title in TITLES:
        raise SystemExit(f"/black-friday/{slug_s}/: title collides ({title})")
    desc=bf_brand_desc(brand, rows)
    intro=bf_brand_intro(brand, rows)
    _check_bf_brand_copy(brand, rows, intro)
    faqs=[
        ("When is Black Friday 2026?",
         "Black Friday 2026 is Friday, November 27, 2026. Cyber Monday 2026 is Monday, November 30."),
        ("Are these separate Black Friday prices?",
         f"No. The lowest {brand} price we checked is ${lo['price']:.2f} for {fullname(lo)} ({sz(lo.get('size') or '')}) at {lo['retailer']}. Last updated {bf_when}."),
        ("Which bottles are on this page?",
         f"{len(rows)} {brand} bottles, from ${lo['price']:.2f} for {lo['name']} to ${hi['price']:.2f} for {hi['name']}, sorted by the price we checked."),
    ]
    use_sid("bfcm", slug_s)
    related=_related_html(brand, rows)
    top, rest_html=fold_offer(lead_offer(rows), intro, gift_table(rows))
    listed=index and not sale_archive_expired()
    thin="" if index else "<p>Fewer than 3 bottles are priced for this brand today, so this page is not in the sitemap.</p>"
    page(f"black-friday/{slug_s}/index.html", title, desc,
         f"<h1>{e(h1)}</h1><p class='sub'>Last updated {e(bf_when)}. Checked {e(upd_h)}.</p>{top}{links_html}{rest_html}{thin}{related}{GIFT_DISC}{faqhtml(faqs)}{BREVO_FORM}<p class='meta'>Prices and photos come from the deals we already checked. We do not invent a price or a photo, and we do not list testers, decants, gift sets, or Amazon.</p>",
         [itemlist(rows, h1), faqld(faqs)],
         index=listed, feed=listed, robots=None if listed else "noindex,follow",
         image="/media/pins/holiday-fragrance-gifts.png")
    KW.append(f"{brand.lower()} black friday deals")
    text=open(f"{OUT}/black-friday/{slug_s}/index.html", encoding="utf-8").read()
    if f"<title>{e(title)}</title>" not in text:
        raise SystemExit(f"/black-friday/{slug_s}/: title was rewritten ({title})")
    if text.count('<article class="card">')!=len(rows):
        raise SystemExit(f"/black-friday/{slug_s}/: card count is not {len(rows)}")
    got=re.findall(r'<article class="card">.*?<span class="price">\$(\d+\.\d{2})</span>', text, re.S)
    expect=[f"{d['price']:.2f}" for d in rows]
    if got!=expect:
        raise SystemExit(f"/black-friday/{slug_s}/: cards are not sorted by price ({got})")
    if "lead-offer" not in text or f"Buy at {e(lo['retailer'])}" not in text:
        raise SystemExit(f"/black-friday/{slug_s}/: missing the lead Buy button")
    for href, label in link_pairs:
        if f"<a href='{PREFIX}{href}'>{e(label)}</a>" not in text:
            raise SystemExit(f"/black-friday/{slug_s}/: missing link {label} {href}")
    if listed and 'content="noindex' in text:
        raise SystemExit(f"/black-friday/{slug_s}/: indexable page is noindex")
    if not listed and 'content="noindex' not in text:
        raise SystemExit(f"/black-friday/{slug_s}/: thin page is missing noindex")
    state="index" if listed else "noindex"
    print(f"black friday brand /black-friday/{slug_s}/: {len(rows)} bottles, from ${lo['price']:.2f}, title {len(title)} chars, {state}")
def render_bf_brand_pages():
    """One /black-friday/<brand>/ page per house with 3 priced bottles, plus a noindex shell if it later falls short."""
    global BF_BRAND_PAGES
    if bf_brand_visibility(2)!="noindex" or bf_brand_visibility(3)!="index" or bf_brand_visibility(0)!="noindex":
        raise SystemExit("brand Black Friday minimum rule drifted")
    grouped=bf_collect_bottles()
    registry=_load_bf_brand_registry()
    registered={item["slug"] for item in registry}
    planned=[]; used=set()
    for brand in sorted(grouped, key=lambda b: b.lower()):
        rows=grouped[brand]
        if len(rows)<BF_BRAND_MIN: continue
        slug_s=bslug(brand)
        if not slug_s or slug_s in used:
            raise SystemExit(f"bad Black Friday slug for {brand}")
        if slug_s not in registered:
            taken=bf_brand_intent_taken(brand, slug_s)
            if taken:
                print(f"SKIP /black-friday/{slug_s}/: {taken} already covers {brand} Black Friday")
                continue
        used.add(slug_s)
        planned.append({"brand":brand,"slug":slug_s,"rows":rows,"index":True})
    for entry in registry:
        if entry["slug"] in used: continue
        brand, rows=_rows_for_bf_entry(entry, grouped)
        planned.append({"brand":brand,"slug":entry["slug"],"rows":rows,"index":False})
        used.add(entry["slug"])
    intros=[]; descs=[]
    BF_BRAND_PAGES=[]
    saved=[]; seen_save=set()
    for entry in registry:
        if entry["slug"] in seen_save: continue
        saved.append({"slug":entry["slug"],"brand":entry["brand"]})
        seen_save.add(entry["slug"])
    for spec in planned:
        if spec["index"]:
            intro=bf_brand_intro(spec["brand"], spec["rows"])
            desc=bf_brand_desc(spec["brand"], spec["rows"])
            if intro in intros:
                raise SystemExit(f"{spec['brand']}: intro matches another brand page")
            if desc in descs:
                raise SystemExit(f"{spec['brand']}: meta description matches another brand page")
            intros.append(intro); descs.append(desc)
        _render_one_bf_brand(spec)
        if spec["index"]:
            _link_brand_page_to_bf(spec["brand"], spec["slug"])
        BF_BRAND_PAGES.append({
            "brand":spec["brand"], "slug":spec["slug"], "index":spec["index"],
            "count":len(spec["rows"]), "lo":spec["rows"][0]["price"] if spec["rows"] else None,
        })
        if spec["index"] and spec["slug"] not in seen_save:
            saved.append({"slug":spec["slug"],"brand":spec["brand"]})
            seen_save.add(spec["slug"])
    _save_bf_brand_registry(saved)
    print(f"black friday brands: {sum(1 for p in BF_BRAND_PAGES if p['index'])} indexable pages")
    apply_bf_brand_gender_rows()
def apply_bf_brand_gender_rows():
    """Compact Black Friday brand links on /men/ and /women/, only for houses that have that gender.

    Brand pages and their /black-friday/<brand>/ pages already point at each other when both exist.
    This check keeps that pair, and it refuses a link to a page this build did not write.
    """
    grouped=bf_collect_bottles()
    indexable=[p for p in BF_BRAND_PAGES if p["index"]]
    for gender in ("men","women"):
        rel=f"{gender}/index.html"
        fp=f"{OUT}/{rel}"
        text=open(fp, encoding="utf-8").read()
        if text.count(BF_BRAND_ROW_MARK)!=1:
            raise SystemExit(f"{rel}: expected one Black Friday brand row mark")
        links=[]
        for p in sorted(indexable, key=lambda item: item["brand"].lower()):
            rows=grouped.get(p["brand"]) or []
            if not any(d.get("gender")==gender for d in rows): continue
            href=f"/black-friday/{p['slug']}/"
            if not os.path.isfile(f"{OUT}/black-friday/{p['slug']}/index.html"):
                raise SystemExit(f"/{gender}/: {href} was not built")
            links.append((href, f"{p['brand']} Black Friday"))
        if len(links)<4:
            raise SystemExit(f"/{gender}/: Black Friday by brand has {len(links)} houses")
        chips="".join(f"<a href='{PREFIX}{href}'>{e(label)}</a>" for href, label in links)
        block=f"<section class='box'><h2 style='margin-top:0'>Black Friday by brand</h2><div class='chips'>{chips}</div></section>"
        text=text.replace(BF_BRAND_ROW_MARK, block, 1)
        open(fp, "w", encoding="utf-8").write(text)
        text=open(fp, encoding="utf-8").read()
        card_at=text.find('<article class="card">')
        if text.find("lead-offer")>card_at or text.find("Black Friday by brand")<card_at:
            raise SystemExit(f"{rel}: Black Friday by brand disturbed the lead Buy or the cards")
        if BF_BRAND_ROW_MARK in text:
            raise SystemExit(f"{rel}: Black Friday brand row mark is still in the page")
        for href, label in links:
            if f"<a href='{PREFIX}{href}'>{e(label)}</a>" not in text:
                raise SystemExit(f"{rel}: missing {label}")
        print(f"/{gender}/ Black Friday by brand: {len(links)} houses")
    linked=0
    for p in indexable:
        brand_fp=f"{OUT}/brands/{p['slug']}/index.html"
        bf_fp=f"{OUT}/black-friday/{p['slug']}/index.html"
        if not os.path.isfile(brand_fp):
            raise SystemExit(f"black-friday/{p['slug']}/ has no matching /brands/{p['slug']}/ page")
        brand=open(brand_fp, encoding="utf-8").read()
        bf=open(bf_fp, encoding="utf-8").read()
        if f"href='{PREFIX}/black-friday/{p['slug']}/'" not in brand:
            raise SystemExit(f"brands/{p['slug']}/: missing the link to its Black Friday page")
        if f"href='{PREFIX}/brands/{p['slug']}/'" not in bf:
            raise SystemExit(f"black-friday/{p['slug']}/: missing the link back to the brand page")
        linked+=1
    if linked<10:
        raise SystemExit(f"brand and Black Friday crosslinks: only {linked} pairs")
    print(f"brand Black Friday crosslinks: {linked} pairs, both directions")
def audit_bf_brand_pages():
    """Indexable brand pages are in the sitemap. A house under 3 bottles is not, and a previously published URL stays noindex."""
    sm=open(f"{OUT}/sitemap.xml", encoding="utf-8").read()
    hub=open(f"{OUT}/black-friday/index.html", encoding="utf-8").read()
    indexable=[p for p in BF_BRAND_PAGES if p["index"]]
    if not indexable:
        raise SystemExit("no indexable Black Friday brand pages")
    if "Shop by brand" not in hub or "id='shop-by-brand'" not in hub:
        raise SystemExit(f"{BF_HUB_PATH}: missing the Shop by brand grid")
    expired=sale_archive_expired()
    for p in BF_BRAND_PAGES:
        loc=f"{BASE}{PREFIX}/black-friday/{p['slug']}/"
        rel=f"black-friday/{p['slug']}/index.html"
        exists=os.path.isfile(f"{OUT}/{rel}")
        listed=f"<loc>{loc}</loc>" in sm
        href=f"href='{PREFIX}/black-friday/{p['slug']}/'"
        if p["index"] and not expired:
            if not exists or not listed:
                raise SystemExit(f"{loc} missing from the built site or the sitemap")
            if href not in hub or f"From ${p['lo']:.2f}" not in hub:
                raise SystemExit(f"{BF_HUB_PATH}: Shop by brand is missing {p['brand']} from ${p['lo']:.2f}")
        elif p["index"] and expired:
            if not exists:
                raise SystemExit(f"archive brand page was deleted: {loc}")
            if listed:
                raise SystemExit(f"expired brand page is still in the sitemap: {loc}")
            text=open(f"{OUT}/{rel}", encoding="utf-8").read()
            if 'content="noindex,follow"' not in text:
                raise SystemExit(f"{rel}: expected noindex,follow")
            if href not in hub or f"From ${p['lo']:.2f}" not in hub:
                raise SystemExit(f"{BF_HUB_PATH}: Shop by brand is missing {p['brand']} from ${p['lo']:.2f}")
        else:
            if not exists:
                raise SystemExit(f"thin brand page was deleted: {loc}")
            if listed:
                raise SystemExit(f"thin brand page is still in the sitemap: {loc}")
            text=open(f"{OUT}/{rel}", encoding="utf-8").read()
            if 'content="noindex' not in text:
                raise SystemExit(f"{rel}: expected noindex")
            if href in hub:
                raise SystemExit(f"{BF_HUB_PATH}: still links noindex {p['brand']}")
    grouped=bf_collect_bottles()
    for brand, rows in grouped.items():
        if len(rows)>=BF_BRAND_MIN: continue
        loc=f"{BASE}{PREFIX}/black-friday/{bslug(brand)}/"
        if f"<loc>{loc}</loc>" in sm:
            raise SystemExit(f"{brand} has {len(rows)} bottles and is still in the sitemap")
    print(f"black friday brand audit: {len(indexable)} in the sitemap, {sum(1 for p in BF_BRAND_PAGES if not p['index'])} noindex")
_HUB_FOLD_PINS=(
    "le male le parfum",
    "le male elixir",
    "ultra male",
    {"sku":"FS1191490"},
    {"sku":"FS190074"},
    {"brand":"lanc","name_is":"la vie est belle perfume","size":"3.4"},
    {"brand":"carolina","name_is":"good girl perfume","size":"2.7"},
    {"brand":"carolina","name_is":"good girl blush perfume","size":"2.7"},
    {"sku":"FS42082"},
    "afternoon delight",
    "free cologne",
)
def render_black_friday_hub():
    """One hub at /black-friday/. Prices and photos come from the deals already checked."""
    rows=[d for d in deals if gift_ok(d) and retailer_image(d) and not isinstance(d.get("price"), bool)]
    bands=[
        ("under-25", "Under $25", lambda d: d["price"]<25),
        ("25-50", "$25 to $50", lambda d: 25<=d["price"]<50),
        ("50-100", "$50 to $100", lambda d: 50<=d["price"]<100),
        ("100-up", "$100 and up", lambda d: d["price"]>=100),
    ]
    shown=[]; parts=[]
    for anchor, heading, pred in bands:
        band=_band_picks([d for d in rows if pred(d)])
        if band:
            blurb=f"{len(band)} checked deals in this band. Bottles shoppers have bought lead when their price is in this band. The rest are steepest discount first, and the lowest price in the band stays on the list."
            parts.append(f"<h2 id='{anchor}'>{e(heading)}</h2><p>{e(blurb)}</p>{gift_table(band)}")
            shown.extend(band)
        else:
            parts.append(f"<h2 id='{anchor}'>{e(heading)}</h2><p>None of the deals we checked today fall in this price band.</p>")
    if not shown:
        raise SystemExit(f"{BF_HUB_PATH}: no checked deals to list")
    shop=bf_brand_shop_html()
    if shop:
        parts.insert(0, shop)
    lo=lowest_deal(shown)
    price=f"${lo['price']:.2f}"
    if holiday_gift_on():
        title=fit([
            f"Buy Black Friday 2026 Archive: From {price}",
            f"Black Friday 2026 Archive: From {price}",
            f"Buy Black Friday Deals 2026: From {price}",
        ])
    else:
        title=fit([
            f"Buy Black Friday Deals 2026: From {price}",
            f"Black Friday Perfume & Cologne Deals 2026: From {price}",
            f"Black Friday Perfume & Cologne 2026: From {price}",
            f"Black Friday Deals 2026: From {price}",
        ])
    if len(title)>60 or "2026" not in title or f"From {price}" not in title or "black friday" not in title.lower():
        raise SystemExit(f"{BF_HUB_PATH}: title is {len(title)} chars or misses the price ({title})")
    if title in TITLES:
        raise SystemExit(f"{BF_HUB_PATH}: title collides ({title})")
    when=f"{upd:%b %-d, %Y}"
    off=max((d.get("pct_off") or 0) for d in shown)
    off_bit=f", up to {off}% off" if off else ""
    cands=[
        f"Buy Black Friday perfume and cologne from {price}. {len(shown)} bottles by price band. Prices checked {when}.",
        f"Buy Black Friday perfume and cologne deals from {price}. {len(shown)} bottles{off_bit}. Prices checked {when}.",
        f"Buy Black Friday deals from {price}. {len(shown)} checked bottles. Prices checked {when}.",
    ]
    desc=next((c for c in cands if 70<=len(c)<=160 and price in c and re.search(r"\b(Buy|Shop)\b", c)), None)
    if not desc:
        raise SystemExit(f"{BF_HUB_PATH}: meta description does not fit ({[len(c) for c in cands]})")
    h1="Black Friday 2026 has ended" if holiday_gift_on() else "Black Friday perfume and cologne deals"
    if holiday_gift_on():
        intro=("Past event. Black Friday 2026 ended November 27 and Cyber Monday 2026 ended November 30. "
               "This archive keeps the price bands from the daily check. Current Christmas and December gift deals are on the homepage. "
               "Le Male Le Parfum, La Vie Est Belle, Good Girl, and Afternoon Delight lead the band their checked price falls in. "
               "This is not a separate sale price. Prices are the ones we checked. ")
    else:
        intro=("Shop now for Black Friday 2026 on November 27. Cyber Monday 2026 is November 30. "
           "Le Male Le Parfum, La Vie Est Belle, Good Girl, Afternoon Delight, and Bubble Bath lead the band their checked price falls in. "
           "The rest of each band is the steepest discount we already checked, and the lowest price in the band stays on the list. "
           "This is not a separate Black Friday sale price. Prices are current and checked daily. Black Friday prices may change.")
    faqs=[
        ("When is Black Friday 2026?",
         "Black Friday 2026 is Friday, November 27, 2026. Cyber Monday 2026 is Monday, November 30."),
        ("Are these separate Black Friday prices?",
         f"No. Each price is one we already checked. The lowest on this page is {price} for {fullname(lo)} ({sz(lo['size'])}) at {lo['retailer']}. Last updated {when}."),
        ("How are the price bands chosen?",
         "Under $25, $25 to $50, $50 to $100, and $100 and up. A bottle is placed by the price we checked. Bottles shoppers have bought lead the band they fall in. Each band then keeps the steepest discounts and the lowest price in that band."),
        ("Where is the full list?",
         "The Black Friday fragrance, cologne, and perfume pages list every checked bottle. This page is the short list by price band, and it links the Christmas, Cyber Monday, stocking stuffer, and holiday gift pages."),
    ]
    related=_seasonal_hub_links()
    if len(related)<8:
        raise SystemExit(f"{BF_HUB_PATH}: only {len(related)} seasonal pages to link")
    related_html="<section class='box'><h2 style='margin-top:0'>Holiday and sale guides</h2><div class='chips'>"+"".join(f"<a href='{PREFIX}{href}'>{e(label)}</a>" for href, label in related)+"</div></section>"
    use_sid("bfcm", "hub")
    top, rest_html=fold_offer(lead_offer(shown)+proven_deal_links_html()+fs_fold_html(deals, _HUB_FOLD_PINS), intro, "".join(parts))
    _hub_archive=sale_archive_noindex("black-friday/index.html")
    page("black-friday/index.html", title, desc,
     f"{archive_note('bf')}<h1>{e(h1)}</h1><p class='sub'>Prices checked {e(when)}.</p>{top}{gift_nav(skip_hub=True)}{related_html}{rest_html}{GIFT_DISC}{faqhtml(faqs)}{BREVO_FORM}<p class='meta'>Prices and photos come from the deals we already checked. We do not invent a price or a photo, and we do not list testers, decants, or Amazon.</p>",
     [itemlist(shown, h1), faqld(faqs)], image="/media/pins/holiday-fragrance-gifts.png", feed=not _hub_archive, index=not _hub_archive, robots="noindex,follow" if _hub_archive else None, canonical=archive_canonical("black-friday/index.html"))
    KW.append("black friday perfume and cologne deals 2026")
    text=open(f"{OUT}/black-friday/index.html", encoding="utf-8").read()
    if text.count('<article class="card">')!=len(shown):
        raise SystemExit(f"{BF_HUB_PATH}: card count is not {len(shown)}")
    blocks=[]
    for raw in re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, re.S):
        blocks.append(json.loads(raw))
    lists_ld=[b for b in blocks if isinstance(b, dict) and b.get("@type")=="ItemList"]
    faqs_ld=[b for b in blocks if isinstance(b, dict) and b.get("@type")=="FAQPage"]
    if len(lists_ld)!=1 or len(lists_ld[0].get("itemListElement") or [])!=schema_count(shown):
        raise SystemExit(f"{BF_HUB_PATH}: ItemList length is not the verified-offer count {schema_count(shown)}")
    if len(faqs_ld)!=1:
        raise SystemExit(f"{BF_HUB_PATH}: expected one FAQPage")
    faq_blob=re.search(r"<h2 style='margin-top:0'>FAQ</h2>(.*?)</section>", text, re.S)
    shown_q=[(html.unescape(q), html.unescape(a)) for q,a in re.findall(r"<h3>(.*?)</h3><p>(.*?)</p>", faq_blob.group(1) if faq_blob else "", re.S)]
    ld_pairs=[(q["name"], (q.get("acceptedAnswer") or {}).get("text")) for q in faqs_ld[0].get("mainEntity") or []]
    if shown_q!=ld_pairs:
        raise SystemExit(f"{BF_HUB_PATH}: visible FAQ does not match FAQPage JSON-LD")
    for href, label in related:
        if f"<a href='{PREFIX}{href}'>{e(label)}</a>" not in text:
            raise SystemExit(f"{BF_HUB_PATH}: missing link {label} {href}")
    print(f"black friday hub {BF_HUB_PATH}: {len(shown)} bottles, from {price}, {len(related)} seasonal links")
_AFTER_CHRISTMAS_HUB="/after-christmas-fragrance-deals/"
_GIFT_CARD_VS=(
    ("/vs/prada-paradoxe-vs-good-girl/", "Prada Paradoxe vs Good Girl"),
    ("/vs/jadore-vs-ysl-libre/", "Dior J'adore vs YSL Libre"),
    ("/vs/ysl-y-intense-vs-sauvage-elixir/", "YSL Y Intense vs Dior Sauvage Elixir"),
    ("/vs/prada-paradoxe-vs-black-opium/", "Prada Paradoxe vs YSL Black Opium"),
    ("/vs/prada-paradoxe-vs-donna-born-in-roma/", "Prada Paradoxe vs Donna Born In Roma"),
    ("/vs/ysl-y-intense-vs-acqua-di-gio-profondo/", "YSL Y Intense vs Acqua di Gio Profondo"),
)
_SHARP_STORES=("FragranceShop","HottPerfume","Perfumania","eCosmetics")
def _hub_live_deal(d):
    """A checked sealed bottle we can list. Testers, excluded merchants, and Bright Crystal stay out."""
    if not isinstance(d, dict) or not early_gift_ok(d):
        return False
    if _excluded_bottle(d):
        return False
    blob=_deal_blob(d)
    if any(x in blob for x in ("gift set", "mini set", "coffret")):
        return False
    if d.get("retailer") not in merchants.AFFILIATE_COMMISSION:
        return False
    return True
def _hub_savings(d):
    was=d.get("was")
    price=d.get("price")
    if isinstance(was, bool) or isinstance(price, bool):
        return 0.0
    if not isinstance(was, (int, float)) or not isinstance(price, (int, float)):
        return 0.0
    return max(0.0, float(was)-float(price))
def _scentdeals_offer_on():
    """HottPerfume reader code while config/hott_coupon say it is active."""
    return _hott_coupon()
def _hott_store_price(d):
    """Checked HottPerfume price for this bottle, or None. Does not open a store URL."""
    if not isinstance(d, dict):
        return None
    if d.get("retailer")=="HottPerfume":
        try:
            price=float(d.get("price"))
        except (TypeError, ValueError):
            return None
        return price if price>0 else None
    nodes=[]
    for comp in d.get("comps") or []:
        nodes.append(comp)
    also=d.get("also")
    if isinstance(also, list):
        nodes.extend(also)
    elif isinstance(also, dict):
        nodes.append(also)
    for node in nodes:
        if not isinstance(node, dict) or node.get("retailer")!="HottPerfume":
            continue
        try:
            price=float(node.get("price"))
        except (TypeError, ValueError):
            continue
        if price>0:
            return price
    return None
def _after_coupon_price(price, coupon):
    """10% off a HottPerfume price at or above the order minimum. None when the code does not apply."""
    if not coupon or price is None:
        return None
    try:
        min_order=float(coupon.get("min_order") or 50)
        pct=float(coupon.get("percent_off") or 10)
        price=float(price)
    except (TypeError, ValueError):
        return None
    if price+1e-9<min_order or pct<=0:
        return None
    return round(price*(1.0-pct/100.0), 2)
def _other_store_price(d, retailer):
    if not isinstance(d, dict):
        return None
    if d.get("retailer")==retailer:
        try:
            price=float(d.get("price"))
        except (TypeError, ValueError):
            return None
        return price if price>0 else None
    nodes=list(d.get("comps") or [])
    also=d.get("also")
    if isinstance(also, list):
        nodes.extend(also)
    elif isinstance(also, dict):
        nodes.append(also)
    for node in nodes:
        if not isinstance(node, dict) or node.get("retailer")!=retailer:
            continue
        try:
            price=float(node.get("price"))
        except (TypeError, ValueError):
            continue
        if price>0:
            return price
    return None
_HOTT_CODE_EXAMPLES=(
    ("fs-jpg-le-male-le-parfum-4-2", "Jean Paul Gaultier Le Male Le Parfum EDP Intense 4.2 oz"),
    ("fs-paco-1-million-lucky-edt-3-4", "Paco Rabanne 1 Million Lucky EDT 3.4 oz"),
    ("fs-jpg-ultra-male-edt-4-2", "Jean Paul Gaultier Ultra Male EDT Intense 4.2 oz"),
)
def _hott_code_examples_html(coupon):
    """Live HottPerfume $50+ examples after the reader code. Empty when the offer is off."""
    if not coupon:
        return ""
    items=[]
    for deal_id, label in _HOTT_CODE_EXAMPLES:
        d=BYID.get(deal_id)
        if not d:
            continue
        hp=_hott_store_price(d)
        after=_after_coupon_price(hp, coupon)
        if hp is None or after is None:
            continue
        extra=""
        if deal_id=="fs-jpg-le-male-le-parfum-4-2":
            fs=_other_store_price(d, "FragranceShop")
            if fs is not None and after+1e-9<fs:
                extra=f" After the code that beats FragranceShop's ${fs:.2f}."
        items.append(
            f"<li>{e(label)}: ${hp:.2f} before {e(coupon['code'])}, ${after:.2f} after the code.{extra}</li>"
        )
    if not items:
        return ""
    return (
        f"<p>HottPerfume bottles at $50 or more after code {e(coupon['code'])}, before shipping. "
        "The listed card price stays the checked price before the code.</p>"
        "<ul>"+"".join(items)+"</ul>"
    )
def write_after_christmas_fragrance_hub():
    """After-Christmas, Boxing Day, and gift-card hub. Prices come from the live deal check."""
    rel="after-christmas-fragrance-deals/index.html"
    live=[d for d in deals if _hub_live_deal(d)]
    live.sort(key=lambda d: (-(d.get("pct_off") or 0), -_hub_savings(d), d["price"], d.get("id") or ""))
    when=upd_h
    use_sid("afterxmas", "hub")
    if len(live)<2:
        title=fit(["After-Christmas Fragrance Deals 2026", "After-Christmas Fragrance Deals"])
        desc=_clip_after(
            "After-Christmas fragrance deals are not in today's price check, so this page does not list a price. The row comes back on the next refresh that prices a bottle.",
            "After-Christmas fragrance deals are not priced in today's check. This page does not keep an old price.",
        )
        body=(
            "<h1>After-Christmas Fragrance Deals 2026</h1>"
            f"<p class='sub'>Prices checked {e(when)}.</p>"
            "<p>None of the bottles in this check has a current price today. This page does not keep an old price.</p>"
            f"<p><a href='{PREFIX}/'>Today's deals</a> · <a href='{PREFIX}/men/'>Men's cologne deals</a> · "
            f"<a href='{PREFIX}/women/'>Women's perfume deals</a></p>"
        )
        page(rel, title, desc, body, index=False, feed=False, image=DEFAULT_SHARE)
        print("after-christmas-fragrance-deals: fewer than 2 priced bottles, page is noindex")
        return
    lead=min([d for d in live if row_is_fresh(d)] or live, key=lambda d: (d["price"], d.get("id") or ""))
    floor=f"${lead['price']:.2f}"
    title=fit([
        f"After-Christmas Fragrance Deals 2026: From {floor}",
        "After-Christmas Fragrance Deals 2026",
        f"After-Christmas Fragrance Deals: From {floor}",
    ])
    desc=next((c for c in [
        f"Buy After-Christmas Fragrance Deals 2026 from {floor}. Boxing Day cologne and perfume sales, plus gift-card bottles.",
        f"Buy After-Christmas Fragrance Deals 2026 from {floor}. Spend a Christmas gift card on authentic bottles.",
        f"Buy Boxing Day cologne and perfume from {floor}. After-Christmas Fragrance Deals 2026 gift-card picks.",
    ] if 70<=len(c)<=160), None)
    if not desc:
        raise SystemExit(f"{rel}: meta does not fit")
    if len(title)>60:
        raise SystemExit(f"{rel}: title is {len(title)} chars ({title})")
    coupon=_scentdeals_offer_on()
    hott=[d for d in live if d.get("retailer")=="HottPerfume"][:8]
    sharp=[d for d in live if d.get("retailer") in _SHARP_STORES][:8]
    under=[d for d in live if d["price"]<50][:6]
    mid=[d for d in live if 50<=d["price"]<=100][:6]
    high=[d for d in live if d["price"]>100][:6]
    shown=[]
    seen=set()
    for group in (hott, sharp, under, mid, high, [lead]):
        for d in group:
            key=d.get("id") or frag_slug(d)
            if key in seen:
                continue
            seen.add(key)
            shown.append(d)
    hott_html=""
    if hott or coupon:
        if coupon:
            hott_note=(
                f"Best HottPerfume deals in this check. Extra 10% off $50+ with code {e(coupon['code'])}, "
                "stackable on HottPerfume sale prices. The listed price is before the code."
            )
        else:
            hott_note="Best HottPerfume deals in this check. This page does not add a coupon code. The listed price is the checked selling price."
        hott_html=f"<section class='box' id='hottperfume-deals'><h2 style='margin-top:0'>Best HottPerfume Deals</h2><p>{hott_note}</p>{_hott_code_examples_html(coupon)}{gift_table(hott)}</section>"
    sharp_html=""
    if sharp:
        sharp_html=(
            "<section class='box' id='sharpest-drops'><h2 style='margin-top:0'>Sharpest Discounter Price Drops Right Now</h2>"
            "<p>Live FragranceShop, HottPerfume, Perfumania, and eCosmetics bottles, largest stored discount first. "
            "A missing store is left off. This page does not invent a price.</p>"
            f"{gift_table(sharp)}</section>"
        )
    budget_bits=[]
    if under:
        budget_bits.append("<h3>Under $50</h3><p>Spend a $50 gift card on a sealed bottle still in this check.</p>"+gift_table(under))
    if mid:
        budget_bits.append("<h3>$50–$100</h3><p>The usual $75–$100 gift-card range, using the checked price only.</p>"+gift_table(mid))
    if high:
        budget_bits.append("<h3>$100+ Splurge / Niche picks</h3><p>Higher checked prices for a larger gift card or leftover holiday cash.</p>"+gift_table(high))
    budget_html=""
    if budget_bits:
        budget_html="<section class='box' id='gift-card-picks'><h2 style='margin-top:0'>Gift-Card Budget Picks</h2>"+"".join(budget_bits)+"</section>"
    vs_bits=[]
    for href, label in _GIFT_CARD_VS:
        if os.path.isfile(f"{OUT}{href}index.html"):
            vs_bits.append(f"<a href='{PREFIX}{href}'>{e(label)}</a>")
    hub_bits=[]
    for href, label in (
        ("/best/after-christmas-cologne-deals/", "After-Christmas cologne deals"),
        ("/best/after-christmas-perfume-deals/", "After-Christmas perfume deals"),
        ("/jean-paul-gaultier-le-male-deals/", "Le Male deals"),
        ("/carolina-herrera-good-girl-deals/", "Good Girl deals"),
        ("/lancome-la-vie-est-belle-deals/", "La Vie Est Belle deals"),
        ("/men/", "Men's cologne deals"),
        ("/women/", "Women's perfume deals"),
        ("/best-sellers/", "Best sellers"),
    ):
        if href in ("/men/", "/women/", "/best-sellers/") or os.path.isfile(f"{OUT}{href}index.html"):
            hub_bits.append(f"<a href='{PREFIX}{href}'>{e(label)}</a>")
    showdown=""
    if vs_bits or hub_bits:
        showdown=(
            "<section class='box' id='gift-card-showdowns'><h2 style='margin-top:0'>Popular Gift-Card Bottle Showdowns</h2>"
            "<p>Compare two bottles before you spend a Christmas gift card or holiday cash. Brand and deal hubs sit under the matchups.</p>"
            +(f"<p class='chips'>{''.join(vs_bits)}</p>" if vs_bits else "")
            +(f"<p class='chips'>{''.join(hub_bits)}</p>" if hub_bits else "")
            +"</section>"
        )
    faqs=[
        ("What are After-Christmas Fragrance Deals 2026?",
         f"This page lists sealed bottles still in the price check after Christmas, including Boxing Day cologne and perfume shopping. The lowest checked price here is {floor} for {fullname(lead)} ({sz(lead.get('size') or '')}) at {lead['retailer']}. Checked {checked_h(lead.get('checked'))}."),
        ("Can I spend a Christmas gift card on these bottles?",
         "Yes. The gift-card bands use the checked selling price: under $50, $50 to $100, and $100 and up. A bottle that leaves the check is dropped. This page does not keep that old price."),
        ("Is the HottPerfume reader code applied to these prices?",
         ((f"No. Extra 10% off $50+ with code {coupon['code']} is HottPerfume's reader offer while it is active. "
           "It is stackable on HottPerfume sale prices. The listed prices on this page are before that code. "
           "After-code examples for bottles at $50 or more are listed with the HottPerfume deals.")
          if coupon else
          "This page does not add a coupon code. Each price is the checked selling price.")),
        ("Are these Boxing Day cologne and perfume sales a separate price?",
         "No. Each price is one we already checked at FragranceShop, HottPerfume, Perfumania, eCosmetics, or FragranceNet. This page does not invent a Boxing Day markdown."),
    ]
    intro=(
        "After-Christmas Fragrance Deals 2026 for Boxing Day cologne and perfume shopping, and for spending a Christmas gift card or holiday cash on authentic discounter bottles. "
        f"The lowest checked price on this page is {floor}. Prices are the ones in this check. We do not invent a rating, a review, or an expired code."
    )
    body=(
        "<h1>After-Christmas Fragrance Deals 2026</h1>"
        f"<p class='sub'>Boxing Day cologne and perfume sales, plus gift-card bottles. Prices checked {e(when)}.</p>"
        +lead_offer(live, prefer=lead)
        +f"<p>{intro}</p>"
        +hott_html+sharp_html+budget_html+showdown
        +faqhtml(faqs)
        +GIFT_DISC
        +"<p class='meta'>Prices and photos come from the deals we already checked. We do not invent a price or a photo, and we do not list testers, decants, or Amazon.</p>"
    )
    extra=share_kwargs(lead)
    page(rel, title, desc, body, [itemlist(shown, "After-Christmas Fragrance Deals 2026"), faqld(faqs)], feed=True,
         image="/media/pins/holiday-fragrance-gifts.png",
         image_alt="After-Christmas Fragrance Deals 2026", price=extra.get("price"))
    KW.append("after-christmas fragrance deals 2026")
    KW.append("boxing day cologne perfume sales")
    print(f"after-christmas-fragrance-deals: {len(shown)} bottles, title {len(title)} chars, meta {len(desc)} chars")
_BOXING_STORES=("FragranceShop","HottPerfume","Perfumania","FragranceNet")
_BOXING_FEATURED=(
    "fs-jpg-le-male-elixir-parfum-4-2",
    "fs-jpg-le-male-le-parfum-4-2",
    "fs-jpg-ultra-male-edt-4-2",
    "fs-azzaro-most-wanted-parfum-3-4",
    "fs-lancome-la-vie-est-belle-edp-3-4",
    "fs-ch-good-girl-edp-2-7",
    "fs-ch-good-girl-edp-5-1",
    "fs-ch-good-girl-blush-edp-2-7",
    "fs-prada-paradoxe-edp-3",
    "fs-lancome-idole-edp-3-4",
    "versace-eros-flame-eau-de-parfum-for-men",
)
_BOXING_VALUE=(
    "calvin-klein-eternity-womens-eau-de-parfum-spray",
    "calvin-klein-eternity-mens-eau-de-toilette-spray",
    "burberry-weekend-mens-eau-de-toilette-spray",
    "fs-lattafa-yara-edp-3-4",
)
_BOXING_VS=(
    ("/vs/lancome-idole-vs-la-vie-est-belle/", "Lancôme Idôle vs La Vie Est Belle"),
    ("/vs/lancome-idole-vs-good-girl/", "Lancôme Idôle vs Good Girl"),
    ("/vs/good-girl-blush-vs-la-vie-est-belle/", "Good Girl Blush vs La Vie Est Belle"),
    ("/vs/azzaro-most-wanted-vs-versace-eros-flame/", "Most Wanted Parfum vs Eros Flame"),
)
def _boxing_live(d):
    """A sealed bottle at one of the four Boxing Day stores. A missing SKU is skipped."""
    if not _hub_live_deal(d):
        return False
    return d.get("retailer") in _BOXING_STORES
def _boxing_pick(ids):
    rows=[]
    seen=set()
    for deal_id in ids:
        d=BYID.get(deal_id)
        if not d or not _boxing_live(d):
            continue
        key=d.get("id") or frag_slug(d)
        if key in seen:
            continue
        seen.add(key)
        rows.append(d)
    return rows
def write_boxing_day_fragrance_hub():
    """Boxing Day Fragrance & Cologne Deals 2026. Prices come from the live deal check."""
    rel="boxing-day-fragrance-deals/index.html"
    live=[d for d in deals if _boxing_live(d)]
    live.sort(key=lambda d: (d["price"], d.get("id") or ""))
    when=upd_h
    use_sid("boxing", "hub")
    if len(live)<2:
        title=fit(["Boxing Day Fragrance Deals 2026", "Boxing Day Fragrance Deals"])
        desc=_clip_after(
            "Boxing Day fragrance deals are not in today's price check, so this page does not list a price. The row comes back on the next refresh that prices a bottle.",
            "Boxing Day fragrance deals are not priced in today's check. This page does not keep an old price.",
        )
        body=(
            "<h1>Boxing Day Fragrance Deals 2026</h1>"
            f"<p class='sub'>Prices checked {e(when)}.</p>"
            "<p>None of the bottles in this check has a current price today. This page does not keep an old price.</p>"
            f"<p><a href='{PREFIX}/'>Today's deals</a> · <a href='{PREFIX}/after-christmas-fragrance-deals/'>After-Christmas fragrance deals</a></p>"
        )
        page(rel, title, desc, body, index=False, feed=False, image=DEFAULT_SHARE)
        print("boxing-day-fragrance-deals: fewer than 2 priced bottles, page is noindex")
        return
    lead=min([d for d in live if row_is_fresh(d)] or live, key=lambda d: (d["price"], d.get("id") or ""))
    floor=f"${lead['price']:.2f}"
    title=fit([
        f"Boxing Day Fragrance Deals 2026: From {floor}",
        "Boxing Day Fragrance Deals 2026",
        f"Boxing Day Fragrance Deals: From {floor}",
    ])
    desc=next((c for c in [
        f"Buy Boxing Day fragrance deals from {floor}. Cologne and perfume prices for Dec 26 and Christmas gift cards.",
        f"Buy Boxing Day cologne and perfume from {floor}. Live FragranceShop, HottPerfume, Perfumania, and FragranceNet bottles.",
        f"Buy Boxing Day Fragrance Deals 2026 from {floor}. Spend a Christmas gift card on a sealed bottle.",
    ] if 70<=len(c)<=160), None)
    if not desc:
        raise SystemExit(f"{rel}: meta does not fit")
    if len(title)>60:
        raise SystemExit(f"{rel}: title is {len(title)} chars ({title})")
    coupon=_scentdeals_offer_on()
    featured=_boxing_pick(_BOXING_FEATURED)
    value=[d for d in _boxing_pick(_BOXING_VALUE) if float(d["price"])<50]
    hott=[d for d in live if d.get("retailer")=="HottPerfume"][:8]
    fs=[d for d in live if d.get("retailer")=="FragranceShop"][:8]
    pm=[d for d in live if d.get("retailer")=="Perfumania"][:6]
    fn=[d for d in live if d.get("retailer")=="FragranceNet"][:6]
    shown=[]
    seen=set()
    for group in (featured, value, hott, fs, pm, fn, [lead]):
        for d in group:
            key=d.get("id") or frag_slug(d)
            if key in seen:
                continue
            seen.add(key)
            shown.append(d)
    featured_html=""
    if featured:
        featured_html=(
            "<section class='box' id='boxing-featured'><h2 style='margin-top:0'>Proven winners and high-demand bottles</h2>"
            "<p>Le Male Elixir, Le Male Le Parfum, Ultra Male, The Most Wanted Parfum, La Vie Est Belle, Good Girl, "
            "Good Girl Blush, Prada Paradoxe, Lancôme Idôle, and Versace Eros Flame, kept only while that bottle is still in this check. "
            "A missing SKU is left off. This page does not invent a price.</p>"
            f"{gift_table(featured)}</section>"
        )
    value_html=""
    if value:
        value_html=(
            "<section class='box' id='boxing-value'><h2 style='margin-top:0'>Value picks under $50</h2>"
            "<p>Calvin Klein Eternity, Burberry Weekend, and Lattafa Yara, only when the checked price is under $50.</p>"
            f"{gift_table(value)}</section>"
        )
    store_bits=[]
    if hott or coupon:
        if coupon:
            hott_note=(
                f"HottPerfume bottles in this check. Extra 10% off $50+ with code {e(coupon['code'])}, "
                "stackable on HottPerfume sale prices. The listed price is before the code."
            )
        else:
            hott_note="HottPerfume bottles in this check. This page does not add a coupon code. The listed price is the checked selling price."
        store_bits.append(f"<h3>HottPerfume</h3><p>{hott_note}</p>{_hott_code_examples_html(coupon)}{gift_table(hott)}")
    if fs:
        store_bits.append("<h3>FragranceShop</h3><p>FragranceShop bottles still in this check.</p>"+gift_table(fs))
    if pm:
        store_bits.append("<h3>Perfumania</h3><p>Perfumania bottles still in this check.</p>"+gift_table(pm))
    if fn:
        store_bits.append("<h3>FragranceNet</h3><p>FragranceNet bottles still in this check.</p>"+gift_table(fn))
    store_html=""
    if store_bits:
        store_html="<section class='box' id='boxing-stores'><h2 style='margin-top:0'>Live deals by store</h2>"+"".join(store_bits)+"</section>"
    vs_bits=[]
    for href, label in _BOXING_VS:
        if os.path.isfile(f"{OUT}{href}index.html"):
            vs_bits.append(f"<a href='{PREFIX}{href}'>{e(label)}</a>")
    hub_bits=[]
    for href, label in (
        ("/after-christmas-fragrance-deals/", "After-Christmas fragrance deals"),
        ("/best/after-christmas-cologne-deals/", "After-Christmas cologne deals"),
        ("/best/after-christmas-perfume-deals/", "After-Christmas perfume deals"),
        ("/men/", "Men's cologne deals"),
        ("/women/", "Women's perfume deals"),
        ("/best-sellers/", "Best sellers"),
        ("/coupons/", "Coupon codes"),
    ):
        if href in ("/men/", "/women/", "/best-sellers/", "/coupons/") or os.path.isfile(f"{OUT}{href}index.html"):
            hub_bits.append(f"<a href='{PREFIX}{href}'>{e(label)}</a>")
    showdown=""
    if vs_bits or hub_bits:
        showdown=(
            "<section class='box' id='boxing-showdowns'><h2 style='margin-top:0'>Compare two bottles before Boxing Day</h2>"
            "<p>These matchups use the same checked prices. A missing comparison stays off this list.</p>"
            +(f"<p class='chips'>{''.join(vs_bits)}</p>" if vs_bits else "")
            +(f"<p class='chips'>{''.join(hub_bits)}</p>" if hub_bits else "")
            +"</section>"
        )
    faqs=[
        ("What are Boxing Day Fragrance Deals 2026?",
         f"This page lists sealed bottles still in the price check for Boxing Day, December 26, 2026, and for spending a Christmas gift card. The lowest checked price here is {floor} for {fullname(lead)} ({sz(lead.get('size') or '')}) at {lead['retailer']}. Checked {checked_h(lead.get('checked'))}."),
        ("Can I spend a Christmas gift card on these bottles?",
         "Yes. Each price is the checked selling price. A bottle that leaves the check is dropped. This page does not keep that old price."),
        ("Is the HottPerfume reader code applied to these prices?",
         ((f"No. Extra 10% off $50+ with code {coupon['code']} is HottPerfume's reader offer while it is active. "
           "It is stackable on HottPerfume sale prices. The listed prices on this page are before that code. "
           "After-code examples for bottles at $50 or more are listed with the HottPerfume deals.")
          if coupon else
          "This page does not add a coupon code. Each price is the checked selling price.")),
        ("Are these Boxing Day prices a separate markdown?",
         "No. Each price is one we already checked at FragranceShop, HottPerfume, Perfumania, or FragranceNet. This page does not invent a Boxing Day markdown."),
    ]
    intro=(
        "Boxing Day Fragrance and Cologne Deals 2026 for December 26 shopping and for spending a Christmas gift card. "
        f"The lowest checked price on this page is {floor}. Prices are the ones in this check at FragranceShop, HottPerfume, Perfumania, and FragranceNet. "
        "We do not invent a rating, a review, or an expired code."
    )
    body=(
        "<h1>Boxing Day Fragrance Deals 2026</h1>"
        f"<p class='sub'>Boxing Day is December 26. Prices checked {e(when)}.</p>"
        +lead_offer(live, prefer=lead)
        +f"<p>{intro}</p>"
        +featured_html+value_html+store_html+showdown
        +faqhtml(faqs)
        +GIFT_DISC
        +"<p class='meta'>Prices and photos come from the deals we already checked. We do not invent a price or a photo, and we do not list testers, decants, or Amazon.</p>"
    )
    extra=share_kwargs(lead)
    page(rel, title, desc, body, [itemlist(shown, "Boxing Day Fragrance Deals 2026"), faqld(faqs)], feed=True,
         image="/media/pins/holiday-fragrance-gifts.png",
         image_alt="Boxing Day Fragrance Deals 2026", price=extra.get("price"))
    KW.append("boxing day fragrance deals 2026")
    KW.append("boxing day cologne deals")
    print(f"boxing-day-fragrance-deals: {len(shown)} bottles, title {len(title)} chars, meta {len(desc)} chars")
_NYE_FEATURED=(
    "fs-jpg-le-male-elixir-parfum-4-2",
    "fs-jpg-le-male-le-parfum-4-2",
    "fs-jpg-ultra-male-edt-4-2",
    "fs-azzaro-most-wanted-parfum-3-4",
    "versace-eros-flame-eau-de-parfum-for-men",
    "fs-dior-sauvage-elixir-edp-2",
    "fs-ysl-black-opium-edp-3-0",
    "fs-lancome-la-vie-est-belle-edp-3-4",
    "fs-ch-good-girl-edp-2-7",
    "valentino-donna-born-in-roma-perfume-eau-de-parfum-for-women",
)
_NYE_VS=(
    ("/vs/eros-flame-vs-stronger-with-you-intensely/", "Eros Flame vs Stronger With You Intensely"),
    ("/vs/sauvage-elixir-vs-le-male-elixir/", "Sauvage Elixir vs Le Male Elixir"),
    ("/vs/le-male-elixir-vs-stronger-with-you-intensely/", "Le Male Elixir vs Stronger With You Intensely"),
    ("/vs/black-opium-vs-la-vie-est-belle/", "Black Opium vs La Vie Est Belle"),
)
def write_new_years_eve_fragrance_hub():
    """New Year's Eve Fragrance Deals 2026. Prices come from the live deal check."""
    rel="new-years-eve-fragrance-deals/index.html"
    live=[d for d in deals if _boxing_live(d)]
    live.sort(key=lambda d: (d["price"], d.get("id") or ""))
    when=upd_h
    use_sid("new-years-eve", "hub")
    if len(live)<2:
        title=fit(["New Year's Eve Fragrance Deals 2026", "New Year's Eve Fragrance Deals"])
        desc=_clip_after(
            "New Year's Eve fragrance deals are not in today's price check, so this page does not list a price. The row comes back on the next refresh that prices a bottle.",
            "New Year's Eve fragrance deals are not priced in today's check. This page does not keep an old price.",
        )
        body=(
            "<h1>New Year's Eve Fragrance Deals 2026</h1>"
            f"<p class='sub'>Prices checked {e(when)}.</p>"
            "<p>None of the bottles in this check has a current price today. This page does not keep an old price.</p>"
            f"<p><a href='{PREFIX}/'>Today's deals</a> · <a href='{PREFIX}/boxing-day-fragrance-deals/'>Boxing Day fragrance deals</a> · <a href='{PREFIX}/after-christmas-fragrance-deals/'>After-Christmas fragrance deals</a></p>"
        )
        page(rel, title, desc, body, index=False, feed=False, image=DEFAULT_SHARE)
        print("new-years-eve-fragrance-deals: fewer than 2 priced bottles, page is noindex")
        return
    lead=min([d for d in live if row_is_fresh(d)] or live, key=lambda d: (d["price"], d.get("id") or ""))
    floor=f"${lead['price']:.2f}"
    title=fit([
        f"New Year's Eve Fragrance Deals 2026: From {floor}",
        "New Year's Eve Fragrance Deals 2026",
        f"New Year's Eve Fragrance Deals: From {floor}",
    ])
    desc=next((c for c in [
        f"Buy New Year's Eve fragrance deals from {floor}. Date-night cologne and perfume for Dec 31, plus gift-card picks under $100.",
        f"Buy New Year's Eve cologne and perfume from {floor}. Live FragranceShop, HottPerfume, Perfumania, and FragranceNet bottles.",
        f"Buy New Year's Eve Fragrance Deals 2026 from {floor}. Party and date-night bottles still in the price check.",
    ] if 70<=len(c)<=160), None)
    if not desc:
        raise SystemExit(f"{rel}: meta does not fit")
    if len(title)>60:
        raise SystemExit(f"{rel}: title is {len(title)} chars ({title})")
    coupon=_scentdeals_offer_on()
    featured=_boxing_pick(_NYE_FEATURED)
    men=[d for d in live if d.get("gender")=="men" and float(d["price"])<100][:8]
    women=[d for d in live if d.get("gender")=="women" and float(d["price"])<100][:8]
    splurge=sorted([d for d in live if float(d["price"])>=100], key=lambda d: (-(d.get("pct_off") or 0), d["price"], d.get("id") or ""))[:6]
    hott=[d for d in live if d.get("retailer")=="HottPerfume"][:8]
    fs=[d for d in live if d.get("retailer")=="FragranceShop"][:8]
    pm=[d for d in live if d.get("retailer")=="Perfumania"][:6]
    fn=[d for d in live if d.get("retailer")=="FragranceNet"][:6]
    shown=[]
    seen=set()
    for group in (featured, men, women, splurge, hott, fs, pm, fn, [lead]):
        for d in group:
            key=d.get("id") or frag_slug(d)
            if key in seen:
                continue
            seen.add(key)
            shown.append(d)
    featured_html=""
    if featured:
        featured_html=(
            "<section class='box' id='nye-featured'><h2 style='margin-top:0'>Date-night and party standouts</h2>"
            "<p>Le Male Elixir, Le Male Le Parfum, Ultra Male, The Most Wanted Parfum, Eros Flame, Sauvage Elixir, "
            "Black Opium, La Vie Est Belle, Good Girl, and Donna Born In Roma, kept only while that bottle is still in this check. "
            "A missing SKU is left off. This page does not invent a price.</p>"
            f"{gift_table(featured)}</section>"
        )
    men_html=""
    if men:
        men_html=(
            "<section class='box' id='nye-men'><h2 style='margin-top:0'>Men's picks under $100</h2>"
            "<p>Cologne for New Year's Eve parties and date night, each under $100 in this check. Spend a Christmas gift card or buy for the night.</p>"
            f"{gift_table(men)}</section>"
        )
    women_html=""
    if women:
        women_html=(
            "<section class='box' id='nye-women'><h2 style='margin-top:0'>Women's picks under $100</h2>"
            "<p>Perfume for New Year's Eve parties and date night, each under $100 in this check. Spend a Christmas gift card or buy for the night.</p>"
            f"{gift_table(women)}</section>"
        )
    splurge_html=""
    if splurge:
        splurge_html=(
            "<section class='box' id='nye-splurge'><h2 style='margin-top:0'>Standout splurges</h2>"
            "<p>The $100-and-up bottles with the deepest checked discount in this check, for a bigger gift-card spend or a signature scent.</p>"
            f"{gift_table(splurge)}</section>"
        )
    store_bits=[]
    if hott or coupon:
        if coupon:
            hott_note=(
                f"HottPerfume bottles in this check. Extra 10% off $50+ with code {e(coupon['code'])}, "
                "stackable on HottPerfume sale prices. The listed price is before the code."
            )
        else:
            hott_note="HottPerfume bottles in this check. This page does not add a coupon code. The listed price is the checked selling price."
        store_bits.append(f"<h3>HottPerfume</h3><p>{hott_note}</p>{_hott_code_examples_html(coupon)}{gift_table(hott)}")
    if fs:
        store_bits.append("<h3>FragranceShop</h3><p>FragranceShop bottles still in this check.</p>"+gift_table(fs))
    if pm:
        store_bits.append("<h3>Perfumania</h3><p>Perfumania bottles still in this check.</p>"+gift_table(pm))
    if fn:
        store_bits.append("<h3>FragranceNet</h3><p>FragranceNet bottles still in this check.</p>"+gift_table(fn))
    store_html=""
    if store_bits:
        store_html="<section class='box' id='nye-stores'><h2 style='margin-top:0'>Live deals by store</h2>"+"".join(store_bits)+"</section>"
    vs_bits=[]
    for href, label in _NYE_VS:
        if os.path.isfile(f"{OUT}{href}index.html"):
            vs_bits.append(f"<a href='{PREFIX}{href}'>{e(label)}</a>")
    hub_bits=[]
    for href, label in (
        ("/boxing-day-fragrance-deals/", "Boxing Day fragrance deals"),
        ("/after-christmas-fragrance-deals/", "After-Christmas fragrance deals"),
        ("/best/date-night-colognes-under-100/", "Date-night colognes under $100"),
        ("/best/winter-colognes-under-100/", "Winter colognes under $100"),
        ("/men/", "Men's cologne deals"),
        ("/women/", "Women's perfume deals"),
        ("/best-sellers/", "Best sellers"),
        ("/coupons/", "Coupon codes"),
    ):
        if href in ("/men/", "/women/", "/best-sellers/", "/coupons/") or os.path.isfile(f"{OUT}{href}index.html"):
            hub_bits.append(f"<a href='{PREFIX}{href}'>{e(label)}</a>")
    showdown=""
    if vs_bits or hub_bits:
        showdown=(
            "<section class='box' id='nye-showdowns'><h2 style='margin-top:0'>Compare two bottles before New Year's Eve</h2>"
            "<p>These matchups use the same checked prices. A missing comparison stays off this list.</p>"
            +(f"<p class='chips'>{''.join(vs_bits)}</p>" if vs_bits else "")
            +(f"<p class='chips'>{''.join(hub_bits)}</p>" if hub_bits else "")
            +"</section>"
        )
    faqs=[
        ("What are New Year's Eve Fragrance Deals 2026?",
         f"This page lists sealed bottles still in the price check for New Year's Eve, December 31, 2026, party and date-night buying, and for spending a Christmas gift card. The lowest checked price here is {floor} for {fullname(lead)} ({sz(lead.get('size') or '')}) at {lead['retailer']}. Checked {checked_h(lead.get('checked'))}."),
        ("Can I spend a Christmas gift card on these bottles?",
         "Yes. Each price is the checked selling price: men's and women's picks under $100, plus standout splurges at $100 and up. A bottle that leaves the check is dropped. This page does not keep that old price."),
        ("Is the HottPerfume reader code applied to these prices?",
         ((f"No. Extra 10% off $50+ with code {coupon['code']} is HottPerfume's reader offer while it is active. "
           "It is stackable on HottPerfume sale prices. The listed prices on this page are before that code. "
           "After-code examples for bottles at $50 or more are listed with the HottPerfume deals.")
          if coupon else
          "This page does not add a coupon code. Each price is the checked selling price.")),
        ("Are these New Year's Eve prices a separate markdown?",
         "No. Each price is one we already checked at FragranceShop, HottPerfume, Perfumania, or FragranceNet. This page does not invent a New Year's Eve markdown."),
    ]
    intro=(
        "New Year's Eve Fragrance and Cologne Deals 2026 for December 31 party and date-night buying, and for spending a Christmas gift card or holiday cash. "
        f"The lowest checked price on this page is {floor}. Prices are the ones in this check at FragranceShop, HottPerfume, Perfumania, and FragranceNet. "
        "We do not invent a rating, a review, or an expired code."
    )
    body=(
        "<h1>New Year's Eve Fragrance Deals 2026</h1>"
        f"<p class='sub'>New Year's Eve is December 31. Prices checked {e(when)}.</p>"
        +lead_offer(live, prefer=lead)
        +f"<p>{intro}</p>"
        +featured_html+men_html+women_html+splurge_html+store_html+showdown
        +faqhtml(faqs)
        +GIFT_DISC
        +"<p class='meta'>Prices and photos come from the deals we already checked. We do not invent a price or a photo, and we do not list testers, decants, or Amazon.</p>"
    )
    extra=share_kwargs(lead)
    page(rel, title, desc, body, [itemlist(shown, "New Year's Eve Fragrance Deals 2026"), faqld(faqs)], feed=True,
         image="/media/pins/holiday-fragrance-gifts.png",
         image_alt="New Year's Eve Fragrance Deals 2026", price=extra.get("price"))
    KW.append("new year's eve fragrance deals 2026")
    KW.append("new years eve cologne deals")
    print(f"new-years-eve-fragrance-deals: {len(shown)} bottles, title {len(title)} chars, meta {len(desc)} chars")
def _after_christmas_ok(d):
    if d.get("in_stock") is False or not d.get("url"):
        return False
    if not price_is_current(d.get("checked")):
        return False
    price=d.get("price")
    if isinstance(price, bool) or not isinstance(price, (int, float)) or price<=0:
        return False
    blob=_deal_blob(d)
    if any(x in blob for x in ("gift set", "mini set", "coffret", "tester", "decant")):
        return False
    return True
def _after_christmas_match(d):
    blob=f"{d.get('brand') or ''} {d.get('name') or ''}".lower()
    if "le male elixir" in blob: return "le-male-elixir"
    if "ultra male" in blob: return "ultra-male"
    if "le male le parfum" in blob: return "le-male-le-parfum"
    if "most wanted" in blob and "parfum" in blob and "intense" not in blob: return "most-wanted-parfum"
    if ("lancome" in blob or "lancôme" in blob) and "vie est belle" in blob: return "la-vie-est-belle"
    if "good girl" in blob and "blush" not in blob and "very good" not in blob: return "good-girl"
    if "le beau" in blob and "paradise" not in blob and "narcisse" not in blob: return "le-beau"
    return ""
_AFTER_CHRISTMAS_PERFUME_IDS=(
    "fs-lancome-la-vie-est-belle-edp-3-4",
    "lancome-la-vie-est-belle-perfume-eau-de-parfum-for-women",
    "fs-ch-good-girl-edp-2-7",
    "fs-ch-good-girl-edp-5-1",
    "fs-ch-good-girl-blush-edp-2-7",
    "fs-ch-very-good-girl-edp-1-7",
    "fs-ysl-black-opium-edp-1-6",
    "fs-ysl-black-opium-edp-3-0",
    "fs-ysl-libre-edp-3",
    "fs-prada-paradoxe-edp-3",
    "valentino-donna-born-in-roma-perfume-eau-de-parfum-for-women",
)
def write_after_christmas_page():
    """Late-December list of bottles that already sold. A missing SKU is skipped."""
    slug_s="after-christmas-cologne-deals"
    rel=f"best/{slug_s}/index.html"
    rows=[]
    seen=set()
    for d in deals:
        if not _after_christmas_ok(d):
            continue
        key=_after_christmas_match(d)
        if not key:
            continue
        mark=(key, d.get("id"))
        if mark in seen:
            continue
        seen.add(mark)
        rows.append(d)
    rows.sort(key=lambda d: (d["price"], d.get("id") or ""))
    when=upd_h
    use_sid("best", slug_s)
    if len(rows)<2:
        title=fit(["After-Christmas Fragrance Deals", "After-Christmas Cologne Deals"])
        desc=_clip_after(
            "After-Christmas cologne and perfume deals are not in today's price check, so this page does not list a price. The row comes back on the next refresh that prices a bottle.",
            "After-Christmas fragrance deals are not priced in today's check. This page does not keep an old price.",
        )
        body=(
            "<h1>After-Christmas cologne and perfume deals</h1>"
            f"<p class='sub'>Prices checked {e(when)}.</p>"
            "<p>None of the proven bottles on this list has a checked price today. "
            "This page does not keep an old price.</p>"
            f"<p><a href='{PREFIX}/'>Today's deals</a> · <a href='{PREFIX}/men/'>Men's cologne deals</a> · "
            f"<a href='{PREFIX}/women/'>Women's perfume deals</a></p>"
        )
        page(rel, title, desc, body, index=False, feed=False, image=DEFAULT_SHARE)
        print(f"{slug_s}: fewer than 2 priced bottles, page is noindex")
        return
    lead=min([d for d in rows if row_is_fresh(d)] or rows, key=lambda d: (d["price"], d.get("id") or ""))
    floor=f"${lead['price']:.2f}"
    title=fit([
        f"Buy After-Christmas Fragrance: From {floor}",
        f"Buy After-Christmas Deals: From {floor}",
        f"After-Christmas Cologne Deals: From {floor}",
    ])
    desc=next((c for c in [
        f"Buy after-Christmas cologne and perfume deals from {floor}. Proven bottles still in this price check. Checked {when}.",
        f"Buy after-Christmas fragrance deals from {floor}. {len(rows)} checked bottles. Price checked {when}.",
        f"Buy late-December fragrance deals from {floor}. Price checked {when}.",
    ] if 70<=len(c)<=160), None)
    if not desc:
        raise SystemExit(f"{slug_s}: meta does not fit")
    if len(title)>60:
        raise SystemExit(f"{slug_s}: title is {len(title)} chars ({title})")
    labels=[]
    table=[]
    for d in rows:
        href=f"/fragrance/{frag_slug(d)}/"
        labels.append(f"{fullname(d)} {sz(d.get('size') or '')} ${d['price']:.2f}".strip())
        table.append(
            "<tr>"
            f"<td><a href='{PREFIX}{href}'>{e(fullname(d))}</a></td>"
            f"<td>{e(d.get('type') or '—')}</td>"
            f"<td>{e(sz(d.get('size') or ''))}</td>"
            f"<td><b class='price'>${d['price']:.2f}</b> <span class='meta'>at {e(d.get('retailer') or '')}</span></td>"
            f"<td>{e(unit_pair(d) or '—')}</td>"
            f"<td>{ext_a(d['url'], 'Buy at '+e(d.get('retailer') or ''), placement='table', product=frag_slug(d))}</td>"
            "</tr>"
        )
    faqs=[
        ("Which bottles are on this after-Christmas list?",
         f"This check prices {', '.join(labels)}. A bottle that leaves the price check is dropped. This page does not keep that old price."),
        ("What is the lowest price on this page?",
         f"The lowest price in the table is {floor} for {fullname(lead)} ({sz(lead.get('size') or '')}) at {lead['retailer']}. Checked {checked_h(lead.get('checked'))}."),
        ("Are these Christmas gift sets?",
         "No. This page is sealed bottles that have already sold through ScentDealsDaily. Boxed sets stay on the gift-set guides."),
    ]
    chips=[]
    for href, label in (
        ("/best/after-christmas-perfume-deals/", "After-Christmas perfume deals"),
        ("/jean-paul-gaultier-le-male-deals/", "Le Male deals"),
        ("/azzaro-the-most-wanted-deals/", "Most Wanted deals"),
        ("/carolina-herrera-good-girl-deals/", "Good Girl deals"),
        ("/lancome-la-vie-est-belle-deals/", "La Vie Est Belle deals"),
        ("/montblanc-legend-deals/", "Montblanc Legend deals"),
        ("/paco-rabanne-invictus-deals/", "Invictus deals"),
        ("/gifts/holiday-gift-sets/", "Holiday gift sets"),
        ("/men/", "Men's cologne deals"),
        ("/women/", "Women's perfume deals"),
    ):
        if href.startswith("/gifts/") or os.path.isfile(f"{OUT}{href}index.html") or href in ("/men/", "/women/"):
            chips.append(f"<a href='{PREFIX}{href}'>{e(label)}</a>")
    body=(
        "<h1>After-Christmas cologne and perfume deals</h1>"
        f"<p class='sub'>Late December 2026. Only bottles in this price check. Prices checked {e(when)}.</p>"
        +lead_offer(rows, prefer=lead)
        +"<p>These are the bottles shoppers have already bought here, plus Le Beau while it still has a checked price: Le Male Elixir, Ultra Male, Le Male Le Parfum, The Most Wanted Parfum, Le Beau, La Vie Est Belle, and Good Girl. A missing bottle is left off. This page does not add a scent note. Women's bottles for gift-card and clearance shopping are also on the after-Christmas perfume list.</p>"
        +"<h2>Checked prices</h2>"
        +"<table><thead><tr><th>Bottle</th><th>Concentration</th><th>Size</th><th>Our price</th><th>Per ounce</th><th>Buy</th></tr></thead><tbody>"
        +"".join(table)+"</tbody></table>"
        +(f"<p class='chips'>{''.join(chips)}</p>" if chips else "")
        +faqhtml(faqs)
    )
    shown=[]
    for d in rows:
        item=dict(d)
        shown.append(item)
    blocks=[itemlist(shown, "After-Christmas cologne and perfume deals"), faqld(faqs)]
    extra=share_kwargs(lead)
    page(rel, title, desc, body, blocks, feed=True,
         image=extra.get("image"), image_alt=extra.get("image_alt"), price=extra.get("price"))
    print(f"{slug_s}: {len(rows)} bottles, title {len(title)} chars, meta {len(desc)} chars")
def write_after_christmas_perfume_page():
    """Women's after-Christmas list. A missing SKU is skipped. Fewer than 2 bottles stays noindex."""
    slug_s="after-christmas-perfume-deals"
    rel=f"best/{slug_s}/index.html"
    want=set(_AFTER_CHRISTMAS_PERFUME_IDS)
    rows=[]
    seen=set()
    for d in deals:
        if d.get("id") not in want:
            continue
        if not _after_christmas_ok(d):
            continue
        if d.get("id") in seen:
            continue
        seen.add(d.get("id"))
        rows.append(d)
    rows.sort(key=lambda d: (d["price"], d.get("id") or ""))
    when=upd_h
    use_sid("best", slug_s)
    if len(rows)<2:
        title=fit(["After-Christmas Perfume Deals", "After-Christmas Perfume"])
        desc=_clip_after(
            "After-Christmas perfume deals are not in today's price check, so this page does not list a price. The row comes back on the next refresh that prices a bottle.",
            "After-Christmas perfume deals are not priced in today's check. This page does not keep an old price.",
        )
        body=(
            "<h1>After-Christmas perfume deals</h1>"
            f"<p class='sub'>Prices checked {e(when)}.</p>"
            "<p>None of the women's bottles on this list has a checked price today. "
            "This page does not keep an old price.</p>"
            f"<p><a href='{PREFIX}/'>Today's deals</a> · <a href='{PREFIX}/women/'>Women's perfume deals</a> · "
            f"<a href='{PREFIX}/best/after-christmas-cologne-deals/'>After-Christmas cologne deals</a></p>"
        )
        page(rel, title, desc, body, index=False, feed=False, image=DEFAULT_SHARE)
        print(f"{slug_s}: fewer than 2 priced bottles, page is noindex")
        return
    lead=min([d for d in rows if row_is_fresh(d)] or rows, key=lambda d: (d["price"], d.get("id") or ""))
    floor=f"${lead['price']:.2f}"
    title=fit([
        f"Buy After-Christmas Perfume: From {floor}",
        f"Buy After-Christmas Perfume Deals: From {floor}",
        f"After-Christmas Perfume Deals: From {floor}",
    ])
    desc=next((c for c in [
        f"Buy after-Christmas perfume deals from {floor}. Women's bottles still in this price check. Checked {when}.",
        f"Buy after-Christmas perfume from {floor}. {len(rows)} checked bottles. Price checked {when}.",
        f"Buy late-December perfume deals from {floor}. Price checked {when}.",
    ] if 70<=len(c)<=160), None)
    if not desc:
        raise SystemExit(f"{slug_s}: meta does not fit")
    if len(title)>60:
        raise SystemExit(f"{slug_s}: title is {len(title)} chars ({title})")
    labels=[]
    table=[]
    for d in rows:
        href=f"/fragrance/{frag_slug(d)}/"
        labels.append(f"{fullname(d)} {sz(d.get('size') or '')} ${d['price']:.2f}".strip())
        table.append(
            "<tr>"
            f"<td><a href='{PREFIX}{href}'>{e(fullname(d))}</a></td>"
            f"<td>{e(d.get('type') or '—')}</td>"
            f"<td>{e(sz(d.get('size') or ''))}</td>"
            f"<td><b class='price'>${d['price']:.2f}</b> <span class='meta'>at {e(d.get('retailer') or '')}</span></td>"
            f"<td>{e(unit_pair(d) or '—')}</td>"
            f"<td>{ext_a(d['url'], 'Buy at '+e(d.get('retailer') or ''), placement='table', product=frag_slug(d))}</td>"
            "</tr>"
        )
    faqs=[
        ("Which bottles are on this after-Christmas perfume list?",
         f"This check prices {', '.join(labels)}. A bottle that leaves the price check is dropped. This page does not keep that old price."),
        ("What is the lowest price on this page?",
         f"The lowest price in the table is {floor} for {fullname(lead)} ({sz(lead.get('size') or '')}) at {lead['retailer']}. Checked {checked_h(lead.get('checked'))}."),
        ("How is this different from the after-Christmas cologne list?",
         "The cologne list keeps the men's proven bottles and still includes a few women's sellers. This page is the women's list: La Vie Est Belle, Good Girl, Good Girl Blush, Very Good Girl, Black Opium, Libre, Prada Paradoxe, and Donna Born In Roma, when each one still has a checked price."),
        ("Are these Christmas gift sets?",
         "No. This page is sealed bottles. Boxed sets stay on the gift-set guides."),
    ]
    chips=[]
    for href, label in (
        ("/best/after-christmas-cologne-deals/", "After-Christmas cologne deals"),
        ("/lancome-la-vie-est-belle-deals/", "La Vie Est Belle deals"),
        ("/carolina-herrera-good-girl-deals/", "Good Girl deals"),
        ("/yves-saint-laurent-black-opium-deals/", "Black Opium deals"),
        ("/women/", "Women's perfume deals"),
        ("/best-sellers/", "Best sellers"),
        ("/gifts/christmas-perfume-gifts-for-her/", "Christmas perfume gifts for her"),
    ):
        if href.startswith("/gifts/") or os.path.isfile(f"{OUT}{href}index.html") or href in ("/women/", "/best-sellers/"):
            chips.append(f"<a href='{PREFIX}{href}'>{e(label)}</a>")
    body=(
        "<h1>After-Christmas perfume deals</h1>"
        f"<p class='sub'>Late December 2026 gift-card and clearance shopping. Only bottles in this price check. Prices checked {e(when)}.</p>"
        +lead_offer(rows, prefer=lead)
        +"<p>This list is for after-Christmas perfume shopping: proven women's sellers and rising-demand bottles that still have a checked price. La Vie Est Belle, Good Girl, Good Girl Blush, Very Good Girl, Black Opium, Libre, Prada Paradoxe, and Donna Born In Roma stay on the table only while that size is priced. A missing bottle is left off. This page does not add a scent note.</p>"
        +"<h2>Checked prices</h2>"
        +"<table><thead><tr><th>Bottle</th><th>Concentration</th><th>Size</th><th>Our price</th><th>Per ounce</th><th>Buy</th></tr></thead><tbody>"
        +"".join(table)+"</tbody></table>"
        +(f"<p class='chips'>{''.join(chips)}</p>" if chips else "")
        +faqhtml(faqs)
    )
    shown=[dict(d) for d in rows]
    blocks=[itemlist(shown, "After-Christmas perfume deals"), faqld(faqs)]
    extra=share_kwargs(lead)
    page(rel, title, desc, body, blocks, feed=True,
         image=extra.get("image"), image_alt=extra.get("image_alt"), price=extra.get("price"))
    print(f"{slug_s}: {len(rows)} bottles, title {len(title)} chars, meta {len(desc)} chars")
def _clip_after(*cands):
    for cand in cands:
        if cand and 70<=len(cand)<=160:
            return cand
    text=clip(cands[0], 160)
    if len(text)<70:
        text=(text+" Prices are the ones in this check.").strip()
    return text[:160]
def _splice_after_link(rel, href, label):
    path=f"{OUT}/{rel}"
    if not os.path.isfile(path):
        return
    target=f"{OUT}/{href.strip('/')}/index.html"
    if not os.path.isfile(target) and href not in ("/men/", "/women/", "/best-sellers/"):
        if href.startswith("/best/") or href.startswith("/vs/"):
            return
    text=open(path, encoding="utf-8").read()
    needle=f"href='{PREFIX}{href}'"
    if needle in text or f'href="{PREFIX}{href}"' in text:
        return
    anchor=f"<a href='{PREFIX}{href}'>{e(label)}</a>"
    lead=re.search(r"<div class=['\"]lead-offer['\"]>.*?</div>", text, flags=re.S)
    if lead:
        text=text[:lead.end()]+f"<p class='chips'>{anchor}</p>"+text[lead.end():]
    else:
        h1=re.search(r"</h1>", text)
        if not h1:
            return
        text=text[:h1.end()]+f"<p class='chips'>{anchor}</p>"+text[h1.end():]
    open(path, "w", encoding="utf-8").write(text)
def link_after_christmas():
    href="/best/after-christmas-cologne-deals/"
    label="After-Christmas cologne deals"
    rels=["index.html","men/index.html","women/index.html","best-sellers/index.html",
          "brands/jean-paul-gaultier/index.html","brands/azzaro/index.html",
          "brands/carolina-herrera/index.html","brands/lancome/index.html",
          "brands/montblanc/index.html","brands/paco-rabanne/index.html",
          "jean-paul-gaultier-le-male-deals/index.html",
          "azzaro-the-most-wanted-deals/index.html",
          "carolina-herrera-good-girl-deals/index.html",
          "lancome-la-vie-est-belle-deals/index.html",
          "montblanc-legend-deals/index.html",
          "paco-rabanne-invictus-deals/index.html",
          "best/after-christmas-perfume-deals/index.html"]
    for d in deals:
        if _after_christmas_ok(d) and _after_christmas_match(d):
            rels.append(f"fragrance/{frag_slug(d)}/index.html")
    seen=set()
    for rel in rels:
        if rel in seen: continue
        seen.add(rel)
        _splice_after_link(rel, href, label)
    hub_href="/after-christmas-fragrance-deals/"
    hub_label="After-Christmas fragrance deals"
    for rel in ("index.html","men/index.html","women/index.html","best-sellers/index.html",
                "best/after-christmas-cologne-deals/index.html",
                "best/after-christmas-perfume-deals/index.html"):
        _splice_after_link(rel, hub_href, hub_label)
    perfume_href="/best/after-christmas-perfume-deals/"
    perfume_label="After-Christmas perfume deals"
    perfume_rels=["index.html","women/index.html","best-sellers/index.html",
                  "best/after-christmas-cologne-deals/index.html",
                  "lancome-la-vie-est-belle-deals/index.html",
                  "carolina-herrera-good-girl-deals/index.html"]
    for deal_id in _AFTER_CHRISTMAS_PERFUME_IDS:
        d=BYID.get(deal_id)
        if d and _after_christmas_ok(d):
            perfume_rels.append(f"fragrance/{frag_slug(d)}/index.html")
    seen=set()
    for rel in perfume_rels:
        if rel in seen: continue
        seen.add(rel)
        _splice_after_link(rel, perfume_href, perfume_label)
    vs_links=(
        ("fragrance/prada-paradoxe-perfume/index.html", "/vs/prada-paradoxe-vs-ysl-libre/", "Prada Paradoxe vs YSL Libre"),
        ("fragrance/prada-paradoxe-perfume/index.html", "/vs/prada-paradoxe-vs-la-vie-est-belle/", "Prada Paradoxe vs La Vie Est Belle"),
        ("fragrance/yves-saint-laurent-libre-perfume/index.html", "/vs/prada-paradoxe-vs-ysl-libre/", "Prada Paradoxe vs YSL Libre"),
        ("fragrance/lanc-me-la-vie-est-belle-perfume-3-4-oz/index.html", "/vs/prada-paradoxe-vs-la-vie-est-belle/", "Prada Paradoxe vs La Vie Est Belle"),
        ("lancome-la-vie-est-belle-deals/index.html", "/vs/prada-paradoxe-vs-la-vie-est-belle/", "Prada Paradoxe vs La Vie Est Belle"),
        ("fragrance/jean-paul-gaultier-le-beau-cologne/index.html", "/vs/le-beau-vs-le-male-elixir/", "Le Beau vs Le Male Elixir"),
        ("fragrance/jean-paul-gaultier-le-beau-cologne/index.html", "/vs/le-beau-vs-le-male-le-parfum/", "Le Beau vs Le Male Le Parfum"),
        ("fragrance/jean-paul-gaultier-le-male-elixir-cologne/index.html", "/vs/le-beau-vs-le-male-elixir/", "Le Beau vs Le Male Elixir"),
        ("fragrance/jean-paul-gaultier-le-male-le-parfum-cologne/index.html", "/vs/le-beau-vs-le-male-le-parfum/", "Le Beau vs Le Male Le Parfum"),
        ("jean-paul-gaultier-le-male-deals/index.html", "/vs/le-beau-vs-le-male-elixir/", "Le Beau vs Le Male Elixir"),
        ("jean-paul-gaultier-le-male-deals/index.html", "/vs/le-beau-vs-le-male-le-parfum/", "Le Beau vs Le Male Le Parfum"),
        ("vs/index.html", "/vs/prada-paradoxe-vs-ysl-libre/", "Prada Paradoxe vs YSL Libre"),
        ("vs/index.html", "/vs/prada-paradoxe-vs-la-vie-est-belle/", "Prada Paradoxe vs La Vie Est Belle"),
        ("vs/index.html", "/vs/le-beau-vs-le-male-elixir/", "Le Beau vs Le Male Elixir"),
        ("vs/index.html", "/vs/le-beau-vs-le-male-le-parfum/", "Le Beau vs Le Male Le Parfum"),
    )
    for rel, href, label in vs_links:
        _splice_after_link(rel, href, label)
    boxing_href="/boxing-day-fragrance-deals/"
    boxing_label="Boxing Day fragrance deals"
    boxing_rels=["men/index.html","women/index.html","best-sellers/index.html",
                 "coupons/index.html","after-christmas-fragrance-deals/index.html"]
    for rel in boxing_rels:
        _splice_after_link(rel, boxing_href, boxing_label)
        _splice_after_link(rel, "/after-christmas-fragrance-deals/", "After-Christmas fragrance deals")
        _splice_after_link(rel, "/new-years-eve-fragrance-deals/", "New Year's Eve fragrance deals")
    nye_href="/new-years-eve-fragrance-deals/"
    nye_label="New Year's Eve fragrance deals"
    nye_rels=["boxing-day-fragrance-deals/index.html","after-christmas-fragrance-deals/index.html",
              "best/date-night-colognes-under-100/index.html","best/winter-colognes-under-100/index.html"]
    for rel in nye_rels:
        _splice_after_link(rel, nye_href, nye_label)
    bottle_links=(
        ("fragrance/lanc-me-id-le-perfume/index.html", "/vs/lancome-idole-vs-la-vie-est-belle/", "Lancôme Idôle vs La Vie Est Belle"),
        ("fragrance/lanc-me-id-le-perfume/index.html", "/vs/lancome-idole-vs-good-girl/", "Lancôme Idôle vs Good Girl"),
        ("fragrance/lanc-me-id-le-perfume/index.html", boxing_href, boxing_label),
        ("fragrance/lanc-me-la-vie-est-belle-perfume-3-4-oz/index.html", "/vs/lancome-idole-vs-la-vie-est-belle/", "Lancôme Idôle vs La Vie Est Belle"),
        ("fragrance/lanc-me-la-vie-est-belle-perfume-3-4-oz/index.html", "/vs/good-girl-blush-vs-la-vie-est-belle/", "Good Girl Blush vs La Vie Est Belle"),
        ("fragrance/lanc-me-la-vie-est-belle-perfume-3-4-oz/index.html", boxing_href, boxing_label),
        ("fragrance/lanc-me-la-vie-est-belle-perfume/index.html", boxing_href, boxing_label),
        ("fragrance/carolina-herrera-good-girl-perfume/index.html", "/vs/lancome-idole-vs-good-girl/", "Lancôme Idôle vs Good Girl"),
        ("fragrance/carolina-herrera-good-girl-perfume/index.html", boxing_href, boxing_label),
        ("fragrance/carolina-herrera-good-girl-perfume-5-1-oz/index.html", "/vs/lancome-idole-vs-good-girl/", "Lancôme Idôle vs Good Girl"),
        ("fragrance/carolina-herrera-good-girl-perfume-5-1-oz/index.html", boxing_href, boxing_label),
        ("fragrance/carolina-herrera-good-girl-blush-perfume/index.html", "/vs/good-girl-blush-vs-la-vie-est-belle/", "Good Girl Blush vs La Vie Est Belle"),
        ("fragrance/carolina-herrera-good-girl-blush-perfume/index.html", boxing_href, boxing_label),
        ("fragrance/azzaro-the-most-wanted-parfum-cologne-3-4-oz/index.html", "/vs/azzaro-most-wanted-vs-versace-eros-flame/", "Most Wanted Parfum vs Eros Flame"),
        ("fragrance/azzaro-the-most-wanted-parfum-cologne-3-4-oz/index.html", boxing_href, boxing_label),
        ("fragrance/azzaro-the-most-wanted-parfum-cologne/index.html", boxing_href, boxing_label),
        ("fragrance/versace-eros-flame-cologne/index.html", "/vs/azzaro-most-wanted-vs-versace-eros-flame/", "Most Wanted Parfum vs Eros Flame"),
        ("fragrance/versace-eros-flame-cologne/index.html", boxing_href, boxing_label),
        ("vs/index.html", "/vs/lancome-idole-vs-la-vie-est-belle/", "Lancôme Idôle vs La Vie Est Belle"),
        ("vs/index.html", "/vs/lancome-idole-vs-good-girl/", "Lancôme Idôle vs Good Girl"),
        ("vs/index.html", "/vs/good-girl-blush-vs-la-vie-est-belle/", "Good Girl Blush vs La Vie Est Belle"),
        ("vs/index.html", "/vs/azzaro-most-wanted-vs-versace-eros-flame/", "Most Wanted Parfum vs Eros Flame"),
    )
    for rel, href, label in bottle_links:
        _splice_after_link(rel, href, label)
    for rel in ("gifts/christmas-cologne-gift-sets/index.html","gifts/holiday-gift-sets/index.html","index.html"):
        path=f"{OUT}/{rel}"
        if not os.path.isfile(path):
            continue
        text=open(path, encoding="utf-8").read()
        if "id='post-christmas-crosslink'" in text:
            continue
        bits=[]
        if os.path.isfile(f"{OUT}/boxing-day-fragrance-deals/index.html"):
            bits.append(f"<a href='{PREFIX}/boxing-day-fragrance-deals/'>Boxing Day fragrance deals</a>")
        if os.path.isfile(f"{OUT}/after-christmas-fragrance-deals/index.html"):
            bits.append(f"<a href='{PREFIX}/after-christmas-fragrance-deals/'>After-Christmas fragrance deals</a>")
        if os.path.isfile(f"{OUT}/new-years-eve-fragrance-deals/index.html"):
            bits.append(f"<a href='{PREFIX}/new-years-eve-fragrance-deals/'>New Year's Eve fragrance deals</a>")
        if not bits:
            continue
        note=("<p id='post-christmas-crosslink'>After Christmas, or spending a gift card? "
              +" · ".join(bits)+".</p>")
        lead=re.search(r"<div class=['\"]lead-offer['\"]>.*?</div>", text, flags=re.S)
        if lead:
            text=text[:lead.end()]+note+text[lead.end():]
        else:
            h1=re.search(r"</h1>", text)
            if not h1:
                continue
            text=text[:h1.end()]+note+text[h1.end():]
        open(path, "w", encoding="utf-8").write(text)
    for rel in ("gifts/perfume-gifts-for-her-under-30/index.html","gifts/perfume-gifts-for-her-under-40/index.html",
                "gifts/perfume-gifts-for-her-under-50/index.html","gifts/christmas-cologne-gift-sets/index.html",
                "gifts/stocking-stuffer-fragrances/index.html"):
        path=f"{OUT}/{rel}"
        if not os.path.isfile(path):
            continue
        text=open(path, encoding="utf-8").read()
        if "id='post-christmas-deals-banner'" in text:
            continue
        bits=[]
        for href, label in (("/boxing-day-fragrance-deals/", "Boxing Day fragrance deals"),
                            ("/new-years-eve-fragrance-deals/", "New Year's Eve fragrance deals"),
                            ("/after-christmas-fragrance-deals/", "After-Christmas fragrance deals")):
            if os.path.isfile(f"{OUT}{href}index.html"):
                bits.append(f"<a href='{PREFIX}{href}'>{e(label)}</a>")
        if not bits:
            continue
        note=("<p id='post-christmas-deals-banner'>Shopping after Christmas, or spending a gift card? Live checked prices: "
              +" · ".join(bits)+".</p>")
        lead=re.search(r"<div class=['\"]lead-offer['\"]>.*?</div>", text, flags=re.S)
        if lead:
            text=text[:lead.end()]+note+text[lead.end():]
        else:
            h1=re.search(r"</h1>", text)
            if not h1:
                continue
            text=text[:h1.end()]+note+text[h1.end():]
        open(path, "w", encoding="utf-8").write(text)
    page_path=f"{OUT}/best/after-christmas-cologne-deals/index.html"
    if os.path.isfile(page_path):
        text=open(page_path, encoding="utf-8").read()
        extra=[]
        for href, label in (
            ("/best/after-christmas-perfume-deals/", "After-Christmas perfume deals"),
            ("/montblanc-legend-deals/", "Montblanc Legend deals"),
            ("/paco-rabanne-invictus-deals/", "Invictus deals"),
            ("/jean-paul-gaultier-le-male-deals/", "Le Male deals"),
        ):
            if os.path.isfile(f"{OUT}{href}index.html") and f"href='{PREFIX}{href}'" not in text:
                extra.append(f"<a href='{PREFIX}{href}'>{e(label)}</a>")
        if extra:
            if "<p class='chips'>" in text:
                text=text.replace("<p class='chips'>", "<p class='chips'>"+"".join(extra), 1)
            else:
                h1=re.search(r"</h1>", text)
                if h1:
                    text=text[:h1.end()]+f"<p class='chips'>{''.join(extra)}</p>"+text[h1.end():]
            open(page_path, "w", encoding="utf-8").write(text)
write_after_christmas_page()
write_after_christmas_perfume_page()
write_after_christmas_fragrance_hub()
write_boxing_day_fragrance_hub()
write_new_years_eve_fragrance_hub()
import sales_pages
sales_pages.build_pages(globals())
print(f"freshness guard: {len(FRESH_STATS['noted'])} rows flagged with a last-checked note, {len(FRESH_STATS['hidden'])} rows hidden after 72 hours")
print(f"best-sellers Nov 15: {len(NOV15['replaced'])} stamps replaced from the daily check, {len(NOV15['hidden'])} rows hidden")
_best_html=open(f"{OUT}/best-sellers/index.html", encoding="utf-8").read()
if "Nov 15" in _best_html:
    raise SystemExit("best sellers still stamps Nov 15")
render_bf_brand_pages()
render_black_friday_hub()
sales_pages.apply_links(globals())
link_after_christmas()
def apply_money_chips():
    """Homepage only: Black Friday and Cyber Monday buys, directly under the lead price and before the newsletter."""
    specs=[
        (BF_HUB_PATH, "Black Friday hub"),
        (BF_COLOGNE_PATH, "Black Friday cologne"),
        (BF_PERFUME_PATH, "Black Friday perfume"),
        (BF_U30_PATH, "Black Friday under $30"),
        (CM_PATH, "Cyber Monday"),
        ("/gifts/black-friday-gift-sets/", "Black Friday gift sets"),
    ]
    def _home_chip_ok(href):
        if not href.startswith("/gifts/") or href.strip("/")=="gifts": return True
        return not gift_noindex(href.strip("/").split("/")[-1])
    links=[]
    for href, label in specs:
        rel=href.strip("/")+"/index.html"
        if os.path.isfile(f"{OUT}/{rel}") and _home_chip_ok(href):
            links.append((href, label))
    if len(links)<4:
        raise SystemExit(f"homepage money chips: only {len(links)} of the Black Friday and Cyber Monday pages exist")
    home_specs=(
        ("/gifts/christmas-fragrance-gifts-for-her/","Gifts for her"),
        ("/gifts/christmas-fragrance-gifts-for-him/","Gifts for him"),
        ("/gifts/best-fragrance-gifts-under-100/","Under $100"),
        ("/gifts/christmas-cologne-gifts-for-him-under-100/","Cologne under $100"),
        ("/gifts/christmas-perfume-gifts-for-her-under-100/","Perfume under $100"),
        ("/gifts/","Gift guides"),
        ("/gifts/holiday-gift-sets/","Holiday gift sets"),
        ("/gifts/christmas-cologne-gift-sets/","Cologne gift sets"),
        (BF_COLOGNE_PATH,"Black Friday cologne"),
        (BF_PERFUME_PATH,"Black Friday perfume"),
        (BF_U30_PATH,"Under $30"),
        ("/fragrance-gift-sets/","Gift sets"),
    )
    if cm_title_on():
        home_specs=((CM_PATH,"Cyber Monday"),)+tuple(item for item in home_specs if item[0]!=CM_PATH)
    bits=[]
    for href, label in home_specs:
        rel=href.strip("/")
        fp_page=f"{OUT}/{rel}/index.html"
        if os.path.isfile(fp_page) and _home_chip_ok(href):
            bits.append(f"<a href='{PREFIX}{href if href.endswith('/') else href+'/'}'>{e(label)}</a>")
    if len(bits)>12:
        bits=bits[:12]
    block="<p class='chips' id='home-chips'>"+"".join(bits)+"</p>"
    fp=f"{OUT}/index.html"
    text=open(fp, encoding="utf-8").read()
    if text.count(MONEY_MARK)!=1:
        raise SystemExit("homepage missing the money-page mark")
    lead_at=text.find("lead-offer")
    mark_at=text.find(MONEY_MARK)
    form_at=text.find('id="newsletter"')
    if not (0<=lead_at<mark_at<form_at):
        raise SystemExit("money chips are not between the lead Buy and the newsletter")
    open(fp, "w", encoding="utf-8").write(text.replace(MONEY_MARK, block, 1))
    print(f"homepage money chips: {len(links)} Black Friday and Cyber Monday links under the lead Buy")
    def _title_from_price(rel):
        page_fp=f"{OUT}/{rel}"
        if not os.path.isfile(page_fp): return ""
        page_text=open(page_fp, encoding="utf-8").read()
        title_m=re.search(r"<title>(.*?)</title>", page_text, re.S)
        if not title_m: return ""
        hit=re.search(r"From (\$[0-9]+\.[0-9]{2})", html.unescape(title_m.group(1)))
        return hit.group(1) if hit else ""
    home_text=open(fp, encoding="utf-8").read()
    hero_m=re.search(r"<p class='sub'>.*?</p>", home_text, re.S)
    if not hero_m:
        raise SystemExit("homepage hero sub line is missing")
    hero=hero_m.group(0)
    # Cyber Monday stays in the hero only through Dec 1, 2026, 11:59:59 PM ET.
    # After that the sub line keeps Black Friday and gifts. Requiring the
    # Cyber Monday link on Dec 2 and later failed the daily refresh.
    hero_links=[
        ("/black-friday-fragrance-deals/", "black-friday-fragrance-deals/index.html", "Black Friday fragrance deals"),
        ("/gifts/", "gifts/index.html", "Fragrance gifts"),
    ]
    if cm_title_on():
        hero_links.insert(0, ("/cyber-monday-fragrance-deals/", "cyber-monday-fragrance-deals/index.html", "Cyber Monday fragrance deals"))
    for href, rel, label in hero_links:
        price=_title_from_price(rel)
        if not price: continue
        old=f"<a href='{PREFIX}{href}'>{label}</a>"
        new=f"<a href='{PREFIX}{href}'>{label} from {price}</a>"
        if old not in hero:
            raise SystemExit(f"homepage hero is missing {label}")
        hero=hero.replace(old, new, 1)
    open(fp, "w", encoding="utf-8").write(home_text[:hero_m.start()]+hero+home_text[hero_m.end():])
    print("homepage hero: sale links include the checked from-price")
apply_money_chips()
link_after_christmas()
# ---------- 404 (GitHub Pages serves site/404.html for any unknown path) ----------
def _merchant_offers(d):
    """Approved prices for one bottle. A missing or stale price is skipped."""
    stores=("FragranceShop","Perfumania","FragranceNet","eCosmetics","HottPerfume")
    if not price_is_current(d.get("checked")): return None
    if d.get("in_stock") is False or not d.get("url"): return None
    price=d.get("price")
    if isinstance(price, bool) or not isinstance(price, (int, float)) or price<=0: return None
    blob=f"{d.get('name') or ''} {d.get('type') or ''} {d.get('kind') or ''}".lower()
    if d.get("kind") in ("set","mini"): return None
    if any(x in blob for x in ("gift set","tester","unboxed","decant","coffret")): return None
    by={}
    if d.get("retailer") in stores:
        by[d["retailer"]]=float(price)
    comps=d.get("comps")
    if isinstance(comps, dict): comps=[comps]
    if isinstance(comps, list):
        for c in comps:
            if not isinstance(c, dict): continue
            store=c.get("retailer")
            if store not in stores: continue
            cp=c.get("price")
            if isinstance(cp, bool) or not isinstance(cp, (int, float)) or cp<=0: continue
            if not price_is_current(c.get("checked") or d.get("checked")): continue
            if store not in by or float(cp)<by[store]:
                by[store]=float(cp)
    return by or None
def write_merchant_guide():
    """RM-11. Shipping, returns, and authenticity quoted from the stores' own pages.

    The cheapest-store counts are computed from this price check. A bottle that
    leaves the check leaves the count. No code or rating is added. Holiday
    order-by lines are the ones each store printed on its own page on Dec 13, 2026.
    """
    use_sid("about", "stores")
    checked="Dec 7, 2026"
    when=f"{upd:%b %-d, %Y}"
    wins={"FragranceShop":[],"Perfumania":[],"FragranceNet":[],"eCosmetics":[],"HottPerfume":[]}
    tracked=0
    ties=0
    for d in deals:
        by=_merchant_offers(d)
        if not by: continue
        tracked+=1
        low=min(by.values())
        leaders=[store for store, price in by.items() if abs(price-low)<0.009]
        if len(leaders)!=1:
            ties+=1
            continue
        wins[leaders[0]].append((d, by, low))
    def examples(rows):
        rows=sorted(rows, key=lambda item: (-(max(item[1].values())-item[2]), item[0].get("id") or ""))
        bits=[]
        for d, by, low in rows[:3]:
            others=[f"{store} {money(price)}" for store, price in sorted(by.items()) if store!=min(by, key=by.get)]
            other=(" Other checked prices: "+", ".join(others)+"." ) if others else ""
            bits.append(f"<li>{e(fullname(d))} {e(sz(d.get('size') or ''))} at {money(low)}.{e(other)}</li>")
        if not bits:
            return "<p>No tracked bottle in this check has this store alone at the lowest price.</p>"
        return "<ul>"+"".join(bits)+"</ul>"
    rows_html=[]
    for store in ("FragranceShop","Perfumania","FragranceNet","eCosmetics","HottPerfume"):
        rows_html.append(f"<tr><td>{store}</td><td>{len(wins[store])}</td></tr>")
    title=fit([
        "FragranceShop vs FragranceNet vs Perfumania",
        "Compare FragranceShop, FragranceNet, Perfumania",
        "Three Fragrance Stores Compared",
    ])
    desc=fit([
        f"Shipping, returns, and authenticity quoted from FragranceShop, FragranceNet, and Perfumania. Policy pages checked {checked}. Bottle counts use the {when} price check.",
        f"Compare FragranceShop, FragranceNet, and Perfumania using their own shipping, returns, and authenticity pages. Checked {checked}.",
        f"What FragranceShop, FragranceNet, and Perfumania publish about shipping, returns, and authenticity. Checked {checked}.",
    ], 160)
    if len(title)>60:
        raise SystemExit(f"store comparison: title is {len(title)} chars ({title})")
    if not (70<=len(desc)<=160):
        raise SystemExit(f"store comparison: meta is {len(desc)} chars ({desc})")
    faqs=[
        ("Which store is cheapest in this price check?",
         f"This check has {tracked} tracked bottles. FragranceShop is the only lowest price on {len(wins['FragranceShop'])}, Perfumania on {len(wins['Perfumania'])}, FragranceNet on {len(wins['FragranceNet'])}, eCosmetics on {len(wins['eCosmetics'])}, and HottPerfume on {len(wins['HottPerfume'])}. {ties} bottles are tied at the lowest price and are not counted for one store. A bottle that leaves the check leaves this count."),
        ("Do these pages promise delivery by December 25?",
         "No. This page does not promise December 25. FragranceNet's shipping page, read Dec 13, 2026, says to order Express by December 20 at 12 p.m. EST, or Overnight by December 21 at 12 p.m. EST, for delivery by December 24. Express is not guaranteed. Overnight is. Perfumania's shipping policy page shows a banner: Holiday Shipping Deadline: Order by December 15 at 3 pm EST. HottPerfume's shipping page lists standard shipping through December 19 and says it cannot guarantee arrival. FragranceShop and eCosmetics do not publish a holiday order-by date. The Christmas shipping deadlines page quotes each of those pages."),
        ("Where do the policy sentences come from?",
         f"Each shipping, returns, and authenticity sentence is quoted from the store page linked beside it. Those pages were checked {checked}. The holiday order-by lines were read Dec 13, 2026. This page does not add a rating."
         + (" The HottPerfume reader code is HottPerfume's own offer and is not one of those policy quotes." if _hott_coupon() else " This page does not add a coupon code.")),
    ]
    hp_offer=""
    if _hott_coupon():
        hp_offer=(f"<p>HottPerfume code {e(_hott_coupon()['code'])}: extra 10% off orders of $50 or more, "
                  "stackable on HottPerfume sale prices. "
                  "The bottle prices above are the checked prices before that code. This page does not calculate a price after the code.</p>"+_hott_note_html())
    body=(
        "<h1>FragranceShop, FragranceNet, and Perfumania</h1>"
        f"<p class='sub'>Policy pages checked {checked}. Holiday order-by lines read Dec 13, 2026. The bottle counts use the price check from {e(when)}. "
        + ("The HottPerfume reader code is in the HottPerfume section. Bottle prices are before that code. This page does not add a rating." if _hott_coupon() else "This page does not add a coupon code or a rating.")
        + "</p>"
        + "<div class='box'><h2 style='margin-top:0'>Which store is cheapest here</h2>"
        +f"<p>{tracked} tracked bottles have a current price at FragranceShop, Perfumania, FragranceNet, eCosmetics, or HottPerfume. A tie at the lowest price is not given to one store in this table. Gift sets, minis, testers, and unboxed bottles are left out. Ulta is compare-at only and is not in this count.</p>"
        +"<p>eCosmetics is listed when the catalog has the same sealed bottle, concentration, and size. It is the buy button only when its price is lower than the other stores. This page does not quote eCosmetics shipping or returns.</p>"
        +"<p>HottPerfume is listed when the same sealed bottle, concentration, and size is in stock there. The buy button is HottPerfume when that price is equal to or lower than the other stores. A higher HottPerfume price stays in the comparison. This page does not quote HottPerfume shipping or returns, and it does not use HottPerfume's suggested retail price.</p>"
        +hp_offer
        +"<table><thead><tr><th>Store</th><th>Bottles where it is the only lowest price</th></tr></thead><tbody>"
        +"".join(rows_html)+"</tbody></table>"
        +"<h3>FragranceShop examples</h3>"+examples(wins["FragranceShop"])
        +"<h3>Perfumania examples</h3>"+examples(wins["Perfumania"])
        +"<h3>FragranceNet examples</h3>"+examples(wins["FragranceNet"])
        +"<h3>eCosmetics examples</h3>"+examples(wins["eCosmetics"])
        +"<h3>HottPerfume examples</h3>"+examples(wins["HottPerfume"])
        +"</div>"
        +"<div class='box'><h2 style='margin-top:0'>Shipping</h2>"
        +"<p>FragranceShop's shipping page says standard shipping in the lower 48 states costs $7.95, and is free for U.S. orders over $50, with delivery in 5-10 business days excluding weekends and holidays. "
        +"<a href='https://www.fragranceshop.com/shipping-information/' rel='noopener'>FragranceShop shipping</a>.</p>"
        +"<p>FragranceNet's shipping page, read Dec 13, 2026, lists Holiday Express shipping (transit 1-3 business days, free on orders of $59 or more and $8.95 under $59), No-Rush shipping (transit 2-7 business days, free on orders of $59 or more and $5.95 under $59), and 1-Business Day shipping (same day if ordered by 12 p.m. ET, starting at $17.95). "
        +"For delivery by December 24 it says to order Express by December 20 at 12 p.m. EST, or Overnight by December 21 at 12 p.m. EST. Express is not a guaranteed service. Overnight is. "
        +"<a href='https://www.fragrancenet.com/help/shippinginfo' rel='noopener'>FragranceNet shipping</a>.</p>"
        +"<p>FragranceShop's shipping page, read Dec 13, 2026, does not list a Christmas order-by date. Perfumania's shipping policy page shows this banner: Holiday Shipping Deadline: Order by December 15 at 3 pm EST. "
        +"<a href='"+PREFIX+"/christmas-shipping-deadlines-2026/'>Christmas shipping deadlines</a> quotes each store's page, including HottPerfume and eCosmetics.</p>"
        +"<p>Perfumania publishes two shipping pages, and they do not list the same standard rate. The shipping-and-returns page says standard shipping to the 48 states is free over $59 or $7.50 under $59, in 3-5 business days. The shipping-policy page says standard ground shipping is $6.95 in 4-8 business days. This guide does not choose between those two pages. "
        +"<a href='https://www.perfumania.com/pages/shipping-and-returns' rel='noopener'>Perfumania shipping and returns</a>. "
        +"<a href='https://www.perfumania.com/pages/shipping-policy' rel='noopener'>Perfumania shipping policy</a>.</p></div>"
        +"<div class='box'><h2 style='margin-top:0'>Returns</h2>"
        +"<p>FragranceShop says you have 30 days from the delivery date to return unopened merchandise, excluding skincare and haircare, for a refund of the purchase price excluding shipping. Opened products are subject to a 15% restocking fee. Used merchandise cannot be returned for credit or refund. A return authorization number is required. "
        +"<a href='https://www.fragranceshop.com/returns/' rel='noopener'>FragranceShop returns</a>.</p>"
        +"<p>FragranceNet says you may return unopened merchandise, except skincare, haircare, and makeup, in its original condition within 30 days of receipt for a full refund minus shipping charges. A return merchandise authorization number is required. "
        +"<a href='https://www.fragrancenet.com/help/returns_cancellations' rel='noopener'>FragranceNet returns</a>.</p>"
        +"<p>Perfumania's return policy says you may return unopened and unused merchandise in its original condition within 30 days for a full refund. It does not accept returns of cosmetics, hair care, or skincare. "
        +"<a href='https://www.perfumania.com/pages/return-policy' rel='noopener'>Perfumania returns</a>.</p></div>"
        +"<div class='box'><h2 style='margin-top:0'>Authenticity</h2>"
        +"<p>FragranceShop's customer service page says: \"Absolutely, all our products are authentic. We pride ourselves on offering only genuine brand-name items.\" "
        +"<a href='https://www.fragranceshop.com/customer-service/' rel='noopener'>FragranceShop customer service</a>.</p>"
        +"<p>FragranceNet's about page answers \"Are the perfumes and colognes on FragranceNet.com 100% authentic?\" with: \"Yes. We sell 100% original fragrances and beauty products, not imitations or knock-offs.\" "
        +"<a href='https://www.fragrancenet.com/help/aboutus' rel='noopener'>FragranceNet about</a>.</p>"
        +"<p>Perfumania's homepage answers \"Is Perfumania authentic?\" with: \"Yes. Every fragrance sold on Perfumania.com and in our 200+ retail stores is 100% authentic, sourced directly from designer brands and authorized distributors.\" "
        +"<a href='https://www.perfumania.com/' rel='noopener'>Perfumania</a>.</p></div>"
        +faqhtml(faqs)
        +f"<p><a href='{PREFIX}/how-we-check-prices/'>How we check prices</a> · <a href='{PREFIX}/about/'>About</a></p>"
    )
    article={
        "@context":"https://schema.org",
        "@type":"Article",
        "headline":title,
        "dateModified":f"{upd:%Y-%m-%d}",
        "author":{"@type":"Organization","name":NAME},
        "publisher":{"@type":"Organization","name":NAME},
        "mainEntityOfPage":f"{BASE}{PREFIX}/guides/fragranceshop-vs-fragrancenet-vs-perfumania/",
    }
    page("guides/fragranceshop-vs-fragrancenet-vs-perfumania/index.html", title, desc, body, [article, faqld(faqs)], feed=True)
    print(f"store comparison: {tracked} bottles, title {len(title)} chars, meta {len(desc)} chars")
def write_how_we_check():
    """RM-08. The price method, stated from the scripts. No bottle price is typed in."""
    use_sid("about", "prices")
    when=f"{upd:%b %-d, %Y}"
    title=fit(["How We Check Fragrance Prices", "How ScentDealsDaily Checks Prices", "How We Check Prices"])
    desc=fit([
        f"Prices are read from Perfumania, FragranceShop, FragranceNet, and the eCosmetics catalog. A row older than 72 hours is hidden. Checked {when}.",
        f"How ScentDealsDaily checks Perfumania, FragranceShop, FragranceNet, and eCosmetics. Prices older than 72 hours are hidden. Updated {when}.",
        "How ScentDealsDaily checks fragrance prices at Perfumania, FragranceShop, FragranceNet, and eCosmetics, and which sellers are left out.",
    ], 160)
    if not (70<=len(desc)<=160):
        raise SystemExit(f"how we check prices: meta is {len(desc)} chars ({desc})")
    if len(title)>60:
        raise SystemExit(f"how we check prices: title is {len(title)} chars ({title})")
    faqs=[
        ("Which stores are checked, and how often?",
         "The price refresh runs every day at 11:17 UTC. A push to main builds and deploys the site from the prices already on file, so a site fix does not wait on a catalog crawl. The refresh reads Perfumania's public product JSON, FragranceShop's public store API, and FragranceNet's public product pages. A miss is not filled in with a guessed price. A FragranceShop 403, 429, or 5xx is retried. If it still fails, the last verified price and its checked time stay."),
        ("Which sellers are left out?",
         "Buy buttons can go to FragranceShop, Perfumania, FragranceNet, eCosmetics, or HottPerfume. eCosmetics is the button only when its price is lower than the other stores on that bottle and size. HottPerfume is the button when its price is equal to or lower than the other stores. A higher price is only listed beside them. Ulta can appear as a stored compare-at price and is not a buy button. Amazon, eBay, Walmart, PerfumesAmerica, Nordstrom Rack, and Sephora are left off by host. Bestseller lists also skip Versace Bright Crystal, including Absolu. Testers, unboxed bottles, decants, samples, and body products are skipped when matching a sealed spray."),
        ("What does the compare-at price mean?",
         "On a Perfumania deal it is that variant's compare-at price when it is higher than the selling price. On FragranceShop it is the store's regular price when that is higher. On FragranceNet it is the retail price printed on that size's page when it is higher. If the selling store's own compare-at is under 15% off, the page can use the highest stored price from another authorized retailer, such as an Ulta price already saved in the config, and it names that retailer. A deal still under 15% off is dropped."),
        ("What happens when a price is old?",
         "A row older than 48 hours shows the last-checked date. A row older than 72 hours is left off the cards and out of the price markup, unless that row was kept because a FragranceShop fetch failed and the last verified price is still the one on the page. The page stays up. Its check-price link is the tracked store link, with a sid. If a refresh fails for more than a fifth of Perfumania fetches and the previous file is under 48 hours old, that file is kept. A blocked FragranceNet fetch keeps the last checked FragranceNet price."),
        ("What if a bottle leaves the price check?",
         "It is recorded as dropped and is not given an old price. A product page that was already published stays at the same URL without a price. Winner hubs skip that bottle and still publish the hub URL."),
        ("Do commissions change the listed price?",
         "No. The price is the one read on the store page. When two of FragranceShop, Perfumania, and FragranceNet are within 5%, rounded to the cent, the buy button goes to the higher-commission store. Those rates are HottPerfume 12.5%, FragranceShop 5%, Perfumania 4%, and FragranceNet 0.10%. A wider gap keeps the lower price. eCosmetics is the button only when its price is lower than every other store on that bottle and size. HottPerfume is the button when its price is equal to or lower than the other stores. A higher HottPerfume price does not take the button. A switch that would leave the deal under 15% off the stored compare-at is skipped."),
    ]
    body=(
        "<h1>How we check prices</h1>"
        f"<p class='sub'>What the daily refresh actually does. This page does not add a bottle price. File date {e(when)}.</p>"
        "<div class='box'><h2 style='margin-top:0'>The daily check</h2>"
        "<p>GitHub Actions runs the price refresh at 11:17 UTC, about 7:17 AM Eastern during daylight time and 6:17 AM Eastern in winter. A push to main builds and deploys the site without crawling the stores again. The daily refresh re-checks HottPerfume pages for bottles the site already tracks. The full HottPerfume sitemap crawl runs weekly.</p>"
        "<p>Perfumania prices come from the public Shopify product JSON for each handle in the config, plus the storefront file that says whether a variant is in stock. The refresh waits between products. FragranceShop prices come from that store's public product API. A 403, 429, or 5xx is retried with backoff. If the fetch still fails, the last verified price and its checked time stay on the row. A confirmed out-of-stock size is not given that old price. A bottle is attached only when the brand, name, concentration, and size match a sealed spray. FragranceNet prices are read from the public product page. A blocked FragranceNet fetch keeps the last price already stored for that row. eCosmetics prices come from the Commission Junction catalog saved on December 10, 2026. A row is added only when the name, concentration, and size match a sealed bottle already on the site, and only when that catalog row is in stock. HottPerfume prices come from public product pages saved in data/hottperfume.json. A matched re-check older than about 18 hours reads those tracked pages again. The full catalog crawl is weekly. A price older than three days is not shown as current. A missing size is skipped. Open-box bottles and Versace Bright Crystal, including Absolu, are left out.</p>"
        "<p>The refresh does not request an affiliate click URL. It uses the plain retailer product URL.</p>"
        +("<p>When the HottPerfume reader code in the config is on, the page shows it beside the HottPerfume price. The price stays the checked selling price. The page does not subtract the code from that price.</p>" if _hott_coupon() else "")
        +"</div>"
        +"<div class='box'><h2 style='margin-top:0'>Stores we list, and stores we leave out</h2>"
        +"<p>A buy button can go to FragranceShop, Perfumania, FragranceNet, eCosmetics, or HottPerfume. eCosmetics is the button only when its catalog price is lower than the other stores on that bottle and size. HottPerfume is the button when its price is equal to or lower than the other stores on that bottle and size. Its suggested retail price is not used as a was price. Ulta is not a buy button. An Ulta amount is used only when the config already stored it as a compare-at price.</p>"
        +"<p>Amazon, eBay, Walmart, PerfumesAmerica, Nordstrom Rack, and Sephora are excluded by host. Bestseller lists also skip a product whose name matches Versace Bright Crystal. Testers, unboxed bottles, decants, samples, minis, oils, and body products are skipped when the match is for a sealed spray.</p>"
        +"<p>A deal is published only when it is at least 15% below its compare-at price. Gift-catalog minis and boxed sets are listed at the checked price without that 15% rule. They still have to be in stock on the store page.</p></div>"
        +"<div class='box'><h2 style='margin-top:0'>The compare-at price</h2>"
        +"<p>The crossed-out price is a price the store page listed, not a number this site made up. For Perfumania it is the variant compare-at price when that is higher than the selling price. For FragranceShop it is the regular price from the store API when that is higher. For FragranceNet it is the retail price printed for that size when that is higher.</p>"
        +"<p>If the selling store's own compare-at is under 15% off, the refresh can use the highest stored price from another authorized retailer for the same bottle and label that retailer. Those stored rows include Ulta prices already saved in the config. They are not re-fetched from Ulta during the daily run. A row that is still under 15% off is dropped.</p></div>"
        +"<div class='box'><h2 style='margin-top:0'>Freshness</h2>"
        +"<p>Each row keeps the time it was checked. Older than 48 hours, the page says last checked and the date. Older than 72 hours, the price comes off the card and out of the price markup. The page stays, and the check-price button is a tracked store link. A price kept after a failed FragranceShop fetch stays on the page with that last-checked date. A HottPerfume price older than three days is left off the same way, even when the rest of the check is current.</p>"
        +"<p>The daily file of checked prices is kept per bottle and store. A bottle page lists the recorded low, the recorded high, and the number of days for each store that has a row, plus a small chart of those stored prices. The line \"Lowest price we've recorded\" is added only when today's price at that store is at or under every stored price for the same bottle and store, and that store has at least 7 recorded days. Today's drops are prices at least 5% and $3 under that bottle's own median over its recent recorded days at that store. A drop over 60%, or a series whose prices look like two sizes, is left off. A bottle missing from the file is skipped.</p>"
        +"<p>If more than a fifth of the Perfumania fetches fail and the previous file is under 48 hours old, the refresh keeps that file instead of publishing a short list. If more than half of the FragranceShop fetches fail on the same terms, the previous FragranceShop prices for those rows are kept. If the FragranceShop catalog fetch fails the same way, the previous catalog rows are kept. If the gift catalog comes back empty, the previous gift rows are kept.</p></div>"
        +"<div class='box'><h2 style='margin-top:0'>A bottle that drops out</h2>"
        +"<p>A product that 404s, a size that is missing, a tester, or a discount under 15% is recorded as dropped and left out of the live list. The page does not keep the old price as if it were current.</p>"
        +"<p>A product URL that was already published stays up after its row leaves the check. It shows no price. The button says to check the current price at the store and uses that store's tracked link. When FragranceShop is the store, the page says it is currently out of stock there. If another approved store has that bottle in stock, or a close bottle from the same line is in stock, the page shows that price and a tracked Buy button. Winner hubs skip a bottle that is not in the check. The hub URL is still written. If none of that line is priced, the hub says so and is left out of the sitemap.</p></div>"
        +"<div class='box'><h2 style='margin-top:0'>Affiliate disclosure</h2>"
        +"<p>We may earn a commission when you buy through a link, at no extra cost to you. That commission does not change the price on the store page. Among FragranceShop, Perfumania, and FragranceNet the button uses FragranceShop at 5%, Perfumania at 4%, and FragranceNet at 0.10%. When the higher price is within 5% of the lower price, rounded to the cent, the higher-commission store is the button. A wider gap keeps the lower price. eCosmetics is the button only when its price is lower than every other store on that bottle and size. It is not given the button just because the prices are close. A move that would leave the deal under 15% off the stored compare-at is skipped. The other approved price is noted beside the button when we have one.</p>"
        +"<p>Men's cologne gift pages may include a sponsored Simpletics link. It is labeled Sponsored. It is not a fragrance price.</p>"
        +f"<p>More on commissions: <a href='{PREFIX}/disclosure/'>affiliate disclosure</a>. Shipping, returns, and authenticity wording from each store's own pages is on <a href='{PREFIX}/guides/fragranceshop-vs-fragrancenet-vs-perfumania/'>the store comparison</a>.</p></div>"
        + faqhtml(faqs)
    )
    page("how-we-check-prices/index.html", title, desc, body, [faqld(faqs)], feed=False)
    print(f"how we check prices: title {len(title)} chars, meta {len(desc)} chars")
write_how_we_check()
write_merchant_guide()
def write_404():
    """Branded not-found page using the same header, footer, and CSS as every other page.

    index=False keeps it out of PAGES, so the sitemap rewrite, llms.txt, the RSS feed,
    and IndexNow (which submits sitemap.xml) never see it.
    Links are root-relative because this file is served at whatever path was requested.
    Gift-guide links are GIFT_SUBPAGES, the same list the /gifts/ hub just wrote.
    Deal cards are the checked deals only. No price is typed in by hand.
    """
    use_sid("404")
    if not GIFT_SUBPAGES:
        raise SystemExit("404 page: gift guide list is empty")
    entry=[(f"{PREFIX}/","Homepage"),(f"{PREFIX}/gifts/","Holiday gifts"),
           (f"{PREFIX}/men/","Men's deals"),(f"{PREFIX}/women/","Women's deals")]
    start=("<section class='box'><h2 style='margin-top:0'>Start here</h2><div class='chips'>"
           +"".join(f"<a href='{href}'>{e(label)}</a>" for href,label in entry)+"</div></section>")
    guides=gift_guide_section("Gift guides", [(slug, title) for slug, title in GIFT_SUBPAGES if not gift_noindex(slug) and slug not in GIFT_CANONICAL_OVERRIDES])
    top=[d for d in deals if isinstance(d.get("price"),(int,float)) and not isinstance(d.get("price"),bool)
         and isinstance(d.get("was"),(int,float)) and not isinstance(d.get("was"),bool)
         and d.get("url") and d.get("retailer")][:4]
    deals_html=""
    if top:
        deals_html=("<h2>A few of today's top deals</h2>"
                    "<p class='sub'>Largest checked discount first. Prices are the ones we checked.</p>"
                    f"<div class='grid'>{''.join(card(d) for d in top)}</div>")
    page("404.html", f"Page not found | {NAME}",
         "That page isn't on ScentDealsDaily. Browse today's fragrance deals, the holiday gift guides, and men's and women's deals.",
         "<h1>Page not found</h1><p class='sub'>That page isn't on ScentDealsDaily. The link may be old, or the address was mistyped.</p>"
         +start+guides+deals_html,
         index=False)
    text=open(f"{OUT}/404.html",encoding="utf-8").read()
    if '<meta name="robots" content="noindex">' not in text:
        raise SystemExit("404.html missing noindex")
    if "<h1>Page not found</h1>" not in text:
        raise SystemExit("404.html missing not-found heading")
    if any(u.rstrip("/").endswith("/404.html") for u in PAGES):
        raise SystemExit("404 page was added to the page index")
    refs=[html.unescape(a or b).strip() for a,b in re.findall(r"""(?:href|src|srcset)\s*=\s*(?:"([^"]*)"|'([^']*)')""", text)]
    for ref in refs:
        if not ref or ref.startswith(("#","mailto:","tel:","javascript:","data:","http://","https://","/")):
            continue
        raise SystemExit(f"404.html link is not root-relative or absolute: {ref}")
    if _section_anchors("404.html","Gift guides")!=_section_anchors("gifts/index.html","Gift guides"):
        raise SystemExit("404 gift guides drifted from the /gifts/ hub")
    for href,label in entry:
        if f"<a href='{href}'>{e(label)}</a>" not in text:
            raise SystemExit(f"404.html missing entry link {label} {href}")
    intro=re.search(r"<h1>Page not found</h1><p class='sub'>(.*?)</p>", text)
    if not intro or "$" in intro.group(1):
        raise SystemExit("404 intro is missing or states a price")
    for d in top:
        price=f"${d['price']:.2f}"
        was=f"${d['was']:.2f}"
        if price not in text or was not in text:
            raise SystemExit(f"404 card missing the checked price for {d.get('id')}")
    print(f"404.html: {len([s for s,_ in GIFT_SUBPAGES if not gift_noindex(s)])} indexed gift guides, {len(top)} top deals, noindex")
write_404()
def assert_404_unlisted():
    """sitemap.xml and llms.txt are what crawlers and IndexNow read. The feed is the same set."""
    for rel in ("sitemap.xml","llms.txt","feed.xml"):
        blob=open(f"{OUT}/{rel}",encoding="utf-8").read()
        if "404.html" in blob:
            raise SystemExit(f"{rel} lists the 404 page")
    n=len(re.findall(r"<loc>", open(f"{OUT}/sitemap.xml",encoding="utf-8").read()))
    if n!=len(sitemap_urls()):
        raise SystemExit(f"sitemap has {n} urls, page index has {len(sitemap_urls())}")
    print(f"404.html excluded from sitemap ({n} urls), llms.txt, feed.xml, and IndexNow")
def _ship_checked_label(raw):
    text=str(raw or "").strip()
    if len(text)>=10:
        try:
            day=datetime.date.fromisoformat(text[:10])
        except ValueError:
            return text
        return f"{day:%b} {day.day}, {day.year}"
    return text
def write_christmas_shipping():
    """One page of quoted shipping deadlines. A missing store or bottle is left out."""
    try:
        import shipping
        doc=shipping.load()
    except Exception as exc:
        print(f"christmas shipping: {exc}")
        doc={"merchants":[]}
    rows=[r for r in (doc.get("merchants") or []) if isinstance(r, dict) and r.get("merchant")]
    checked=_ship_checked_label(doc.get("checked") or "2026-12-13")
    sections=[]
    dated=[]
    undated=[]
    for row in rows:
        name=str(row.get("merchant") or "").strip()
        source=str(row.get("source") or "").strip()
        source_html=""
        if source.startswith("https://") and not links.is_tracking_url(source) and not links.is_internal_redirect(source):
            source_html=f"<a href='{e(source)}' rel='noopener'>{e(name)} shipping page</a>"
        bits=[f"<h2>{e(name)}</h2>"]
        note=str(row.get("holiday_note") or "").strip()
        if note:
            bits.append(f"<p>{e(note)}</p>")
        deadlines=[item for item in (row.get("deadlines") or []) if isinstance(item, dict) and str(item.get("quote") or "").strip()]
        transit=[item for item in (row.get("transit") or []) if isinstance(item, dict) and str(item.get("time") or "").strip()]
        if deadlines:
            dated.append(name)
            body_rows=[]
            for item in deadlines:
                method=str(item.get("method") or "").strip()
                quote=str(item.get("quote") or "").strip()
                passed=""
                try:
                    import shipping as _shipping
                    if not _shipping.deadline_open(item, doc=doc):
                        passed=" That order-by time has passed."
                except Exception:
                    passed=""
                body_rows.append(f"<tr><td>{e(method)}</td><td>{e(quote)}{e(passed)}</td></tr>")
            bits.append("<table><thead><tr><th>Method</th><th>What that page says</th></tr></thead><tbody>"+"".join(body_rows)+"</tbody></table>")
        else:
            undated.append(name)
            bits.append("<p>This page does not state a holiday order-by date.</p>")
        if transit:
            trows=[]
            for item in transit:
                detail=str(item.get("detail") or "").strip()
                trows.append(f"<tr><td>{e(item.get('method') or '')}</td><td>{e(item.get('time') or '')}</td><td>{e(detail)}</td></tr>")
            bits.append("<table><thead><tr><th>Method</th><th>Transit time</th><th>What that page says</th></tr></thead><tbody>"+"".join(trows)+"</tbody></table>")
        if source_html:
            bits.append(f"<p class='meta'>Source: {source_html}. Checked {e(_ship_checked_label(row.get('checked') or doc.get('checked')))}.</p>")
        sections.append("".join(bits))
    by_id={d.get("id"): d for d in deals if isinstance(d, dict)}
    bottle_ids=(
        "fs-jpg-le-male-le-parfum-4-2",
        "fs-lancome-la-vie-est-belle-edp-3-4",
        "fs-ch-good-girl-edp-2-7",
        "fs-jpg-le-male-elixir-parfum-4-2",
        "fs-mm-afternoon-delight-edt-3-4",
        "calvin-klein-free-mens-eau-de-toilette-spray",
    )
    links_html=[]
    for deal_id in bottle_ids:
        d=by_id.get(deal_id)
        if not isinstance(d, dict) or d.get("in_stock") is False:
            continue
        if not price_is_current(d.get("checked")) or _price_of(d) is None:
            continue
        if not d.get("brand") or not d.get("name"):
            continue
        href=f"{PREFIX}/fragrance/{frag_slug(d)}/"
        rel=f"fragrance/{frag_slug(d)}/index.html"
        if not os.path.isfile(f"{OUT}/{rel}"):
            continue
        links_html.append(f"<a href='{href}'>{e(fullname(d))}</a>")
    bottles=("<p>These bottles have a checked price today: "+" · ".join(links_html)+".</p>") if links_html else ""
    dated_bit=", ".join(dated) if dated else "none of these stores"
    undated_bit=", ".join(undated) if undated else "none"
    faqs=[
        ("Which stores published a Christmas order-by date?",
         f"On the {checked} read, a holiday order-by date was on the page for {dated_bit}. No holiday order-by date was on the page for {undated_bit}. A store that is not in this list was not given a date."),
        ("Does an order-by date mean the bottle arrives on December 25?",
         "No. The date is the one that store published for its own shipping method. HottPerfume says it cannot guarantee arrival. FragranceNet says Express is not a guaranteed service and Overnight is. This page does not turn a transit time into an order-by date."),
        ("What if the store did not publish a date?",
         "The table shows the transit time that store published. If the page did not state a transit time either, that store's row says so and this page does not add one."),
    ]
    title=fit(["Christmas Shipping Deadlines 2026", "Christmas Delivery Deadlines 2026"])
    desc=fit([
        f"Order-by dates and transit times quoted from FragranceShop, FragranceNet, Perfumania, eCosmetics, and HottPerfume. Checked {checked}.",
        f"Christmas shipping deadlines quoted from each store's own page. Checked {checked}. No date was added.",
    ], 160)
    indexed=bool(rows)
    if indexed:
        if len(title)>60:
            raise SystemExit(f"shipping page title is {len(title)} chars ({title})")
        if not (70<=len(desc)<=160):
            raise SystemExit(f"shipping page meta is {len(desc)} chars ({desc})")
    body=(f"<h1>Christmas shipping deadlines 2026</h1>"
          f"<p class='sub'>Each line is quoted from that store's own shipping page. Checked {e(checked)}. This page does not invent a date.</p>"
          +"".join(sections)
          +bottles
          +f"<p><a href='{PREFIX}/coupons/'>Coupon codes</a> lists only codes this site was sent. "
          +f"<a href='{PREFIX}/guides/fragranceshop-vs-fragrancenet-vs-perfumania/'>Store comparison</a> quotes shipping, returns, and authenticity.</p>"
          +faqhtml(faqs))
    page("christmas-shipping-deadlines-2026/index.html", title, desc, body,
         [faqld(faqs)], index=indexed, feed=indexed, robots=None if indexed else "noindex,follow")
    print(f"christmas shipping: {len(rows)} stores, {len(links_html)} bottle links, indexed={indexed}")
def write_coupons_page():
    """Codes in data/coupons.json only. An expired code is left off. The URL stays."""
    try:
        import coupons as coupon_mod
        rows=coupon_mod.live()
    except Exception as exc:
        print(f"coupons page: {exc}")
        rows=[]
    if not rows:
        title=fit(["Coupon Codes", "Fragrance Coupon Codes"])
        desc=fit([
            "No coupon this site was sent is current. This page does not list a code, and it does not invent one.",
            "Coupon codes we were sent. None are current, so this page does not list a code.",
        ], 160)
        body=("<h1>Coupon codes</h1>"
              "<p>No coupon this site was sent is current. This page does not list a code.</p>"
              f"<p><a href='{PREFIX}/christmas-shipping-deadlines-2026/'>Christmas shipping deadlines</a></p>")
        page("coupons/index.html", title, desc, body, index=False, feed=False, robots="noindex,follow")
        print("coupons: no current code, page is noindex")
        return
    blocks=[]
    for row in rows:
        code=str(row.get("code") or "").strip()
        merchant=str(row.get("merchant") or "").strip()
        terms=str(row.get("terms") or "").strip()
        detail=str(row.get("detail") or "").strip()
        source=str(row.get("source") or "").strip()
        verified=_ship_checked_label(row.get("last_verified"))
        expires=str(row.get("expires") or "").strip()
        expiry="No expiry date was included with this code." if not expires else f"Expires {e(_ship_checked_label(expires))}."
        chip=(f"<button type='button' class='code-chip' data-code='{e(code)}' aria-label='Copy code {e(code)}'>{e(code)}</button>")
        blocks.append(
            f"<h2>{e(merchant)}</h2>"
            f"<p>Code {chip}. {e(terms)}.</p>"
            +(f"<p>{e(detail)}</p>" if detail else "")
            +f"<p>{e(source)} Last verified {e(verified)}. {expiry}</p>"
            "<p>This page does not subtract the code from a bottle price.</p>"
            +(_hott_code_examples_html(_hott_coupon()) if merchant=="HottPerfume" else "")
        )
    first=rows[0]
    code=str(first.get("code") or "").strip()
    merchant=str(first.get("merchant") or "").strip()
    title=fit([
        f"Coupon Code {code} at {merchant}",
        f"{merchant} Coupon Code {code}",
        "Coupon Codes We Hold",
    ])
    verified=_ship_checked_label(first.get("last_verified"))
    desc=fit([
        f"{merchant} sent code {code} on {verified}: {first.get('terms')}. The bottle price on this site is before that code.",
        f"Code {code} at {merchant}: {first.get('terms')}. Last verified {verified}. The checked price is before the code.",
    ], 160)
    if len(title)>60:
        raise SystemExit(f"coupons title is {len(title)} chars ({title})")
    if not (70<=len(desc)<=160):
        raise SystemExit(f"coupons meta is {len(desc)} chars ({desc})")
    faqs=[
        (f"What is the {merchant} code?",
         f"The code is {code}. {first.get('terms')}. The bottle price on this site is before that code."),
        ("When was this code verified?",
         f"Last verified {verified}. {first.get('source')} This page does not add an expiry date that was not included."),
        ("Does the code change the checked price?",
         "No. The price on a deal page is the price we checked. The code is not subtracted from that price."),
        ("Does the code work on sale prices?",
         f"Yes. {code} is extra 10% off orders of $50 or more, including HottPerfume sale prices. A live cart check showed 10.00% off each item ({code})."),
    ]
    body=("<h1>Coupon codes</h1>"
          "<p class='sub'>Only codes this site was sent. A code past its expiry date is left off. Nothing here is invented.</p>"
          +"".join(blocks)
          +f"<p><a href='{PREFIX}/christmas-shipping-deadlines-2026/'>Christmas shipping deadlines</a></p>"
          +faqhtml(faqs))
    page("coupons/index.html", title, desc, body, [faqld(faqs)], feed=True)
    print(f"coupons: {len(rows)} live code(s)")
write_christmas_shipping()
write_coupons_page()
_splice_after_link("coupons/index.html", "/boxing-day-fragrance-deals/", "Boxing Day fragrance deals")
_splice_after_link("coupons/index.html", "/after-christmas-fragrance-deals/", "After-Christmas fragrance deals")
_splice_after_link("coupons/index.html", "/new-years-eve-fragrance-deals/", "New Year's Eve fragrance deals")
def _index_built(path):
    rel=(path or "").strip("/")
    if not rel:
        return os.path.isfile(f"{OUT}/index.html")
    return os.path.isfile(f"{OUT}/{rel}/index.html")
def write_fragrance_price_index():
    """Live discount index from the deal rows this build already checked. No URL is requested."""
    index=price_index.compute(deals, now=_FRESH_NOW, updated=D.get("updated"))
    price_index.assert_publishable(index)
    updated_label=price_index.display_date(D.get("updated"))
    title, desc=price_index.page_copy(index, updated_label)
    if len(title)>60:
        raise SystemExit(f"fragrance price index: title is {len(title)} chars ({title})")
    if not (70<=len(desc)<=160):
        raise SystemExit(f"fragrance price index: meta is {len(desc)} chars ({desc})")
    canonical=f"{BASE}{PREFIX}/fragrance-price-index/"
    csv_href=f"{PREFIX}/fragrance-price-index/{price_index.CSV_NAME}"
    csv_url=f"{BASE}{PREFIX}/fragrance-price-index/{price_index.CSV_NAME}"
    body=price_index.html_body(index, PREFIX, _index_built, updated_label, csv_href)
    # The page names HottPerfume prices. Keep the reader-code note under the heading,
    # not inside the brand table.
    note=_hott_note_html()
    if note and "at HottPerfume" in body and "class='hp-code'" not in body:
        body=body.replace("</h1>", "</h1>"+note, 1)
    use_sid("index", "price")
    page("fragrance-price-index/index.html", title, desc, body,
         price_index.jsonld(index, title, desc, canonical, csv_url, D.get("updated")),
         canonical=canonical, feed=False)
    os.makedirs(f"{OUT}/fragrance-price-index", exist_ok=True)
    open(f"{OUT}/fragrance-price-index/{price_index.CSV_NAME}","w", encoding="utf-8").write(
        price_index.csv_text(index, BASE, PREFIX, _index_built))
    KW.append("fragrance discount index")
    print(f"fragrance price index: {index['count']} bottles, median {index['median_pct']:.1f}% off, average savings ${index['avg_savings']:.2f}")
write_fragrance_price_index()
# rewrite sitemap with new pages + keyword list + IndexNow key
write_sitemap()
apply_people_buying()
def audit_vs_gift_links():
    """Every sitemap /vs/ URL links the gift guides that list either bottle, or the /gifts/ hub."""
    paths=_sitemap_paths()
    vs_urls=sorted(p for p in paths if p.startswith(f"{PREFIX}/vs/") and p.rstrip("/")!=f"{PREFIX}/vs")
    if not VS_GIFT_LINKS:
        print("vs gift guides: nothing indexed today")
        return
    want=[]
    for rel, _pairs, _mode, _extra in VS_GIFT_LINKS:
        folder=rel[:-len("index.html")] if rel.endswith("index.html") else rel
        if not folder.endswith("/"): folder+="/"
        want.append(f"{PREFIX}/{folder}" if not folder.startswith("/") else f"{PREFIX}{folder}")
    if sorted(want)!=vs_urls:
        raise SystemExit(f"vs gift guides: sitemap comparison urls drifted ({len(vs_urls)} sitemap, {len(want)} linked)")
    hub=f"{PREFIX}/gifts/"
    by_slug=dict(GIFT_SUBPAGES)
    counts=[]
    for rel, pairs, mode, extra in VS_GIFT_LINKS:
        text=open(f"{OUT}/{rel}", encoding="utf-8").read()
        if VS_GIFT_MARK in text:
            raise SystemExit(f"{rel}: gift guide marker was not replaced")
        anchors=_section_anchors(rel, VS_GIFT_HEADING)
        specific=[(href, label) for href, label in anchors if _href_path(href).startswith(f"{PREFIX}/gifts/") and _href_path(href)!=hub]
        expect=[(f"{PREFIX}/gifts/{gslug}/", title) for gslug, title in pairs]
        if specific!=expect:
            raise SystemExit(f"{rel}: sitemap audit gift links drifted")
        if mode=="hub":
            if specific or anchors!=[(hub, _page_h1("gifts/index.html"))]:
                raise SystemExit(f"{rel}: hub fallback should be the only gift link")
        elif len(specific)<1:
            raise SystemExit(f"{rel}: no specific gift guide link")
        for href, label in anchors:
            path=_href_path(href)
            if path not in paths:
                raise SystemExit(f"{rel}: {href} is not in the sitemap")
            local=path[len(PREFIX):] if PREFIX and path.startswith(PREFIX) else path
            if not os.path.isfile(f"{OUT}{local}index.html"):
                raise SystemExit(f"{rel}: {href} has no built page")
            if path==hub: continue
            gslug=path[len(f"{PREFIX}/gifts/"):].strip("/")
            if gslug not in by_slug or label!=by_slug[gslug]:
                raise SystemExit(f"{rel}: {label!r} is not a gift guide title")
        if mode!="hub" and extra:
            raise SystemExit(f"{rel}: a specific guide list also links the hub")
        counts.append(len(specific))
    print(f"vs gift guides: {len(vs_urls)} sitemap pages, min {min(counts)} max {max(counts)} specific guide links")
audit_dupe_related()
audit_dupe_deal_cards()
audit_fragrance_gift_links()
audit_vs_gift_links()
def rfc822(dt):
    days=["Mon","Tue","Wed","Thu","Fri","Sat","Sun"]; mons=["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
    return f"{days[dt.weekday()]}, {dt.day:02d} {mons[dt.month-1]} {dt.year} {dt:%H:%M:%S} +0000"
def write_feed():
    """RSS 2.0 for the latest deal and comparison pages. Descriptions are the pages' meta descriptions."""
    import xml.etree.ElementTree as ET
    groups={"deal":[],"compare":[],"hub":[],"dupe":[]}
    for kind,title,url,desc in FEED: groups[kind].append((title,url,desc))
    # Every roundup and vs page, then dupe hubs, then the steepest deals.
    # A fixed cap used to drop the newest guides once the compare list grew past it.
    items=groups["compare"]+groups["hub"]+groups["deal"][:8]
    ET.register_namespace("atom","http://www.w3.org/2005/Atom")
    rss=ET.Element("rss",{"version":"2.0"})
    ch=ET.SubElement(rss,"channel")
    def add(parent,tag,text,**attrs):
        el=ET.SubElement(parent,tag,attrs) if attrs else ET.SubElement(parent,tag)
        el.text=text
        return el
    add(ch,"title",NAME)
    add(ch,"link",f"{BASE}{PREFIX}/")
    add(ch,"description","Daily-checked deals and comparisons for authentic designer perfume and cologne.")
    add(ch,"language","en-us")
    add(ch,"lastBuildDate",rfc822(upd))
    ET.SubElement(ch,"{http://www.w3.org/2005/Atom}link",{"href":FEED_HREF,"rel":"self","type":"application/rss+xml"})
    published=rfc822(upd)
    for title,url,desc in items:
        it=ET.SubElement(ch,"item")
        add(it,"title",title)
        add(it,"link",url)
        add(it,"guid",url,isPermaLink="true")
        add(it,"pubDate",published)
        add(it,"description",desc)
    ET.indent(rss,space="  ")
    xml=ET.tostring(rss,encoding="unicode")
    open(f"{OUT}/feed.xml","w").write('<?xml version="1.0" encoding="UTF-8"?>\n'+xml)
    return len(items)
nfeed=write_feed()
KEY=hashlib.md5(b"scentdealsdaily-indexnow").hexdigest(); open(f"{OUT}/{KEY}.txt","w").write(KEY)
open(f"{ROOT}/docs/keywords.txt","w").write("\n".join(KW)+"\n")
with open(f"{OUT}/llms.txt","a") as f: f.write("\n## Per-product & per-dupe pages\n"+"\n".join(u for u in PAGES if "/fragrance/" in u or "/dupe/" in u)+"\n")
with open(f"{OUT}/llms.txt","a") as f: f.write("\n## Buying guides & dupe comparisons\n"+"\n".join(u for u in PAGES if "/best/" in u or "/vs/" in u or "/gifts/" in u or "/notes/" in u or "/black-friday" in u or "/cyber-monday" in u or any(f"/{hub}/" in u for hub in _COMPARE_HUBS) or "/how-we-check-prices/" in u or any(f"/dupes/{h['slug']}/" in u for h in HUBS))+"\n")
with open(f"{OUT}/llms.txt","a") as f: f.write("\n## Christmas shipping and coupons\n"+"\n".join(u for u in PAGES if "/christmas-shipping-deadlines-2026/" in u or "/coupons/" in u)+"\n")
assert_404_unlisted()
print(len(PAGES),"pages total;",len(KW),"keywords;",nfeed,"feed items")
if _media_tmp:
    shutil.copytree(f"{_media_tmp}/media", f"{OUT}/media")
    shutil.rmtree(_media_tmp)
    print("copied site/media ->", OUT)
if _MEDIA_BEFORE:
    # Gift pins are rewritten every build. Everything else in site/media stays byte-for-byte.
    changed=[rel for rel,digest in _MEDIA_BEFORE.items() if rel not in _GIFT_PINS_WRITTEN and (not os.path.isfile(f"{OUT}/media/{rel}") or _sha256_file(f"{OUT}/media/{rel}")!=digest)]
    if changed:
        raise SystemExit("existing media changed or deleted: "+", ".join(changed[:12]))
    print(f"media preserved: {len(_MEDIA_BEFORE)-len(_GIFT_PINS_WRITTEN & set(_MEDIA_BEFORE))} existing files unchanged")

_photo_rows=list(deals)
_photo_ids={id(row) for row in _photo_rows}
for _row in (D.get("gifts") or []):
    if id(_row) not in _photo_ids:
        _photo_rows.append(_row)
        _photo_ids.add(id(_row))
product_images.cache(_photo_rows, f"{OUT}/media/products", frag_slug, retailer_image)
def _sales_photo_slug(row):
    return slug(f"{row.get('brand') or ''} {row.get('name') or ''}")
def _sales_photo_url(row):
    url=row.get("image") if isinstance(row.get("image"), str) else ""
    return url or ""
if os.path.isfile(f"{ROOT}/data/sales.json"):
    _sales_rows=[]
    _sales_doc=json.load(open(f"{ROOT}/data/sales.json"))
    _best=_sales_doc.get("bestsellers") or {}
    for _key in ("fragranceshop","fragrancenet"):
        _sales_rows.extend(_best.get(_key) or [])
    _sales_rows.extend(_sales_doc.get("gift_sets") or [])
    _sales_rows.extend(_sales_doc.get("le_male") or [])
    product_images.cache(_sales_rows, f"{OUT}/media/products", _sales_photo_slug, _sales_photo_url)
import deal_pins
deal_pins.generate(f"{OUT}/media/pins/deals", f"{OUT}/media/products", site_url=BASE)

# Parent crumb labels. The current page uses its own h1. A section missing from
# the built files is not linked, so /fragrance/, /dupe/, /best/, and /vs/ stay
# two-level trails (Home > this page) instead of pointing at a missing index.
SECTION_LABELS={
    "gifts":"Gift guides",
    "brands":"Brands",
    "dupes":"Dupes",
    "men":"Men's cologne",
    "women":"Women's perfume",
    "unisex":"Unisex fragrance",
}
def _html_rels():
    found=[]
    for dirpath,_,files in os.walk(OUT):
        for fn in files:
            if fn.endswith(".html"):
                found.append(os.path.relpath(os.path.join(dirpath,fn), OUT).replace(os.sep,"/"))
    return found
def _canon_of(text, rel):
    m=re.search(r'<link rel="canonical" href="([^"]*)"', text)
    if not m: raise SystemExit(f"{rel}: missing canonical")
    return html.unescape(m.group(1))
def _h1_of(text, rel):
    m=re.search(r"<h1>(.*?)</h1>", text, re.S)
    if not m: raise SystemExit(f"{rel}: no h1 for breadcrumb")
    name=html.unescape(re.sub(r"<[^>]+>","", m.group(1))).strip()
    if not name: raise SystemExit(f"{rel}: empty h1 for breadcrumb")
    return name
def _url_path(canonical):
    path=urllib.parse.urlparse(canonical).path or "/"
    return path if path.startswith("/") else "/"+path
def _self_path(rel):
    if rel=="index.html": return "/"
    if rel.endswith("/index.html"): return "/"+rel[:-len("index.html")]
    return "/"+rel
def _self_url(rel):
    path=_self_path(rel)
    return f"{BASE}{PREFIX}/" if path=="/" else f"{BASE}{PREFIX}{path}"
def _prefix_parts():
    return [p for p in (PREFIX or "").strip("/").split("/") if p]
def _ancestor_paths(path):
    parts=[p for p in path.strip("/").split("/") if p]
    return ["/"+"/".join(parts[:i])+"/" for i in range(1,len(parts))]
def _section_key(path):
    """First path segment below PATH_PREFIX when this URL is a section index, else None."""
    parts=[p for p in path.strip("/").split("/") if p]
    pre=_prefix_parts()
    if pre and parts[:len(pre)]==pre: parts=parts[len(pre):]
    return parts[0] if len(parts)==1 else None
def _crumb_name(path, h1):
    key=_section_key(path)
    if key and key in SECTION_LABELS: return SECTION_LABELS[key]
    return h1
def _ld_scripts(text):
    return re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, re.S)
def _load_pages():
    pages={}
    by_path={}
    for rel in _html_rels():
        text=open(f"{OUT}/{rel}", encoding="utf-8").read()
        canon=_canon_of(text, rel)
        path=_url_path(canon)
        info={"rel":rel,"text":text,"canon":canon,"path":path,"self_path":_self_path(rel),"self_url":_self_url(rel),"h1":_h1_of(text, rel)}
        pages[rel]=info
        # An alias canonicalizes to a page that owns the path. It is not a second copy of that URL.
        if rel in ALIAS_RELS or rel in FRAG_ALIAS_RELS: continue
        if rel in GIFT_CANONICAL_OVERRIDE_RELS: continue
        if holiday_gift_on() and rel in ARCHIVE_TARGETS: continue
        if path in by_path:
            raise SystemExit(f"duplicate canonical path {path}: {by_path[path]} and {rel}")
        by_path[path]=rel
    if by_path.get("/")!="index.html":
        raise SystemExit(f"homepage canonical path did not resolve to index.html ({by_path.get('/')})")
    return pages, by_path
def _crumbs_for(info, pages, by_path):
    """Home, then each ancestor that was actually built, then this page."""
    home=pages["index.html"]
    crumbs=[("Home", home["canon"], home["path"])]
    trail=info["self_path"] if holiday_gift_on() and info["rel"] in ARCHIVE_TARGETS else info["path"]
    for ap in _ancestor_paths(trail):
        if ap==home["path"]: continue
        parent=by_path.get(ap)
        if not parent: continue
        pinfo=pages[parent]
        crumbs.append((_crumb_name(ap, pinfo["h1"]), pinfo["canon"], pinfo["path"]))
    last=info["self_url"] if holiday_gift_on() and info["rel"] in ARCHIVE_TARGETS else info["canon"]
    crumbs.append((info["h1"], last, None))
    return crumbs
def _crumb_nav(crumbs):
    bits=[]
    for i,(name,_url,href) in enumerate(crumbs):
        if i: bits.append('<span class="sep" aria-hidden="true">&gt;</span>')
        if href: bits.append(f'<a href="{e(href)}">{e(name)}</a>')
        else: bits.append(f'<span aria-current="page">{e(name)}</span>')
    return '<nav class="crumbs" aria-label="Breadcrumb">'+"".join(bits)+"</nav>"
def _crumb_ld(crumbs):
    ld={"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[
        {"@type":"ListItem","position":i+1,"name":name,"item":url} for i,(name,url,_href) in enumerate(crumbs)]}
    payload=json.dumps(ld, ensure_ascii=False).replace("<","\\u003c")
    return f'<script type="application/ld+json">{payload}</script>'
def apply_breadcrumbs():
    """Insert the trail and its JSON-LD after every page exists, so a hub counts only if it was built."""
    pages, by_path=_load_pages()
    n=0
    hub_n=0
    for rel,info in pages.items():
        if rel in ("index.html","404.html") or rel in ALIAS_RELS or rel in FRAG_ALIAS_RELS or rel in GIFT_CANONICAL_OVERRIDE_RELS: continue
        before=_ld_scripts(info["text"])
        crumbs=_crumbs_for(info, pages, by_path)
        if len(crumbs)<2: raise SystemExit(f"{rel}: breadcrumb is missing the current page")
        if len(crumbs)>2: hub_n+=1
        nav=_crumb_nav(crumbs)
        script=_crumb_ld(crumbs)
        text=info["text"]
        if text.count("<main>")!=1: raise SystemExit(f"{rel}: expected one <main> for the breadcrumb")
        if text.count("</head>")!=1: raise SystemExit(f"{rel}: expected one </head>")
        text=text.replace("<main>","<main>"+nav,1).replace("</head>",script+"</head>",1)
        open(f"{OUT}/{rel}","w",encoding="utf-8").write(text)
        after=_ld_scripts(text)
        if after[:-1]!=before:
            raise SystemExit(f"{rel}: existing JSON-LD was changed while adding the breadcrumb")
        n+=1
    print(f"breadcrumbs: {n} pages ({hub_n} with a section hub); skipped homepage and 404")
def _walk_type(node, typ, acc):
    if isinstance(node, dict):
        t=node.get("@type")
        if t==typ or (isinstance(t, list) and typ in t): acc.append(node)
        for v in node.values(): _walk_type(v, typ, acc)
    elif isinstance(node, list):
        for v in node: _walk_type(v, typ, acc)
def audit_breadcrumbs():
    """Every sitemap URL except the homepage has one BreadcrumbList whose last item is that canonical.
    Every crumb URL is a page this build wrote. Homepage and 404 have neither trail nor schema."""
    pages, by_path=_load_pages()
    by_canon={info["canon"]:rel for rel,info in pages.items()}
    bad=[]
    sitemap=open(f"{OUT}/sitemap.xml", encoding="utf-8").read()
    locs=re.findall(r"<loc>([^<]+)</loc>", sitemap)
    home=pages["index.html"]["canon"]
    if home not in locs: bad.append("homepage missing from sitemap")
    seen=set()
    with_hub=0
    skipped_section=0
    for rel,info in pages.items():
        text=open(f"{OUT}/{rel}", encoding="utf-8").read()
        blocks=[]
        for raw in _ld_scripts(text):
            try: blocks.append(json.loads(raw))
            except json.JSONDecodeError as ex:
                bad.append(f"{rel}: JSON-LD did not parse ({ex})")
        found=[]
        for block in blocks: _walk_type(block, "BreadcrumbList", found)
        navs=re.findall(r'<nav class="crumbs" aria-label="Breadcrumb">(.*?)</nav>', text, re.S)
        if rel in ("index.html","404.html") or rel in ALIAS_RELS or rel in FRAG_ALIAS_RELS or rel in GIFT_CANONICAL_OVERRIDE_RELS:
            if found: bad.append(f"{rel}: unexpected BreadcrumbList")
            if navs: bad.append(f"{rel}: unexpected breadcrumb trail")
            continue
        if len(found)!=1:
            bad.append(f"{rel}: expected one BreadcrumbList, found {len(found)}")
            continue
        if len(navs)!=1:
            bad.append(f"{rel}: expected one breadcrumb trail, found {len(navs)}")
            continue
        bc=found[0]
        if bc.get("@context")!="https://schema.org":
            bad.append(f"{rel}: BreadcrumbList @context is {bc.get('@context')}")
        els=bc.get("itemListElement")
        if not isinstance(els, list) or len(els)<2:
            bad.append(f"{rel}: BreadcrumbList needs Home and this page")
            continue
        for i,el in enumerate(els):
            if not isinstance(el, dict) or el.get("@type")!="ListItem":
                bad.append(f"{rel}: crumb {i+1} is not a ListItem")
                continue
            if el.get("position")!=i+1:
                bad.append(f"{rel}: crumb position {el.get('position')} != {i+1}")
            name,item=el.get("name"),el.get("item")
            if not isinstance(name, str) or not name.strip():
                bad.append(f"{rel}: empty crumb name at {i+1}")
            if not isinstance(item, str) or urllib.parse.urlparse(item).scheme!="https":
                bad.append(f"{rel}: crumb {i+1} item is not an absolute https URL ({item})")
                continue
            host=(urllib.parse.urlparse(item).hostname or "").lower()
            if host!=(urllib.parse.urlsplit(BASE).hostname or "").lower():
                bad.append(f"{rel}: crumb URL is not on {BASE} ({item})")
            archive_self=holiday_gift_on() and rel in ARCHIVE_TARGETS and item==info["self_url"]
            if item not in by_canon and not archive_self:
                bad.append(f"{rel}: crumb URL is not a built page ({item})")
            elif item in by_canon and _url_path(item)!=pages[by_canon[item]]["path"]:
                bad.append(f"{rel}: crumb URL path does not match that page ({item})")
        last_item=info["self_url"] if holiday_gift_on() and rel in ARCHIVE_TARGETS else info["canon"]
        if els[-1].get("item")!=last_item:
            bad.append(f"{rel}: last crumb {els[-1].get('item')} != {last_item}")
        if els[0].get("name")!="Home" or els[0].get("item")!=home:
            bad.append(f"{rel}: first crumb is not the homepage")
        trail=info["self_path"] if holiday_gift_on() and rel in ARCHIVE_TARGETS else info["path"]
        expect=[pages[by_path[ap]]["canon"] for ap in _ancestor_paths(trail) if ap!=_url_path(home) and ap in by_path]
        got=[el.get("item") for el in els[1:-1]]
        if got!=expect:
            bad.append(f"{rel}: parent crumbs {got} != built hubs {expect}")
        if len(els)>2: with_hub+=1
        else:
            parts=[p for p in info["path"].strip("/").split("/") if p]
            pre=_prefix_parts()
            rel_parts=parts[len(pre):] if pre and parts[:len(pre)]==pre else parts
            if len(rel_parts)>=2: skipped_section+=1
        nav=navs[0]
        links=re.findall(r'<a href="([^"]*)">(.*?)</a>', nav)
        current=re.search(r'<span aria-current="page">(.*?)</span>', nav)
        if len(links)!=len(els)-1 or not current:
            bad.append(f"{rel}: visible trail does not match BreadcrumbList ({len(links)} links, current={bool(current)})")
        else:
            if html.unescape(current.group(1))!=els[-1].get("name"):
                bad.append(f"{rel}: visible current crumb does not match the last BreadcrumbList name")
            for (href,label),el in zip(links, els[:-1]):
                if html.unescape(label)!=el.get("name"):
                    bad.append(f"{rel}: visible label {label!r} != {el.get('name')!r}")
                href_path=html.unescape(href)
                if _url_path(el.get("item") or "")!=href_path:
                    bad.append(f"{rel}: visible href {href_path} != {el.get('item')}")
                if not _local_file(href_path):
                    bad.append(f"{rel}: breadcrumb link does not resolve ({href_path})")
        seen.add(info["self_url"] if holiday_gift_on() and rel in ARCHIVE_TARGETS else info["canon"])
    for loc in locs:
        if loc==home: continue
        if loc not in seen:
            bad.append(f"sitemap URL has no BreadcrumbList: {loc}")
    if len(locs)!=len(set(locs)):
        bad.append("sitemap has duplicate URLs")
    sample=pages.get("gifts/fragrance-gifts-for-teens/index.html")
    if not sample:
        bad.append("missing /gifts/fragrance-gifts-for-teens/ sample page")
    else:
        blocks=[json.loads(s) for s in _ld_scripts(open(f"{OUT}/{sample['rel']}", encoding="utf-8").read())]
        bc=next((b for b in blocks if b.get("@type")=="BreadcrumbList"), None)
        names=[el["name"] for el in bc["itemListElement"]] if bc else []
        if names!=["Home","Gift guides",sample["h1"]]:
            bad.append(f"teens gift trail names {names}")
        elif bc["itemListElement"][-1]["item"]!=sample["canon"]:
            bad.append("teens gift trail last item is not the canonical")
        elif bc["itemListElement"][1]["item"]!=pages[by_path["/gifts/"]]["canon"]:
            bad.append("teens gift trail does not link the /gifts/ hub")
    if bad:
        print("breadcrumb check failed:")
        for line in bad[:40]: print(" ", line)
        raise SystemExit(f"breadcrumb check failed ({len(bad)} problems)")
    nonhome=len(locs)-(1 if home in locs else 0)
    print(f"breadcrumb audit: sitemap {len(locs)} urls, {nonhome} non-home each with one BreadcrumbList; {len(seen)} html trails ({with_hub} via a hub, {skipped_section} sections with no hub skipped); homepage and 404 have none")
def audit_affiliate_output():
    """String-check every tracking href. Do not request tracking or /go links."""
    bad=[]
    tracking_hrefs=0
    href_re=re.compile(r"""href\s*=\s*(?:"([^"]+)"|'([^']+)')""", re.I)
    rel_re=re.compile(r"""rel\s*=\s*(?:"([^"]*)"|'([^']*)')""", re.I)
    for dirpath, _, files in os.walk(OUT):
        for fn in files:
            if os.path.splitext(fn)[1].lower() not in (".html",".txt",".xml",".json",".css"): continue
            path=os.path.join(dirpath, fn)
            text=open(path, encoding="utf-8", errors="replace").read()
            relpath=os.path.relpath(path, OUT)
            for tag in re.findall(r"<a\b[^>]*>", text, re.I):
                hm=href_re.search(tag)
                href=html.unescape((hm.group(1) or hm.group(2)) if hm else "")
                if not (links.is_tracking_url(href) or links.is_internal_redirect(href)): continue
                tracking_hrefs+=1
                relm=rel_re.search(tag)
                relv=(relm.group(1) or relm.group(2) or "") if relm else ""
                tokens=set(relv.split())
                if not {"nofollow","sponsored","noopener"}<=tokens:
                    bad.append(f"{relpath}: affiliate link missing rel nofollow sponsored noopener")
                if tokens & {"prefetch","prerender"} or re.search(r"prefetch|prerender", tag, re.I):
                    bad.append(f"{relpath}: prefetch or prerender on an affiliate link")
                if links.is_tracking_url(href) and not links.affiliate_link_ok(href):
                    bad.append(f"{relpath}: affiliate link failed string check")
            stripped=re.sub(r"<a\b[^>]*>.*?</a>", " ", text, flags=re.I|re.S)
            low=stripped.lower()
            for domain in links.TRACKING_DOMAINS:
                if domain in low:
                    bad.append(f"{relpath}: {domain} outside an affiliate anchor")
                    break
            if re.search(r"""(?:href|url)\s*[=:]\s*["'][^"']*(?:/go/|/out/|/redirect/|/r/)""", stripped, re.I):
                bad.append(f"{relpath}: internal redirect URL outside an anchor")
    if re.search(r"""rel\s*=\s*["'][^"']*(?:prefetch|prerender)""", open(f"{OUT}/index.html", encoding="utf-8").read(), re.I):
        bad.append("homepage has prefetch or prerender")
    robots=open(f"{OUT}/robots.txt", encoding="utf-8").read()
    for rule in ("Disallow: /go/","Disallow: /out/","Disallow: /redirect/","Disallow: /r/"):
        if rule not in robots: bad.append(f"robots.txt missing {rule}")
    if open(f"{OUT}/CNAME", encoding="utf-8").read().strip()!=CUSTOM_DOMAIN:
        bad.append("CNAME changed")
    home=open(f"{OUT}/index.html", encoding="utf-8").read()
    for token in ("GASeKy1uEWpsrSn1II701znBYlw6mBhAwvimW0Yi8Io","AnNdRzKxRNra8nkj3gri7zC9kJYJ-aZehksWkrfImx4"):
        if token not in home: bad.append("missing Google site-verification meta tag")
    if bad:
        raise SystemExit("affiliate audit failed:\n"+"\n".join(bad[:40]))
    print(f"affiliate audit: {tracking_hrefs} tracking hrefs checked by string only; no prefetch; robots disallow redirect paths")
def _attr(attrs, name):
    m=re.search(rf'{name}\s*=\s*(?:"([^"]*)"|\'([^\']*)\')', attrs, re.I)
    return html.unescape((m.group(1) if m.group(1) is not None else m.group(2)) if m else "")
def _ld_images(node):
    img=node.get("image") if isinstance(node, dict) else None
    if isinstance(img, str): return [img]
    if isinstance(img, list):
        out=[]
        for x in img:
            if isinstance(x, str): out.append(x)
            elif isinstance(x, dict) and x.get("url"): out.append(x["url"])
        return out
    if isinstance(img, dict) and img.get("url"): return [img["url"]]
    return []
def _walk_ld(node, products):
    if isinstance(node, dict):
        if node.get("@type")=="Product": products.append(node)
        for v in node.values(): _walk_ld(v, products)
    elif isinstance(node, list):
        for v in node: _walk_ld(v, products)
def _local_path(href):
    """Site path for an internal URL, or None when it is external or a tracking URL. Does not fetch."""
    href=html.unescape(href or "").strip()
    if not href or href.startswith(("#","mailto:","tel:","javascript:","data:")): return None
    if links.is_tracking_url(href) or links.is_internal_redirect(href): return None
    parsed=urllib.parse.urlparse(href)
    if parsed.scheme in ("http","https"):
        host=(parsed.hostname or "").lower()
        if host not in ("scentdealsdaily.com","www.scentdealsdaily.com"): return None
        path=urllib.parse.unquote(parsed.path or "/")
    elif parsed.scheme: return None
    else:
        path=urllib.parse.unquote(parsed.path or href)
    path=path.split("?")[0].split("#")[0]
    if PREFIX and path.startswith(PREFIX+"/"): path=path[len(PREFIX):] or "/"
    if not path.startswith("/"): path="/"+path
    return path
def _local_file(path):
    rel=path.lstrip("/")
    cands=[os.path.join(OUT, rel)] if rel else [os.path.join(OUT, "index.html")]
    if rel.endswith("/"): cands.append(os.path.join(OUT, rel, "index.html"))
    elif rel: cands.append(os.path.join(OUT, rel, "index.html"))
    return next((c for c in cands if os.path.isfile(c)), None)
def _photo_roundup(rel):
    """Pages whose product cards must keep a real img. A missing image fails the build."""
    return rel.startswith("gifts/") or rel.startswith("black-friday") or rel.startswith("cyber-monday")
def audit_cards_links_jsonld():
    """Fail when a product card has no image. Warn when the only image is the neutral placeholder.
    Parse every JSON-LD block and resolve internal links on disk. Never request a tracking URL."""
    bad=[]
    broken=[]
    jsonld_blocks=0
    card_re=re.compile(r'<article class="card">(.*?)</article>', re.S)
    img_re=re.compile(r"<img\b([^>]*)>", re.I)
    href_re=re.compile(r"""<(?:a|link)\b([^>]*?)href\s*=\s*(?:"([^"]*)"|'([^']*)')""", re.I)
    gift_rows=[]
    cards=0
    for dirpath, _, files in os.walk(OUT):
        for fn in files:
            if not fn.endswith(".html"): continue
            path=os.path.join(dirpath, fn)
            rel=os.path.relpath(path, OUT).replace(os.sep, "/")
            text=open(path, encoding="utf-8").read()
            page_dir=os.path.dirname(rel)
            for raw in re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, re.S):
                jsonld_blocks+=1
                try: data=json.loads(raw)
                except json.JSONDecodeError as ex:
                    bad.append(f"{rel}: JSON-LD did not parse ({ex})")
                    continue
                products=[]
                _walk_ld(data, products)
                for product in products:
                    for img in _ld_images(product):
                        host=(urllib.parse.urlparse(img).hostname or "").lower()
                        if "macys" in host:
                            bad.append(f"{rel}: JSON-LD image is from macys.com ({product.get('name')})")
            found=card_re.findall(text)
            card_srcs=[]
            placeholders=0
            for body in found:
                cards+=1
                ims=img_re.findall(body)
                if not ims:
                    bad.append(f"{rel}: product card rendered with no img")
                    continue
                attrs=ims[0]
                src=_attr(attrs, "src"); alt=_attr(attrs, "alt")
                if not src: bad.append(f"{rel}: product card img has an empty src")
                if not alt: bad.append(f"{rel}: product card img has an empty alt")
                if not _attr(attrs, "width") or not _attr(attrs, "height"):
                    bad.append(f"{rel}: product card img missing width or height")
                if not re.search(r"decoding\s*=\s*[\"']async[\"']", attrs, re.I):
                    bad.append(f"{rel}: product card img missing decoding=async")
                lazy=re.search(r"loading\s*=\s*[\"']lazy[\"']", attrs, re.I)
                eager=re.search(r"fetchpriority\s*=\s*[\"']high[\"']", attrs, re.I)
                if not lazy and not eager:
                    bad.append(f"{rel}: product card img missing loading=lazy")
                host=(urllib.parse.urlparse(src).hostname or "").lower()
                if "macys" in host or "macys.com" in src.lower():
                    bad.append(f"{rel}: product card uses a macys.com image")
                if src.startswith("data:"): placeholders+=1
                elif src.startswith(("http://","https://")): card_srcs.append(src)
                elif src.startswith("/"):
                    if not _local_file(src.split("?")[0].split("#")[0]):
                        bad.append(f"{rel}: product card image file missing ({src[:80]})")
                if _photo_roundup(rel) and not lazy:
                    bad.append(f"{rel}: gift card image must use loading=lazy")
            if _photo_roundup(rel) and found:
                # ItemList products only. FAQPage blocks on the same page are not products.
                item_imgs=[]
                item_n=0
                bare=0
                for raw in re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, re.S):
                    try: data=json.loads(raw)
                    except json.JSONDecodeError: continue
                    lists=[]
                    def walk_lists(node):
                        if isinstance(node, dict):
                            if node.get("@type")=="ItemList": lists.append(node)
                            for v in node.values(): walk_lists(v)
                        elif isinstance(node, list):
                            for v in node: walk_lists(v)
                    walk_lists(data)
                    for lst in lists:
                        for el in lst.get("itemListElement") or []:
                            item=(el.get("item") if isinstance(el, dict) else None) or {}
                            if item.get("@type")!="Product": continue
                            item_n+=1
                            imgs=_ld_images(item)
                            if imgs: item_imgs.extend(imgs)
                            else: bare+=1
                missing=[s for s in card_srcs if s not in set(item_imgs)]
                if missing:
                    bad.append(f"{rel}: {len(missing)} card photo(s) missing from ItemList JSON-LD")
                if bare!=placeholders:
                    bad.append(f"{rel}: {bare} ItemList products lack an image, {placeholders} cards use the placeholder")
                if item_n and len(found)<item_n:
                    bad.append(f"{rel}: {len(found)} cards for {item_n} ItemList products")
                gift_rows.append((rel, len(found), len(found)-placeholders, placeholders))
            for tag, h1, h2 in href_re.findall(text):
                href=h1 or h2
                local=_local_path(href)
                if local is None:
                    # Relative links stay on this page's directory.
                    raw_href=html.unescape(href or "").strip()
                    if raw_href and not raw_href.startswith(("#","mailto:","tel:","javascript:","data:","http://","https://","/")) and not links.is_tracking_url(raw_href):
                        joined=os.path.normpath(os.path.join("/"+page_dir, raw_href.split("?")[0].split("#")[0]))
                        local=joined if joined.startswith("/") else "/"+joined
                if not local: continue
                if not _local_file(local):
                    broken.append(f"{rel}: {local}")
    if MISSING_PHOTOS:
        print("WARNING: product cards with no retailer image. A neutral placeholder is shown. Do not invent a photo.")
        for row in MISSING_PHOTOS:
            size=f" {row['size']}" if row["size"] else ""
            print(f"WARNING: missing image: {row['label']}{'' if row['size'] and row['size'].lower() in row['label'].lower() else size}")
    else:
        print("product images: every rendered product has a retailer image; no placeholders")
    if broken:
        bad.extend(f"broken internal link {line}" for line in broken)
    if bad:
        print("WARNING: product-card image check failed:")
        for line in bad[:60]: print(" ", line)
        raise SystemExit(f"product-card image check failed ({len(bad)} problems)")
    print(f"product-card image check: {cards} cards, all have an image; {jsonld_blocks} JSON-LD blocks parsed; {len(broken)} broken internal links")
    for rel, n, photos, ph in sorted(gift_rows):
        print(f"  /{os.path.dirname(rel) or 'gifts'}/: {n} cards, {photos} retailer photos, {ph} placeholders")
def audit_share_meta():
    """Every HTML page has one absolute og:image on this host, and og:url equals the canonical."""
    bad=[]
    specific=[]
    defaulted=[]
    rich={"product":[], "best":[], "vs":[], "hub":[]}
    htmls=0
    prop_re=re.compile(r'<meta\s+property="([^"]+)"\s+content="([^"]*)"', re.I)
    name_re=re.compile(r'<meta\s+name="([^"]+)"\s+content="([^"]*)"', re.I)
    canon_re=re.compile(r'<link\s+rel="canonical"\s+href="([^"]*)"', re.I)
    title_re=re.compile(r"<title>(.*?)</title>", re.S)
    host=(urllib.parse.urlsplit(BASE).hostname or "").lower()
    for dirpath, _, files in os.walk(OUT):
        for fn in files:
            if not fn.endswith(".html"): continue
            htmls+=1
            path=os.path.join(dirpath, fn)
            rel=os.path.relpath(path, OUT).replace(os.sep, "/")
            text=open(path, encoding="utf-8").read()
            head=text.split("</head>",1)[0]
            props={}; names={}
            for k,v in prop_re.findall(head): props.setdefault(k, []).append(html.unescape(v))
            for k,v in name_re.findall(head): names.setdefault(k, []).append(html.unescape(v))
            def one(bag, key):
                vals=bag.get(key) or []
                if len(vals)!=1:
                    bad.append(f"{rel}: expected one {key}, found {len(vals)}")
                    return None
                return vals[0]
            og_type,og_site=one(props,"og:type"),one(props,"og:site_name")
            og_title,og_desc=one(props,"og:title"),one(props,"og:description")
            og_url,og_img=one(props,"og:url"),one(props,"og:image")
            tw_card,tw_title=one(names,"twitter:card"),one(names,"twitter:title")
            tw_desc,tw_img=one(names,"twitter:description"),one(names,"twitter:image")
            canon_m=canon_re.search(head)
            canon=html.unescape(canon_m.group(1)) if canon_m else ""
            title_m=title_re.search(head)
            title=html.unescape(title_m.group(1)) if title_m else ""
            desc_vals=names.get("description") or []
            desc=desc_vals[0] if desc_vals else ""
            if not canon: bad.append(f"{rel}: missing canonical")
            if og_url and canon and og_url!=canon: bad.append(f"{rel}: og:url {og_url} != canonical {canon}")
            amounts=props.get("product:price:amount") or []
            currencies=props.get("product:price:currency") or []
            price_n=None
            if len(amounts)==1:
                try: price_n=float(amounts[0])
                except ValueError: price_n=None
            kind=_og_kind(rel, price_n)
            if og_type!=kind: bad.append(f"{rel}: og:type {og_type} expected {kind}")
            if kind=="product":
                avail=props.get("og:availability") or []
                product_avail=props.get("product:availability") or []
                if avail not in (["instock"], ["oos"]) or product_avail!=avail:
                    bad.append(f"{rel}: availability {avail} / {product_avail}")
                if len(amounts)!=1 or currencies!=["USD"]:
                    bad.append(f"{rel}: product price tags missing")
                rich["product"].append((rel, avail[0] if avail else "", amounts[0] if amounts else ""))
            elif kind=="article":
                if props.get("og:availability") or props.get("product:availability"):
                    bad.append(f"{rel}: article page has product availability")
                pub=props.get("article:published_time") or []
                mod=props.get("article:modified_time") or []
                if _ARTICLE_STAMP and (pub!=[_ARTICLE_STAMP] or mod!=[_ARTICLE_STAMP]):
                    bad.append(f"{rel}: article dates {pub} {mod}")
                stamp=(pub or [""])[0]
                if rel.startswith("best/"): rich["best"].append((rel, stamp))
                elif rel.startswith("vs/") and rel!="vs/index.html": rich["vs"].append((rel, stamp))
                elif rel.endswith("-deals/index.html"): rich["hub"].append((rel, stamp))
            elif props.get("og:availability") or props.get("product:availability") or props.get("article:published_time"):
                bad.append(f"{rel}: unexpected rich-pin tags")
            if og_site and og_site!=NAME: bad.append(f"{rel}: og:site_name {og_site}")
            if og_title is not None and title and og_title!=title: bad.append(f"{rel}: og:title does not match <title>")
            if og_desc is not None and desc and og_desc!=desc: bad.append(f"{rel}: og:description does not match meta description")
            if tw_card and tw_card!="summary_large_image": bad.append(f"{rel}: twitter:card {tw_card}")
            if tw_title and og_title and tw_title!=og_title: bad.append(f"{rel}: twitter:title does not match og:title")
            if tw_desc and og_desc and tw_desc!=og_desc: bad.append(f"{rel}: twitter:description does not match og:description")
            if tw_img and og_img and tw_img!=og_img: bad.append(f"{rel}: twitter:image does not match og:image")
            one(props,"og:image:alt")
            if not og_img: continue
            parsed=urllib.parse.urlparse(og_img)
            if parsed.scheme!="https" or (parsed.hostname or "").lower()!=host:
                bad.append(f"{rel}: og:image is not an absolute https://{host} URL ({og_img})")
            elif not _local_file(parsed.path):
                bad.append(f"{rel}: og:image file missing ({parsed.path})")
            else:
                page_path=urllib.parse.urlparse(canon).path if canon else "/"+rel
                if parsed.path==DEFAULT_SHARE:
                    defaulted.append(page_path)
                else:
                    specific.append((page_path, parsed.path))
    for label, need in (("product", 3), ("best", 3), ("vs", 3), ("hub", 3)):
        if len(rich[label])<need:
            bad.append(f"pinterest {label} sample set is {len(rich[label])}")
    if bad:
        print("share metadata check failed:")
        for line in bad[:40]: print(" ", line)
        raise SystemExit(f"share metadata check failed ({len(bad)} problems)")
    print(f"share metadata: {htmls} pages, {len(specific)} page-specific images, {len(defaulted)} default images")
    print("pinterest rich pins:")
    for label in ("product", "best", "vs", "hub"):
        for row in rich[label][:3]:
            print(f"  {label} {row[0]} {row[1]}")
    for url, img in sorted(specific):
        print(f"  specific {url} -> {img}")
def audit_gift_pins():
    """Every sitemap /gifts/ URL has its own 1000x1500 pin. Other pages keep their image."""
    from PIL import Image
    bad=[]
    prop_re=re.compile(r'<meta\s+property="og:image"\s+content="([^"]*)"', re.I)
    def og_of(rel):
        text=open(os.path.join(OUT, rel), encoding="utf-8").read().split("</head>",1)[0]
        vals=[html.unescape(v) for v in prop_re.findall(text)]
        if len(vals)!=1:
            bad.append(f"{rel}: expected one og:image, found {len(vals)}")
            return None
        return vals[0]
    def rel_for(loc):
        path=urllib.parse.urlparse(loc).path
        if PREFIX and path.startswith(PREFIX+"/"): path=path[len(PREFIX):] or "/"
        if not path.startswith("/"): path="/"+path
        rel=path.strip("/")
        return (rel+"/index.html") if path.endswith("/") or not rel else rel
    sitemap=open(f"{OUT}/sitemap.xml", encoding="utf-8").read()
    locs=re.findall(r"<loc>([^<]+)</loc>", sitemap)
    gift_locs=[u for u in locs if urllib.parse.urlparse(u).path.rstrip("/").endswith("/gifts") or "/gifts/" in urllib.parse.urlparse(u).path]
    seen={}; hashes={}; rows=[]
    for loc in gift_locs:
        rel=rel_for(loc)
        og=og_of(rel)
        if not og: continue
        parsed=urllib.parse.urlparse(og)
        slug="gifts" if urllib.parse.urlparse(loc).path.rstrip("/").endswith("/gifts") else urllib.parse.urlparse(loc).path.rstrip("/").split("/")[-1]
        expect=f"/media/pins/{slug}.png"
        if not parsed.path.endswith(expect):
            bad.append(f"{loc}: og:image {parsed.path} is not {expect}")
        local=_local_file(parsed.path)
        if not local:
            bad.append(f"{loc}: og:image file missing ({parsed.path})")
            continue
        if Image.open(local).size!=(1000,1500):
            bad.append(f"{loc}: og:image is {Image.open(local).size}, expected 1000x1500")
        if og in seen:
            bad.append(f"{loc}: og:image also used by {seen[og]}")
        seen[og]=loc
        digest=_sha256_file(local)
        if digest in hashes:
            bad.append(f"{loc}: pin pixels match {hashes[digest]}")
        hashes[digest]=loc
        base=os.path.basename(parsed.path)
        if base in giftpins.LEGACY or parsed.path.endswith(DEFAULT_SHARE):
            bad.append(f"{loc}: still using a shared image ({parsed.path})")
        rows.append((loc, og))
    built=[]
    for dirpath,_,files in os.walk(os.path.join(OUT,"gifts")):
        for fn in files:
            if fn.endswith(".html"):
                built.append(os.path.relpath(os.path.join(dirpath,fn), OUT).replace(os.sep,"/"))
    sitemap_rels={rel_for(u) for u in gift_locs}
    for rel in built:
        if rel not in sitemap_rels:
            if rel in ALIAS_RELS: continue
            slug=rel.split("/")[1] if rel.startswith("gifts/") else ""
            if gift_noindex(slug):
                head=open(os.path.join(OUT, rel), encoding="utf-8").read().split("</head>",1)[0]
                if 'content="noindex,follow"' not in head:
                    bad.append(f"{rel}: thin gift page is off the sitemap without noindex,follow")
                continue
            bad.append(f"{rel}: gift page missing from the sitemap")
    for dirpath,_,files in os.walk(OUT):
        for fn in files:
            if not fn.endswith(".html"): continue
            rel=os.path.relpath(os.path.join(dirpath,fn), OUT).replace(os.sep,"/")
            if rel.startswith("gifts/"): continue
            og=og_of(rel)
            if not og: continue
            if (rel.startswith(("black-friday-","black-friday/","cyber-monday-")) or rel in ("after-christmas-fragrance-deals/index.html","boxing-day-fragrance-deals/index.html","new-years-eve-fragrance-deals/index.html")) and rel.endswith("/index.html"):
                if not og.endswith("/media/pins/holiday-fragrance-gifts.png"):
                    bad.append(f"{rel}: image changed ({og})")
            elif rel.startswith(("fragrance/","best/")) or rel in ("index.html","men/index.html","women/index.html","best-sellers/index.html","jean-paul-gaultier-le-male-deals/index.html","carolina-herrera-good-girl-deals/index.html","lancome-la-vie-est-belle-deals/index.html","maison-margiela-replica-jazz-club-deals/index.html","maison-margiela-replica-afternoon-delight-deals/index.html","azzaro-the-most-wanted-deals/index.html","paco-rabanne-1-million-lucky-deals/index.html","versace-dylan-blue-pour-femme-deals/index.html","montblanc-legend-deals/index.html","paco-rabanne-invictus-deals/index.html","valentino-born-in-roma-deals/index.html","yves-saint-laurent-black-opium-deals/index.html","giorgio-armani-acqua-di-gio-deals/index.html","versace-eros-deals/index.html","hugo-boss-bottled-deals/index.html","giorgio-armani-stronger-with-you-deals/index.html","notes/vanilla/index.html","notes/lavender/index.html","notes/cardamom/index.html","notes/mint/index.html"):
                path=urllib.parse.urlparse(og).path
                product_jpg=path.startswith("/media/products/") and path.endswith(".jpg")
                if not product_jpg and not og.endswith(DEFAULT_SHARE):
                    bad.append(f"{rel}: share image is not a product jpg or the default ({og})")
            elif not og.endswith(DEFAULT_SHARE):
                bad.append(f"{rel}: non-gift og:image changed ({og})")
    if bad:
        print("gift pin check failed:")
        for line in bad[:40]: print(" ", line)
        raise SystemExit(f"gift pin check failed ({len(bad)} problems)")
    print(f"gift pins: {len(rows)} /gifts/ URLs, each image distinct and 1000x1500")
    for loc, og in rows:
        print(f"  {loc} -> {og}")
def audit_gift_aliases():
    """Old gift URLs stay on disk, canonicalize to the surviving guide, and are not linked."""
    if not ALIAS_RELS:
        return
    href_re=re.compile(r"""<a\b[^>]*href\s*=\s*(?:"([^"]+)"|'([^']+)')""", re.I)
    bad=[]
    for rel in sorted(ALIAS_RELS):
        slug_s=rel.split("/")[1]
        path=f"/gifts/{slug_s}/"
        text=open(f"{OUT}/{rel}", encoding="utf-8").read()
        if '<meta name="robots" content="noindex,follow">' not in text:
            bad.append(f"{rel}: missing noindex,follow")
        target=next(spec["canonical_slug"] for spec in GIFT_ALIASES if spec["slug"]==slug_s)
        canon_url=f"{BASE}{PREFIX}/gifts/{target}/"
        if f'<link rel="canonical" href="{canon_url}">' not in text:
            bad.append(f"{rel}: canonical is not {canon_url}")
        for listing in ("sitemap.xml","llms.txt","feed.xml"):
            blob=open(f"{OUT}/{listing}", encoding="utf-8").read()
            if path in blob or slug_s in blob:
                bad.append(f"{listing} still lists {path}")
        for dirpath, _, files in os.walk(OUT):
            for fn in files:
                if not fn.endswith(".html"): continue
                other=os.path.relpath(os.path.join(dirpath, fn), OUT).replace(os.sep, "/")
                page_text=open(os.path.join(dirpath, fn), encoding="utf-8").read()
                for m in href_re.finditer(page_text):
                    href=html.unescape(m.group(1) or m.group(2) or "")
                    if path in href or href.rstrip("/").endswith("/gifts/"+slug_s):
                        bad.append(f"{other}: still links {href}")
    if bad:
        print("gift alias check failed:")
        for line in bad[:40]: print(" ", line)
        raise SystemExit(f"gift alias check failed ({len(bad)} problems)")
    print(f"gift aliases: {len(ALIAS_RELS)} old URLs, noindex,follow, canonicalized, absent from sitemap, unlinked")
def _visible_words(html_text):
    class _T(html.parser.HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.parts=[]; self.skip=0
        def handle_starttag(self, tag, attrs):
            if tag in ("script","style","noscript"): self.skip+=1
        def handle_endtag(self, tag):
            if tag in ("script","style","noscript") and self.skip: self.skip-=1
        def handle_data(self, data):
            if not self.skip: self.parts.append(data)
    parser=_T(); parser.feed(html_text)
    return re.sub(r"\s+"," "," ".join(parser.parts)).strip().split()
def audit_brand_pages():
    """Brand pages keep their URLs and gain house, gift, and FAQ copy from data/brand_guides.json.
    Prices stay in the deal grid. FAQPage JSON-LD matches the visible questions."""
    import html.parser
    bad=[]
    counts=[]
    guide_brands=BRAND_GUIDES.get("brands") or {}
    for b in brands:
        rel=f"brands/{bslug(b)}/index.html"
        fp=f"{OUT}/{rel}"
        if not os.path.isfile(fp):
            bad.append(f"{rel}: missing"); continue
        text=open(fp, encoding="utf-8").read()
        for heading in ("The house and its scent style","Best-known fragrances to look for","Which one to gift","FAQ"):
            if text.count(f">{heading}</h2>")!=1:
                bad.append(f"{rel}: heading {heading!r} count is {text.count('>'+heading+'</h2>')}")
        if "Only the bottles in the grid have a price we checked." not in text:
            bad.append(f"{rel}: missing the no-invented-price line")
        ds=[d for d in deals if canon(d["brand"])==b]
        if any(roundups_of(d) or vs_of(d) for d in ds) and text.count(">Comparisons and roundups</h2>")!=1:
            bad.append(f"{rel}: missing comparisons and roundups")
        blocks=[]
        for raw in re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, re.S):
            try: blocks.append(json.loads(raw))
            except json.JSONDecodeError as ex:
                bad.append(f"{rel}: JSON-LD did not parse ({ex})")
        faqs=[block for block in blocks if isinstance(block, dict) and block.get("@type")=="FAQPage"]
        if len(faqs)!=1:
            bad.append(f"{rel}: expected one FAQPage, found {len(faqs)}")
            continue
        entities=faqs[0].get("mainEntity") or []
        if not 3<=len(entities)<=4:
            bad.append(f"{rel}: FAQPage has {len(entities)} questions")
        if faqs[0].get("@context")!="https://schema.org":
            bad.append(f"{rel}: FAQPage @context")
        ld_pairs=[]
        for ent in entities:
            if ent.get("@type")!="Question":
                bad.append(f"{rel}: FAQ entity is not a Question"); continue
            ans=(ent.get("acceptedAnswer") or {})
            if ans.get("@type")!="Answer" or not str(ans.get("text") or "").strip():
                bad.append(f"{rel}: FAQ answer missing for {ent.get('name')}")
            ld_pairs.append((ent.get("name"), ans.get("text")))
        vis=re.findall(r"<h2 style='margin-top:0'>FAQ</h2>(.*?)</section>", text, re.S)
        if len(vis)!=1:
            bad.append(f"{rel}: FAQ section missing")
        else:
            shown=[(html.unescape(q), html.unescape(a)) for q,a in re.findall(r"<h3>(.*?)</h3><p>(.*?)</p>", vis[0], re.S)]
            if shown!=ld_pairs:
                bad.append(f"{rel}: visible FAQ does not match FAQPage JSON-LD")
        guide=guide_brands[b]
        for item in guide["known"]:
            did=(item.get("deal_id") or "").strip()
            d=next((x for x in ds if x["id"]==did), None)
            if not d: continue
            href=f"/fragrance/{frag_slug(d)}/"
            if href not in text:
                bad.append(f"{rel}: missing link to {href}")
        counts.append((b, len(_visible_words(text))))
    hub_fp=f"{OUT}/brands/index.html"
    hub=open(hub_fp, encoding="utf-8").read() if os.path.isfile(hub_fp) else ""
    if "How to use this list" not in hub:
        bad.append("brands hub: missing the intro")
    if "Gift guides featuring" in hub:
        bad.append("brands hub: per-brand gift list leaked onto the index")
    hub_words=len(_visible_words(hub)) if hub else 0
    if bad:
        print("brand page check failed:")
        for line in bad[:40]: print(" ", line)
        raise SystemExit(f"brand page check failed ({len(bad)} problems)")
    print(f"brand pages: {len(counts)} guides, hub {hub_words} visible words")
    for b,n in counts:
        print(f"  {b}: {n} visible words")
import hub_spoke
hub_spoke.apply(globals())
apply_breadcrumbs()
audit_breadcrumbs()
audit_affiliate_output()
audit_cards_links_jsonld()
def audit_deal_pins():
    """Deal pins use the current deals.json price and a 1000x1500 file. No affiliate URL."""
    from PIL import Image
    path=f"{OUT}/media/pins/deals/index.json"
    if not os.path.isfile(path):
        raise SystemExit("deal pin index is missing")
    doc=json.load(open(path, encoding="utf-8"))
    pins=doc.get("pins") if isinstance(doc, dict) else None
    if not isinstance(pins, list) or not pins or len(pins)>25:
        raise SystemExit(f"deal pins: {0 if not isinstance(pins, list) else len(pins)} (want 1 to 25)")
    if len(pins)<15:
        print(f"WARNING: deal pins {len(pins)} is under 15; bottles without a current price were skipped")
    by_slug={}
    for d in deals:
        if isinstance(d, dict) and d.get("brand") and d.get("name"):
            by_slug[frag_slug(d)]=d
    bad=[]
    for row in pins:
        if not isinstance(row, dict):
            bad.append("deal pin row is not an object")
            continue
        slug_s=row.get("slug") or ""
        d=by_slug.get(slug_s)
        price=_price_of(d) if d else None
        got=row.get("price")
        if d is None or price is None or not isinstance(got, (int, float)) or isinstance(got, bool) or abs(float(got)-price)>0.001 or row.get("store")!=d.get("retailer"):
            bad.append(f"{slug_s}: {got} at {row.get('store')} is not the current deal")
            continue
        if not price_is_current(d.get("checked")):
            bad.append(f"{slug_s}: price is not current")
        if row.get("url")!=f"{BASE}{PREFIX}/fragrance/{slug_s}/":
            bad.append(f"{slug_s}: page url {row.get('url')}")
        img=row.get("image") or ""
        local=_local_file(img) if isinstance(img, str) and img.startswith("/media/pins/deals/") and img.endswith(".png") else ""
        if not local:
            bad.append(f"{slug_s}: image missing ({img})")
        elif Image.open(local).size!=(1000,1500):
            bad.append(f"{slug_s}: image is {Image.open(local).size}")
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(row.get("generated") or "")):
            bad.append(f"{slug_s}: generated date {row.get('generated')}")
    blob=json.dumps(doc)
    for host in ("anrdoezrs", "jdoqocy", "tkqlhce", "dpbolvw", "kqzyfj", "awin1.com", "linksynergy"):
        if host in blob:
            bad.append(f"affiliate host {host} in deal pin index")
    if bad:
        print("deal pin check failed:")
        for line in bad[:40]: print(" ", line)
        raise SystemExit(f"deal pin check failed ({len(bad)} problems)")
    print(f"deal pins: {len(pins)} bottles, each price matches deals.json, each image is 1000x1500")
audit_share_meta()
audit_gift_pins()
audit_deal_pins()
audit_gift_aliases()
def audit_bf_landings():
    """The split Black Friday pages are in the sitemap only when they cleared the bottle minimum."""
    sm=open(f"{OUT}/sitemap.xml", encoding="utf-8").read()
    llms=open(f"{OUT}/llms.txt", encoding="utf-8").read()
    feed=open(f"{OUT}/feed.xml", encoding="utf-8").read()
    published={spec["path"] for spec in BF_LANDINGS}
    for path in (BF_COLOGNE_PATH, BF_PERFUME_PATH):
        loc=f"{BASE}{PREFIX}{path}"
        rel=path.strip("/")+"/index.html"
        exists=os.path.isfile(f"{OUT}/{rel}")
        listed=f"<loc>{loc}</loc>" in sm
        if path in published:
            if sale_archive_noindex(path):
                if not exists:
                    raise SystemExit(f"{path} archive page is missing from the built site")
                if listed or loc in llms or loc in feed:
                    raise SystemExit(f"{path} expired archive is still listed")
                text=open(f"{OUT}/{rel}", encoding="utf-8").read()
                if 'content="noindex,follow"' not in text:
                    raise SystemExit(f"{path}: expected noindex,follow")
            elif not exists or not listed or loc not in llms or loc not in feed:
                raise SystemExit(f"{path} missing from the built site, sitemap, llms.txt, or feed")
            text=open(f"{OUT}/{rel}", encoding="utf-8").read()
            if text.count('<article class="card">')<BF_MIN_BOTTLES:
                raise SystemExit(f"{path}: fewer than {BF_MIN_BOTTLES} cards")
            if '"@type": "FAQPage"' not in text and '"@type":"FAQPage"' not in text:
                raise SystemExit(f"{path}: FAQPage JSON-LD missing")
        elif exists or listed:
            raise SystemExit(f"{path} was skipped but is still published")
    linked_from=("black-friday-fragrance-deals/index.html","gifts/index.html","gifts/for-him/index.html","gifts/for-her/index.html")
    for rel in linked_from:
        text=open(f"{OUT}/{rel}", encoding="utf-8").read()
        for spec in BF_LANDINGS:
            needle=f"<a href='{PREFIX}{spec['path']}'>{e(spec['chip'])}</a>"
            if needle not in text:
                raise SystemExit(f"{rel}: missing seasonal link to {spec['path']}")
    print(f"black friday landings: {len(BF_LANDINGS)} pages in the sitemap and cross-linked")
audit_bf_landings()
audit_bf_brand_pages()
def audit_holiday_additions():
    """Cyber Monday and the general Christmas hubs are published only when they have enough bottles."""
    sm=open(f"{OUT}/sitemap.xml", encoding="utf-8").read()
    llms=open(f"{OUT}/llms.txt", encoding="utf-8").read()
    feed=open(f"{OUT}/feed.xml", encoding="utf-8").read()
    loc=f"{BASE}{PREFIX}{CM_PATH}"
    rel=CM_PATH.strip("/")+"/index.html"
    exists=os.path.isfile(f"{OUT}/{rel}")
    listed=f"<loc>{loc}</loc>" in sm
    if CM_ROWS:
        if sale_archive_noindex(CM_PATH):
            if not exists:
                raise SystemExit(f"{CM_PATH} archive page is missing from the built site")
            if listed or loc in llms or loc in feed:
                raise SystemExit(f"{CM_PATH} expired archive is still listed")
            text=open(f"{OUT}/{rel}", encoding="utf-8").read()
            if 'content="noindex,follow"' not in text:
                raise SystemExit(f"{CM_PATH}: expected noindex,follow")
        elif not exists or not listed or loc not in llms or loc not in feed:
            raise SystemExit(f"{CM_PATH} missing from the built site, sitemap, llms.txt, or feed")
        text=open(f"{OUT}/{rel}", encoding="utf-8").read()
        if text.count('<article class="card">')<CM_MIN_BOTTLES:
            raise SystemExit(f"{CM_PATH}: fewer than {CM_MIN_BOTTLES} cards")
        if '"@type":"FAQPage"' not in text and '"@type": "FAQPage"' not in text:
            raise SystemExit(f"{CM_PATH}: FAQPage JSON-LD missing")
        titles=re.findall(r"<title>(.*?)</title>", text, re.S)
        descs=re.findall(r'<meta name="description" content="([^"]*)"', text)
        if len(titles)!=1 or len(descs)!=1:
            raise SystemExit(f"{CM_PATH}: expected one title and one meta description")
        bf_pages=["black-friday-fragrance-deals/index.html"]
        for extra in ("black-friday-cologne-deals/index.html","black-friday-perfume-deals/index.html"):
            if os.path.isfile(f"{OUT}/{extra}"): bf_pages.append(extra)
        if len(bf_pages)<3:
            raise SystemExit(f"{CM_PATH}: expected links back from 3 Black Friday pages, found {len(bf_pages)}")
        for bf_rel in bf_pages:
            bf_text=open(f"{OUT}/{bf_rel}", encoding="utf-8").read()
            if f"<a href='{PREFIX}{CM_PATH}'>" not in bf_text:
                raise SystemExit(f"{bf_rel}: missing the link back to {CM_PATH}")
            bf_title=re.search(r"<title>(.*?)</title>", bf_text, re.S)
            bf_desc_m=re.search(r'<meta name="description" content="([^"]*)"', bf_text)
            if bf_title and html.unescape(bf_title.group(1))==html.unescape(titles[0]):
                raise SystemExit(f"{CM_PATH}: title matches {bf_rel}")
            if bf_desc_m and html.unescape(bf_desc_m.group(1))==html.unescape(descs[0]):
                raise SystemExit(f"{CM_PATH}: meta description matches {bf_rel}")
        for href,label in cm_related_links():
            if f"<a href='{PREFIX}{href}'>{e(label)}</a>" not in text:
                raise SystemExit(f"{CM_PATH}: missing cross link {href}")
        print(f"cyber monday: {text.count('<article class=\"card\">')} bottles, linked with the Black Friday pages")
    elif exists or listed:
        raise SystemExit(f"{CM_PATH} was skipped but is still published")
    else:
        print(f"cyber monday: skipped, not in the sitemap")
    christmas=(
        ("christmas-cologne-gifts-for-him",
         ("/gifts/christmas-cologne-gifts-for-dad/","/gifts/christmas-cologne-gifts-for-husband/",
          "/gifts/christmas-cologne-gifts-for-boyfriend/","/gifts/for-him/"),
         ("christmas-cologne-gifts-for-dad","christmas-cologne-gifts-for-husband","christmas-cologne-gifts-for-boyfriend")),
        ("christmas-perfume-gifts-for-her",
         ("/gifts/christmas-perfume-gifts-for-mom/","/gifts/christmas-perfume-gifts-for-wife/",
          "/gifts/christmas-perfume-gifts-for-girlfriend/","/gifts/for-her/"),
         ("christmas-perfume-gifts-for-mom","christmas-perfume-gifts-for-wife","christmas-perfume-gifts-for-girlfriend")),
    )
    built={g["slug"] for g in GIFT_GUIDES}
    hub=open(f"{OUT}/gifts/index.html", encoding="utf-8").read()
    seen_desc={}
    for slug_s, hrefs, backs in christmas:
        gpath=f"/gifts/{slug_s}/"
        gloc=f"{BASE}{PREFIX}{gpath}"
        grel=f"gifts/{slug_s}/index.html"
        gexists=os.path.isfile(f"{OUT}/{grel}")
        glisted=f"<loc>{gloc}</loc>" in sm
        if slug_s not in built:
            if gexists or glisted:
                raise SystemExit(f"{gpath} was skipped but is still published")
            print(f"SKIP confirmed: {gpath} is not in the sitemap")
            continue
        if gexists and _thin_gift_fallback(slug_s, open(f"{OUT}/{grel}", encoding="utf-8").read()):
            continue
        if not gexists or not glisted or gloc not in llms:
            raise SystemExit(f"{gpath} missing from the built site, sitemap, or llms.txt")
        text=open(f"{OUT}/{grel}", encoding="utf-8").read()
        n=text.count('<article class="card">')
        if n<6:
            raise SystemExit(f"{gpath}: {n} cards, need 6")
        if f"<a href='{PREFIX}{gpath}'>" not in hub:
            raise SystemExit(f"gifts hub missing {gpath}")
        for href in hrefs:
            back_slug=href.strip("/").split("/")[-1]
            if gift_noindex(back_slug):
                continue
            if f"href='{PREFIX}{href}'" not in text:
                raise SystemExit(f"{gpath}: missing link to {href}")
        title=html.unescape(re.search(r"<title>(.*?)</title>", text, re.S).group(1))
        desc=html.unescape(re.search(r'<meta name="description" content="([^"]*)"', text).group(1))
        if title in seen_desc or desc in seen_desc.values():
            raise SystemExit(f"{gpath}: title or meta description is not unique")
        seen_desc[title]=desc
        for back in backs:
            if gift_noindex(back):
                continue
            back_text=open(f"{OUT}/gifts/{back}/index.html", encoding="utf-8").read()
            if f"href='{PREFIX}{gpath}'" not in back_text:
                raise SystemExit(f"/gifts/{back}/: missing the link back to {gpath}")
            back_title=html.unescape(re.search(r"<title>(.*?)</title>", back_text, re.S).group(1))
            back_desc=html.unescape(re.search(r'<meta name="description" content="([^"]*)"', back_text).group(1))
            if back_title==title or back_desc==desc:
                raise SystemExit(f"{gpath}: title or meta description matches /gifts/{back}/")
        print(f"{gpath}: {n} bottles, on the gifts hub, linked to the Christmas pages")
audit_holiday_additions()
def _buy_button(tag):
    """One Buy anchor. rel must include sponsored and nofollow. Link format stays the existing affiliate wrapper."""
    if not re.search(r"""rel\s*=\s*["'][^"']*\bnofollow\b[^"']*\bsponsored\b|rel\s*=\s*["'][^"']*\bsponsored\b[^"']*\bnofollow\b""", tag):
        return False
    inner=re.search(r">([^<]*)</a>", tag, re.S)
    text=html.unescape(inner.group(1)).strip() if inner else ""
    return text.startswith("Buy at ") and len(text)>len("Buy at ")
def _read_built(rel):
    """A guide skipped for too few bottles is not an audit failure."""
    path=f"{OUT}/{rel}"
    if os.path.isfile(path):
        return open(path, encoding="utf-8").read()
    print(f"{rel}: not built today, skip the page audit")
    return None
def audit_luxury_and_home_buy():
    """Luxury guides and the homepage deals: lead Buy block, and every card has price, store, and one Buy button.

    Merchant order is merchants.apply_rows, already run on this deal list. The card price
    and store are that row's checked price and retailer. No price is typed in here.
    """
    card_re=re.compile(r'<article class="card">(.*?)</article>', re.S)
    btn_re=re.compile(r"<a\b[^>]*class=\"btn\"[^>]*>.*?</a>", re.S)
    by_slug={slug: picks for slug, _h1, picks in GIFT_PAGE_PICKS}
    pages=[("index.html", [d for d in deals if price_is_current(d.get("checked"))], False)]
    for slug in LUXURY_GIFT_SLUGS:
        rel=f"gifts/{slug}/index.html"
        if slug not in by_slug or not os.path.isfile(f"{OUT}/{rel}"):
            print(f"{rel}: not built today, skip the page audit")
            continue
        pages.append((rel, by_slug[slug], True))
    if os.path.isfile(f"{OUT}/gifts/luxury-unisex-fragrance-gifts/index.html"):
        raise SystemExit("luxury unisex page was generated; this pass does not add pages")
    for rel, rows, luxury in pages:
        text=open(f"{OUT}/{rel}", encoding="utf-8").read()
        lead=re.search(r"<div class='lead-offer'>(.*?)</div>", text, re.S)
        if not lead:
            raise SystemExit(f"{rel}: missing the above-the-fold buy block")
        lead_btns=btn_re.findall(lead.group(1))
        if len(lead_btns)!=1 or not _buy_button(lead_btns[0]):
            raise SystemExit(f"{rel}: lead block needs one Buy button with rel sponsored nofollow")
        if not rows:
            raise SystemExit(f"{rel}: no deals to buy")
        lo=lowest_deal(rows)
        expect=lowest_deal([d for d in rows if row_is_fresh(d)] or rows)
        if rel=="index.html":
            proven=proven_bottle(rows)
            if proven: expect=proven
        price=f"${expect['price']:.2f}"
        if price not in lead.group(1) or f"at {e(expect['retailer'])}" not in lead.group(1):
            raise SystemExit(f"{rel}: lead block is not {fullname(expect)} at {expect['retailer']}")
        cards=card_re.findall(text)
        if len(cards)!=len(rows):
            raise SystemExit(f"{rel}: {len(cards)} cards for {len(rows)} bottles")
        for i, body in enumerate(cards, 1):
            if not re.search(r'class="price">\$\d+\.\d{2}<', body):
                raise SystemExit(f"{rel}: card {i} missing the current price")
            btns=btn_re.findall(body)
            if len(btns)!=1 or not _buy_button(btns[0]):
                raise SystemExit(f"{rel}: card {i} needs one Buy button with rel sponsored nofollow")
            store=html.unescape(re.search(r">Buy at ([^<]+)</a>", btns[0]).group(1)).strip()
            if f"at {e(store)}" not in body and f"at {store}" not in body:
                raise SystemExit(f"{rel}: card {i} buy button store is not on the card")
        for d in rows:
            price=f"${d['price']:.2f}"
            buy=f"Buy at {e(d['retailer'])}"
            if price not in text or buy not in text:
                raise SystemExit(f"{rel}: missing checked {price} at {d['retailer']} for {d.get('id')}")
        if luxury:
            title=html.unescape(re.search(r"<title>(.*?)</title>", text, re.S).group(1))
            desc=html.unescape(re.search(r'<meta name="description" content="([^"]*)"', text).group(1))
            low=f"${lo['price']:.2f}"
            if len(title)>60 or "2026" not in title or "gift" not in title.lower() or f"From {low}" not in title:
                raise SystemExit(f"{rel}: title is {len(title)} chars or misses 2026, gift, or From {low} ({title})")
            if not (70<=len(desc)<=160) or "2026" not in desc or "gift" not in desc.lower() or f"from {low}" not in desc:
                raise SystemExit(f"{rel}: meta is {len(desc)} chars or misses 2026, gift, or from {low}")
            print(f"{rel}: title {len(title)} chars, meta {len(desc)} chars, {len(cards)} cards, lead {low} at {lo['retailer']}")
        else:
            print(f"homepage top deals: lead ${expect['price']:.2f} at {expect['retailer']}, {len(cards)} cards with price, store, and one Buy button")
audit_luxury_and_home_buy()
def audit_conversion_order():
    """Product cards come before the gift chip nav. The lead Buy stays sticky. Homepage money links sit under that Buy."""
    css=open(f"{OUT}/style.css", encoding="utf-8").read()
    rule=re.search(r"\.lead-offer\{[^}]*\}", css)
    if not rule or "position:sticky" not in rule.group(0) or "top:0" not in rule.group(0) or "z-index:30" not in rule.group(0) or "background:#fff" not in rule.group(0):
        raise SystemExit("lead-offer is missing sticky top, z-index, or a solid background")
    home=open(f"{OUT}/index.html", encoding="utf-8").read()
    if "position:sticky" not in home or "top:0" not in home:
        raise SystemExit("homepage CSS is missing the sticky lead")
    lead_at=home.find("lead-offer")
    form_at=home.find('id="newsletter"')
    for href in ("/black-friday-cologne-deals/","/black-friday-perfume-deals/","/black-friday-fragrance-deals-under-30/","/cyber-monday-fragrance-deals/","/fragrance-gift-sets/"):
        at=home.find(f"href='{PREFIX}{href}'", lead_at)
        if not (0<=lead_at<at<form_at):
            raise SystemExit(f"homepage money link {href} is not between the lead Buy and the newsletter")
    samples=(
        "gifts/index.html",
        "gifts/for-him/index.html",
        "gifts/perfume-gifts-for-her-under-50/index.html",
        "gifts/black-friday-cologne-under-40/index.html",
        "gifts/black-friday-perfume-under-40/index.html",
        "gifts/thanksgiving-fragrance-gifts/index.html",
        "gifts/cyber-monday-gift-sets/index.html",
        "gifts/cyber-monday-perfume-under-30/index.html",
        "black-friday/index.html",
        "black-friday-fragrance-deals/index.html",
        "black-friday-cologne-deals/index.html",
        "black-friday-perfume-deals/index.html",
        "black-friday-fragrance-deals-under-30/index.html",
        "cyber-monday-fragrance-deals/index.html",
        "cyber-monday-cologne-deals/index.html",
        "cyber-monday-perfume-deals/index.html",
    )
    checked=0
    for rel in samples:
        fp=f"{OUT}/{rel}"
        if not os.path.isfile(fp):
            if rel.startswith("gifts/"):
                print(f"{rel}: not built today, skip the page audit")
                continue
            raise SystemExit(f"{rel}: conversion sample was not built")
        text=open(fp, encoding="utf-8").read()
        card_at=text.find('<article class="card">')
        nav_at=text.find("Black Friday &amp; Cyber Monday")
        if card_at<0 or nav_at<0 or card_at>nav_at:
            raise SystemExit(f"{rel}: product cards are not before the gift chip nav")
        if "lead-offer" not in text or "Buy at " not in text:
            raise SystemExit(f"{rel}: missing the lead Buy")
        disc_at=text.find("Affiliate disclosure: some links on this page")
        if disc_at>=0 and disc_at<card_at:
            raise SystemExit(f"{rel}: disclosure is still above the product cards")
        checked+=1
    print(f"conversion order: sticky lead, homepage money chips under the Buy, cards before the chip nav on {checked} pages")
audit_conversion_order()
def audit_nov7_buys():
    """Christmas, best-seller, new holiday, and clicked brand pages lead with Buy, a from-price, and a checked date."""
    gift_slugs=(
        "christmas-perfume-gifts-for-wife","christmas-cologne-gifts-for-dad","christmas-cologne-gifts-for-husband",
        "christmas-perfume-gifts-for-girlfriend","christmas-perfume-gifts-for-mom","christmas-cologne-gifts-for-boyfriend",
        "best-selling-colognes-2026","best-selling-perfumes-2026",
        "early-black-friday-fragrance-deals","last-minute-christmas-fragrance-gifts",
        "christmas-vanilla-fragrance-gifts","christmas-minis-under-40",
    )
    for slug in gift_slugs:
        rel=f"gifts/{slug}/index.html"
        text=_read_built(rel)
        if text is None:
            continue
        title=html.unescape(re.search(r"<title>(.*?)</title>", text, re.S).group(1))
        desc=html.unescape(re.search(r'<meta name="description" content="([^"]*)"', text).group(1))
        if len(title)>60 or not title.startswith("Buy ") or "From $" not in title:
            raise SystemExit(f"{rel}: title is {len(title)} chars or misses Buy / From price ({title})")
        if not (70<=len(desc)<=160) or not desc.startswith("Buy ") or "from $" not in desc:
            raise SystemExit(f"{rel}: meta is {len(desc)} chars or misses Buy / from price ({desc})")
        lead=re.search(r"<div class='lead-offer'>(.*?)</div>", text, re.S)
        if not lead or "Price checked " not in lead.group(1) or "Buy at " not in lead.group(1):
            raise SystemExit(f"{rel}: lead Buy is missing the price-checked date")
        if text.find("lead-offer")>text.find('<article class="card">'):
            raise SystemExit(f"{rel}: cards are above the lead Buy")
        if '"@type":"FAQPage"' not in text and '"@type": "FAQPage"' not in text:
            raise SystemExit(f"{rel}: missing FAQPage")
        if '"@type":"ItemList"' not in text and '"@type": "ItemList"' not in text:
            raise SystemExit(f"{rel}: missing ItemList")
        print(f"{rel}: {title} ({len(title)}) / meta {len(desc)}")
    for slug in ("calvin-klein","versace","giorgio-armani","juicy-couture","burberry","hugo-boss","jean-paul-gaultier","lancome","carolina-herrera","maison-margiela","paco-rabanne"):
        rel=f"brands/{slug}/index.html"
        text=_read_built(rel)
        if text is None:
            continue
        title=html.unescape(re.search(r"<title>(.*?)</title>", text, re.S).group(1))
        desc=html.unescape(re.search(r'<meta name="description" content="([^"]*)"', text).group(1))
        if len(title)>60 or not title.startswith("Buy ") or "From $" not in title:
            raise SystemExit(f"{rel}: title is {len(title)} chars or misses Buy / From price ({title})")
        if not (70<=len(desc)<=160) or not desc.startswith("Buy ") or "from $" not in desc:
            raise SystemExit(f"{rel}: meta is {len(desc)} chars or misses Buy / from price ({desc})")
        lead_at=text.find("lead-offer")
        card_at=text.find('<article class="card">')
        house_at=text.find("The house and its scent style")
        if not (0<=lead_at<card_at<house_at):
            raise SystemExit(f"{rel}: lead Buy, cards, then house copy is out of order")
        if "Price checked " not in text[lead_at:card_at]:
            raise SystemExit(f"{rel}: price-checked date is not in the lead Buy")
        print(f"{rel}: {title} ({len(title)}) / meta {len(desc)}")
audit_nov7_buys()
def audit_nov8_buys():
    """Impression pages lead with Buy. New holiday guides have a lead Buy, schema, and a from-price title."""
    converted=(
        "fragrance-gifts-for-teens",
        "perfume-gifts-for-mother-in-law",
        "luxury-fragrance-gifts-under-100",
    )
    added=(
        "veterans-day-cologne-gifts",
        "cyber-monday-cologne-under-40",
        "christmas-fragrance-gifts-under-30",
        "black-friday-perfume-under-30",
        "friendsgiving-fragrance-gifts",
    )
    seen_title={}
    seen_desc={}
    for slug in converted+added:
        rel=f"gifts/{slug}/index.html"
        if not os.path.isfile(f"{OUT}/{rel}"):
            print(f"{rel}: not built today, skip the page audit")
            continue
        text=open(f"{OUT}/{rel}", encoding="utf-8").read()
        title=html.unescape(re.search(r"<title>(.*?)</title>", text, re.S).group(1))
        desc=html.unescape(re.search(r'<meta name="description" content="([^"]*)"', text).group(1))
        if len(title)>60 or not title.startswith("Buy ") or "From $" not in title:
            raise SystemExit(f"{rel}: title is {len(title)} chars or misses Buy / From price ({title})")
        if not (70<=len(desc)<=160) or not desc.startswith("Buy ") or "from $" not in desc:
            raise SystemExit(f"{rel}: meta is {len(desc)} chars or misses Buy / from price ({desc})")
        if title in seen_title or desc in seen_desc:
            raise SystemExit(f"{rel}: title or meta description is not unique")
        seen_title[title]=rel
        seen_desc[desc]=rel
        lead=re.search(r"<div class='lead-offer'>(.*?)</div>", text, re.S)
        if not lead or "Price checked " not in lead.group(1) or "Buy at " not in lead.group(1):
            raise SystemExit(f"{rel}: lead Buy is missing the price-checked date")
        if _lead_photo(lead.group(1)):
            raise SystemExit(f"{rel}: lead block has an image")
        card_at=text.find('<article class="card">')
        nav_at=text.find("Black Friday &amp; Cyber Monday")
        if card_at<0 or text.find("lead-offer")>card_at:
            raise SystemExit(f"{rel}: cards are above the lead Buy")
        if nav_at>=0 and card_at>nav_at:
            raise SystemExit(f"{rel}: product cards are not before the gift chip nav")
        disc_at=text.find("Affiliate disclosure: some links on this page")
        if disc_at>=0 and disc_at<card_at:
            raise SystemExit(f"{rel}: disclosure is still above the product cards")
        if '"@type":"FAQPage"' not in text and '"@type": "FAQPage"' not in text:
            raise SystemExit(f"{rel}: missing FAQPage")
        if '"@type":"ItemList"' not in text and '"@type": "ItemList"' not in text:
            raise SystemExit(f"{rel}: missing ItemList")
        if slug in added and text.count('<article class="card">')<6:
            raise SystemExit(f"{rel}: fewer than 6 cards")
        print(f"{rel}: {title} ({len(title)}) / meta {len(desc)}")
audit_nov8_buys()
def audit_nov9_buys():
    """Category pages and this run's holiday guides: a lead Buy, a check date, and schema."""
    for rel in ("men/index.html","women/index.html","unisex/index.html","gifts/index.html","gifts/luxury-fragrance-gifts/index.html","gifts/cologne-gifts-for-teen-boys/index.html","gifts/perfume-gifts-for-teen-girls/index.html","gifts/fragrance-gifts-for-teens/index.html","gifts/perfume-gifts-for-mother-in-law/index.html"):
        if rel.startswith("gifts/") and not os.path.isfile(f"{OUT}/{rel}"):
            print(f"{rel}: not built today, skip the page audit")
            continue
        text=open(f"{OUT}/{rel}", encoding="utf-8").read()
        lead=re.search(r"<div class='lead-offer'>(.*?)</div>", text, re.S)
        card_at=text.find('<article class="card">')
        if not lead or "Buy at " not in lead.group(1) or _lead_photo(lead.group(1)):
            raise SystemExit(f"{rel}: missing the above-the-fold Buy block")
        if "Price checked " not in lead.group(1) and "Prices checked " not in text[:card_at if card_at>0 else 800]:
            raise SystemExit(f"{rel}: missing the prices-checked line above the cards")
        if card_at>=0 and text.find("lead-offer")>card_at:
            raise SystemExit(f"{rel}: cards are above the lead Buy")
        if '"@type": "ItemList"' not in text and '"@type":"ItemList"' not in text:
            raise SystemExit(f"{rel}: missing ItemList")
        if rel.split("/")[0] in ("men","women","unisex"):
            title=html.unescape(re.search(r"<title>(.*?)</title>", text, re.S).group(1))
            desc=html.unescape(re.search(r'<meta name="description" content="([^"]*)"', text).group(1))
            if post_christmas_on() and rel in ("men/index.html","women/index.html"):
                if len(title)>60 or "From $" not in title or "% Off" not in title:
                    raise SystemExit(f"{rel}: title is {len(title)} chars or misses the price hook ({title})")
            elif len(title)>60 or "2026" not in title or "From $" not in title or "% Off" not in title:
                raise SystemExit(f"{rel}: title is {len(title)} chars or misses the price hook ({title})")
            if not (70<=len(desc)<=155) or "Prices checked" not in desc or "%" not in desc:
                raise SystemExit(f"{rel}: meta is {len(desc)} chars or misses the check date ({desc})")
            if '"@type": "FAQPage"' not in text and '"@type":"FAQPage"' not in text:
                raise SystemExit(f"{rel}: missing FAQPage")
            print(f"{rel}: {title} ({len(title)}) / meta {len(desc)}")
    added=(
        "stocking-stuffers-for-men",
        "stocking-stuffers-for-her",
        "black-friday-designer-cologne",
        "black-friday-luxury-perfume",
        "cyber-monday-perfume-gift-sets",
    )
    id_sets={}
    for slug in added:
        rel=f"gifts/{slug}/index.html"
        if not os.path.isfile(f"{OUT}/{rel}"):
            print(f"{rel}: not built today, skip the page audit")
            continue
        text=open(f"{OUT}/{rel}", encoding="utf-8").read()
        if _thin_gift_fallback(slug, text):
            continue
        title=html.unescape(re.search(r"<title>(.*?)</title>", text, re.S).group(1))
        desc=html.unescape(re.search(r'<meta name="description" content="([^"]*)"', text).group(1))
        if len(title)>60 or not title.startswith("Buy ") or "From $" not in title:
            raise SystemExit(f"{rel}: title is {len(title)} chars or misses Buy / From price ({title})")
        if not (70<=len(desc)<=160) or not desc.startswith("Buy ") or "from $" not in desc:
            raise SystemExit(f"{rel}: meta is {len(desc)} chars or misses Buy / from price ({desc})")
        lead=re.search(r"<div class='lead-offer'>(.*?)</div>", text, re.S)
        if not lead or "Price checked " not in lead.group(1) or "Buy at " not in lead.group(1) or _lead_photo(lead.group(1)):
            raise SystemExit(f"{rel}: lead Buy is missing the price-checked date")
        card_at=text.find('<article class="card">')
        if card_at<0 or text.find("lead-offer")>card_at:
            raise SystemExit(f"{rel}: cards are above the lead Buy")
        if '"@type":"FAQPage"' not in text and '"@type": "FAQPage"' not in text:
            raise SystemExit(f"{rel}: missing FAQPage")
        if '"@type":"ItemList"' not in text and '"@type": "ItemList"' not in text:
            raise SystemExit(f"{rel}: missing ItemList")
        n=text.count('<article class="card">')
        if n<6:
            raise SystemExit(f"{rel}: fewer than 6 cards")
        canon=re.search(r'<link rel="canonical" href="([^"]+)"', text)
        if not canon or not canon.group(1).startswith("https://scentdealsdaily.com/gifts/"):
            raise SystemExit(f"{rel}: canonical is not on the live host")
        names=tuple(re.findall(r'<article class="card">.*?<div class="nm">(.*?)</div>', text, re.S))
        if names in id_sets.values():
            raise SystemExit(f"{rel}: card list matches another new page")
        id_sets[slug]=names
        for other in GIFT_PAGE_PICKS:
            if other[0]==slug: continue
            # A new page that reprints an older guide's exact bottles is a duplicate.
        print(f"{rel}: {title} ({len(title)}) / meta {len(desc)} / {n} cards")
    # The new lists must not reprint an older guide bottle-for-bottle when they use the same filters.
    # A women's-only page can match the women's-plus-unisex page on a day when no unisex bottle qualifies.
    def _filter_key(slug):
        spec=next((g for g in GIFT_GUIDES if g["slug"]==slug), None)
        if not spec: return None
        genders=spec.get("genders") or ((spec.get("gender"),) if spec.get("gender") else ())
        return (tuple(genders), spec.get("min_was"), spec.get("max_price"), spec.get("min_price"),
                bool(spec.get("exclude_mini")), bool(spec.get("exclude_set")), bool(spec.get("sets_only")))
    by_picks={slug: tuple(f"{d['id']}|{sz(d.get('size') or '')}|{d['price']:.2f}" for d in picks) for slug, _h1, picks in GIFT_PAGE_PICKS}
    for slug in added:
        if slug in _THIN_GIFT_NOINDEX:
            continue
        key=by_picks.get(slug)
        if not key:
            print(f"gifts/{slug}/index.html: not built today, skip the page audit")
            continue
        twins=[other for other, rows in by_picks.items() if other!=slug and rows==key and other not in _THIN_GIFT_NOINDEX and not gift_noindex(other)]
        same=[other for other in twins if _filter_key(other)==_filter_key(slug)]
        if same:
            raise SystemExit(f"{slug}: same bottles as {', '.join(same)}")
        if twins:
            print(f"{slug}: same bottles as {', '.join(twins)} today; the audience filters still differ")
audit_nov9_buys()
def audit_holiday_hub_links():
    """Homepage, gender pages, and every gift page point at the Black Friday hub."""
    def has(text, href):
        return f"href='{href}'" in text or f'href="{href}"' in text
    home=open(f"{OUT}/index.html", encoding="utf-8").read()
    if not has(home, f"{PREFIX}{BF_HUB_PATH}"):
        raise SystemExit("homepage does not link /black-friday/")
    if ">Holiday gift guides</h2>" in home:
        raise SystemExit("homepage still has the duplicate Holiday gift guides block")
    if "id='home-chips'" not in home:
        raise SystemExit("homepage is missing the short chip row")
    nav=re.search(r"<nav>(.*?)</nav>", home, re.S)
    if not nav or not has(nav.group(1), f"{PREFIX}/after-christmas-fragrance-deals/"):
        raise SystemExit("site nav does not link /after-christmas-fragrance-deals/")
    if has(nav.group(1), f"{PREFIX}{BF_HUB_PATH}"):
        raise SystemExit("site nav still links /black-friday/")
    if 'aria-current="page"' not in nav.group(1):
        raise SystemExit("site nav is missing aria-current on the homepage")
    if has(nav.group(1), f"{PREFIX}/sponsor/"):
        raise SystemExit("site nav still links /sponsor/")
    buyer_nav=(
        ("/", "Today's deals"),
        ("/best-sellers/", "Best sellers"),
        ("/jean-paul-gaultier-le-male-deals/", "Le Male"),
        ("/fragrance-gift-sets/", "Gift sets"),
        ("/after-christmas-fragrance-deals/", "After Christmas"),
        ("/dupes/", "Dupes"),
        ("/men/", "Men"),
        ("/women/", "Women"),
        ("/brands/", "Brands"),
    )
    for href, label in buyer_nav:
        if not has(nav.group(1), f"{PREFIX}{href}") or f">{label}</a>" not in nav.group(1):
            raise SystemExit(f"site nav is missing {label} ({href})")
    home_footer=home.split("</main>",1)[-1]
    if not has(home_footer, f"{PREFIX}/sponsor/"):
        raise SystemExit("footer does not link /sponsor/")
    if post_christmas_on():
        banner=re.search(r"<p class='bf-banner'>.*?</p>", home.split("<main>",1)[0])
        banner_html=banner.group(0) if banner else ""
        if (not has(banner_html, f"{PREFIX}/boxing-day-fragrance-deals/")
                or ">Boxing Day fragrance deals</a>" not in banner_html
                or not has(banner_html, f"{PREFIX}/new-years-eve-fragrance-deals/")
                or ">New Year's Eve fragrance deals</a>" not in banner_html):
            raise SystemExit("site banner does not promote Boxing Day and New Year's Eve deals")
        if "Christmas fragrance gifts for December 2026" in banner_html:
            raise SystemExit("site banner still promotes Christmas gifts during the post-Christmas window")
    hero=re.search(r"<p class='sub'>(.*?)</p>", home, re.S)
    if not hero or not has(hero.group(1), f"{PREFIX}{BF_HUB_PATH}"):
        raise SystemExit("homepage hero does not link /black-friday/")
    if cm_title_on():
        if "/cyber-monday-fragrance-deals/" not in hero.group(1):
            raise SystemExit("homepage hero does not link Cyber Monday during the window")
        banner=home.split("<main>",1)[0]
        if "href='"+PREFIX+"/cyber-monday-fragrance-deals/'" not in banner or ">Cyber Monday fragrance deals</a>" not in banner:
            raise SystemExit("site banner does not point at Cyber Monday during the window")
        if ">Cyber Monday</a>" not in (nav.group(1) if nav else ""):
            raise SystemExit("site nav does not link Cyber Monday during the window")
        for rel in ("men/index.html","women/index.html","unisex/index.html","gifts/index.html","best-sellers/index.html"):
            text=open(f"{OUT}/{rel}", encoding="utf-8").read()
            head=text.split("<article",1)[0]
            if "/cyber-monday-fragrance-deals/" not in head:
                raise SystemExit(f"{rel}: Cyber Monday link is not above the cards")
    for rel in ("men/index.html","women/index.html","unisex/index.html"):
        text=open(f"{OUT}/{rel}", encoding="utf-8").read()
        if ">Holiday gift guides</h2>" not in text or not has(text, f"{PREFIX}{BF_HUB_PATH}"):
            raise SystemExit(f"{rel}: missing the Holiday gift guides block or the hub link")
    gift_n=0
    for dirpath, _, files in os.walk(f"{OUT}/gifts"):
        for fn in files:
            if fn!="index.html": continue
            rel=os.path.relpath(os.path.join(dirpath, fn), OUT).replace(os.sep, "/")
            text=open(f"{OUT}/{rel}", encoding="utf-8").read()
            if not has(text, f"{PREFIX}{BF_HUB_PATH}"):
                raise SystemExit(f"{rel}: does not link back to /black-friday/")
            if not has(text, f"{PREFIX}/gifts/"):
                raise SystemExit(f"{rel}: does not link back to /gifts/")
            gift_n+=1
    sm=open(f"{OUT}/sitemap.xml", encoding="utf-8").read()
    hub=f"{BASE}{PREFIX}{BF_HUB_PATH}"
    if sale_archive_noindex(BF_HUB_PATH):
        if f"<loc>{hub}</loc>" in sm:
            raise SystemExit(f"{BF_HUB_PATH} expired archive is still in the sitemap")
        hub_html=open(f"{OUT}/black-friday/index.html", encoding="utf-8").read()
        if 'content="noindex,follow"' not in hub_html:
            raise SystemExit(f"{BF_HUB_PATH}: expected noindex,follow")
    elif f"<loc>{hub}</loc>" not in sm:
        raise SystemExit(f"{BF_HUB_PATH} is not in the sitemap")
    print(f"holiday hub links: /after-christmas-fragrance-deals/ in the nav, /black-friday/ in the hero, homepage, men, women, unisex, and {gift_n} gift pages")
audit_holiday_hub_links()
def audit_fs_fold():
    """Top traffic pages show FragranceShop prices and Buy buttons before the product grid.

    The homepage keeps every proven pin that is still a FragranceShop bottle, so it can
    show more than three. The other pages stay at three.
    """
    btn_re=re.compile(r"<a\b[^>]*class=\"btn\"[^>]*>.*?</a>", re.S)
    home_pins=(
        {"sku":"FS1191490"}, {"sku":"FS190074"}, "ultra male",
        "le male elixir", "le male le parfum", _LUCKY_PIN,
        {"brand":"carolina","name_is":"good girl perfume","size":"2.7"},
        {"brand":"carolina","name_is":"good girl blush perfume","size":"2.7"},
        {"sku":"FS42082"},
        {"brand":"lanc","name_is":"la vie est belle perfume","size":"3.4"},
        "afternoon delight", "free cologne",
    )
    women_pins=(
        {"brand":"lanc","name_is":"la vie est belle perfume","size":"3.4"},
        {"brand":"carolina","name_is":"good girl perfume","size":"2.7"},
        {"brand":"carolina","name_is":"good girl blush perfume","size":"2.7"},
        {"sku":"FS42082"},
        {"brand":"carolina","name_is":"very good girl perfume","size":"1.7"},
    )
    home_expect=max(3, len(_fold_pins([d for d in deals if fs_fold_ok(d)], home_pins)))
    women_expect=max(3, len(_fold_pins([d for d in deals if fs_fold_ok(d) and d.get("gender")=="women"], women_pins)))
    hub_expect=max(3, len(_fold_pins([d for d in deals if fs_fold_ok(d)], _HUB_FOLD_PINS)))
    for rel in ("index.html","women/index.html","unisex/index.html","black-friday/index.html"):
        text=open(f"{OUT}/{rel}", encoding="utf-8").read()
        card_at=text.find('<article class="card">')
        fold_at=text.find("id='fs-deals'")
        if card_at<0 or not (0<=fold_at<card_at):
            gender={"unisex/index.html":"unisex","women/index.html":"women"}.get(rel)
            pool=[d for d in deals if fs_fold_ok(d) and price_is_current(d.get("checked")) and (gender is None or d.get("gender")==gender)]
            if len(pool)<3:
                print(f"{rel}: FragranceShop fold omitted, {len(pool)} bottles in this check")
                continue
            raise SystemExit(f"{rel}: FragranceShop deals are not above the product cards")
        deals_html=re.findall(r"<div class='fold-deal'>(.*?)</div>", text[fold_at:card_at], re.S)
        expect=home_expect if rel=="index.html" else (hub_expect if rel=="black-friday/index.html" else (women_expect if rel=="women/index.html" else 3))
        if len(deals_html)!=expect:
            raise SystemExit(f"{rel}: expected {expect} FragranceShop deals above the fold, found {len(deals_html)}")
        for i, body in enumerate(deals_html, 1):
            if not re.search(r"class='price'>\$\d+\.\d{2}<", body):
                raise SystemExit(f"{rel}: fold deal {i} is missing a price")
            btns=btn_re.findall(body)
            if len(btns)!=1 or "Buy at FragranceShop" not in html.unescape(btns[0]):
                raise SystemExit(f"{rel}: fold deal {i} needs one FragranceShop Buy button")
            if not _buy_button(btns[0].replace("Buy at FragranceShop →", "Buy at FragranceShop")) and "sponsored" not in btns[0]:
                raise SystemExit(f"{rel}: fold deal {i} Buy button is missing rel sponsored")
            if "nofollow" not in btns[0] or "sponsored" not in btns[0]:
                raise SystemExit(f"{rel}: fold deal {i} Buy button is missing nofollow sponsored")
        if "Affiliate disclosure" not in text:
            raise SystemExit(f"{rel}: affiliate disclosure is missing")
        print(f"{rel}: {len(deals_html)} FragranceShop deals with prices and Buy buttons above the grid")
audit_fs_fold()
def audit_nov10_pages():
    """This pass's buying pages: unique bottle lists, Buy titles, and the men's Black Friday brand row."""
    slugs=(
        "perfume-gifts-for-her-under-25",
        "christmas-cologne-gifts-under-100",
        "christmas-perfume-gifts-under-100",
        "black-friday-unisex-fragrance-deals",
        "cyber-monday-luxury-fragrance-deals",
    )
    sm=open(f"{OUT}/sitemap.xml", encoding="utf-8").read()
    llms=open(f"{OUT}/llms.txt", encoding="utf-8").read()
    feed=open(f"{OUT}/feed.xml", encoding="utf-8").read()
    by_picks={slug: tuple(f"{d['id']}|{sz(d.get('size') or '')}|{d['price']:.2f}" for d in picks) for slug, _h1, picks in GIFT_PAGE_PICKS}
    seen_title={}
    seen_desc={}
    for dirpath, _, files in os.walk(OUT):
        for fn in files:
            if not fn.endswith(".html"): continue
            rel=os.path.relpath(os.path.join(dirpath, fn), OUT).replace(os.sep, "/")
            head=open(os.path.join(dirpath, fn), encoding="utf-8").read().split("</head>", 1)[0]
            if 'content="noindex' in head: continue
            title=html.unescape(re.search(r"<title>(.*?)</title>", head, re.S).group(1))
            desc=html.unescape(re.search(r'<meta name="description" content="([^"]*)"', head).group(1))
            if len(title)>60 or not (70<=len(desc)<=160):
                raise SystemExit(f"{rel}: title {len(title)} or meta {len(desc)} is outside the limit")
            if title in seen_title or desc in seen_desc:
                raise SystemExit(f"{rel}: title or description duplicates {seen_title.get(title) or seen_desc.get(desc)}")
            seen_title[title]=rel
            seen_desc[desc]=rel
    for slug in slugs:
        rel=f"gifts/{slug}/index.html"
        text=_read_built(rel)
        if text is None:
            continue
        if _thin_gift_fallback(slug, text):
            continue
        title=html.unescape(re.search(r"<title>(.*?)</title>", text, re.S).group(1))
        desc=html.unescape(re.search(r'<meta name="description" content="([^"]*)"', text).group(1))
        if len(title)>60 or not title.startswith("Buy ") or "From $" not in title:
            raise SystemExit(f"{rel}: title is {len(title)} chars or misses Buy / From price ({title})")
        if not (70<=len(desc)<=160) or not desc.startswith("Buy ") or "from $" not in desc:
            raise SystemExit(f"{rel}: meta is {len(desc)} chars or misses Buy / from price ({desc})")
        key=by_picks.get(slug)
        if not key or len(key)<4:
            raise SystemExit(f"{slug}: expected at least 4 priced bottles, got {0 if not key else len(key)}")
        twins=[other for other, rows in by_picks.items() if other!=slug and rows==key and other not in _THIN_GIFT_NOINDEX and not gift_noindex(other)]
        if twins:
            raise SystemExit(f"{slug}: same bottles as {', '.join(twins)}")
        loc=f"{BASE}{PREFIX}/gifts/{slug}/"
        if f"<loc>{loc}</loc>" not in sm or loc not in llms or loc not in feed:
            raise SystemExit(f"{loc} missing from sitemap, llms.txt, or feed.xml")
        lead=re.search(r"<div class='lead-offer'>(.*?)</div>", text, re.S)
        card_at=text.find('<article class="card">')
        if not lead or "Price checked " not in lead.group(1) or "Buy at " not in lead.group(1) or _lead_photo(lead.group(1)):
            raise SystemExit(f"{rel}: lead Buy is missing the price-checked date")
        if card_at<0 or text.find("lead-offer")>card_at:
            raise SystemExit(f"{rel}: cards are above the lead Buy")
        if '"@type":"FAQPage"' not in text and '"@type": "FAQPage"' not in text:
            raise SystemExit(f"{rel}: missing FAQPage")
        if '"@type":"ItemList"' not in text and '"@type": "ItemList"' not in text:
            raise SystemExit(f"{rel}: missing ItemList")
        if "AggregateOffer" not in text and '"@type": "Offer"' not in text and '"@type":"Offer"' not in text:
            raise SystemExit(f"{rel}: ItemList product is missing an Offer")
        print(f"{rel}: {title} ({len(title)}) / meta {len(desc)} / {len(key)} bottles")
    men=open(f"{OUT}/men/index.html", encoding="utf-8").read()
    men_title=html.unescape(re.search(r"<title>(.*?)</title>", men, re.S).group(1))
    if (not post_christmas_on() and not men_title.startswith("Buy ")) or "Black Friday by brand" not in men:
        raise SystemExit(f"men/index.html: title or Black Friday brand row missing ({men_title})")
    if post_christmas_on() and ("Cologne Deals" not in men_title or "From $" not in men_title):
        raise SystemExit(f"men/index.html: post-Christmas title missing ({men_title})")
    women=open(f"{OUT}/women/index.html", encoding="utf-8").read()
    if "Black Friday by brand" not in women:
        raise SystemExit("women/index.html: missing the Black Friday by brand row")
    print(f"men title: {men_title} ({len(men_title)})")
audit_nov10_pages()
def audit_nov11_pages():
    """Women and unisex use the men's Buy title. Four new gift lists are not reprints."""
    when=f"{upd:%b %-d, %Y}"
    for rel, expect_buy in (("women/index.html", True),("unisex/index.html", True),("index.html", True),("black-friday/index.html", False)):
        text=open(f"{OUT}/{rel}", encoding="utf-8").read()
        title=html.unescape(re.search(r"<title>(.*?)</title>", text, re.S).group(1))
        desc=html.unescape(re.search(r'<meta name="description" content="([^"]*)"', text).group(1))
        if expect_buy and not title.startswith("Buy "):
            if not (post_christmas_on() and rel in ("women/index.html","index.html")):
                raise SystemExit(f"{rel}: title does not lead with Buy ({title})")
        if "From $" not in title:
            raise SystemExit(f"{rel}: title is missing the from-price ({title})")
        if rel=="index.html" and post_christmas_on() and "After-Christmas" not in title:
            raise SystemExit(f"{rel}: post-Christmas title missing ({title})")
        if rel=="women/index.html" and post_christmas_on():
            if "Perfume Deals" not in title or "% Off" not in title:
                raise SystemExit(f"{rel}: post-Christmas title missing ({title})")
        elif rel in ("women/index.html","unisex/index.html") and ("% Off" not in title or "2026" not in title):
            raise SystemExit(f"{rel}: title is missing the month hook ({title})")
        card_at=text.find('<article class="card">')
        sub=re.search(r"<p class='sub'>(.*?)</p>", text, re.S)
        if not sub or "Prices checked" not in html.unescape(sub.group(1)) or when not in html.unescape(sub.group(1)):
            raise SystemExit(f"{rel}: missing the Prices checked date from deals.json")
        lead_at=text.find("lead-offer")
        if lead_at<0 or (card_at>=0 and lead_at>card_at):
            raise SystemExit(f"{rel}: the lead Buy is not above the cards")
        lead=re.search(r"<div class='lead-offer'>(.*?)</div>", text, re.S)
        if not lead or "Buy at " not in lead.group(1) or "$" not in lead.group(1):
            raise SystemExit(f"{rel}: lead block is missing the price or the Buy button")
        if "Prices checked" not in desc and rel!="black-friday/index.html":
            raise SystemExit(f"{rel}: meta is missing Prices checked ({desc})")
        if rel=="black-friday/index.html" and "Prices checked" not in desc:
            raise SystemExit(f"{rel}: meta is missing Prices checked ({desc})")
        print(f"{rel}: {title} ({len(title)}) / meta {len(desc)}")
    css=open(f"{OUT}/style.css", encoding="utf-8").read()
    if "flex-wrap:nowrap" not in css:
        raise SystemExit("mobile header nav still wraps, which pushes the Buy button down")
    slugs=(
        "christmas-gift-sets-for-her-under-50",
        "christmas-gift-sets-for-men-under-100",
        "christmas-cologne-gifts-under-50",
        "christmas-perfume-gifts-under-50",
    )
    sm=open(f"{OUT}/sitemap.xml", encoding="utf-8").read()
    llms=open(f"{OUT}/llms.txt", encoding="utf-8").read()
    feed=open(f"{OUT}/feed.xml", encoding="utf-8").read()
    by_picks={slug: tuple(f"{d['id']}|{sz(d.get('size') or '')}|{d['price']:.2f}" for d in picks) for slug, _h1, picks in GIFT_PAGE_PICKS}
    for slug in slugs:
        rel=f"gifts/{slug}/index.html"
        text=_read_built(rel)
        if text is None:
            continue
        if gift_noindex(slug):
            if "noindex" not in text:
                raise SystemExit(f"{rel}: a guide under its minimum is still indexed")
            loc=f"{BASE}{PREFIX}/gifts/{slug}/"
            if f"<loc>{loc}</loc>" in sm:
                raise SystemExit(f"{rel}: a noindex guide is in the sitemap")
            print(f"{rel}: under the minimum, noindex, still on disk")
            continue
        title=html.unescape(re.search(r"<title>(.*?)</title>", text, re.S).group(1))
        desc=html.unescape(re.search(r'<meta name="description" content="([^"]*)"', text).group(1))
        if len(title)>60 or not title.startswith("Buy ") or "From $" not in title:
            raise SystemExit(f"{rel}: title is {len(title)} chars or misses Buy / From price ({title})")
        if not (70<=len(desc)<=160) or not desc.startswith("Buy ") or "from $" not in desc:
            raise SystemExit(f"{rel}: meta is {len(desc)} chars or misses Buy / from price ({desc})")
        key=by_picks.get(slug)
        if not key or len(key)<4:
            raise SystemExit(f"{slug}: expected at least 4 priced products, got {0 if not key else len(key)}")
        twins=[other for other, rows in by_picks.items() if other!=slug and rows==key and other not in _THIN_GIFT_NOINDEX and not gift_noindex(other)]
        if twins:
            raise SystemExit(f"{slug}: same products as {', '.join(twins)}")
        loc=f"{BASE}{PREFIX}/gifts/{slug}/"
        if f"<loc>{loc}</loc>" not in sm or loc not in llms or loc not in feed:
            raise SystemExit(f"{loc} missing from sitemap, llms.txt, or feed.xml")
        if "Prices checked" not in text[:text.find('<article class="card">')]:
            raise SystemExit(f"{rel}: Prices checked is not above the cards")
        for href in ("/gifts/","/black-friday/"):
            if f"href='{PREFIX}{href}'" not in text and f'href="{PREFIX}{href}"' not in text:
                raise SystemExit(f"{rel}: missing the link to {href}")
        if '"@type":"FAQPage"' not in text and '"@type": "FAQPage"' not in text:
            raise SystemExit(f"{rel}: missing FAQPage")
        if '"@type":"ItemList"' not in text and '"@type": "ItemList"' not in text:
            raise SystemExit(f"{rel}: missing ItemList")
        if "AggregateOffer" not in text and '"@type": "Offer"' not in text and '"@type":"Offer"' not in text:
            raise SystemExit(f"{rel}: ItemList product is missing an Offer")
        if '"@type": "BreadcrumbList"' not in text and '"@type":"BreadcrumbList"' not in text:
            raise SystemExit(f"{rel}: missing BreadcrumbList")
        print(f"{rel}: {title} ({len(title)}) / meta {len(desc)} / {len(key)} products")
audit_nov11_pages()
def _sid_keeps_product(sid, product, place):
    """True when the sid still has the product slug, or a long prefix left by the 64-character cut.

    Placement stays whole. A brand-length page slug is not treated as the product.
    """
    if not product or not str(sid).endswith("-"+place):
        return False
    core=sid[:-(len(place)+1)]
    if re.search(r"(?:^|-)"+re.escape(product)+r"(?:-|$)", core):
        return True
    parts=product.split("-")
    prefix=""
    for n in range(len(parts)-1, 0, -1):
        candidate="-".join(parts[:n])
        if re.search(r"(?:^|-)"+re.escape(candidate)+r"(?:-|$)", core):
            prefix=candidate
            break
    return len(prefix)>=24
def audit_product_sids():
    """Hub CJ links carry the product slug. Deal-page SIDs stay pagetype-slug-placement. String check only."""
    placements=("cta","table","grid","also","link","src")
    saved=(CTX["type"], CTX["slug"])
    bare=re.compile(r"^(?:home|men|women|unisex|sub|dupes|brand|gifts|bfcm|best|hub|dupe|cmp|llms|404)-(?:cta|table|grid|also|link|src)$")
    checked=0
    bare_hits=[]
    try:
        use_sid("deal", "sample-product")
        for place in placements:
            if make_sid(place)!=make_sid(place, "other-product"):
                raise SystemExit("deal-page sid changed when a product slug was passed")
        plain="https://www.fragrancenet.com/cologne/calvin-klein/ck-free/edt"
        if affiliate_url(plain, "grid", "calvin-klein-free-cologne")!=RAKUTEN_DEEPLINK+"&murl="+urllib.parse.quote(plain, safe=""):
            raise SystemExit("FragranceNet link was rewritten")
        for dirpath, _, files in os.walk(OUT):
            for name in files:
                if not name.endswith(".html"): continue
                rel=os.path.relpath(os.path.join(dirpath, name), OUT).replace(os.sep, "/")
                text=open(os.path.join(dirpath, name), encoding="utf-8").read()
                deal_page=rel.startswith("fragrance/") and rel.endswith("/index.html")
                if deal_page:
                    use_sid("deal", rel.split("/")[1])
                for href in re.findall(r'href="(https://[^"]*click-101905413-[0-9]+\?[^"]*)"', text):
                    raw=html.unescape(href)
                    sid_m=re.search(r"[?&]sid=([^&]+)", raw)
                    if not sid_m:
                        raise SystemExit(f"{rel}: CJ link has no sid")
                    sid=urllib.parse.unquote(sid_m.group(1))
                    if not re.fullmatch(r"[a-z0-9-_]{1,64}", sid):
                        raise SystemExit(f"{rel}: sid {sid} breaks the 64-character charset")
                    if not any(sid.endswith("-"+p) for p in placements):
                        raise SystemExit(f"{rel}: sid {sid} lost its placement")
                    place=next(p for p in placements if sid.endswith("-"+p))
                    if deal_page:
                        if sid!=make_sid(place):
                            raise SystemExit(f"{rel}: deal sid {sid} != {make_sid(place)}")
                        continue
                    inner=(urllib.parse.parse_qs(urllib.parse.urlparse(raw).query).get("url") or [""])[0]
                    product=product_slug_for_url(inner)
                    fs="anrdoezrs.net/click-101905413-16941523" in raw
                    if bare.match(sid) and (fs or product):
                        bare_hits.append(f"{rel}: {sid}")
                    if fs and not product:
                        raise SystemExit(f"{rel}: FragranceShop link has no product for {inner[:90]}")
                    if product and not _sid_keeps_product(sid, product, place):
                        raise SystemExit(f"{rel}: sid {sid} is missing {product}")
                    if fs:
                        checked+=1
        if bare_hits:
            raise SystemExit("product-less hub sid:\n"+"\n".join(bare_hits[:12]))
    finally:
        CTX["type"], CTX["slug"]=saved
    print(f"hub sids: {checked} FragranceShop links carry a product slug")
def audit_converter_fold():
    """Proven sellers stay above the fold, at the prices already in deals.json."""
    def named(needle):
        hits=[d for d in deals if needle in f"{d.get('brand') or ''} {d.get('name') or ''}".lower() and d.get("retailer")=="FragranceShop"]
        return hits[0] if len(hits)==1 else None
    def fold_names(rel):
        text=open(f"{OUT}/{rel}", encoding="utf-8").read()
        fold=re.search(r"id='fs-deals'>(.*?)</div></div>", text, re.S)
        if not fold:
            gender={"unisex/index.html":"unisex","women/index.html":"women"}.get(rel)
            pool=[d for d in deals if fs_fold_ok(d) and price_is_current(d.get("checked")) and (gender is None or d.get("gender")==gender)]
            if len(pool)<3:
                return text, []
            raise SystemExit(f"{rel}: missing the FragranceShop fold")
        return text, [html.unescape(n) for n in re.findall(r"lead-name'><b>(.*?)</b>", fold.group(1))]
    def lead_name(text):
        lead=re.search(r"<div class='lead-offer'>.*?lead-name'><b>(.*?)</b>", text, re.S)
        return html.unescape(lead.group(1)) if lead else ""
    home_text, home_fold=fold_names("index.html")
    _uni_text, uni_fold=fold_names("unisex/index.html")
    checks=(
        ("free cologne", "index.html", home_fold, home_text, deals),
        ("le male le parfum", "index.html", home_fold, home_text, deals),
        ("1 million lucky", "index.html", home_fold, home_text, deals),
        ("afternoon delight", "index.html", home_fold, home_text, deals),
        ("afternoon delight", "unisex/index.html", uni_fold, _uni_text, [d for d in deals if d.get("gender")=="unisex"]),
    )
    def fold_plain(rel):
        text=open(f"{OUT}/{rel}", encoding="utf-8").read()
        start=text.find("id='fs-deals'")
        end=text.find('<article class="card">', start)
        if start<0 or end<start:
            raise SystemExit(f"{rel}: missing the FragranceShop fold")
        bodies=[]
        for body in re.findall(r"<div class='fold-deal'>(.*?)</div>", text[start:end], re.S):
            bodies.append(html.unescape(re.sub(r"<[^>]+>", " ", body)))
        return bodies
    def fold_has(rel, pred):
        return any(pred(plain) for plain in fold_plain(rel))
    sized_pins=(
        ("la vie est belle", {"name_is":"la vie est belle perfume","size":"3.4"}, lambda plain: "La Vie Est Belle" in plain and "3.4 oz" in plain),
        ("good girl", {"name_is":"good girl perfume","size":"2.7"}, lambda plain: "Good Girl Perfume" in plain and "Very" not in plain and "Blush" not in plain and "2.7 oz" in plain),
        ("le male le parfum", "le male le parfum", lambda plain: "Le Male Le Parfum" in plain),
    )
    for rel in ("index.html","women/index.html","black-friday/index.html"):
        for label, spec, pred in sized_pins:
            if rel=="women/index.html" and label=="le male le parfum":
                continue
            if rel=="index.html" and label=="le male le parfum":
                continue
            row=next((d for d in deals if _fold_match(d, spec) and fs_fold_ok(d)), None)
            if not row: continue
            if not fold_has(rel, pred):
                raise SystemExit(f"{rel}: fold is missing {label}")
    for needle, rel, fold, text, pool in checks:
        row=named(needle)
        if not row or not fs_fold_ok(row): continue
        label=fullname(row)
        if label not in fold:
            raise SystemExit(f"{rel}: fold missing {label}: {fold}")
        low=min(pool, key=lambda d:(d["price"], -(d.get("pct_off") or 0), d["id"]))
        if low.get("id")==row.get("id") and lead_name(text)!=label:
            raise SystemExit(f"{rel}: {label} is the lowest price and is not the lead")
    by_id={d["id"]: d for d in deals}
    for row in _CONVERTERS:
        live=by_id[row["id"]]
        if live.get("retailer")!="FragranceShop":
            raise SystemExit(f"{live['id']}: buy retailer is {live.get('retailer')}, FragranceShop has the priced offer")
        rel=f"fragrance/{frag_slug(live)}/index.html"
        text=open(f"{OUT}/{rel}", encoding="utf-8").read()
        if len(_CONVERTERS)<2:
            continue
        if "also popular:" not in text:
            raise SystemExit(f"{rel}: missing the also popular row")
        block=text.split("also popular:", 1)[1][:4000]
        for other in _CONVERTERS:
            if other["id"]==live["id"]: continue
            href=f"{PREFIX}/fragrance/{frag_slug(other)}/"
            if href not in block:
                raise SystemExit(f"{rel}: also popular does not link {href}")
            if f"${other['price']:.2f}" not in block:
                raise SystemExit(f"{rel}: also popular price is not the deals.json price for {other['id']}")
        if f"${live['price']:.2f}" not in text:
            raise SystemExit(f"{rel}: offer price drifted from deals.json")
    parfum_live=any(d.get("id")=="fs-jpg-le-male-le-parfum-4-2" and fs_fold_ok(d) for d in deals)
    if parfum_live:
        for i, name in enumerate(home_fold):
            if "Le Male Le Parfum" in name:
                nxt=home_fold[i+1] if i+1<len(home_fold) else ""
                if "1 Million Lucky" not in nxt:
                    raise SystemExit(f"homepage fold: 1 Million Lucky is not next to Le Male Le Parfum ({home_fold})")
                break
        else:
            raise SystemExit(f"homepage fold: Le Male Le Parfum is missing ({home_fold})")
    else:
        print("homepage fold: Le Male Le Parfum left the price check, so it is not pinned")
    print("converter fold: proven FragranceShop bottles are above the fold, with also-popular deal links")
audit_product_sids()
audit_converter_fold()
def audit_seller_pages():
    """Proven sellers and their closest siblings: Buy title, sticky price, and the higher-commission store when prices are close."""
    if len(SELLER_PAGES)<12:
        raise SystemExit(f"seller pages: expected the CK, Le Male, and Replica rows, found {len(SELLER_PAGES)}")
    seen_title={}
    lines={}
    for rel, d in SELLER_PAGES:
        line=seller_line(d)
        lines.setdefault(line, []).append(d)
        text=open(f"{OUT}/{rel}", encoding="utf-8").read()
        title=html.unescape(re.search(r"<title>(.*?)</title>", text, re.S).group(1))
        desc=html.unescape(re.search(r'<meta name="description" content="([^"]*)"', text).group(1))
        price=f"${d['price']:.2f}"
        if len(title)>60 or not title.startswith("Buy ") or price not in title:
            raise SystemExit(f"{rel}: title is {len(title)} chars or misses Buy / price ({title})")
        if not (70<=len(desc)<=160) or not desc.startswith("Buy ") or price not in desc or "Prices checked" not in desc:
            raise SystemExit(f"{rel}: meta is {len(desc)} chars or misses Buy, price, or the check date ({desc})")
        if title in seen_title:
            raise SystemExit(f"{rel}: title duplicates {seen_title[title]}")
        seen_title[title]=rel
        lead=re.search(r"<div class='lead-offer'>(.*?)</div>", text, re.S)
        lead_at=text.find("<div class='lead-offer'>")
        card_at=text.find('<article class="card">')
        if not lead or "Buy at " not in lead.group(1) or price not in lead.group(1) or ("Price checked " not in lead.group(1) and "Black Friday week price, checked " not in lead.group(1)):
            raise SystemExit(f"{rel}: lead Buy is missing the price or the check date")
        if _lead_photo(lead.group(1)):
            raise SystemExit(f"{rel}: lead block has an image")
        if lead_at<0 or card_at<0 or lead_at>card_at:
            raise SystemExit(f"{rel}: cards are above the lead Buy")
        main=text.split("<main>",1)[-1]
        if main.find("Prices checked")<0 or main.find("Prices checked")>main.find("<div class='lead-offer'>"):
            raise SystemExit(f"{rel}: Prices checked is not above the Buy button")
        canon=re.search(r'<link rel="canonical" href="([^"]+)"', text)
        if not canon or not canon.group(1).startswith("https://scentdealsdaily.com/fragrance/"):
            raise SystemExit(f"{rel}: canonical is not on the live host")
        offers=[]
        def add(retailer, price_n, url):
            if retailer in merchants.AFFILIATE_COMMISSION and isinstance(price_n,(int,float)) and not isinstance(price_n, bool) and url:
                offers.append({"retailer": retailer, "price": price_n, "url": url})
        add(d.get("retailer"), d.get("price"), d.get("url"))
        for comp in d.get("comps") or []:
            if isinstance(comp, dict): add(comp.get("retailer"), comp.get("price"), comp.get("url"))
        chosen=merchants.prefer(offers)
        if not chosen or chosen.get("retailer")!=d.get("retailer"):
            raise SystemExit(f"{rel}: buy button is not the close higher-commission store")
        table=re.search(r"<tbody>(.*?)</tbody>", text, re.S)
        if not table or e(d["retailer"]) not in table.group(1)[:400]:
            raise SystemExit(f"{rel}: price table does not lead with {d.get('retailer')}")
        sibs=[x for x in deals if x.get("id")!=d.get("id") and seller_line(x)==line]
        block=text.split("<div class='lead-offer'>", 1)[1][:4000]
        for sib in sibs:
            href=f"{PREFIX}/fragrance/{frag_slug(sib)}/"
            if href not in block or f"${sib['price']:.2f}" not in block:
                raise SystemExit(f"{rel}: missing the sibling link for {sib.get('id')}")
        print(f"{rel}: {title} ({len(title)}) / meta {len(desc)} / {d['retailer']} {price}")
    expected={}
    for d in deals:
        line=seller_line(d)
        if line:
            expected.setdefault(line, set()).add(d.get("id"))
    for line, ids in expected.items():
        got={d.get("id") for d in lines.get(line) or []}
        if got!=ids:
            raise SystemExit(f"seller pages: {line} built {sorted(got)} but today's deals are {sorted(ids)}")
    print(f"seller pages: {len(SELLER_PAGES)} Buy titles, lead price above the cards")
audit_seller_pages()
def audit_nov12_pages():
    """Holiday buying pages for the bottles that have sold, plus their lines. Not reprints of an older guide."""
    slugs=(
        "le-male-christmas-gifts",
        "replica-christmas-gifts",
        "calvin-klein-christmas-fragrance-deals",
        "black-friday-calvin-klein-under-30",
    )
    sm=open(f"{OUT}/sitemap.xml", encoding="utf-8").read()
    llms=open(f"{OUT}/llms.txt", encoding="utf-8").read()
    feed=open(f"{OUT}/feed.xml", encoding="utf-8").read()
    by_picks={slug: tuple(f"{d['id']}|{sz(d.get('size') or '')}|{d['price']:.2f}" for d in picks) for slug, _h1, picks in GIFT_PAGE_PICKS}
    hubs=("gifts/index.html","index.html","men/index.html","women/index.html","unisex/index.html")
    def _read_built(rel):
        path=f"{OUT}/{rel}"
        if not os.path.isfile(path):
            return ""
        return open(path, encoding="utf-8").read()
    hub_text={rel: _read_built(rel) for rel in hubs}
    brand_text={
        "le-male-christmas-gifts": _read_built("brands/jean-paul-gaultier/index.html"),
        "replica-christmas-gifts": _read_built("brands/maison-margiela/index.html"),
        "calvin-klein-christmas-fragrance-deals": _read_built("brands/calvin-klein/index.html"),
        "black-friday-calvin-klein-under-30": _read_built("brands/calvin-klein/index.html"),
    }
    bf_text={
        "le-male-christmas-gifts": _read_built("black-friday/jean-paul-gaultier/index.html"),
        "replica-christmas-gifts": _read_built("black-friday/maison-margiela/index.html"),
        "calvin-klein-christmas-fragrance-deals": _read_built("black-friday/calvin-klein/index.html"),
        "black-friday-calvin-klein-under-30": _read_built("black-friday/calvin-klein/index.html"),
    }
    for slug in slugs:
        rel=f"gifts/{slug}/index.html"
        if not os.path.isfile(f"{OUT}/{rel}"):
            print(f"{rel}: not built today, skip the page audit")
            continue
        text=open(f"{OUT}/{rel}", encoding="utf-8").read()
        if _thin_gift_fallback(slug, text):
            continue
        title=html.unescape(re.search(r"<title>(.*?)</title>", text, re.S).group(1))
        desc=html.unescape(re.search(r'<meta name="description" content="([^"]*)"', text).group(1))
        if len(title)>60 or not title.startswith("Buy ") or "From $" not in title:
            raise SystemExit(f"{rel}: title is {len(title)} chars or misses Buy / From price ({title})")
        if not (70<=len(desc)<=160) or not desc.startswith("Buy ") or "from $" not in desc:
            raise SystemExit(f"{rel}: meta is {len(desc)} chars or misses Buy / from price ({desc})")
        key=by_picks.get(slug)
        if not key or len(key)<3:
            raise SystemExit(f"{slug}: expected at least 3 priced bottles, got {0 if not key else len(key)}")
        twins=[other for other, rows in by_picks.items() if other!=slug and rows==key and other not in _THIN_GIFT_NOINDEX and not gift_noindex(other)]
        if twins:
            raise SystemExit(f"{slug}: same products as {', '.join(twins)}")
        loc=f"{BASE}{PREFIX}/gifts/{slug}/"
        if f"<loc>{loc}</loc>" not in sm or loc not in llms or loc not in feed:
            raise SystemExit(f"{loc} missing from sitemap, llms.txt, or feed.xml")
        canon=re.search(r'<link rel="canonical" href="([^"]+)"', text)
        if not canon or canon.group(1)!=loc:
            raise SystemExit(f"{rel}: canonical is not {loc}")
        lead=re.search(r"<div class='lead-offer'>(.*?)</div>", text, re.S)
        card_at=text.find('<article class="card">')
        if not lead or "Price checked " not in lead.group(1) or "Buy at " not in lead.group(1) or _lead_photo(lead.group(1)):
            raise SystemExit(f"{rel}: lead Buy is missing the price-checked date")
        if card_at<0 or text.find("lead-offer")>card_at:
            raise SystemExit(f"{rel}: cards are above the lead Buy")
        if "Prices checked" not in text[:card_at]:
            raise SystemExit(f"{rel}: Prices checked is not above the cards")
        if '"@type":"FAQPage"' not in text and '"@type": "FAQPage"' not in text:
            raise SystemExit(f"{rel}: missing FAQPage")
        if '"@type":"ItemList"' not in text and '"@type": "ItemList"' not in text:
            raise SystemExit(f"{rel}: missing ItemList")
        if "AggregateOffer" not in text:
            raise SystemExit(f"{rel}: ItemList product is missing an AggregateOffer")
        if '"@type": "BreadcrumbList"' not in text and '"@type":"BreadcrumbList"' not in text:
            raise SystemExit(f"{rel}: missing BreadcrumbList")
        href=f"{PREFIX}/gifts/{slug}/"
        inbound=[hub for hub, blob in hub_text.items() if f"href='{href}'" in blob or f'href="{href}"' in blob]
        if f"href='{href}'" not in brand_text[slug] and f'href="{href}"' not in brand_text[slug]:
            raise SystemExit(f"{rel}: brand page does not link it")
        if f"href='{href}'" not in bf_text[slug] and f'href="{href}"' not in bf_text[slug]:
            raise SystemExit(f"{rel}: Black Friday brand page does not link it")
        if "gifts/index.html" not in inbound:
            raise SystemExit(f"{rel}: /gifts/ does not link it ({inbound})")
        if not any(h in inbound for h in ("men/index.html","women/index.html","unisex/index.html")):
            raise SystemExit(f"{rel}: no gender page links it ({inbound})")
        print(f"{rel}: {title} ({len(title)}) / meta {len(desc)} / {len(key)} bottles / hubs {', '.join(inbound)}")
audit_nov12_pages()
def _card_names(html_blob):
    names=[]
    for body in re.findall(r'<article class="card">(.*?)</article>', html_blob, re.S):
        nm=re.search(r'class="nm">(.*?)</div>', body, re.S)
        if not nm: continue
        names.append(html.unescape(re.sub(r"<[^>]+>", " ", nm.group(1))))
    return names
def _first_proven(names, specs):
    """The leading cards that match specs, in spec order. Stops at the first card that is not a spec."""
    found=[]
    for i, spec in enumerate(specs):
        if i>=len(names): return found
        plain=names[i]
        if spec=="le male" and "Le Male Le Parfum" in plain: found.append(spec); continue
        if spec=="lveb" and "La Vie Est Belle" in plain and "3.4 oz" in plain: found.append(spec); continue
        if spec=="good girl" and "Good Girl Perfume" in plain and "Blush" not in plain and "Very" not in plain: found.append(spec); continue
        if spec=="afternoon" and "Afternoon Delight" in plain: found.append(spec); continue
        if spec=="bubble" and "Bubble Bath" in plain: found.append(spec); continue
        if spec=="jazz" and "Jazz Club" in plain: found.append(spec); continue
        return found
    return found
def _proven_grid_labels():
    """Proven-grid labels for bottles still at FragranceShop, in pin order."""
    pairs=(
        ("le male le parfum", "le male"),
        ({"brand":"lanc","name_is":"la vie est belle perfume","size":"3.4"}, "lveb"),
        ({"brand":"carolina","name_is":"good girl perfume","size":"2.7"}, "good girl"),
        ("afternoon delight", "afternoon"),
        ("bubble bath", "bubble"),
        ({"brand":"margiela","name_is":"replica jazz club","size":"3.4"}, "jazz"),
    )
    labels=[]
    for spec, label in pairs:
        if any(fs_fold_ok(d) and _fold_match(d, spec) for d in deals):
            labels.append(label)
    return labels
def audit_proven_grids():
    """The Black Friday cologne page that sold Le Male, and the mixed hubs, lead with the bottles that sold."""
    cologne=open(f"{OUT}/black-friday-cologne-deals/index.html", encoding="utf-8").read()
    perfume=open(f"{OUT}/black-friday-perfume-deals/index.html", encoding="utf-8").read()
    cyber=open(f"{OUT}/cyber-monday-fragrance-deals/index.html", encoding="utf-8").read()
    hub=open(f"{OUT}/black-friday/index.html", encoding="utf-8").read()
    cologne_names=_card_names(cologne)
    parfum_live=any(_fold_match(d, "le male le parfum") and d.get("gender")=="men" and fs_fold_ok(d) for d in deals)
    lucky_live=any(_fold_match(d, _LUCKY_PIN) and d.get("gender")=="men" and fs_fold_ok(d) for d in deals)
    if parfum_live and lucky_live:
        if len(cologne_names)<2 or "Le Male Le Parfum" not in cologne_names[0] or "1 Million Lucky" not in cologne_names[1]:
            raise SystemExit(f"black-friday-cologne-deals: expected Le Male Le Parfum then 1 Million Lucky ({cologne_names[:3]})")
    else:
        print(f"black-friday-cologne-deals: a lead bottle left the price check ({cologne_names[:3]})")
    perfume_names=_card_names(perfume)
    lveb_live=any(_fold_match(d, {"brand":"lanc","name_is":"la vie est belle perfume","size":"3.4"}) and fs_fold_ok(d) for d in deals)
    girl_live=any(_fold_match(d, {"brand":"carolina","name_is":"good girl perfume","size":"2.7"}) and fs_fold_ok(d) for d in deals)
    perfume_lead=_first_proven(perfume_names, ("lveb","good girl"))
    if lveb_live and girl_live:
        if perfume_lead!=["lveb","good girl"]:
            raise SystemExit(f"black-friday-perfume-deals: expected La Vie Est Belle 3.4 oz then Good Girl, got {perfume_names[:4]}")
    else:
        print(f"black-friday-perfume-deals: a lead bottle left the price check ({perfume_names[:4]})")
    want=tuple(_proven_grid_labels())
    cyber_names=_card_names(cyber)
    cm_pinned=_fold_pins(CM_ROWS, _CM_LEAD_PINS)
    for i, d in enumerate(cm_pinned):
        if i>=len(cyber_names):
            raise SystemExit(f"cyber-monday-fragrance-deals: missing card for {d.get('id')}")
        plain=cyber_names[i]
        if d.get("name")=="Good Girl Perfume":
            ok="Good Girl Perfume" in plain and "Very Good Girl" not in plain and "Blush" not in plain
        elif d.get("name")=="Legend Cologne":
            ok="Legend Cologne" in plain and "Legend Blue" not in plain
        else:
            ok=(d.get("name") or "") in plain
        if not ok:
            raise SystemExit(f"cyber-monday-fragrance-deals: card {i+1} is {plain}, expected {d.get('name')}")
    print(f"cyber monday lead cards: {', '.join(d.get('name') or '' for d in cm_pinned)}")
    band=hub.split("id='50-100'", 1)[-1]
    band=band.split("<h2", 1)[0]
    band_names=_card_names(band)
    band_lead=_first_proven(band_names, want)
    if band_lead!=list(want):
        raise SystemExit(f"/black-friday/ $50 to $100: proven bottles are not the first cards ({band_names[:8]})")
    print("proven grids: Le Male leads cologne; La Vie Est Belle and Good Girl lead perfume; five proven bottles lead Cyber Monday and the $50–$100 hub band")
audit_proven_grids()
def audit_nov13_pages():
    """Holiday pages for the bottles that sold this month. Not reprints of an older guide."""
    slugs=(
        "la-vie-est-belle-christmas-gifts",
        "good-girl-perfume-gift-deals",
        "best-selling-womens-perfume-gifts-under-100",
        "famous-fragrance-gifts-under-100",
    )
    sm=open(f"{OUT}/sitemap.xml", encoding="utf-8").read()
    llms=open(f"{OUT}/llms.txt", encoding="utf-8").read()
    feed=open(f"{OUT}/feed.xml", encoding="utf-8").read()
    by_picks={slug: tuple(f"{d['id']}|{sz(d.get('size') or '')}|{d['price']:.2f}" for d in picks) for slug, _h1, picks in GIFT_PAGE_PICKS}
    hubs=("gifts/index.html","index.html","men/index.html","women/index.html","unisex/index.html","black-friday/index.html")
    hub_text={rel: open(f"{OUT}/{rel}", encoding="utf-8").read() for rel in hubs}
    for slug in slugs:
        rel=f"gifts/{slug}/index.html"
        if not os.path.isfile(f"{OUT}/{rel}"):
            print(f"{rel}: not built today, skip the page audit")
            continue
        text=open(f"{OUT}/{rel}", encoding="utf-8").read()
        if _thin_gift_fallback(slug, text):
            continue
        title=html.unescape(re.search(r"<title>(.*?)</title>", text, re.S).group(1))
        desc=html.unescape(re.search(r'<meta name="description" content="([^"]*)"', text).group(1))
        if len(title)>60 or not title.startswith("Buy ") or "From $" not in title:
            raise SystemExit(f"{rel}: title is {len(title)} chars or misses Buy / From price ({title})")
        if not (70<=len(desc)<=160) or not desc.startswith("Buy ") or "from $" not in desc:
            raise SystemExit(f"{rel}: meta is {len(desc)} chars or misses Buy / from price ({desc})")
        key=by_picks.get(slug)
        need=4 if slug in ("best-selling-womens-perfume-gifts-under-100","famous-fragrance-gifts-under-100") else 3
        if not key or len(key)<need:
            raise SystemExit(f"{slug}: expected at least {need} priced bottles, got {0 if not key else len(key)}")
        twins=[other for other, rows in by_picks.items() if other!=slug and rows==key and other not in _THIN_GIFT_NOINDEX and not gift_noindex(other)]
        if twins:
            raise SystemExit(f"{slug}: same products as {', '.join(twins)}")
        loc=f"{BASE}{PREFIX}/gifts/{slug}/"
        if f"<loc>{loc}</loc>" not in sm or loc not in llms or loc not in feed:
            raise SystemExit(f"{loc} missing from sitemap, llms.txt, or feed.xml")
        canon=re.search(r'<link rel="canonical" href="([^"]+)"', text)
        if not canon or canon.group(1)!=loc:
            raise SystemExit(f"{rel}: canonical is not {loc}")
        if "scentdealsdaily.com" not in canon.group(1):
            raise SystemExit(f"{rel}: canonical is not on the live host")
        lead=re.search(r"<div class='lead-offer'>(.*?)</div>", text, re.S)
        card_at=text.find('<article class="card">')
        if not lead or "Price checked " not in lead.group(1) or "Buy at " not in lead.group(1) or _lead_photo(lead.group(1)):
            raise SystemExit(f"{rel}: lead Buy is missing the price-checked date")
        if card_at<0 or text.find("lead-offer")>card_at:
            raise SystemExit(f"{rel}: cards are above the lead Buy")
        if '"@type":"FAQPage"' not in text and '"@type": "FAQPage"' not in text:
            raise SystemExit(f"{rel}: missing FAQPage")
        if '"@type":"ItemList"' not in text and '"@type": "ItemList"' not in text:
            raise SystemExit(f"{rel}: missing ItemList")
        if "AggregateOffer" not in text:
            raise SystemExit(f"{rel}: ItemList product is missing an AggregateOffer")
        if '"@type": "BreadcrumbList"' not in text and '"@type":"BreadcrumbList"' not in text:
            raise SystemExit(f"{rel}: missing BreadcrumbList")
        href=f"{PREFIX}/gifts/{slug}/"
        inbound=[hub for hub, blob in hub_text.items() if f"href='{href}'" in blob or f'href="{href}"' in blob]
        if slug=="famous-fragrance-gifts-under-100" and len(inbound)<3:
            raise SystemExit(f"{rel}: only {len(inbound)} hub links ({inbound})")
        if slug!="famous-fragrance-gifts-under-100" and "women/index.html" not in inbound:
            raise SystemExit(f"{rel}: /women/ does not link it ({inbound})")
        if "gifts/index.html" not in inbound:
            raise SystemExit(f"{rel}: /gifts/ does not link it ({inbound})")
        print(f"{rel}: {title} ({len(title)}) / meta {len(desc)} / {len(key)} bottles / hubs {', '.join(inbound)}")
    replica=_read_built("gifts/replica-christmas-gifts/index.html")
    if replica is not None and "fs-mm-bubble-bath-edt-3-4" in BYID:
        if "/fragrance/maison-margiela-replica-bubble-bath/" not in replica:
            raise SystemExit("replica christmas gifts: missing the Bubble Bath deal link")
        if "Bubble Bath" not in replica.split("have bought", 1)[-1][:400] and "Bubble Bath" not in replica:
            raise SystemExit("replica christmas gifts: Bubble Bath is not named")
    elif replica is not None:
        print("replica christmas gifts: Bubble Bath left the price check, so the deal link is not required")
    for rel, d in SELLER_PAGES:
        if seller_line(d) not in ("lancome","carolina","replica","paco"): continue
        text=open(f"{OUT}/{rel}", encoding="utf-8").read()
        img_at=_photo_at(text)
        lead_at=text.find("lead-offer")
        if img_at<0 or lead_at<0 or img_at<lead_at:
            raise SystemExit(f"{rel}: the photo is above the Buy button")
    print("seller photo: Lancôme, Carolina Herrera, and Replica Buy buttons sit above the photo")
audit_nov13_pages()
def audit_keyword_pages():
    """Proven deal pages keep the Buy button above the photo, and the new guides are in the sitemap."""
    sm=open(f"{OUT}/sitemap.xml", encoding="utf-8").read()
    new_rels=(
        "best/mens-fragrances-under-100/index.html",
        "best/womens-perfumes-under-100/index.html",
        "best/le-male-le-parfum-alternatives/index.html",
        "best/la-vie-est-belle-alternatives/index.html",
        "best/good-girl-alternatives/index.html",
        "best/maison-margiela-replica-scents/index.html",
        "best/long-lasting-cologne-deals/index.html",
        "vs/le-male-le-parfum-vs-elixir/index.html",
    )
    for rel in new_rels:
        text=_read_built(rel)
        if text is None:
            continue
        if re.search(r'name="robots" content="noindex', text):
            print(f"{rel}: noindex, skip the wording audit")
            continue
        title=html.unescape(re.search(r"<title>(.*?)</title>", text, re.S).group(1))
        desc=html.unescape(re.search(r'<meta name="description" content="([^"]*)"', text).group(1))
        if len(title)>60:
            raise SystemExit(f"{rel}: title is {len(title)} chars ({title})")
        if not (70<=len(desc)<=160):
            raise SystemExit(f"{rel}: meta is {len(desc)} chars ({desc})")
        loc=f"{BASE}{PREFIX}/{rel[:-len('index.html')]}"
        if f"<loc>{loc}</loc>" not in sm:
            raise SystemExit(f"{loc} is not in the sitemap")
        if "Bright Crystal" in text and "absolu" not in text.lower():
            raise SystemExit(f"{rel}: names Bright Crystal")
        if '"@type": "FAQPage"' not in text and '"@type":"FAQPage"' not in text:
            raise SystemExit(f"{rel}: missing FAQPage")
        if "anrdoezrs.net" in text or "tkqlhce.com" in text or "linksynergy.com" in text or "jdoqocy.com" in text:
            pass
        print(f"{rel}: {title} ({len(title)}) / meta {len(desc)}")
    for rel, d in SELLER_PAGES:
        if d.get("id") not in PROVEN_IDS: continue
        text=open(f"{OUT}/{rel}", encoding="utf-8").read()
        lead_at=text.find("lead-offer")
        img_at=_photo_at(text)
        if lead_at<0 or img_at<lead_at:
            raise SystemExit(f"{rel}: the photo is above the Buy button")
        if ">Size and concentration</h2>" not in text or ">How it smells</h2>" not in text:
            raise SystemExit(f"{rel}: missing the size or smell section")
        plain_title=html.unescape(re.search(r"<title>(.*?)</title>", text, re.S).group(1))
        if "Deal" not in plain_title and "Sale" not in plain_title:
            raise SystemExit(f"{rel}: title does not say Deal or Sale")
        print(f"{rel}: keyword section above the FAQ, Buy button above the photo")
audit_keyword_pages()
def audit_occasion_pages():
    """RM-12 occasion roundups. A page that lost its bottles is skipped. A page that built must stay valid."""
    sm=open(f"{OUT}/sitemap.xml", encoding="utf-8").read()
    llms=open(f"{OUT}/llms.txt", encoding="utf-8").read()
    home=open(f"{OUT}/index.html", encoding="utf-8").read()
    men=_read_built("men/index.html") or ""
    built=0
    for slug, _label in OCCASION_PAGES:
        rel=f"best/{slug}/index.html"
        text=_read_built(rel)
        if text is None:
            print(f"{rel}: not built today, skipped")
            continue
        title=html.unescape(re.search(r"<title>(.*?)</title>", text, re.S).group(1))
        desc=html.unescape(re.search(r'<meta name="description" content="([^"]*)"', text).group(1))
        if len(title)>60:
            raise SystemExit(f"{rel}: title is {len(title)} chars ({title})")
        if not (70<=len(desc)<=160):
            raise SystemExit(f"{rel}: meta is {len(desc)} chars ({desc})")
        loc=f"{BASE}{PREFIX}/best/{slug}/"
        if f"<loc>{loc}</loc>" not in sm or loc not in llms:
            raise SystemExit(f"{loc} missing from sitemap or llms.txt")
        canon=re.search(r'<link rel="canonical" href="([^"]+)"', text)
        if not canon or canon.group(1)!=loc:
            raise SystemExit(f"{rel}: canonical is not {loc}")
        if "google-site-verification" not in text or text.count("google-site-verification")<2:
            raise SystemExit(f"{rel}: missing a Google site-verification tag")
        lead=re.search(r"<div class='lead-offer'>(.*?)</div>", text, re.S)
        if not lead or "Buy at " not in lead.group(1) or "$" not in lead.group(1):
            raise SystemExit(f"{rel}: missing the lead price and Buy button")
        if text.find("lead-offer")>text.find("<table>"):
            raise SystemExit(f"{rel}: the Buy button is below the price table")
        for kind in ("ItemList", "FAQPage", "Offer"):
            if kind not in text:
                raise SystemExit(f"{rel}: missing {kind}")
        if "How we pick:" not in text:
            raise SystemExit(f"{rel}: missing the selection rule")
        href=f"{PREFIX}/best/{slug}/"
        if href not in home:
            raise SystemExit(f"homepage does not link {href}")
        if href not in men:
            raise SystemExit(f"/men/ does not link {href}")
        built+=1
        print(f"{rel}: {title} ({len(title)}) / meta {len(desc)}")
    if built and built<3:
        print(f"occasion pages: only {built} built")
    else:
        print(f"occasion pages: {built} built")
audit_occasion_pages()
def audit_bf_ctr_pages():
    """Search pages that already get impressions: Black Friday titles, one lead Buy, price order."""
    when=f"{upd:%b %-d, %Y}"
    def title_desc(text):
        title=html.unescape(re.search(r"<title>(.*?)</title>", text, re.S).group(1))
        desc=html.unescape(re.search(r'<meta name="description" content="([^"]*)"', text).group(1))
        return title, desc
    def lead_block(text):
        lead=re.search(r"<div class='lead-offer'>(.*?)</div>", text, re.S)
        if not lead or "Buy at " not in lead.group(1) or "$" not in lead.group(1):
            raise SystemExit("lead Buy is missing the merchant price")
        return lead.group(1)
    def prices_of(text):
        nums=[]
        for body in re.findall(r"<article class=\"card\">(.*?)</article>", text, re.S):
            found=re.search(r"class=\"price\">\$([0-9]+\.[0-9]{2})<", body)
            if not found:
                raise SystemExit("a card is missing its price")
            nums.append(float(found.group(1)))
        return nums
    men=open(f"{OUT}/men/index.html", encoding="utf-8").read()
    men_title, men_desc=title_desc(men)
    if post_christmas_on():
        _men_hook="Cologne Deals"
    elif holiday_gift_on():
        _men_hook="Christmas 2026"
    elif cm_title_on():
        _men_hook="Cyber Monday 2026"
    elif bf_week_on():
        _men_hook="Black Friday 2026"
    else:
        _men_hook="Buy "
    if post_christmas_on():
        if _men_hook not in men_title or "From $" not in men_title or "% Off" not in men_title:
            raise SystemExit(f"men title missed the {_men_hook} hook ({men_title})")
    elif _men_hook not in men_title or "From $" not in men_title or "% Off" not in men_title or not men_title.startswith("Buy "):
        raise SystemExit(f"men title missed the {_men_hook} hook ({men_title})")
    if post_christmas_on():
        if "men's cologne deals" not in men_desc.lower() or "after christmas" not in men_desc.lower() or "gift card" not in men_desc.lower() or "Prices checked" not in men_desc or when not in men_desc:
            raise SystemExit(f"men meta missed the post-Christmas query, after Christmas, gift card, or the check date ({men_desc})")
    elif holiday_gift_on():
        if "Christmas" not in men_desc or "December" not in men_desc or "Prices checked" not in men_desc or when not in men_desc:
            raise SystemExit(f"men meta missed Christmas, December, or the check date ({men_desc})")
    elif "Black Friday 2026" not in men_desc or "Prices checked" not in men_desc or when not in men_desc:
        raise SystemExit(f"men meta missed Black Friday or the check date ({men_desc})")
    main=men.split("<main>",1)[-1]
    card_at=main.find('<article class="card">')
    if "black-friday-fragrance-deals/" not in main[:card_at] or "best-sellers/" not in main[:card_at]:
        raise SystemExit("men: Black Friday fragrance deals or best sellers is not above the cards")
    if main.find("lead-offer")>card_at or "Prices checked" not in main[:main.find("lead-offer")]:
        raise SystemExit("men: the checked date or the lead Buy is out of order")
    lead_block(men)
    men_prices=prices_of(men)
    if men_prices!=sorted(men_prices):
        raise SystemExit(f"men: cards are not lowest price first ({men_prices[:6]})")
    men_fold=re.search(r"id='fs-deals'>(.*?)</div></div>", men, re.S)
    if not men_fold:
        raise SystemExit("men: missing the FragranceShop fold next to the price list")
    men_names=[html.unescape(n) for n in re.findall(r"lead-name'><b>(.*?)</b>", men_fold.group(1))]
    elixir_live=any(d.get("id")=="fs-jpg-le-male-elixir-parfum-4-2" and fs_fold_ok(d) for d in deals)
    parfum_live=any(d.get("id")=="fs-jpg-le-male-le-parfum-4-2" and fs_fold_ok(d) for d in deals)
    lucky_live=any(fs_fold_ok(d) and _fold_match(d, _LUCKY_PIN) for d in deals)
    if elixir_live and parfum_live and lucky_live:
        if len(men_names)<3 or "Le Male Elixir" not in men_names[0] or "Le Male Le Parfum" not in men_names[1] or "1 Million Lucky" not in men_names[2]:
            raise SystemExit(f"men: fold should show Le Male Elixir next to Le Male Le Parfum, then 1 Million Lucky ({men_names})")
    elif parfum_live and lucky_live:
        if len(men_names)<2 or "Le Male Le Parfum" not in men_names[0] or "1 Million Lucky" not in men_names[1]:
            raise SystemExit(f"men: fold should lead with Le Male Le Parfum then 1 Million Lucky ({men_names})")
    else:
        print(f"men fold: a pinned bottle left the price check ({men_names[:4]})")
    pages=(
        ("gifts/stocking-stuffer-minis/index.html", True),
        ("gifts/perfume-gifts-for-mother-in-law/index.html", True),
        ("fragrance/giorgio-armani-stronger-with-you-intensely-cologne/index.html", True),
        ("gifts/veterans-day-cologne-gifts/index.html", False),
    )
    for rel, need_bf_title in pages:
        if not os.path.isfile(f"{OUT}/{rel}"):
            print(f"{rel}: not built today, skip the page audit")
            continue
        if rel=="fragrance/giorgio-armani-stronger-with-you-intensely-cologne/index.html":
            live=BYID.get("stronger-with-you-intensely-cologne-for-men")
            if not live or not price_is_current(live.get("checked")):
                print(f"{rel}: not in today's price check, skip the priced-title audit")
                continue
        text=open(f"{OUT}/{rel}", encoding="utf-8").read()
        title, desc=title_desc(text)
        if len(title)>60 or not (70<=len(desc)<=160):
            raise SystemExit(f"{rel}: title {len(title)} or meta {len(desc)} ({title})")
        if need_bf_title and "Black Friday 2026" not in title:
            raise SystemExit(f"{rel}: title missed Black Friday 2026 ({title})")
        if need_bf_title and ("Black Friday 2026" not in desc or "Prices checked" not in desc):
            raise SystemExit(f"{rel}: meta missed Black Friday or the check date ({desc})")
        body=text.split("<main>",1)[-1]
        cards=body.find('<article class="card">')
        if "black-friday-fragrance-deals/" not in body[:cards] or "best-sellers/" not in body[:cards]:
            raise SystemExit(f"{rel}: missing a top link to Black Friday fragrance deals or best sellers")
        if "Prices checked" not in body[:body.find("lead-offer")]:
            raise SystemExit(f"{rel}: Prices checked is not above the Buy button")
        lead_block(text)
        if rel.startswith("gifts/"):
            ordered=prices_of(text)
            if ordered!=sorted(ordered):
                raise SystemExit(f"{rel}: cards are not lowest price first")
        if rel.endswith("veterans-day-cologne-gifts/index.html"):
            if "black-friday-cologne-deals/" not in body[:cards]:
                raise SystemExit("veterans page: missing the Black Friday cologne link above the cards")
            if "/gifts/christmas-cologne-gifts-for-him/" not in body[:cards]:
                raise SystemExit("veterans page: missing the Christmas cologne link above the cards")
            if "Veterans Day has passed" not in body[:cards]:
                raise SystemExit("veterans page: the post-holiday banner is not above the cards")
            if "canonical" in text and "veterans-day-cologne-gifts/" not in text:
                raise SystemExit("veterans page: slug changed")
        print(f"{rel}: {title} ({len(title)}) / meta {len(desc)}")
    print(f"men/index.html: {men_title} ({len(men_title)}) / meta {len(men_desc)}")
audit_bf_ctr_pages()
def audit_shopper_row():
    """The pages Google already shows lead with a price, a Buy button, and the three bottles that sold."""
    rows=shopper_picks()
    if len(rows)<3:
        print(f"proven picks: only {len(rows)} of Le Male, Jazz Club, and 1 Million Lucky are in today's deals")
    if not rows:
        print("proven picks: none of those three bottles are in today's deals, skip the row audit")
        return
    rels=[
        "index.html",
        "black-friday-fragrance-deals/index.html",
        "best-sellers/index.html",
        "men/index.html",
        "gifts/veterans-day-cologne-gifts/index.html",
        "gifts/stocking-stuffer-minis/index.html",
        "gifts/perfume-gifts-for-mother-in-law/index.html",
        "fragrance/giorgio-armani-stronger-with-you-intensely-cologne/index.html",
    ]
    rels += [f"fragrance/{frag_slug(d)}/index.html" for d in rows]
    for rel in rels:
        fp=f"{OUT}/{rel}"
        if not os.path.isfile(fp):
            print(f"{rel}: not built today, skip the proven-picks audit")
            continue
        if rel=="fragrance/giorgio-armani-stronger-with-you-intensely-cologne/index.html":
            live=BYID.get("stronger-with-you-intensely-cologne-for-men")
            if not live or not price_is_current(live.get("checked")):
                print(f"{rel}: not in today's price check, skip the proven-picks audit")
                continue
        text=open(fp, encoding="utf-8").read()
        row=re.search(r"<p class='proven-picks'>(.*?)</p>", text, re.S)
        if not row:
            raise SystemExit(f"{rel}: missing the Proven picks row")
        plain=html.unescape(row.group(1))
        if "Proven picks" not in plain or "/black-friday-fragrance-deals/" not in row.group(1):
            raise SystemExit(f"{rel}: Proven picks row is missing the label or the Black Friday link")
        for d in rows:
            if f"${d['price']:.2f}" not in plain:
                raise SystemExit(f"{rel}: Proven picks row is missing ${d['price']:.2f}")
        lead_at=text.find("class='lead-offer'")
        row_at=text.find("class='proven-picks'")
        if lead_at<0 or row_at<lead_at:
            raise SystemExit(f"{rel}: the Buy button is not above the Proven picks row")
        if "Buy at " not in text[lead_at:row_at]:
            raise SystemExit(f"{rel}: the first screen has no Buy button")
    vet_fp=f"{OUT}/gifts/veterans-day-cologne-gifts/index.html"
    if not os.path.isfile(vet_fp):
        print("veterans page was not built today, skip the holiday title audit")
        print(f"proven picks: {len(rels)} pages")
        return
    vet=open(vet_fp, encoding="utf-8").read()
    vtitle=html.unescape(re.search(r"<title>(.*?)</title>", vet, re.S).group(1))
    vh1=html.unescape(re.search(r"<h1>(.*?)</h1>", vet, re.S).group(1))
    vdesc=html.unescape(re.search(r'<meta name="description" content="([^"]*)"', vet).group(1))
    if not vtitle.startswith("Buy ") or "Black Friday 2026" not in vtitle or "From $" not in vtitle or len(vtitle)>60:
        raise SystemExit(f"veterans title is not a holiday Buy title ({vtitle})")
    if vh1!="Holiday cologne gifts, 3 oz and up":
        raise SystemExit(f"veterans H1 is still the old holiday ({vh1})")
    if "Black Friday 2026" not in vdesc or "Prices checked" not in vdesc or not vdesc.startswith("Buy "):
        raise SystemExit(f"veterans meta is not a holiday Buy snippet ({vdesc})")
    if "Veterans Day has passed" not in vet:
        raise SystemExit("veterans page dropped the note that the holiday has passed")
    print(f"proven picks: {len(rels)} pages, veterans title {vtitle}")
audit_shopper_row()
def audit_layout_fixes():
    """Visual fixes stay in the generator: fold label, short homepage chips, local photos, about and privacy."""
    css=open(f"{OUT}/style.css", encoding="utf-8").read()
    if ".fold-deals>.meta{grid-column:1/-1}" not in css:
        raise SystemExit("fold label does not span the row")
    if "nav-scroll::after" not in css:
        raise SystemExit("mobile nav is missing the fade cue")
    home=open(f"{OUT}/index.html", encoding="utf-8").read()
    chips=re.search(r"id='home-chips'>(.*?)</p>", home, re.S)
    if not chips:
        raise SystemExit("homepage chip row is missing")
    chip_n=len(re.findall(r"<a\b", chips.group(1)))
    if not 6<=chip_n<=12:
        raise SystemExit(f"homepage chip row has {chip_n} links")
    if ">Holiday gift guides</h2>" in home:
        raise SystemExit("homepage still has the duplicate Holiday gift guides block")
    if home.count('<article class="card">')>12 and "more-grid" not in home:
        raise SystemExit("homepage long grid has no show-more hook")
    bf=open(f"{OUT}/black-friday-fragrance-deals/index.html", encoding="utf-8").read()
    if "more-grid" not in bf:
        raise SystemExit("black friday fragrance page has no show-more hook")
    women=open(f"{OUT}/women/index.html", encoding="utf-8").read()
    lead=re.search(r"<div class='lead-offer'>.*?lead-name'><b>(.*?)</b>", women, re.S)
    fold=re.search(r"id='fs-deals'>(.*?)</div></div>", women, re.S)
    if not lead or not fold:
        raise SystemExit("women page is missing the lead or the fold")
    women_lead=html.unescape(lead.group(1))
    women_proven=proven_bottle([d for d in deals if d.get("gender")=="women"])
    if not (women_proven and women_lead==fullname(women_proven)) and women_lead in html.unescape(fold.group(1)):
        raise SystemExit("women fold repeats the hero bottle")
    best=open(f"{OUT}/best-sellers/index.html", encoding="utf-8").read()
    if "Price not listed" in best:
        raise SystemExit("best sellers still has an unpriced card")
    head=best.split("<h2>",1)[0]
    jazz_live=any(fs_fold_ok(d) and "jazz club" in f"{d.get('brand') or ''} {d.get('name') or ''}".lower() for d in deals)
    if jazz_live and "Replica Jazz Club" not in head:
        raise SystemExit("best sellers does not lead with Jazz Club")
    if not jazz_live:
        print("best sellers: Jazz Club left the price check, so it is not the lead")
    brands=open(f"{OUT}/brands/index.html", encoding="utf-8").read()
    intro=brands.split("How to use this list",1)[-1].split("</section>",1)[0]
    if "Bright Crystal" in intro:
        raise SystemExit("brands intro still names Bright Crystal")
    sm=open(f"{OUT}/sitemap.xml", encoding="utf-8").read()
    for path in ("/about/","/privacy/","/sponsor/","/disclosure/"):
        if not os.path.isfile(f"{OUT}/{path.strip('/')}/index.html"):
            raise SystemExit(f"missing {path}")
        listed=f"<loc>{BASE}{PREFIX}{path}</loc>" in sm
        if path=="/about/":
            if not listed:
                raise SystemExit(f"{path} is not in the sitemap")
        elif listed:
            raise SystemExit(f"{path} utility page is still in the sitemap")
        text=open(f"{OUT}/{path.strip('/')}/index.html", encoding="utf-8").read()
        if f"href='{PREFIX}{path}'" not in text and f'href="{PREFIX}{path}"' not in text:
            raise SystemExit(f"footer does not link {path}")
    dupes=open(f"{OUT}/dupes/index.html", encoding="utf-8").read()
    if "Not tracked yet" in dupes or "price check coming" in dupes:
        raise SystemExit("dupes index still lists an untracked row")
    sample=next((rel for rel,_d in DUPE_PAGES), None)
    if sample:
        dupe=open(f"{OUT}/{sample}", encoding="utf-8").read()
        if ">varies<" in dupe or ">[1]<" in dupe or ">[1]</a>" in dupe:
            raise SystemExit(f"{sample}: dupe price or sources still look unfinished")
    vs=next((f"vs/{v['slug']}/index.html" for v in VS), None)
    if not vs or not os.path.isfile(f"{OUT}/{vs}"):
        print("layout: no indexed comparison page today")
    else:
        text=open(f"{OUT}/{vs}", encoding="utf-8").read()
        table=re.search(r"Side by side</h2><table>(.*?)</table>", text, re.S)
        if not table or re.search(r">Buy at [^<]+<", table.group(1)):
            raise SystemExit(f"{vs}: comparison button does not name the product")
    hot=re.compile(r"""src=['"]https?://[^'"]*(?:fragranceshop\.com|fragrancenet\.com|cdn\.shopify\.com)""", re.I)
    for rel in ("index.html","women/index.html","best-sellers/index.html","men/index.html"):
        text=open(f"{OUT}/{rel}", encoding="utf-8").read()
        if hot.search(text):
            raise SystemExit(f"{rel}: a product photo is still hotlinked")
    missing=[]
    for src in re.findall(r'''src=["'](/media/products/[^"']+\.jpg)["']''', home):
        if not os.path.isfile(f"{OUT}{src}"):
            missing.append(src)
    if missing:
        raise SystemExit("homepage photo was not saved locally: "+", ".join(missing[:8]))
    print(f"layout: {chip_n} home chips, fold label spans, photos local, about and privacy in the sitemap")
def audit_promos_and_picks():
    """FragranceShop picks stay priced from deals.json. Perfumania offers appear only inside their Eastern Time window."""
    early=datetime.datetime(2026, 11, 20, 12, 0, tzinfo=ET)
    gap=datetime.datetime(2026, 11, 23, 12, 0, tzinfo=ET)
    last_minute=datetime.datetime(2026, 11, 27, 23, 59, 59, tzinfo=ET)
    after=datetime.datetime(2026, 11, 28, 0, 0, tzinfo=ET)
    early_text="Perfumania code EarlySavings: $10 off $99+ (online only, ends Nov 22)"
    bf_texts=[
        "Perfumania code BFBonus10: $10 off $100+ (online and in-store, ends Nov 27)",
        "Perfumania code BFBonus25: $25 off $200+ (online and in-store, ends Nov 27)",
        "Perfumania code BFBonus40: $40 off $300+ (online and in-store, ends Nov 27)",
    ]
    if [r["text"] for r in promo_groups(early)[0]]!=[early_text]:
        raise SystemExit("Nov 20–22 promo did not turn on")
    if promo_groups(gap)[0]:
        raise SystemExit("a promo is still active on Nov 23")
    if [r["text"] for r in promo_groups(last_minute)[0]]!=bf_texts:
        raise SystemExit("the Black Friday codes are missing at 11:59 PM ET on Nov 27")
    if any(str(r.get("code") or "").startswith("BFBonus") for r in promo_groups(after)[0]):
        raise SystemExit("the Black Friday codes did not hide after Nov 27")
    now=_promo_now()
    active, later=promo_groups(now)
    home=open(f"{OUT}/index.html", encoding="utf-8").read()
    bf=open(f"{OUT}/black-friday-fragrance-deals/index.html", encoding="utf-8").read()
    cm=open(f"{OUT}/cyber-monday-fragrance-deals/index.html", encoding="utf-8").read()
    for row in active:
        for label, text in (("home", home), ("black friday", bf), ("cyber monday", cm)):
            if row["text"] not in text:
                raise SystemExit(f"active promo is missing on {label}")
    for row in later:
        if row["text"] in home or row["text"] in cm:
            raise SystemExit("a future Perfumania offer is showing before its date")
        if row["text"] not in bf:
            raise SystemExit("upcoming list is missing an offer")
    for row in _promo_rows():
        if row in active or row in later: continue
        if row["text"] in home or row["text"] in bf or row["text"] in cm:
            raise SystemExit("an ended Perfumania offer is still on a page")
    if (active or later) and "Upcoming Perfumania offers" not in bf:
        raise SystemExit("black friday page is missing the upcoming offer list")
    if "Upcoming Perfumania offers" in home or "Upcoming Perfumania offers" in cm:
        raise SystemExit("the upcoming list is not limited to the black friday fragrance page")
    picks=fs_bf_picks()
    if not 8<=len(picks)<=12:
        raise SystemExit(f"FragranceShop picks are {len(picks)}, need 8 to 12")
    if any(d.get("id")=="fs-jpg-le-male-le-parfum-4-2" and fs_fold_ok(d) for d in deals) and "Le Male Le Parfum" not in fullname(picks[0]):
        raise SystemExit("proven sellers are not leading the picks")
    if any(fs_fold_ok(d) and _fold_match(d, {"brand":"margiela","name_is":"replica jazz club","size":"3.4"}) for d in deals) and "Jazz Club" not in " ".join(fullname(d) for d in picks[:6]):
        raise SystemExit("proven sellers are not leading the picks")
    for rel in ("index.html", "black-friday-fragrance-deals/index.html"):
        text=open(f"{OUT}/{rel}", encoding="utf-8").read()
        if text.count("class='fs-pick'")!=len(picks):
            raise SystemExit(f"{rel}: pick count is not {len(picks)}")
        section=text.split("id='fs-bf-picks'",1)[1].split("</section>",1)[0]
        for d in picks:
            if f"${d['price']:.2f}" not in section or f"${d['was']:.2f}" not in section:
                raise SystemExit(f"{rel}: pick price drifted for {d.get('id')}")
    if now<=datetime.datetime(2026, 12, 1, 23, 59, 59, tzinfo=ET) and "class='bf-banner'" not in home:
        raise SystemExit("the FragranceShop banner is missing before December 1")
    banner=home.split("<main>",1)[0]
    if cm_title_on():
        if ">Cyber Monday fragrance deals</a></p>" not in banner:
            raise SystemExit("Cyber Monday banner copy is missing during the title window")
    elif now<=datetime.datetime(2026, 12, 1, 23, 59, 59, tzinfo=ET) and "FragranceShop Black Friday picks" not in banner:
        raise SystemExit("Black Friday banner copy is missing before the Cyber Monday window")
    pins=json.load(open(os.path.join(ROOT, "data", "pin_posts.json"), encoding="utf-8"))
    products=[p for p in pins.get("posts") or [] if p.get("kind")=="product"][:4]
    want={
        "/fragrance/jean-paul-gaultier-le-male-le-parfum-cologne/",
        "/fragrance/maison-margiela-replica-jazz-club/",
        "/fragrance/lanc-me-la-vie-est-belle-perfume-3-4-oz/",
        "/fragrance/carolina-herrera-good-girl-perfume/",
    }
    if {p.get("page") for p in products}!=want:
        raise SystemExit("pin posts are missing a FragranceShop pick")
    for post in products:
        if not str(post.get("image") or "").startswith("/media/products/") or not os.path.isfile(f"{OUT}{post.get('image')}"):
            raise SystemExit(f"pin photo is not on the site ({post.get('image')})")
    print(f"promos: {len(active)} active, {len(later)} upcoming; {len(picks)} FragranceShop picks")
audit_promos_and_picks()
audit_layout_fixes()
def audit_nov20_pages():
    """Wife, husband, and boyfriend under $100, plus this week's proven bottles. Each list is its own set."""
    slugs=(
        "perfume-gifts-for-wife-under-100",
        "cologne-gifts-for-husband-under-100",
        "cologne-gifts-for-boyfriend-under-100",
        "best-selling-fragrance-deals-this-week",
    )
    sm=open(f"{OUT}/sitemap.xml", encoding="utf-8").read()
    llms=open(f"{OUT}/llms.txt", encoding="utf-8").read()
    feed=open(f"{OUT}/feed.xml", encoding="utf-8").read()
    by_picks={slug: tuple(f"{d['id']}|{sz(d.get('size') or '')}|{d['price']:.2f}" for d in picks) for slug, _h1, picks in GIFT_PAGE_PICKS}
    html_files=[]
    for dirpath, _, files in os.walk(OUT):
        for fn in files:
            if fn.endswith(".html"):
                html_files.append(os.path.join(dirpath, fn))
    blobs=[open(fp, encoding="utf-8").read() for fp in html_files]
    built=0
    for slug in slugs:
        rel=f"gifts/{slug}/index.html"
        # A guide under its bottle minimum is not generated. That is not an audit failure.
        text=_read_built(rel)
        if text is None:
            continue
        if _thin_gift_fallback(slug, text):
            continue
        built+=1
        title=html.unescape(re.search(r"<title>(.*?)</title>", text, re.S).group(1))
        desc=html.unescape(re.search(r'<meta name="description" content="([^"]*)"', text).group(1))
        if len(title)>60 or not title.startswith("Buy ") or "From $" not in title:
            raise SystemExit(f"{rel}: title is {len(title)} chars or misses Buy / From price ({title})")
        if not (70<=len(desc)<=160) or not desc.startswith("Buy ") or "from $" not in desc:
            raise SystemExit(f"{rel}: meta is {len(desc)} chars or misses Buy / from price ({desc})")
        key=by_picks.get(slug)
        if not key or len(key)<4:
            raise SystemExit(f"{slug}: expected at least 4 priced bottles")
        twins=[other for other, rows in by_picks.items() if other!=slug and rows==key and other not in _THIN_GIFT_NOINDEX and not gift_noindex(other)]
        if twins:
            raise SystemExit(f"{slug}: same products as {', '.join(twins)}")
        loc=f"{BASE}{PREFIX}/gifts/{slug}/"
        if f"<loc>{loc}</loc>" not in sm or loc not in llms or loc not in feed:
            raise SystemExit(f"{loc} missing from sitemap, llms.txt, or feed.xml")
        canon=re.search(r'<link rel="canonical" href="([^"]+)"', text)
        if not canon or canon.group(1)!=loc or not canon.group(1).startswith("https://scentdealsdaily.com/"):
            raise SystemExit(f"{rel}: canonical is not {loc}")
        lead=re.search(r"<div class='lead-offer'>(.*?)</div>", text, re.S)
        card_at=text.find('<article class="card">')
        if not lead or "Buy at " not in lead.group(1) or "Price checked " not in lead.group(1) or _lead_photo(lead.group(1)):
            raise SystemExit(f"{rel}: lead Buy is missing the price or sits under a photo")
        if card_at<0 or text.find("lead-offer")>card_at:
            raise SystemExit(f"{rel}: cards are above the lead Buy")
        for kind in ("FAQPage", "ItemList", "AggregateOffer", "BreadcrumbList"):
            if kind not in text:
                raise SystemExit(f"{rel}: missing {kind}")
        href=f"{PREFIX}/gifts/{slug}/"
        inbound=0
        for fp, blob in zip(html_files, blobs):
            if os.path.relpath(fp, OUT).replace(os.sep, "/")==rel: continue
            inbound += blob.count(f"href='{href}'")+blob.count(f'href="{href}"')
        if inbound<10:
            raise SystemExit(f"{rel}: only {inbound} inbound links, need 10")
        print(f"{rel}: {title} ({len(title)}) / meta {len(desc)} / {len(key)} bottles / {inbound} inbound")
    print(f"nov 20: {built} buying pages still in this price check")
audit_nov20_pages()
def audit_nov21_pages():
    """Black Friday week is date-gated. New buying pages keep a lead Buy, proven links, and schema."""
    noon=datetime.datetime(2026, 11, 21, 12, 0, tzinfo=ET)
    edge=datetime.datetime(2026, 12, 1, 23, 59, 59, tzinfo=ET)
    after=datetime.datetime(2026, 12, 2, 0, 0, 1, tzinfo=ET)
    before=datetime.datetime(2026, 11, 20, 23, 59, tzinfo=ET)
    if not (bf_week_on(noon) and bf_week_on(edge) and not bf_week_on(after) and not bf_week_on(before)):
        raise SystemExit("Black Friday week window is not Nov 21 through Dec 1 ET")
    cm_on=datetime.datetime(2026, 11, 27, 12, 0, tzinfo=ET)
    cm_edge=datetime.datetime(2026, 12, 1, 23, 59, 59, tzinfo=ET)
    cm_before=datetime.datetime(2026, 11, 26, 23, 59, tzinfo=ET)
    if not (cm_hook_on(cm_on) and cm_hook_on(cm_edge) and not cm_hook_on(cm_before) and not cm_hook_on(after)):
        raise SystemExit("Cyber Monday hook is not Nov 27 through Dec 1 ET")
    cm_title_day=datetime.datetime(2026, 11, 29, 0, 0, tzinfo=ET)
    cm_title_noon=datetime.datetime(2026, 11, 29, 12, 0, tzinfo=ET)
    cm_title_edge=datetime.datetime(2026, 12, 1, 23, 59, 59, tzinfo=ET)
    cm_title_before=datetime.datetime(2026, 11, 28, 23, 59, tzinfo=ET)
    if not (cm_title_on(cm_title_day) and cm_title_on(cm_title_noon) and cm_title_on(cm_title_edge) and not cm_title_on(cm_title_before) and not cm_title_on(after)):
        raise SystemExit("Cyber Monday title window is not Nov 29 through Dec 1 ET")
    xmas_on=datetime.datetime(2026, 12, 2, 0, 0, tzinfo=ET)
    xmas_edge=datetime.datetime(2027, 1, 6, 23, 59, 59, tzinfo=ET)
    xmas_after=datetime.datetime(2027, 1, 7, 0, 0, tzinfo=ET)
    if not (holiday_gift_on(xmas_on) and holiday_gift_on(xmas_edge) and not holiday_gift_on(edge) and not holiday_gift_on(xmas_after)):
        raise SystemExit("Christmas wording window is not Dec 2, 2026 through Jan 6, 2027 ET")
    pc_before=datetime.datetime(2026, 12, 24, 23, 59, 59, tzinfo=ET)
    pc_on=datetime.datetime(2026, 12, 25, 0, 0, tzinfo=ET)
    pc_morning=datetime.datetime(2026, 12, 25, 8, 0, tzinfo=ET)
    pc_edge=datetime.datetime(2027, 1, 1, 23, 59, 59, tzinfo=ET)
    pc_after=datetime.datetime(2027, 1, 2, 0, 0, tzinfo=ET)
    if not (post_christmas_on(pc_on) and post_christmas_on(pc_morning) and post_christmas_on(pc_edge) and not post_christmas_on(pc_before) and not post_christmas_on(pc_after)):
        raise SystemExit("Post-Christmas wording window is not Dec 25, 2026 through Jan 1, 2027 ET")
    on=bf_week_on()
    for rel, d in SELLER_PAGES:
        if d.get("id") not in PROVEN_IDS: continue
        text=open(f"{OUT}/{rel}", encoding="utf-8").read()
        title=html.unescape(re.search(r"<title>(.*?)</title>", text, re.S).group(1))
        desc=html.unescape(re.search(r'<meta name="description" content="([^"]*)"', text).group(1))
        lead_at=text.find("class='lead-offer'")
        img_at=_photo_at(text)
        if lead_at<0 or img_at<lead_at:
            raise SystemExit(f"{rel}: the photo is above the Buy button")
        block=text[lead_at:img_at]
        if on:
            if "Black Friday week price" not in block or f"${d['price']:.2f}" not in block or "Buy at " not in block:
                raise SystemExit(f"{rel}: Black Friday week price is not next to the checked price and Buy button")
            if "Black Friday" not in title or "Deal:" not in title or f"${d['price']:.2f}" not in title or len(title)>60:
                raise SystemExit(f"{rel}: Black Friday title does not fit ({len(title)}) {title}")
            if not (70<=len(desc)<=160) or "Black Friday" not in desc or f"${d['price']:.2f}" not in desc or "Prices checked" not in desc:
                raise SystemExit(f"{rel}: Black Friday meta is {len(desc)} chars ({desc})")
            if cm_hook_on() and "Cyber Monday" not in desc:
                raise SystemExit(f"{rel}: Cyber Monday is missing from the meta ({desc})")
            if not cm_hook_on() and "Cyber Monday is November 30" in block:
                raise SystemExit(f"{rel}: Cyber Monday hook is on before November 27")
        else:
            if "Black Friday week price" in text:
                raise SystemExit(f"{rel}: Black Friday week price is still on the page")
            if "Black Friday" in title:
                raise SystemExit(f"{rel}: Black Friday title did not revert ({title})")
        print(f"{rel}: {title} ({len(title)}) / meta {len(desc)} / week label {'on' if on else 'off'}")
    sm=open(f"{OUT}/sitemap.xml", encoding="utf-8").read()
    llms=open(f"{OUT}/llms.txt", encoding="utf-8").read()
    feed=open(f"{OUT}/feed.xml", encoding="utf-8").read()
    html_files=[]
    for dirpath, _, files in os.walk(OUT):
        for fn in files:
            if fn.endswith(".html"):
                html_files.append(os.path.join(dirpath, fn))
    blobs=[open(fp, encoding="utf-8").read() for fp in html_files]
    pages=(
        ("best/good-girl-deal/index.html", "/best/good-girl-deal/"),
        ("best/1-million-lucky-deal/index.html", "/best/1-million-lucky-deal/"),
        ("best/afternoon-delight-deal/index.html", "/best/afternoon-delight-deal/"),
        ("best/cyber-monday-cologne-deal/index.html", "/best/cyber-monday-cologne-deal/"),
        ("gifts/christmas-cologne-gifts-for-dad-under-100/index.html", "/gifts/christmas-cologne-gifts-for-dad-under-100/"),
    )
    for rel, href in pages:
        if not os.path.isfile(f"{OUT}/{rel}"):
            print(f"{rel}: not built today, a listed bottle left the price check")
            continue
        text=open(f"{OUT}/{rel}", encoding="utf-8").read()
        if rel.startswith("gifts/") and _thin_gift_fallback(rel.split("/")[1], text):
            continue
        if sale_archive_noindex(rel):
            if 'content="noindex,follow"' not in text:
                raise SystemExit(f"{rel}: expected noindex,follow")
            loc=f"{BASE}{PREFIX}{href}"
            if f"<loc>{loc}</loc>" in sm or loc in llms or loc in feed:
                raise SystemExit(f"{loc} expired archive is still listed")
            print(f"{rel}: expired archive, noindex, still on disk")
            continue
        title=html.unescape(re.search(r"<title>(.*?)</title>", text, re.S).group(1))
        desc=html.unescape(re.search(r'<meta name="description" content="([^"]*)"', text).group(1))
        if len(title)>60 or "$" not in title:
            raise SystemExit(f"{rel}: title is {len(title)} chars or has no price ({title})")
        if not (70<=len(desc)<=160):
            raise SystemExit(f"{rel}: meta is {len(desc)} chars ({desc})")
        lead=re.search(r"<div class='lead-offer'>(.*?)</div>", text, re.S)
        card_at=text.find('<article class="card">')
        img_at=_photo_at(text)
        if not lead or "Buy at " not in lead.group(1) or ("Price checked " not in lead.group(1) and "Black Friday week price, checked " not in lead.group(1)) or _lead_photo(lead.group(1)):
            raise SystemExit(f"{rel}: lead Buy is missing the price or sits under a photo")
        if img_at<0 or text.find("lead-offer")>img_at:
            raise SystemExit(f"{rel}: the photo is above the Buy button")
        if card_at>=0 and text.find("lead-offer")>card_at:
            raise SystemExit(f"{rel}: cards are above the lead Buy")
        if "also popular:" not in text[text.find("lead-offer"):img_at]:
            raise SystemExit(f"{rel}: also popular is not between the Buy button and the photo")
        for kind in ("FAQPage", "ItemList", "Offer", "BreadcrumbList"):
            if kind not in text:
                raise SystemExit(f"{rel}: missing {kind}")
        loc=f"{BASE}{PREFIX}{href}"
        canon=re.search(r'<link rel="canonical" href="([^"]+)"', text)
        if not canon or canon.group(1)!=loc or not loc.startswith("https://scentdealsdaily.com/"):
            raise SystemExit(f"{rel}: canonical is not {loc}")
        if f"<loc>{loc}</loc>" not in sm or loc not in llms or loc not in feed:
            raise SystemExit(f"{loc} missing from sitemap, llms.txt, or feed.xml")
        inbound=0
        for fp, blob in zip(html_files, blobs):
            if os.path.relpath(fp, OUT).replace(os.sep, "/")==rel: continue
            inbound += blob.count(f"href='{PREFIX}{href}'")+blob.count(f'href="{PREFIX}{href}"')
        if inbound<8:
            raise SystemExit(f"{rel}: only {inbound} inbound links")
        print(f"{rel}: {title} ({len(title)}) / meta {len(desc)} / {inbound} inbound")
    print("nov 21: Black Friday week gate and five buying pages")
audit_nov21_pages()
def audit_nov22_pages():
    """Five bottle deal pages. Prices are the ones in deals.json. Affiliate URLs are not requested."""
    specs=(
        ("best/ck-free-deal/index.html","/best/ck-free-deal/","calvin-klein-free-mens-eau-de-toilette-spray",
         ("calvin-klein-free-mens-eau-de-toilette-spray","calvin-klein-defy-eau-de-toilette-for-men","calvin-klein-eternity-cologne-eau-de-toilette"),
         ("men/index.html",),"brands/calvin-klein/index.html","black-friday/calvin-klein/index.html","fragrance/calvin-klein-free-cologne/index.html"),
        ("best/jazz-club-deal/index.html","/best/jazz-club-deal/","fs-mm-jazz-club-edt-3-4",
         ("fs-mm-jazz-club-edt-3-4","fs-mm-bubble-bath-edt-3-4","fs-jpg-le-male-le-parfum-4-2"),
         ("unisex/index.html","men/index.html"),"brands/maison-margiela/index.html","black-friday/maison-margiela/index.html","fragrance/maison-margiela-replica-jazz-club/index.html"),
        ("best/acqua-di-gio-deal/index.html","/best/acqua-di-gio-deal/","giorgio-armani-acqua-di-gio-eau-de-toilette-cologne-for-men",
         ("giorgio-armani-acqua-di-gio-eau-de-toilette-cologne-for-men","fs-armani-acqua-di-gio-profondo-edp-3-3","fs-armani-code-edt-4-2"),
         ("men/index.html",),"brands/giorgio-armani/index.html","black-friday/giorgio-armani/index.html","fragrance/giorgio-armani-acqua-di-gio-cologne/index.html"),
        ("best/donna-born-in-roma-deal/index.html","/best/donna-born-in-roma-deal/","valentino-donna-born-in-roma-perfume-eau-de-parfum-for-women",
         ("valentino-donna-born-in-roma-perfume-eau-de-parfum-for-women","valentino-uomo-born-in-roma-cologne-eau-de-toilette-for-men","uomo-intense-by-valentino-for-men-eau-de-parfum-spray"),
         ("women/index.html","men/index.html"),"brands/valentino/index.html","black-friday/valentino/index.html","fragrance/valentino-donna-born-in-roma-perfume/index.html"),
        ("best/invictus-deal/index.html","/best/invictus-deal/","fs-paco-invictus-edt-3-4",
         ("fs-paco-invictus-edt-3-4","olympea-eau-de-parfum-spray-for-women-by-paco-rabanne","fs-paco-1-million-lucky-edt-3-4"),
         ("men/index.html","women/index.html"),"brands/paco-rabanne/index.html","black-friday/paco-rabanne/index.html","fragrance/paco-rabanne-invictus-cologne/index.html"),
    )
    by_slug={r["slug"]: tuple(sorted(d.get("id") for d in r["items"])) for r in ROUNDUPS}
    skipped=set()
    for rel, _href, _lead, ids, _genders, _brand, _bf, _frag in specs:
        slug=rel.split("/")[1]
        missing=[i for i in ids if i not in BYID]
        if missing:
            print(f"{slug}: not built today, missing {', '.join(missing)}")
            skipped.add(slug)
            continue
        if slug not in by_slug:
            raise SystemExit(f"{slug}: roundup was not built")
        if by_slug[slug]!=tuple(sorted(ids)):
            raise SystemExit(f"{slug}: bottles are {by_slug[slug]}")
        twins=[other for other, key in by_slug.items() if other!=slug and key==by_slug[slug]]
        if twins:
            raise SystemExit(f"{slug}: same bottles as {', '.join(twins)}")
        for i in ids:
            d=BYID.get(i)
            if not d:
                raise SystemExit(f"{slug}: {i} is not in deals.json")
            if (d.get("pct_off") or 0)<15:
                raise SystemExit(f"{slug}: {i} is under 15% off")
            if d.get("retailer") not in merchants.AFFILIATE_COMMISSION:
                raise SystemExit(f"{slug}: {i} is not at an approved merchant")
    if open(f"{OUT}/CNAME", encoding="utf-8").read().strip()!="scentdealsdaily.com":
        raise SystemExit("CNAME is not scentdealsdaily.com")
    sm=open(f"{OUT}/sitemap.xml", encoding="utf-8").read()
    llms=open(f"{OUT}/llms.txt", encoding="utf-8").read()
    feed=open(f"{OUT}/feed.xml", encoding="utf-8").read()
    home=open(f"{OUT}/index.html", encoding="utf-8").read()
    if "Shop by budget" not in home:
        raise SystemExit("homepage is missing the deal-page section")
    home_section=home.split("Shop by budget",1)[1].split("</section>",1)[0]
    html_files=[]
    for dirpath, _, files in os.walk(OUT):
        for fn in files:
            if fn.endswith(".html"):
                html_files.append(os.path.join(dirpath, fn))
    blobs=[open(fp, encoding="utf-8").read() for fp in html_files]
    seen_titles=set()
    for rel, href, lead_id, ids, genders, brand, bf, frag in specs:
        if rel.split("/")[1] in skipped:
            continue
        text=open(f"{OUT}/{rel}", encoding="utf-8").read()
        title=html.unescape(re.search(r"<title>(.*?)</title>", text, re.S).group(1))
        desc=html.unescape(re.search(r'<meta name="description" content="([^"]*)"', text).group(1))
        lead=BYID[lead_id]
        if title in seen_titles or len(title)>60 or not title.startswith("Buy ") or "$" not in title:
            raise SystemExit(f"{rel}: title is {len(title)} chars ({title})")
        seen_titles.add(title)
        if not (70<=len(desc)<=160):
            raise SystemExit(f"{rel}: meta is {len(desc)} chars ({desc})")
        if "github.io" in text:
            raise SystemExit(f"{rel}: github.io link")
        for tag in ("GASeKy1uEWpsrSn1II701znBYlw6mBhAwvimW0Yi8Io","AnNdRzKxRNra8nkj3gri7zC9kJYJ-aZehksWkrfImx4"):
            if tag not in text:
                raise SystemExit(f"{rel}: missing a Google site-verification tag")
        loc=f"{BASE}{PREFIX}{href}"
        canon=re.search(r'<link rel="canonical" href="([^"]+)"', text)
        if not canon or canon.group(1)!=loc or not loc.startswith("https://scentdealsdaily.com/best/"):
            raise SystemExit(f"{rel}: canonical is not {loc}")
        if f"<loc>{loc}</loc>" not in sm or loc not in llms or loc not in feed:
            raise SystemExit(f"{loc} missing from sitemap, llms.txt, or feed.xml")
        lead_html=re.search(r"<div class='lead-offer'>(.*?)</div>", text, re.S)
        img_at=_photo_at(text)
        lead_at=text.find("lead-offer")
        if not lead_html or f"${lead['price']:.2f}" not in lead_html.group(1) or f"Buy at {lead['retailer']}" not in lead_html.group(1) or ("Price checked " not in lead_html.group(1) and "Black Friday week price, checked " not in lead_html.group(1)):
            raise SystemExit(f"{rel}: lead Buy is not {fullname(lead)} at ${lead['price']:.2f}")
        if lead_at<0 or img_at<lead_at:
            raise SystemExit(f"{rel}: the photo is above the Buy button")
        if "also popular:" not in text[lead_at:img_at]:
            raise SystemExit(f"{rel}: also popular is not between the Buy button and the photo")
        for i in ids:
            d=BYID[i]
            if f"${d['price']:.2f}" not in text:
                raise SystemExit(f"{rel}: missing ${d['price']:.2f} for {i}")
        for kind in ("FAQPage","ItemList","AggregateOffer","Offer","BreadcrumbList"):
            if kind not in text:
                raise SystemExit(f"{rel}: missing {kind}")
        if href not in home_section:
            raise SystemExit(f"homepage deal section does not link {href}")
        for surface in genders+(brand, bf, frag):
            blob=open(f"{OUT}/{surface}", encoding="utf-8").read()
            if f"href='{PREFIX}{href}'" not in blob and f'href="{PREFIX}{href}"' not in blob:
                raise SystemExit(f"{surface} does not link {href}")
        if "jean-paul-gaultier" in rel or lead_id=="fs-mm-jazz-club-edt-3-4":
            for surface in ("brands/jean-paul-gaultier/index.html","black-friday/jean-paul-gaultier/index.html"):
                blob=open(f"{OUT}/{surface}", encoding="utf-8").read()
                if f"href='{PREFIX}{href}'" not in blob and f'href="{PREFIX}{href}"' not in blob:
                    raise SystemExit(f"{surface} does not link {href}")
        inbound=0
        for fp, blob in zip(html_files, blobs):
            if os.path.relpath(fp, OUT).replace(os.sep, "/")==rel: continue
            inbound += blob.count(f"href='{PREFIX}{href}'")+blob.count(f'href="{PREFIX}{href}"')
        if inbound<8:
            raise SystemExit(f"{rel}: only {inbound} inbound links")
        others=[BYID[i] for i in ids if i!=lead_id]
        print(f"{rel}: {title} ({len(title)}) / meta {len(desc)} / lead ${lead['price']:.2f} at {lead['retailer']} / related ${others[0]['price']:.2f}, ${others[1]['price']:.2f} / {inbound} inbound")
    print("nov 22: five bottle deal pages")
audit_nov22_pages()
def audit_nov23_pages():
    """Black Friday week line on the five sellers, and five new buying pages. Affiliate URLs are not requested."""
    when_re=re.compile(r"Black Friday week price, checked [A-Z][a-z]{2} \d{1,2}, 2026 ")
    by_id={d["id"]: d for d in deals}
    for deal_id in _SOLD_DEAL_IDS:
        d=by_id.get(deal_id)
        if not d:
            print(f"{deal_id}: left the price check, skip the week-line audit")
            continue
        rel=f"fragrance/{frag_slug(d)}/index.html"
        text=open(f"{OUT}/{rel}", encoding="utf-8").read()
        lead_at=text.find("class='lead-offer'")
        img_at=_photo_at(text)
        if lead_at<0 or img_at<lead_at:
            raise SystemExit(f"{rel}: the photo is above the Buy button")
        block=text[lead_at:img_at]
        week_ok=(not bf_week_on()) or bool(when_re.search(block))
        buy_label=f"Buy at {d.get('retailer') or ''}"
        if not week_ok or f"${d['price']:.2f}" not in block or buy_label not in block:
            raise SystemExit(f"{rel}: missing the Black Friday week line, the checked price, or the {d.get('retailer')} Buy button")
        best_slug=_SOLD_BEST[deal_id]
        if not any(r["slug"]==best_slug for r in ROUNDUPS):
            print(f"{rel}: week line above the photo, ${d['price']:.2f} at FragranceShop; /best/{best_slug}/ is not in this build")
            continue
        best=f"/best/{best_slug}/index.html"
        best_text=open(f"{OUT}/{best}", encoding="utf-8").read()
        best_lead=best_text.find("class='lead-offer'")
        best_img=_photo_at(best_text)
        if best_lead<0 or best_img<best_lead:
            raise SystemExit(f"{best}: the photo is above the Buy button")
        best_block=best_text[best_lead:best_img]
        best_week=(not bf_week_on()) or bool(when_re.search(best_block))
        if not best_week or f"${d['price']:.2f}" not in best_block or buy_label not in best_block:
            raise SystemExit(f"{best}: missing the Black Friday week line or the {d.get('retailer')} Buy button")
        print(f"{rel}: week line above the photo, ${d['price']:.2f} at {d.get('retailer')}")
    for rel in ("index.html","black-friday/index.html"):
        text=open(f"{OUT}/{rel}", encoding="utf-8").read()
        img_at=_photo_at(text)
        row=text.find("id='sold-deal-pages'")
        if row<0:
            print(f"{rel}: sold-deal links omitted, fewer than five of those bottles are in the check")
            continue
        if img_at>=0 and img_at<row:
            raise SystemExit(f"{rel}: deal-page links are not above the first photo")
        head=text[row:img_at if img_at>=0 else None]
        for deal_id in _SOLD_DEAL_IDS:
            d=by_id.get(deal_id)
            if not d:
                continue
            href=f"{PREFIX}/fragrance/{frag_slug(d)}/"
            best_slug=_SOLD_BEST[deal_id]
            best_href=f"{PREFIX}/best/{best_slug}/"
            if href not in head or f"${d['price']:.2f}" not in head:
                raise SystemExit(f"{rel}: fold is missing {d['id']} at ${d['price']:.2f}")
            if any(r["slug"]==best_slug for r in ROUNDUPS) and best_href not in head:
                raise SystemExit(f"{rel}: fold is missing the {best_slug} page for {d['id']}")
        print(f"{rel}: five sold bottles link to their deal pages above the photo")
    sm=open(f"{OUT}/sitemap.xml", encoding="utf-8").read()
    llms=open(f"{OUT}/llms.txt", encoding="utf-8").read()
    feed=open(f"{OUT}/feed.xml", encoding="utf-8").read()
    html_files=[]
    for dirpath, _, files in os.walk(OUT):
        for fn in files:
            if fn.endswith(".html"):
                html_files.append(os.path.join(dirpath, fn))
    blobs=[open(fp, encoding="utf-8").read() for fp in html_files]
    by_picks={slug: tuple(f"{d['id']}|{sz(d.get('size') or '')}|{d['price']:.2f}" for d in picks) for slug, _h1, picks in GIFT_PAGE_PICKS}
    seen=set()
    for slug in _NOV23_GIFTS:
        rel=f"gifts/{slug}/index.html"
        if not os.path.isfile(f"{OUT}/{rel}"):
            print(f"{rel}: not built today, a listed bottle left the price check")
            continue
        text=open(f"{OUT}/{rel}", encoding="utf-8").read()
        if _thin_gift_fallback(slug, text):
            continue
        if slug in GIFT_CANONICAL_OVERRIDES:
            continue
        title=html.unescape(re.search(r"<title>(.*?)</title>", text, re.S).group(1))
        desc=html.unescape(re.search(r'<meta name="description" content="([^"]*)"', text).group(1))
        if title in seen or len(title)>60 or not title.startswith("Buy ") or "$" not in title:
            raise SystemExit(f"{rel}: title is {len(title)} chars ({title})")
        seen.add(title)
        if not (70<=len(desc)<=160) or not desc.startswith("Buy ") or "from $" not in desc:
            raise SystemExit(f"{rel}: meta is {len(desc)} chars ({desc})")
        key=by_picks.get(slug)
        if not key or len(key)<2:
            raise SystemExit(f"{slug}: expected at least 2 priced bottles")
        twins=[other for other, rows in by_picks.items() if other!=slug and rows==key and other not in _THIN_GIFT_NOINDEX and not gift_noindex(other)]
        if twins:
            raise SystemExit(f"{slug}: same bottles as {', '.join(twins)}")
        for bit in key:
            price=float(bit.rsplit("|",1)[-1])
            if price<60 or price>=100:
                raise SystemExit(f"{slug}: {bit} is outside $60 to $100")
        loc=f"{BASE}{PREFIX}/gifts/{slug}/"
        canon=re.search(r'<link rel="canonical" href="([^"]+)"', text)
        if not canon or canon.group(1)!=loc or not canon.group(1).startswith("https://scentdealsdaily.com/"):
            raise SystemExit(f"{rel}: canonical is not {loc}")
        if f"<loc>{loc}</loc>" not in sm or loc not in llms or loc not in feed:
            raise SystemExit(f"{loc} missing from sitemap, llms.txt, or feed.xml")
        if "github.io" in text:
            raise SystemExit(f"{rel}: github.io link")
        for tag in ("GASeKy1uEWpsrSn1II701znBYlw6mBhAwvimW0Yi8Io","AnNdRzKxRNra8nkj3gri7zC9kJYJ-aZehksWkrfImx4"):
            if tag not in text:
                raise SystemExit(f"{rel}: missing a Google site-verification tag")
        lead=re.search(r"<div class='lead-offer'>(.*?)</div>", text, re.S)
        img_at=_photo_at(text)
        if not lead or "Buy at " not in lead.group(1) or "Price checked " not in lead.group(1) or _lead_photo(lead.group(1)):
            raise SystemExit(f"{rel}: lead Buy is missing the price or sits under a photo")
        if img_at<0 or text.find("lead-offer")>img_at:
            raise SystemExit(f"{rel}: the photo is above the Buy button")
        for kind in ("FAQPage","ItemList","AggregateOffer","BreadcrumbList"):
            if kind not in text:
                raise SystemExit(f"{rel}: missing {kind}")
        href=f"{PREFIX}/gifts/{slug}/"
        inbound=0
        for fp, blob in zip(html_files, blobs):
            if os.path.relpath(fp, OUT).replace(os.sep, "/")==rel: continue
            inbound += blob.count(f"href='{href}'")+blob.count(f'href="{href}"')
        if inbound<8:
            raise SystemExit(f"{rel}: only {inbound} inbound links")
        home=open(f"{OUT}/index.html", encoding="utf-8").read()
        if href not in home:
            raise SystemExit(f"homepage does not link {href}")
        print(f"{rel}: {title} ({len(title)}) / meta {len(desc)} / {len(key)} bottles / {inbound} inbound")
    if open(f"{OUT}/CNAME", encoding="utf-8").read().strip()!="scentdealsdaily.com":
        raise SystemExit("CNAME is not scentdealsdaily.com")
    print("nov 23: week line on five sellers, five new buying pages")
audit_nov23_pages()
def audit_nov26_pages():
    """Five buying pages for Thanksgiving week. Prices stay the deals.json prices. Affiliate URLs are not requested."""
    roundups=(
        ("best/ultra-male-deal/index.html","/best/ultra-male-deal/","fs-jpg-ultra-male-edt-4-2",
         ("fs-jpg-ultra-male-edt-4-2","le-beau-eau-de-toilette-spray-for-men-by-jean-paul-gaultier","fs-jpg-le-male-le-parfum-4-2")),
        ("best/most-wanted-parfum-deal/index.html","/best/most-wanted-parfum-deal/","the-most-wanted-parfum-cologne",
         ("the-most-wanted-parfum-cologne","azzaro-wanted-by-night-cologne-eau-de-parfum-for-men","stronger-with-you-intensely-cologne-for-men")),
        ("best/black-opium-deal/index.html","/best/black-opium-deal/","fs-ysl-black-opium-edp-1-6",
         ("fs-ysl-black-opium-edp-1-6","fs-ch-good-girl-edp-2-7","fs-lancome-la-vie-est-belle-edp-3-4")),
    )
    gifts=(
        ("gifts/cyber-monday-famous-fragrance-deals/index.html","/gifts/cyber-monday-famous-fragrance-deals/",
         ("stronger-with-you-intensely-cologne-for-men","fs-jpg-ultra-male-edt-4-2","le-beau-eau-de-toilette-spray-for-men-by-jean-paul-gaultier","fs-ysl-black-opium-edp-1-6","fs-ch-good-girl-edp-2-7","fs-jpg-le-male-le-parfum-4-2")),
        ("gifts/best-selling-perfume-deals-black-friday/index.html","/gifts/best-selling-perfume-deals-black-friday/",
         ("fs-gucci-bloom-edp-3-3","fs-ysl-black-opium-edp-1-6","fs-ch-good-girl-edp-2-7","fs-lancome-la-vie-est-belle-edp-3-4","valentino-donna-born-in-roma-perfume-eau-de-parfum-for-women")),
    )
    by_slug={r["slug"]: tuple(sorted(d.get("id") for d in r["items"])) for r in ROUNDUPS}
    by_picks={slug: tuple(f"{d['id']}|{sz(d.get('size') or '')}|{d['price']:.2f}" for d in picks) for slug, _h1, picks in GIFT_PAGE_PICKS}
    sm=open(f"{OUT}/sitemap.xml", encoding="utf-8").read()
    llms=open(f"{OUT}/llms.txt", encoding="utf-8").read()
    feed=open(f"{OUT}/feed.xml", encoding="utf-8").read()
    html_files=[]
    for dirpath, _, files in os.walk(OUT):
        for fn in files:
            if fn.endswith(".html"):
                html_files.append(os.path.join(dirpath, fn))
    blobs=[open(fp, encoding="utf-8").read() for fp in html_files]
    seen=set()
    pages=[]
    for rel, href, lead_id, ids in roundups:
        missing=[i for i in ids if i not in BYID]
        if missing:
            print(f"{rel}: not built today, missing {', '.join(missing)}")
            continue
        slug=rel.split("/")[1]
        if slug not in by_slug or by_slug[slug]!=tuple(sorted(ids)):
            raise SystemExit(f"{slug}: bottles are not the configured set")
        twins=[other for other, key in by_slug.items() if other!=slug and key==by_slug[slug]]
        if twins:
            raise SystemExit(f"{slug}: same bottles as {', '.join(twins)}")
        pages.append((rel, href, BYID[lead_id], ids, True))
    for rel, href, ids in gifts:
        missing=[i for i in ids if i not in BYID]
        if missing:
            print(f"{rel}: not built today, missing {', '.join(missing)}")
            continue
        slug=rel.split("/")[1]
        if gift_noindex(slug) and os.path.isfile(f"{OUT}/{rel}") and _thin_gift_fallback(slug, open(f"{OUT}/{rel}", encoding="utf-8").read()):
            continue
        key=by_picks.get(slug)
        if not key or len(key)<4:
            raise SystemExit(f"{slug}: expected the curated bottles, got {0 if not key else len(key)}")
        twins=[other for other, rows in by_picks.items() if other!=slug and rows==key and other not in _THIN_GIFT_NOINDEX and not gift_noindex(other)]
        if twins:
            raise SystemExit(f"{slug}: same products as {', '.join(twins)}")
        pages.append((rel, href, None, ids, False))
    if open(f"{OUT}/CNAME", encoding="utf-8").read().strip()!="scentdealsdaily.com":
        raise SystemExit("CNAME is not scentdealsdaily.com")
    for rel, href, lead, ids, is_best in pages:
        text=open(f"{OUT}/{rel}", encoding="utf-8").read()
        title=html.unescape(re.search(r"<title>(.*?)</title>", text, re.S).group(1))
        desc=html.unescape(re.search(r'<meta name="description" content="([^"]*)"', text).group(1))
        if title in seen or len(title)>60 or not title.startswith("Buy ") or "$" not in title:
            raise SystemExit(f"{rel}: title is {len(title)} chars ({title})")
        seen.add(title)
        if is_best:
            if not (70<=len(desc)<=160) or "$" not in desc:
                raise SystemExit(f"{rel}: meta is {len(desc)} chars ({desc})")
        elif not (70<=len(desc)<=160) or not desc.startswith("Buy ") or "from $" not in desc.lower():
            raise SystemExit(f"{rel}: meta is {len(desc)} chars ({desc})")
        loc=f"{BASE}{PREFIX}{href}"
        canon=re.search(r'<link rel="canonical" href="([^"]+)"', text)
        if not canon or canon.group(1)!=loc or not canon.group(1).startswith("https://scentdealsdaily.com/"):
            raise SystemExit(f"{rel}: canonical is not {loc}")
        if f"<loc>{loc}</loc>" not in sm or loc not in llms or loc not in feed:
            raise SystemExit(f"{loc} missing from sitemap, llms.txt, or feed.xml")
        if "github.io" in text:
            raise SystemExit(f"{rel}: github.io link")
        for tag in ("GASeKy1uEWpsrSn1II701znBYlw6mBhAwvimW0Yi8Io","AnNdRzKxRNra8nkj3gri7zC9kJYJ-aZehksWkrfImx4"):
            if tag not in text:
                raise SystemExit(f"{rel}: missing a Google site-verification tag")
        lead_html=re.search(r"<div class='lead-offer'>(.*?)</div>", text, re.S)
        img_at=_photo_at(text)
        lead_at=text.find("lead-offer")
        if not lead_html or "Buy at " not in lead_html.group(1) or ("Price checked " not in lead_html.group(1) and "Black Friday week price, checked " not in lead_html.group(1)) or _lead_photo(lead_html.group(1)):
            raise SystemExit(f"{rel}: lead Buy is missing the checked price")
        if lead_at<0 or img_at<lead_at:
            raise SystemExit(f"{rel}: the photo is above the Buy button")
        if "also popular:" not in text[lead_at:img_at]:
            raise SystemExit(f"{rel}: also popular is not between the Buy button and the photo")
        for i in ids:
            d=BYID[i]
            if f"${d['price']:.2f}" not in text:
                raise SystemExit(f"{rel}: missing ${d['price']:.2f} for {i}")
            if (d.get("pct_off") or 0)<15 or d.get("retailer") not in merchants.AFFILIATE_COMMISSION:
                raise SystemExit(f"{rel}: {i} is not a 15% approved-merchant deal")
        for kind in ("FAQPage","ItemList","BreadcrumbList"):
            if kind not in text:
                raise SystemExit(f"{rel}: missing {kind}")
        if "AggregateOffer" not in text and '"@type":"Offer"' not in text and '"@type": "Offer"' not in text:
            raise SystemExit(f"{rel}: missing an Offer")
        if is_best and lead and f"${lead['price']:.2f}" not in lead_html.group(1):
            raise SystemExit(f"{rel}: lead price is not ${lead['price']:.2f}")
        inbound=0
        for fp, blob in zip(html_files, blobs):
            if os.path.relpath(fp, OUT).replace(os.sep, "/")==rel: continue
            inbound += blob.count(f"href='{PREFIX}{href}'")+blob.count(f'href="{PREFIX}{href}"')
        if inbound<8:
            raise SystemExit(f"{rel}: only {inbound} inbound links")
        print(f"{rel}: {title} ({len(title)}) / meta {len(desc)} / {inbound} inbound")
    winner_ids={row.get("id") for row in _CONVERTERS}
    for row in _CONVERTERS:
        if row.get("id") not in PROVEN_IDS:
            raise SystemExit(f"{row.get('id')}: a sold bottle is missing the Black Friday title path")
    if len(winner_ids)<8:
        print(f"also popular: {len(winner_ids)} sold bottles are still in this check")
    print("nov 26: winner pages keep a Buy above the photo, five new buying pages")
audit_nov26_pages()
def audit_nov27_pages():
    """Hubs lead with the proven FragranceShop bottle. A later order can change which bottle that is.

    Order count comes from winners.json. A tie keeps the lower checked price.
    """
    def hub_lead(rel):
        if rel=="women/index.html":
            return proven_bottle([x for x in deals if x.get("gender")=="women"], "women")
        if rel=="men/index.html":
            return proven_bottle([x for x in deals if x.get("gender")=="men"], "men")
        if rel=="black-friday-fragrance-deals/index.html":
            return proven_bottle(bf_singles)
        if rel=="best-sellers/index.html":
            rows=shopper_picks()
            if not rows: return None
            return max(rows, key=lambda row:(_deal_orders(row), -(row.get("price") or 0), row.get("id") or ""))
        return proven_bottle(deals)
    hubs=(
        "index.html",
        "men/index.html",
        "women/index.html",
        "black-friday-fragrance-deals/index.html",
        "gifts/index.html",
        "best-sellers/index.html",
    )
    for rel in hubs:
        text=open(f"{OUT}/{rel}", encoding="utf-8").read()
        title=html.unescape(re.search(r"<title>(.*?)</title>", text, re.S).group(1))
        desc=html.unescape(re.search(r'<meta name="description" content="([^"]*)"', text).group(1))
        # During December the hubs use Christmas wording. The sale pages stay up as archives.
        if post_christmas_on() and rel in ("index.html","men/index.html","women/index.html","best-sellers/index.html"):
            if len(title)>60 or "From $" not in title:
                raise SystemExit(f"{rel}: post-Christmas title is {len(title)} chars or misses the from-price ({title})")
            if rel=="index.html" and "After-Christmas Fragrance Deals" not in title:
                raise SystemExit(f"{rel}: title missed After-Christmas Fragrance Deals ({title})")
            if rel=="men/index.html" and "Cologne Deals" not in title:
                raise SystemExit(f"{rel}: title missed Men's Cologne Deals ({title})")
            if rel=="women/index.html" and "Perfume Deals" not in title:
                raise SystemExit(f"{rel}: title missed Women's Perfume Deals ({title})")
            if rel=="best-sellers/index.html" and "Best-Selling Fragrance Deals" not in title:
                raise SystemExit(f"{rel}: title missed Best-Selling Fragrance Deals ({title})")
            if rel in ("men/index.html","women/index.html"):
                _need="men's cologne deals" if rel=="men/index.html" else "women's perfume deals"
                if _need not in desc.lower() or "after christmas" not in desc.lower() or "gift card" not in desc.lower() or "Prices checked" not in desc or not (70<=len(desc)<=160):
                    raise SystemExit(f"{rel}: meta missed the post-Christmas wording ({len(desc)}) {desc}")
            elif ("Christmas" not in desc and "December" not in desc) or "2026" not in desc or not (70<=len(desc)<=160):
                raise SystemExit(f"{rel}: meta missed Christmas or December 2026 ({len(desc)}) {desc}")
        elif holiday_gift_on():
            _hub_hook="Christmas" if "Christmas" in title else "December"
            if _hub_hook not in title or "2026" not in title or len(title)>60:
                raise SystemExit(f"{rel}: title missed Christmas or December 2026 ({len(title)}) {title}")
            if ("Christmas" not in desc and "December" not in desc) or "2026" not in desc or not (70<=len(desc)<=160):
                raise SystemExit(f"{rel}: meta missed Christmas or December 2026 ({len(desc)}) {desc}")
        else:
            _hub_hook="Black Friday" if rel=="black-friday-fragrance-deals/index.html" else ("Cyber Monday" if cm_title_on() else "Black Friday")
            if _hub_hook not in title or "2026" not in title or len(title)>60:
                raise SystemExit(f"{rel}: title missed {_hub_hook} 2026 ({len(title)}) {title}")
            if ("Black Friday" not in desc or "2026" not in desc) or not (70<=len(desc)<=160):
                raise SystemExit(f"{rel}: meta missed Black Friday 2026 ({len(desc)}) {desc}")
        if cm_hook_on() and "Cyber Monday" not in desc:
            raise SystemExit(f"{rel}: meta missed Cyber Monday ({desc})")
        lead=re.search(r"<div class='lead-offer'>(.*?)</div>", text, re.S)
        img_at=_photo_at(text)
        lead_at=text.find("lead-offer")
        if not lead or "Buy at " not in lead.group(1) or ("Price checked " not in lead.group(1) and "Black Friday week price, checked " not in lead.group(1)):
            raise SystemExit(f"{rel}: lead Buy is missing the checked price")
        if lead_at<0 or (img_at>=0 and img_at<lead_at):
            raise SystemExit(f"{rel}: the photo is above the Buy button")
        d=hub_lead(rel)
        if d:
            if f"${d['price']:.2f}" not in lead.group(1) or fullname(d) not in html.unescape(lead.group(1)):
                raise SystemExit(f"{rel}: lead is not {fullname(d)} at ${d['price']:.2f}")
            print(f"{rel}: {title} ({len(title)}) / meta {len(desc)} / lead {fullname(d)} ${d['price']:.2f}")
        else:
            print(f"{rel}: no proven FragranceShop bottle in this check, lead stayed on a bottle still priced")
    pages=(
        ("best/stronger-with-you-intensely-deal/index.html","/best/stronger-with-you-intensely-deal/","stronger-with-you-intensely-cologne-for-men",
         ("stronger-with-you-intensely-cologne-for-men","fs-armani-code-edt-4-2","giorgio-armani-acqua-di-gio-eau-de-toilette-cologne-for-men"),
         ("men/index.html","brands/giorgio-armani/index.html","fragrance/giorgio-armani-stronger-with-you-intensely-cologne/index.html")),
        ("best/gucci-bloom-deal/index.html","/best/gucci-bloom-deal/","fs-gucci-bloom-edp-3-3",
         ("fs-gucci-bloom-edp-3-3","fs-gucci-flora-jasmine-edp-3-4","fs-ysl-black-opium-edp-1-6"),
         ("women/index.html","brands/gucci/index.html")),
        ("best/uomo-born-in-roma-deal/index.html","/best/uomo-born-in-roma-deal/","valentino-uomo-born-in-roma-cologne-eau-de-toilette-for-men",
         ("valentino-uomo-born-in-roma-cologne-eau-de-toilette-for-men","uomo-intense-by-valentino-for-men-eau-de-parfum-spray","giorgio-armani-acqua-di-gio-eau-de-toilette-cologne-for-men"),
         ("men/index.html","brands/valentino/index.html")),
        ("best/bad-boy-deal/index.html","/best/bad-boy-deal/","fs-ch-bad-boy-edt-3-4",
         ("fs-ch-bad-boy-edt-3-4","the-most-wanted-parfum-cologne","fs-jpg-ultra-male-edt-4-2"),
         ("men/index.html","brands/carolina-herrera/index.html")),
    )
    by_slug={r["slug"]: tuple(sorted(d.get("id") for d in r["items"])) for r in ROUNDUPS}
    sm=open(f"{OUT}/sitemap.xml", encoding="utf-8").read()
    llms=open(f"{OUT}/llms.txt", encoding="utf-8").read()
    built=0
    for rel, href, lead_id, ids, surfaces in pages:
        missing=[i for i in ids if i not in BYID]
        if missing:
            print(f"{rel}: not built today, missing {', '.join(missing)}")
            if os.path.isfile(f"{OUT}/{rel}"):
                raise SystemExit(f"{rel}: built even though {', '.join(missing)} left the price check")
            continue
        slug=rel.split("/")[1]
        if slug not in by_slug or by_slug[slug]!=tuple(sorted(ids)):
            raise SystemExit(f"{slug}: bottles are not the configured set")
        text=open(f"{OUT}/{rel}", encoding="utf-8").read()
        title=html.unescape(re.search(r"<title>(.*?)</title>", text, re.S).group(1))
        desc=html.unescape(re.search(r'<meta name="description" content="([^"]*)"', text).group(1))
        lead=BYID[lead_id]
        if len(title)>60 or not title.startswith("Buy ") or "$" not in title:
            raise SystemExit(f"{rel}: title is {len(title)} chars ({title})")
        if not (70<=len(desc)<=160) or "$" not in desc:
            raise SystemExit(f"{rel}: meta is {len(desc)} chars ({desc})")
        loc=f"{BASE}{PREFIX}{href}"
        canon=re.search(r'<link rel="canonical" href="([^"]+)"', text)
        if not canon or canon.group(1)!=loc or not canon.group(1).startswith("https://scentdealsdaily.com/"):
            raise SystemExit(f"{rel}: canonical is not {loc}")
        if f"<loc>{loc}</loc>" not in sm or loc not in llms:
            raise SystemExit(f"{loc} missing from sitemap or llms.txt")
        lead_html=re.search(r"<div class='lead-offer'>(.*?)</div>", text, re.S)
        img_at=_photo_at(text)
        lead_at=text.find("lead-offer")
        if not lead_html or f"${lead['price']:.2f}" not in lead_html.group(1) or f"Buy at {lead['retailer']}" not in lead_html.group(1):
            raise SystemExit(f"{rel}: lead Buy is not {fullname(lead)} at ${lead['price']:.2f}")
        if lead_at<0 or img_at<lead_at or "also popular:" not in text[lead_at:img_at]:
            raise SystemExit(f"{rel}: also popular is not between the Buy button and the photo")
        for kind in ("FAQPage","ItemList","BreadcrumbList","Offer"):
            if kind not in text:
                raise SystemExit(f"{rel}: missing {kind}")
        home=open(f"{OUT}/index.html", encoding="utf-8").read()
        if f"href='{PREFIX}{href}'" not in home and f'href="{PREFIX}{href}"' not in home:
            raise SystemExit(f"homepage does not link {href}")
        for surface in surfaces:
            if not os.path.isfile(f"{OUT}/{surface}"):
                print(f"{surface}: not built today, skip the link check for {href}")
                continue
            blob=open(f"{OUT}/{surface}", encoding="utf-8").read()
            if f"href='{PREFIX}{href}'" not in blob and f'href="{PREFIX}{href}"' not in blob:
                raise SystemExit(f"{surface} does not link {href}")
        built+=1
        print(f"{rel}: {title} ({len(title)}) / meta {len(desc)} / lead ${lead['price']:.2f} at {lead['retailer']}")
    if open(f"{OUT}/CNAME", encoding="utf-8").read().strip()!="scentdealsdaily.com":
        raise SystemExit("CNAME is not scentdealsdaily.com")
    print(f"nov 27: {built} new deal pages, hub leads use the proven bottle")
audit_nov27_pages()
def audit_bottle_thumbs():
    """Price cards keep a small local bottle photo beside the name. A deal with no safe image has no img."""
    css=open(f"{OUT}/style.css", encoding="utf-8").read()
    if ".bottle-thumb{width:88px;height:88px;object-fit:contain" not in css:
        raise SystemExit("bottle thumbnail CSS is missing")
    if "grid-template-columns:88px" not in css or ".lead-offer:has(>.bottle-thumb)" not in css or ".fold-deal:has(>.bottle-thumb)" not in css:
        raise SystemExit("bottle thumbnail row CSS is missing")
    tag_re=re.compile(r"<img\b[^>]*class='bottle-thumb'[^>]*>", re.I)
    block_re=re.compile(r"<div class='(lead-offer|fold-deal)'>(.*?)</div>", re.S)
    focus=("index.html","best-sellers/index.html","black-friday/index.html","jean-paul-gaultier-le-male-deals/index.html")
    seen=0
    focused=0
    for dirpath, _, files in os.walk(OUT):
        for fn in files:
            if not fn.endswith(".html"): continue
            rel=os.path.relpath(os.path.join(dirpath, fn), OUT).replace(os.sep, "/")
            text=open(os.path.join(dirpath, fn), encoding="utf-8").read()
            blocks=list(block_re.finditer(text))
            for m in blocks:
                kind, inner=m.group(1), m.group(2)
                thumbs=tag_re.findall(inner)
                if len(thumbs)>1:
                    raise SystemExit(f"{rel}: {kind} card has more than one bottle thumbnail")
                if not thumbs and "<img" in inner:
                    raise SystemExit(f"{rel}: price card has an image without a stored photo")
                for tag in thumbs:
                    src_m=re.search(r"src='([^']*)'", tag)
                    alt_m=re.search(r"alt='([^']*)'", tag)
                    width_m=re.search(r"width='(\d+)'", tag)
                    height_m=re.search(r"height='(\d+)'", tag)
                    load_m=re.search(r"loading='(eager|lazy)'", tag)
                    if not src_m or not alt_m or not alt_m.group(1).strip() or not width_m or not height_m or not load_m:
                        raise SystemExit(f"{rel}: bottle thumbnail is missing src, alt, size, or loading")
                    if width_m.group(1)!=str(THUMB_PX) or height_m.group(1)!=str(THUMB_PX):
                        raise SystemExit(f"{rel}: bottle thumbnail is not {THUMB_PX}px")
                    expect="eager" if kind=="lead-offer" else "lazy"
                    if load_m.group(1)!=expect:
                        raise SystemExit(f"{rel}: {kind} thumbnail loading is {load_m.group(1)}, expected {expect}")
                    url=html.unescape(src_m.group(1))
                    if url.startswith(("http://","https://","data:")) or links.is_tracking_url(url) or links.is_internal_redirect(url):
                        raise SystemExit(f"{rel}: bottle thumbnail is not a local product image")
                    if not _local_file(url.split("?")[0]):
                        raise SystemExit(f"{rel}: bottle thumbnail file is missing ({url})")
                    if "Buy at " in inner and inner.find("bottle-thumb")>inner.find("Buy at "):
                        raise SystemExit(f"{rel}: bottle thumbnail is not beside the name and price")
                    seen+=1
            if rel in focus:
                top=blocks[0] if blocks else None
                if not top or top.group(1)!="lead-offer" or "Buy at " not in top.group(0):
                    raise SystemExit(f"{rel}: the top price card is missing its Buy button")
                if "bottle-thumb" not in top.group(0):
                    raise SystemExit(f"{rel}: the top price card has no bottle thumbnail")
                focused+=1
    if focused!=len(focus) or seen<focused:
        raise SystemExit(f"bottle thumbnails: {seen} photos, {focused} top cards")
    print(f"bottle thumbnails: {seen} price-card photos, {focused} top cards eager")
audit_bottle_thumbs()
def audit_simpletics():
    """The hair-styling add-on is on men's gift pages only. Links are string-checked, never requested."""
    must=("men/index.html","gifts/for-him/index.html","gifts/cologne-gifts-for-dad/index.html",
          "gifts/stocking-stuffers-for-men/index.html","gifts/christmas-cologne-gifts-for-him/index.html",
          "gifts/classic-cologne-gifts/index.html","gifts/luxury-cologne-gifts-for-him/index.html",
          "gifts/best-mens-cologne-under-40/index.html","gifts/winter-cologne-gifts/index.html",
          "gifts/le-male-christmas-gifts/index.html")
    never=("index.html","women/index.html","unisex/index.html","gifts/index.html","gifts/for-her/index.html",
           "gifts/under-50/index.html","gifts/perfume-gifts-for-wife/index.html","gifts/replica-christmas-gifts/index.html",
           "gifts/paco-rabanne-christmas-gifts/index.html","gifts/his-and-hers-fragrance-gifts/index.html",
           "gifts/black-friday-unisex-fragrance-deals/index.html","gifts/luxury-fragrance-gifts/index.html",
           "disclosure/index.html")
    kit="ued=https%3A%2F%2Fsimpletics.com%2Fproducts%2Ffull-styling-kit"
    home="ued=https%3A%2F%2Fsimpletics.com%2F\""
    got=[]
    for dirpath, _, files in os.walk(OUT):
        for fn in files:
            if not fn.endswith(".html"): continue
            rel=os.path.relpath(os.path.join(dirpath, fn), OUT)
            text=open(os.path.join(dirpath, fn), encoding="utf-8").read()
            n=text.count('id="simpletics-addon"')
            want=simpletics_for(rel)
            if want:
                got.append(rel)
            if bool(n)!=want or n>1:
                raise SystemExit(f"{rel}: simpletics block count {n}, expected {1 if want else 0}")
            if not want and ("awinmid=117109" in text or "simpletics.com" in text):
                raise SystemExit(f"{rel}: Awin link on a page that is not a men's gift page")
            if not want: continue
            if kit not in text or home not in text:
                raise SystemExit(f"{rel}: simpletics block is missing a kit or homepage link")
            if "awinmid=117109" not in text or "awinaffid=3128392" not in text:
                raise SystemExit(f"{rel}: simpletics block is missing the Awin ids")
            if "$57.53" not in text:
                raise SystemExit(f"{rel}: simpletics price was checked and should stay on the block")
            for tag in re.findall(r"<a\b[^>]*>", text):
                if "awin1.com" not in tag: continue
                if not {"nofollow","sponsored","noopener"}<=set(re.search(r'rel="([^"]*)"', tag).group(1).split()):
                    raise SystemExit(f"{rel}: simpletics link is missing rel sponsored nofollow noopener")
                if 'target="_blank"' not in tag:
                    raise SystemExit(f"{rel}: simpletics link is missing target=_blank")
    absent=[rel for rel in must if not os.path.isfile(f"{OUT}/{rel}")]
    if absent:
        print("simpletics: page not built today, skip "+", ".join(absent))
    missing=[rel for rel in must if rel not in got and rel not in absent]
    if missing:
        raise SystemExit("simpletics block missing on "+", ".join(missing))
    leaked=[rel for rel in never if rel in got]
    if leaked:
        raise SystemExit("simpletics block leaked onto "+", ".join(leaked))
    print(f"simpletics: {len(got)} men's pages")
audit_simpletics()
def _fold_block(text):
    if "id='fs-deals'" not in text: return ""
    return text.split("id='fs-deals'",1)[1][:12000]
def audit_nov28_pages():
    """Elixir beside Le Parfum, three deal pages, reader favorites, Cyber Monday lead cards."""
    pages=(
        ("best/le-male-elixir-deal/index.html","/best/le-male-elixir-deal/","fs-jpg-le-male-elixir-parfum-4-2",
         ("fs-jpg-le-male-elixir-parfum-4-2","fs-jpg-le-male-le-parfum-4-2","fs-jpg-ultra-male-edt-4-2","giorgio-armani-acqua-di-gio-eau-de-toilette-cologne-for-men","fs-armani-code-edt-4-2"),
         ("index.html","men/index.html","brands/jean-paul-gaultier/index.html","fragrance/jean-paul-gaultier-le-male-elixir-cologne/index.html"),
         ("Le Male Le Parfum","Ultra Male","Acqua Di Gio","Code Cologne")),
        ("best/montblanc-legend-deal/index.html","/best/montblanc-legend-deal/","fs-montblanc-legend-edt-6-7",
         ("fs-montblanc-legend-edt-6-7","fs-montblanc-legend-blue-edp-1","giorgio-armani-acqua-di-gio-eau-de-toilette-cologne-for-men"),
         ("index.html","men/index.html","brands/montblanc/index.html","fragrance/montblanc-legend-cologne/index.html"),
         ("Legend Blue","Acqua Di Gio")),
        ("best/good-girl-blush-deal/index.html","/best/good-girl-blush-deal/","fs-ch-good-girl-blush-edp-2-7",
         ("fs-ch-good-girl-blush-edp-2-7","fs-ch-very-good-girl-edp-1-7","fs-ch-good-girl-edp-2-7"),
         ("index.html","women/index.html","brands/carolina-herrera/index.html","fragrance/carolina-herrera-good-girl-blush-perfume/index.html"),
         ("Very Good Girl","Good Girl Perfume")),
    )
    sm=open(f"{OUT}/sitemap.xml", encoding="utf-8").read()
    llms=open(f"{OUT}/llms.txt", encoding="utf-8").read()
    feed=open(f"{OUT}/feed.xml", encoding="utf-8").read()
    built=0
    for rel, href, lead_id, ids, surfaces, also_bits in pages:
        missing=[i for i in ids if i not in BYID]
        if missing:
            print(f"{rel}: not built today, missing {', '.join(missing)}")
            if os.path.isfile(f"{OUT}/{rel}"):
                raise SystemExit(f"{rel}: built even though {', '.join(missing)} left the price check")
            continue
        text=open(f"{OUT}/{rel}", encoding="utf-8").read()
        title=html.unescape(re.search(r"<title>(.*?)</title>", text, re.S).group(1))
        desc=html.unescape(re.search(r'<meta name="description" content="([^"]*)"', text).group(1))
        lead=BYID[lead_id]
        if len(title)>60 or not title.startswith("Buy ") or "$" not in title:
            raise SystemExit(f"{rel}: title is {len(title)} chars ({title})")
        if not (70<=len(desc)<=160) or "$" not in desc:
            raise SystemExit(f"{rel}: meta is {len(desc)} chars ({desc})")
        loc=f"{BASE}{PREFIX}{href}"
        canon=re.search(r'<link rel="canonical" href="([^"]+)"', text)
        if not canon or canon.group(1)!=loc or not canon.group(1).startswith("https://scentdealsdaily.com/"):
            raise SystemExit(f"{rel}: canonical is not {loc}")
        if f"<loc>{loc}</loc>" not in sm or loc not in llms or loc not in feed:
            raise SystemExit(f"{loc} missing from sitemap, llms.txt, or feed.xml")
        lead_html=re.search(r"<div class='lead-offer'>(.*?)</div>", text, re.S)
        img_at=_photo_at(text)
        lead_at=text.find("lead-offer")
        if not lead_html or f"${lead['price']:.2f}" not in lead_html.group(1) or f"Buy at {lead['retailer']}" not in lead_html.group(1):
            raise SystemExit(f"{rel}: lead Buy is not {fullname(lead)} at ${lead['price']:.2f}")
        if lead_at<0 or img_at<lead_at or "also popular:" not in text[lead_at:img_at]:
            raise SystemExit(f"{rel}: also popular is not between the Buy button and the photo")
        also=text[text.find("also popular:"):text.find("also popular:")+2500]
        for bit in also_bits:
            if bit not in also:
                raise SystemExit(f"{rel}: also popular is missing {bit}")
        for kind in ("FAQPage","ItemList","BreadcrumbList","Offer"):
            if kind not in text:
                raise SystemExit(f"{rel}: missing {kind}")
        for surface in surfaces:
            if not os.path.isfile(f"{OUT}/{surface}"):
                print(f"{surface}: not built today, skip the link check for {href}")
                continue
            blob=open(f"{OUT}/{surface}", encoding="utf-8").read()
            if f"href='{PREFIX}{href}'" not in blob and f'href="{PREFIX}{href}"' not in blob:
                raise SystemExit(f"{surface} does not link {href}")
        built+=1
        print(f"{rel}: {title} ({len(title)}) / meta {len(desc)} / lead ${lead['price']:.2f}")
    for rel in ("index.html","men/index.html"):
        text=open(f"{OUT}/{rel}", encoding="utf-8").read()
        fold=_fold_block(text)
        names=re.findall(r"lead-name'><b>(.*?)</b>", fold)
        elixir_here="fs-jpg-le-male-elixir-parfum-4-2" in BYID
        parfum_here="fs-jpg-le-male-le-parfum-4-2" in BYID
        if elixir_here and parfum_here:
            try:
                pi=next(i for i, n in enumerate(names) if "Le Male Le Parfum" in n)
                ei=next(i for i, n in enumerate(names) if "Le Male Elixir" in n)
            except StopIteration:
                raise SystemExit(f"{rel}: fold is missing Le Male Le Parfum beside Le Male Elixir")
            if abs(pi-ei)!=1:
                raise SystemExit(f"{rel}: Le Male Elixir is not next to Le Male Le Parfum ({names})")
        elif parfum_here and not any("Le Male Le Parfum" in n for n in names):
            raise SystemExit(f"{rel}: fold is missing Le Male Le Parfum")
        else:
            print(f"{rel}: a Le Male pin left the price check")
    women=open(f"{OUT}/women/index.html", encoding="utf-8").read()
    wfold=_fold_block(women)
    women_need=(
        ("fs-ch-good-girl-edp-2-7", "<b>Carolina Herrera Good Girl Perfume</b>"),
        ("fs-ch-very-good-girl-edp-1-7", "<b>Carolina Herrera Very Good Girl Perfume</b>"),
        ("fs-ch-good-girl-blush-edp-2-7", "<b>Carolina Herrera Good Girl Blush Perfume</b>"),
    )
    for deal_id, needle in women_need:
        if deal_id not in BYID: continue
        if needle not in wfold:
            raise SystemExit(f"women fold is missing {needle}")
    label="Based on orders through ScentDealsDaily since Oct 2026."
    for rel in ("index.html","men/index.html","best-sellers/index.html"):
        text=open(f"{OUT}/{rel}", encoding="utf-8").read()
        if "id='reader-favorites'" not in text or label not in text:
            raise SystemExit(f"{rel}: reader favorites module is missing")
        block=text.split("id='reader-favorites'",1)[1].split("</section>",1)[0]
        if "commission" in block.lower() or re.search(r"\b\d+ orders\b", block):
            raise SystemExit(f"{rel}: reader favorites shows an order amount or count")
        if "fs-jpg-le-male-le-parfum-4-2" in BYID and "Le Male Le Parfum" not in block:
            raise SystemExit(f"{rel}: reader favorites is missing Le Male Le Parfum")
        if "fs-jpg-le-male-elixir-parfum-4-2" in BYID and "Le Male Elixir" not in block:
            raise SystemExit(f"{rel}: reader favorites is missing Le Male Elixir")
        if "fs-jpg-le-male-elixir-parfum-4-2" not in BYID and "Le Male Elixir" in block:
            raise SystemExit(f"{rel}: reader favorites still lists Le Male Elixir after it left the price check")
    for rel in ("index.html","men/index.html","women/index.html","black-friday-fragrance-deals/index.html"):
        text=open(f"{OUT}/{rel}", encoding="utf-8").read()
        if "/cyber-monday-fragrance-deals/" not in text:
            raise SystemExit(f"{rel}: missing the Cyber Monday link")
    if open(f"{OUT}/CNAME", encoding="utf-8").read().strip()!="scentdealsdaily.com":
        raise SystemExit("CNAME is not scentdealsdaily.com")
    print(f"nov 28: {built} deal pages, Elixir fold, reader favorites, Cyber Monday links")
audit_nov28_pages()
def audit_rm06():
    """$/oz and $/ml on deal cards and product pages, plus the list sort.

    A size that does not parse is left off. A winner that left the price check
    is not required. The checkout note stays next to the computed unit price.
    """
    note="The retailer's checkout price governs."
    for rel in ("men/index.html","women/index.html","best-sellers/index.html"):
        text=open(f"{OUT}/{rel}", encoding="utf-8").read()
        if "deal-sort" not in text or "data-sort-grid" not in text or note not in text or "<select" not in text:
            raise SystemExit(f"{rel}: sort control or checkout note is missing")
        if 'getElementById("deal-sort")' not in text:
            raise SystemExit(f"{rel}: sort script is missing")
        if "/oz" not in text or "/ml" not in text:
            raise SystemExit(f"{rel}: unit price is missing from the list")
    shown=0
    for d in deals:
        if not price_is_current(d.get("checked")):
            continue
        pair=unit_pair(d)
        if not pair: continue
        rel=f"fragrance/{frag_slug(d)}/index.html"
        path=f"{OUT}/{rel}"
        if not os.path.isfile(path):
            print(f"rm-06: {d.get('id')} has a size but no product page, skipped")
            continue
        text=open(path, encoding="utf-8").read()
        if pair not in text or note not in text:
            raise SystemExit(f"{rel}: missing {pair} or the checkout note")
        shown+=1
    if shown<10:
        raise SystemExit(f"rm-06: only {shown} product pages showed a unit price")
    kept=0
    for d in deals:
        if _deal_orders(d)<=0: continue
        rel=f"fragrance/{frag_slug(d)}/index.html"
        if not os.path.isfile(f"{OUT}/{rel}"):
            print(f"rm-06: winner {d.get('id')} has no page, skipped")
            continue
        text=open(f"{OUT}/{rel}", encoding="utf-8").read()
        lead=text.find("class='lead-offer'")
        img=_photo_at(text)
        block=text[lead:lead+4000] if lead>=0 else ""
        if lead<0 or "Buy at " not in block or f"${d['price']:.2f}" not in block or (img>=0 and img<lead):
            raise SystemExit(f"{rel}: winner price and Buy button are not above the photo")
        kept+=1
    if kept<5:
        raise SystemExit(f"rm-06: only {kept} winner pages kept the Buy button")
    print(f"rm-06: {shown} product pages with $/oz and $/ml; {kept} winner pages keep Buy above the photo")
audit_rm06()
def audit_published_fragrance_pages():
    """A /fragrance/ URL that has already shipped must still exist after this build.

    A bottle that left the check keeps the no-price page (either the under-72-hour
    sentence or the older-than-72-hours sentence). A bottle that comes back with a
    current price, including extra retailer fields, keeps the priced page.
    """
    doc=KEPT_FRAG.get("doc")
    if not doc:
        raise SystemExit("published fragrance registry was not loaded")
    missing=[]
    for spec in doc["pages"]:
        rel=f"fragrance/{spec['slug']}/index.html"
        if not os.path.isfile(f"{OUT}/{rel}"):
            missing.append(spec["slug"])
    for alias in doc.get("aliases") or []:
        rel=f"fragrance/{alias['slug']}/index.html"
        if not os.path.isfile(f"{OUT}/{rel}"):
            missing.append(alias["slug"])
    if missing:
        for slug_s in missing:
            print(f"WARNING: /fragrance/{slug_s}/ would vanish")
        raise SystemExit(f"{len(missing)} previously published /fragrance/ URLs would vanish")
    cologne_slug="jean-paul-gaultier-le-male-le-parfum-cologne"
    cologne=f"fragrance/{cologne_slug}/index.html"
    text=open(f"{OUT}/{cologne}", encoding="utf-8").read()
    live=None
    for d in deals:
        if not (isinstance(d, dict) and d.get("brand") and d.get("name")): continue
        if frag_slug(d)!=cologne_slug: continue
        if price_is_current(d.get("checked")) and _price_of(d) is not None:
            live=d
            break
    if live:
        price=f"${_price_of(live):.2f}"
        retailer=live.get("retailer") or ""
        if price not in text or f"Buy at {retailer}" not in text:
            raise SystemExit(f"{cologne}: current price {price} at {retailer} is not on the page")
        if "did not list a price" in text or "more than 72 hours old, so it is not listed" in text:
            raise SystemExit(f"{cologne}: a current price is still described as missing")
        amount=re.search(r'property="product:price:amount" content="([0-9.]+)"', text)
        if row_is_fresh(live):
            if not amount or abs(float(amount.group(1))-_price_of(live))>0.001:
                raise SystemExit(f"{cologne}: product price meta is not {price}")
            if not re.search(r'"@type":\s*"Offer"', text):
                raise SystemExit(f"{cologne}: a current price did not publish an Offer")
        elif amount or "Stock was not confirmed in the latest check" not in text:
            raise SystemExit(f"{cologne}: an unconfirmed price published current-price meta or lost its stock note")
    else:
        if "did not list a price" not in text and "more than 72 hours old" not in text:
            raise SystemExit(f"{cologne}: missing the no-price line")
        if "Currently out of stock at FragranceShop" not in text:
            raise SystemExit(f"{cologne}: missing the out-of-stock note")
        if "Check current price at FragranceShop" not in text:
            raise SystemExit(f"{cologne}: missing the tracked FragranceShop CTA")
        if "anrdoezrs.net/click-101905413-16941523" not in text or "sid=" not in text:
            raise SystemExit(f"{cologne}: the check-price link is not a CJ url with a sid")
        if re.search(r"""href=['"]https://www\.fragranceshop\.com/product/""", text):
            raise SystemExit(f"{cologne}: plain FragranceShop product link")
        if any(isinstance(d, dict) and d.get("id")=="fs-jpg-le-male-elixir-parfum-4-2" for d in deals):
            if "/fragrance/jean-paul-gaultier-le-male-elixir-cologne/" not in text:
                raise SystemExit(f"{cologne}: missing the Le Male Elixir alternative")
            if "Buy at FragranceShop" not in text and "Buy at HottPerfume" not in text:
                raise SystemExit(f"{cologne}: the in-stock alternative has no tracked Buy button")
        if "product:price:amount" in text or re.search(r'"@type":\s*"Offer"', text):
            raise SystemExit(f"{cologne}: a missing price row still published a price")
    short="fragrance/jean-paul-gaultier-le-male-le-parfum/index.html"
    alias=open(f"{OUT}/{short}", encoding="utf-8").read()
    canon="https://scentdealsdaily.com/fragrance/jean-paul-gaultier-le-male-le-parfum-cologne/"
    if f'<link rel="canonical" href="{canon}">' not in alias:
        raise SystemExit(f"{short}: canonical is not the published product page")
    if f'<meta http-equiv="refresh" content="0;url={canon}">' not in alias and f'<meta http-equiv="refresh" content="0;url={e(canon)}">' not in alias:
        raise SystemExit(f"{short}: missing the meta refresh")
    if 'content="noindex,follow"' not in alias:
        raise SystemExit(f"{short}: missing noindex,follow")
    sitemap=open(f"{OUT}/sitemap.xml", encoding="utf-8").read()
    if f"{canon}" not in sitemap:
        raise SystemExit("sitemap dropped the Le Male Le Parfum page")
    if "https://scentdealsdaily.com/fragrance/jean-paul-gaultier-le-male-le-parfum/</loc>" in sitemap:
        raise SystemExit("sitemap lists the Le Male alias")
    by={p["slug"]: dict(p) for p in doc["pages"]}
    for d in deals:
        if not (d.get("brand") and d.get("name")): continue
        slug_s=frag_slug(d)
        prev=by.get(slug_s) or {}
        url=_plain_store_url(d.get("url")) or prev.get("url") or ""
        if url and (links.is_tracking_url(url) or links.is_internal_redirect(url)):
            raise SystemExit(f"{slug_s}: registry url is a tracking link")
        by[slug_s]={"slug":slug_s,"id":d.get("id") or prev.get("id") or "","brand":d.get("brand") or "",
                    "name":d.get("name") or "","size":d.get("size") or prev.get("size") or "",
                    "type":d.get("type") or prev.get("type") or "","gender":d.get("gender") if d.get("gender") in ("men","women","unisex") else prev.get("gender") or "",
                    "retailer":d.get("retailer") or prev.get("retailer") or "","url":url,
                    "checked":d.get("checked") or prev.get("checked") or ""}
    pages=sorted(by.values(), key=lambda r: r["slug"])
    path=os.path.join(ROOT,"data","published_fragrances.json")
    payload={"note":doc.get("note") or "Fragrance URLs that have already been published. The build keeps the page.","pages":pages,"aliases":doc.get("aliases") or []}
    json.dump(payload, open(path,"w"), indent=1)
    with open(path,"a",encoding="utf-8") as fh:
        fh.write("\n")
    print(f"published fragrances: {len(pages)} URLs on file, none dropped")
audit_published_fragrance_pages()
def audit_price_alert_forms():
    """Each product /fragrance/ page carries one self-contained alert form.

    Alias redirects stay a short moved-page notice. The weekly newsletter keeps
    its own ids, so a bottle page that also has that signup must not repeat them.
    """
    seen=0
    id_re=re.compile(r'\sid="([^"]+)"')
    for rel, d in FRAGRANCE_PAGES:
        if rel in FRAG_ALIAS_RELS:
            continue
        path=f"{OUT}/{rel}"
        if not os.path.isfile(path):
            raise SystemExit(f"{rel}: fragrance page is missing")
        text=open(path, encoding="utf-8").read()
        ids=id_re.findall(text)
        dup=sorted({i for i in ids if ids.count(i)>1})
        if dup:
            raise SystemExit(f"{rel}: duplicate ids {', '.join(dup[:8])}")
        if text.count('id="price-alert-form"')!=1:
            raise SystemExit(f"{rel}: expected one price-drop alert form")
        if ALERT_BREVO_URL not in text:
            raise SystemExit(f"{rel}: alert form is not posting to the price-drop Brevo form")
        bottle=alert_bottle_key(d)
        if f'name="ALERT_BOTTLE" id="price-alert-bottle" value="{e(bottle)}"' not in text:
            raise SystemExit(f"{rel}: ALERT_BOTTLE is not {bottle}")
        if 'name="EMAIL"' not in text or 'id="price-alert-email"' not in text:
            raise SystemExit(f"{rel}: alert email field is missing")
        if 'name="ALERT_TARGET"' not in text or 'id="price-alert-target"' not in text:
            raise SystemExit(f"{rel}: alert target field is missing")
        if 'name="email_address_check"' not in text or 'name="locale" value="en"' not in text:
            raise SystemExit(f"{rel}: alert honeypot or locale is missing")
        priced=("more than 72 hours old, so it is not listed" not in text
                and "did not list a price" not in text
                and _price_of(d) is not None)
        target=alert_target_default(_price_of(d)) if priced else None
        if target is not None:
            if f'id="price-alert-target" min="1" step="1" inputmode="numeric" required value="{target}"' not in text:
                raise SystemExit(f"{rel}: default alert target is not ${target}")
        if 'id="sib-form"' in text:
            if text.count('id="sib-form"')!=1 or text.count('id="EMAIL"')!=1:
                raise SystemExit(f"{rel}: weekly newsletter ids collided with the alert form")
            if BREVO_URL not in text:
                raise SystemExit(f"{rel}: weekly newsletter form lost its Brevo action")
        seen+=1
    home=open(f"{OUT}/index.html", encoding="utf-8").read()
    if "price-alert-form" in home or ALERT_BREVO_URL in home:
        raise SystemExit("homepage picked up the per-bottle alert form")
    print(f"price-drop alerts: {seen} fragrance pages, unique ids, weekly newsletter unchanged")
audit_price_alert_forms()
def audit_rm20():
    """Price-history badges. A missing badge is allowed. A forbidden claim is not."""
    import price_history
    price_history._self_check()
    home=open(f"{OUT}/index.html", encoding="utf-8").read()
    drops=RM20.get("drops") or []
    block=home.split("id='todays-drops'", 1)[1][:4000] if "id='todays-drops'" in home else ""
    if drops and not block:
        raise SystemExit("today's drops were computed but the homepage row was not written")
    if not drops and "id='todays-drops'" in home:
        raise SystemExit("homepage rendered today's drops when none qualified")
    for r in drops:
        price=f"${r['price']:.2f}"
        if price not in block:
            raise SystemExit(f"today's drops is missing {r['deal'].get('id')} at {price}")
        if "lowest ever" in block.lower():
            raise SystemExit("today's drops uses a lowest-ever claim")
    bad=[]
    for dirpath, _, files in os.walk(OUT):
        for fn in files:
            if not fn.endswith(".html"): continue
            text=open(os.path.join(dirpath, fn), encoding="utf-8").read()
            if "lowest ever" in text.lower():
                bad.append(os.path.relpath(os.path.join(dirpath, fn), OUT))
    if bad:
        raise SystemExit(f"lowest-ever claim on {bad[:5]}")
    sample=next((d for d in deals if d.get("brand") and d.get("name")), None)
    if sample:
        rel=f"fragrance/{frag_slug(sample)}/index.html"
        if os.path.isfile(f"{OUT}/{rel}"):
            # Removing the series must not be required for the page to exist.
            print(f"rm-20: {rel} still built with history optional")
    print(f"rm-20: {len(RM20.get('lows') or [])} bottles at a recorded low, {len(drops)} today's drops")
audit_rm20()
def audit_channel_js():
    """The click stamp is on every page. Static CJ sids stay the page sid; the script adds the channel."""
    js_path=f"{OUT}/channel.js"
    if not os.path.isfile(js_path):
        raise SystemExit("channel.js was not copied into the site")
    js=open(js_path, encoding="utf-8").read()
    if "clickref" not in js or "fitSid" not in js:
        raise SystemExit("channel.js is missing the sid or clickref stamp")
    pages=0
    for dirpath, _, files in os.walk(OUT):
        for fn in files:
            if not fn.endswith(".html"): continue
            text=open(os.path.join(dirpath, fn), encoding="utf-8").read()
            rel=os.path.relpath(os.path.join(dirpath, fn), OUT)
            stamp=f'<script src="{PREFIX}/channel.js" defer></script>'
            n=text.count(stamp)
            if n!=1:
                raise SystemExit(f"{rel}: expected channel.js defer once, found {n}")
            head=text.split("</head>",1)[0]
            if stamp not in head:
                raise SystemExit(f"{rel}: channel.js defer is missing from <head>")
            pages+=1
            if 'rel="nofollow sponsored noopener"' not in text and "rel='nofollow sponsored noopener'" not in text:
                if "anrdoezrs.net" in text or "awin1.com" in text or "tkqlhce.com" in text:
                    raise SystemExit(f"{rel}: sponsored rel missing beside an affiliate link")
    if pages<10:
        raise SystemExit("channel.js audit saw too few pages")
    print(f"channel.js: {pages} pages load the click stamp")
audit_channel_js()
def audit_hott_coupon():
    """The reader code sits beside HottPerfume offers. It is not a new price."""
    import hott_coupon
    coupon=hott_coupon.load()
    if not coupon:
        for dirpath, _, files in os.walk(OUT):
            if "index.html" not in files:
                continue
            path=os.path.join(dirpath, "index.html")
            rel=os.path.relpath(path, OUT).replace("\\","/")
            text=open(path, encoding="utf-8").read()
            main=text.split("<main>",1)[-1].split("</main>",1)[0] if "<main>" in text else text
            if "SCENTDEALS" in main or "GIFT26" in main or "class='hp-code'" in main or "hp-banner" in main:
                raise SystemExit(f"{rel}: coupon switch is off but the reader-code callout is still on the page")
            if "before code" in main or "before this code" in main:
                raise SystemExit(f"{rel}: coupon switch is off but before-code wording is still on the page")
            if "G-XKR2Q2MGNY" not in text:
                raise SystemExit(f"{rel}: GA4 tag is missing")
        js=open(f"{OUT}/channel.js", encoding="utf-8").read()
        if "clickref" not in js or "isAwin" not in js:
            raise SystemExit("channel.js lost the Awin clickref stamp")
        print("hott coupon: switch is off, callout omitted")
        return
    code=coupon.get("code")
    if code!="GIFT26" or coupon.get("terms")!="Extra 10% off orders of $50 or more":
        raise SystemExit(f"HottPerfume coupon config drifted: {coupon}")
    if coupon.get("ends"):
        raise SystemExit("GIFT26 has no listed expiry; do not invent an ends date")
    home=open(f"{OUT}/index.html", encoding="utf-8").read()
    if "hp-banner" not in home or code not in home or "extra 10% off orders of $50 or more" not in home:
        raise SystemExit("homepage is missing the HottPerfume coupon line")
    banner=home.split("hp-banner",1)[1][:800].lower()
    if "stack" in banner:
        raise SystemExit("homepage coupon line claims the code stacks")
    if "SCENTDEALS" in home:
        raise SystemExit("homepage still shows the ended SCENTDEALS code")
    guide=open(f"{OUT}/guides/fragranceshop-vs-fragrancenet-vs-perfumania/index.html", encoding="utf-8").read()
    if f"code {code}" not in guide or "orders of $50 or more" not in guide or "does not calculate a price after the code" not in guide:
        raise SystemExit("store comparison is missing the HottPerfume reader code")
    sample=next((d for d in deals if d.get("id")=="fs-ch-good-girl-edp-2-7" and d.get("retailer")=="HottPerfume"), None)
    if not sample:
        sample=next((d for d in deals if d.get("retailer")=="HottPerfume" and float(d.get("price") or 0)>=50), None)
    if not sample:
        raise SystemExit("no HottPerfume buy button at $50 or more")
    rel=f"fragrance/{frag_slug(sample)}/index.html"
    text=open(f"{OUT}/{rel}", encoding="utf-8").read()
    if "Buy at HottPerfume" not in text or "before code" not in text or "Orders of $50 or more" not in text:
        raise SystemExit(f"{rel}: missing the coupon note beside the HottPerfume button")
    if 'rel="nofollow sponsored noopener"' not in text or "awinmid=87957" not in text or "awin1.com/cread.php" not in text:
        raise SystemExit(f"{rel}: HottPerfume link lost the sponsored rel or the Awin ids")
    if f"${float(sample['price']):.2f}" not in text:
        raise SystemExit(f"{rel}: live HottPerfume price is missing")
    chip=text.split("class='hp-code'",1)[1][:420]
    after=f"${round(float(sample['price'])*0.9, 2):.2f}"
    if after in chip or "stack" in chip.lower():
        raise SystemExit(f"{rel}: coupon note prints an after-code price or a stack claim")
    second=None
    hp=None
    for d in deals:
        if d.get("retailer") in (None, "HottPerfume"):
            continue
        cand=next((c for c in (d.get("comps") or []) if isinstance(c, dict) and c.get("retailer")=="HottPerfume"), None)
        if cand and 0<float(cand["price"])-float(d["price"])<=max(2, float(d["price"])*0.05):
            second=d
            hp=cand
            break
    if second is None:
        print("hott coupon: no slightly-higher HottPerfume case in today's data, second-case assertions skipped")
    else:
        srel=f"fragrance/{frag_slug(second)}/index.html"
        spage=open(f"{OUT}/{srel}", encoding="utf-8").read()
        if f"Buy at {second['retailer']}" not in spage or code not in spage or "before code" not in spage:
            raise SystemExit(f"{srel}: slightly higher HottPerfume price is missing the coupon note")
        if f"${float(second['price']):.2f}" not in spage:
            raise SystemExit(f"{srel}: the cheaper store's live price is missing")
    pins=json.load(open(os.path.join(ROOT, "data", "pin_posts.json"), encoding="utf-8"))
    for post in pins.get("posts") or []:
        cap=post.get("caption") or ""
        store=hott_coupon.retailer_for_page(post.get("page") or "")
        if store=="HottPerfume":
            if code not in cap or "orders of $50 or more" not in cap or "before the code" not in cap:
                raise SystemExit(f"pin caption missing the code for {post.get('page')}")
        elif code in cap or "SCENTDEALS" in cap:
            raise SystemExit(f"pin caption has the code on a {store or 'non-HottPerfume'} pin ({post.get('page')})")
    js=open(f"{OUT}/channel.js", encoding="utf-8").read()
    if "clickref" not in js or "isAwin" not in js:
        raise SystemExit("channel.js lost the Awin clickref stamp")
    hub_checked=0
    for dirpath, _, files in os.walk(OUT):
        if "index.html" not in files:
            continue
        path=os.path.join(dirpath, "index.html")
        rel=os.path.relpath(path, OUT).replace("\\","/")
        text=open(path, encoding="utf-8").read()
        main=text.split("<main>",1)[-1].split("</main>",1)[0] if "<main>" in text else text
        if not _body_lists_hott_deal(main):
            continue
        if code not in main or "class='hp-code'" not in main:
            raise SystemExit(f"{rel}: HottPerfume deal is missing the {code} callout")
        if "SCENTDEALS" in main:
            raise SystemExit(f"{rel}: ended SCENTDEALS code is still on the page")
        chip=main.split("class='hp-code'",1)[1].split("</p>",1)[0].lower()
        if "stack" in chip:
            raise SystemExit(f"{rel}: coupon callout claims the code stacks")
        if "before this code" not in chip and "before this code" not in main.lower():
            raise SystemExit(f"{rel}: coupon callout does not say the price is before the code")
        if "G-XKR2Q2MGNY" not in text:
            raise SystemExit(f"{rel}: GA4 tag is missing")
        hub_checked+=1
    if hub_checked<1:
        raise SystemExit("hott coupon audit found no HottPerfume deal pages")
    for rel in (
        "giorgio-armani-stronger-with-you-deals/index.html",
        "yves-saint-laurent-black-opium-deals/index.html",
        "vs/index.html",
    ):
        path=os.path.join(OUT, rel)
        if not os.path.isfile(path):
            raise SystemExit(f"{rel}: expected hub page is missing")
        text=open(path, encoding="utf-8").read()
        main=text.split("<main>",1)[-1].split("</main>",1)[0]
        if "at HottPerfume" in main and (code not in main or "class='hp-code'" not in main):
            raise SystemExit(f"{rel}: hub lists a HottPerfume deal without the {code} callout")
        if 'rel="nofollow sponsored noopener"' not in text and "Buy at " in main:
            raise SystemExit(f"{rel}: sponsored rel missing")
        if "clickref=nojs-" not in text and "sid=" not in text and "Buy at " in main:
            raise SystemExit(f"{rel}: affiliate sid or Awin clickref missing")
    coupons=open(f"{OUT}/coupons/index.html", encoding="utf-8").read()
    if 'content="noindex' in coupons.split("</head>",1)[0]:
        raise SystemExit("/coupons/ is still noindex while GIFT26 is live")
    if code not in coupons or "Extra 10% off orders of $50 or more" not in coupons:
        raise SystemExit("/coupons/ is missing the live HottPerfume code")
    sitemap=open(f"{OUT}/sitemap.xml", encoding="utf-8").read()
    if f"{BASE}{PREFIX}/coupons/" not in sitemap:
        raise SystemExit("/coupons/ is missing from sitemap.xml while a code is live")
    for rel in ("boxing-day-fragrance-deals/index.html", "after-christmas-fragrance-deals/index.html"):
        text=open(f"{OUT}/{rel}", encoding="utf-8").read()
        if code not in text or "extra 10% off $50+" not in text.lower():
            raise SystemExit(f"{rel}: missing the live HottPerfume code")
        le_parfum=BYID.get("fs-jpg-le-male-le-parfum-4-2")
        hp=_hott_store_price(le_parfum) if le_parfum else None
        after=_after_coupon_price(hp, coupon) if hp is not None else None
        if after is not None and f"${after:.2f}" not in text:
            raise SystemExit(f"{rel}: missing the Le Male Le Parfum after-code price")
        if "SCENTDEALS" in text:
            raise SystemExit(f"{rel}: ended SCENTDEALS code is still on the page")
    print(f"hott coupon: {_HP_MAIN_BEFORE} stored as retailer, {_HP_MAIN_AFTER} buy buttons, {len(HP_ONLY_PAGES)} catalog-only pages, {hub_checked} deal pages with the callout")
audit_hott_coupon()
def _buy_disclosure(rel, text):
    """The one-line disclosure sits after the title and directly above the first Buy button."""
    main=text.split("<main>",1)[1].split("</main>",1)[0]
    day=f"{upd:%b %-d, %Y}"
    sentence="We may earn a commission when you buy through our links."
    at=main.find(sentence)
    if at<0:
        raise SystemExit(f"{rel}: disclosure is not in the page body")
    if f"Prices checked {day}." not in main[at:at+280]:
        raise SystemExit(f"{rel}: disclosure is missing the checked date")
    btn=_BUY_BTN.search(main)
    if not btn or not (at < btn.start() < at+320):
        raise SystemExit(f"{rel}: disclosure is not directly above the first Buy button")
    h1=main.find("<h1")
    if 0<=h1<at:
        return
    if h1<0:
        return
    raise SystemExit(f"{rel}: disclosure is above the title")
def audit_disclosure_and_mix():
    """Disclosure above the first Buy. Savings badge and the reader code stay above the fold when that store is already cheapest."""
    footer="some links may earn us a commission at no cost to you"
    checked=0
    for rel in ("index.html","best-sellers/index.html"):
        text=open(f"{OUT}/{rel}", encoding="utf-8").read()
        _buy_disclosure(rel, text)
        if footer not in text.split("</main>",1)[-1]:
            raise SystemExit(f"{rel}: footer disclosure was removed")
        if 'rel="nofollow sponsored noopener"' not in text:
            raise SystemExit(f"{rel}: sponsored rel missing")
        checked+=1
    sample=next((d for d in deals if mix_deal(d) and d.get("retailer")=="HottPerfume" and savings_badge(d)), None)
    eco=next((d for d in deals if mix_deal(d) and d.get("retailer")=="eCosmetics" and savings_badge(d)), None)
    if sample:
        rel=f"fragrance/{frag_slug(sample)}/index.html"
        text=open(f"{OUT}/{rel}", encoding="utf-8").read()
        main=text.split("<main>",1)[1]
        lead=main.split("<div class='lead-offer'>",1)[-1].split("</div>",1)[0]
        _buy_disclosure(rel, text)
        if "badge" not in lead or f"${float(sample['price']):.2f}" not in lead:
            raise SystemExit(f"{rel}: HottPerfume lead is missing the savings badge")
        live_code=(_hott_coupon() or {}).get("code") or ""
        if live_code and live_code not in lead:
            raise SystemExit(f"{rel}: HottPerfume lead is missing the code pill")
        if not live_code and ("SCENTDEALS" in lead or "GIFT26" in lead):
            raise SystemExit(f"{rel}: coupon switch is off but the lead still shows a reader code")
        if f"${round(float(sample['price'])*0.9, 2):.2f}" in lead:
            raise SystemExit(f"{rel}: lead prints a price after the code")
        checked+=1
    home=open(f"{OUT}/index.html", encoding="utf-8").read()
    best=open(f"{OUT}/best-sellers/index.html", encoding="utf-8").read()
    if any(mix_deal(d) for d in deals):
        for rel, text in (("index.html", home), ("best-sellers/index.html", best)):
            if "id='mix-deals'" not in text.split('<article class="card">',1)[0] and "id='mix-deals'" not in text.split("<article class='card'>",1)[0]:
                raise SystemExit(f"{rel}: lowest HottPerfume or eCosmetics deals are not above the cards")
            block=text.split("id='mix-deals'",1)[1].split("</div></div>",1)[0]
            if "Buy at " not in block or "$" not in block:
                raise SystemExit(f"{rel}: mix row is missing a checked price or a Buy button")
            live_code=(_hott_coupon() or {}).get("code") or ""
            if live_code and any(mix_deal(d) and d.get("retailer")=="HottPerfume" and d.get("id") not in (None,) for d in deals) and live_code not in block and "HottPerfume" in block:
                raise SystemExit(f"{rel}: HottPerfume mix card is missing the code pill")
            if not live_code and ("SCENTDEALS" in block or "GIFT26" in block):
                raise SystemExit(f"{rel}: coupon switch is off but the mix card still shows a reader code")
            if "class='badge'" not in block and "class=\"badge\"" not in block:
                raise SystemExit(f"{rel}: mix row is missing the savings badge")
    deal_page=next((rel for rel in (
        "best/le-male-elixir-deal/index.html",
        "jean-paul-gaultier-le-male-deals/index.html",
    ) if os.path.isfile(f"{OUT}/{rel}")), None)
    if deal_page:
        text=open(f"{OUT}/{deal_page}", encoding="utf-8").read()
        _buy_disclosure(deal_page, text)
        checked+=1
    if eco:
        print(f"commission mix: eCosmetics lowest includes {eco.get('id')} at ${float(eco['price']):.2f}")
    print(f"buy disclosure: {checked} checked pages, line sits above the first Buy, footer disclosure kept")
audit_disclosure_and_mix()
_TRACKED_HREF=re.compile(
    r"anrdoezrs\.net|jdoqocy\.com|tkqlhce\.com|dpbolvw\.net|kqzyfj\.com|emjcd\.com|awin1\.com|linksynergy\.com|click-101905413-",
    re.I,
)
_PRODUCT_HOST=re.compile(r"(^|\.)(fragranceshop|hottperfume|fragrancenet|perfumania|ecosmetics)\.com$", re.I)
_CTA_TEXT=re.compile(r"^(buy\b|check current price|check today's price)", re.I)
def _anchor_bits(text):
    found=[]
    for attrs, inner in re.findall(r"<a\b([^>]*)>(.*?)</a>", text, re.I|re.S):
        href_m=re.search(r"""href\s*=\s*(?:"([^"]*)"|'([^']*)')""", attrs, re.I)
        href=html.unescape((href_m.group(1) or href_m.group(2) or "") if href_m else "")
        label=html.unescape(re.sub(r"<[^>]+>", "", inner))
        label=re.sub(r"\s+", " ", label).strip()
        found.append((href, label))
    return found
def _href_tracked(href):
    if not href:
        return False
    if _TRACKED_HREF.search(href):
        return True
    return links.is_tracking_url(href)
def audit_tracked_product_links():
    """Every bottle page has a tracked Buy or check-price link. A plain merchant product href is an error.

    A winner with 2 or more orders that is out of stock or has no price is printed. That warning does not stop the build.
    """
    js_path=f"{OUT}/channel.js"
    if not os.path.isfile(js_path) or os.path.getsize(js_path)<100:
        raise SystemExit("channel.js was not built")
    untracked=[]
    bottles=0
    bare=0
    for dirpath, _, files in os.walk(OUT):
        for fn in files:
            if not fn.endswith(".html"):
                continue
            path=os.path.join(dirpath, fn)
            rel=os.path.relpath(path, OUT).replace(os.sep, "/")
            text=open(path, encoding="utf-8").read()
            anchors=_anchor_bits(text)
            tracked_cta=False
            for href, label in anchors:
                if not _CTA_TEXT.search(label):
                    continue
                host=(urllib.parse.urlparse(href).hostname or "") if href.startswith(("http://","https://")) else ""
                product=_PRODUCT_HOST.search(host) is not None or "/product/" in href
                if _href_tracked(href):
                    tracked_cta=True
                    continue
                if product or href.startswith(("http://","https://")):
                    untracked.append(f"{rel}: {label[:60]} -> {href[:140]}")
            if rel.startswith("fragrance/") and rel.endswith("/index.html") and rel.count("/")==2 and rel not in FRAG_ALIAS_RELS:
                bottles+=1
                if not tracked_cta:
                    bare+=1
                    untracked.append(f"{rel}: no tracked Buy or check-price link")
    if untracked:
        for line in untracked[:40]:
            print("UNTRACKED", line)
        raise SystemExit(f"{len(untracked)} untracked product links")
    print(f"tracked product links: {bottles} bottle pages, 0 untracked Buy or check-price links")
    try:
        winners=json.load(open(os.path.join(ROOT, "data", "winners.json"), encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        print("WARNING: winners.json could not be read; top-seller stock was not checked")
        return
    warned=0
    for row in winners.get("winners") or []:
        if not isinstance(row, dict):
            continue
        orders=row.get("orders")
        if not isinstance(orders, int):
            orders=row.get("orders_group_count") if isinstance(row.get("orders_group_count"), int) else 0
        if orders<2:
            continue
        slug_s=row.get("slug") or ""
        sku=row.get("sku") or ""
        if not slug_s:
            print(f"WARNING: winner {sku} has {orders} orders and no bottle page slug")
            warned+=1
            continue
        page_path=f"{OUT}/fragrance/{slug_s}/index.html"
        if not os.path.isfile(page_path):
            print(f"WARNING: winner {sku} ({slug_s}, {orders} orders) has no bottle page")
            warned+=1
            continue
        page=open(page_path, encoding="utf-8").read()
        priced="product:price:amount" in page or "class='price'" in page or 'class="price"' in page
        oos="Currently out of stock at FragranceShop" in page
        missing="did not list a price" in page or "more than 72 hours old, so it is not listed" in page
        if oos or missing or not priced:
            why="out of stock at FragranceShop" if oos else "no current price on the bottle page"
            print(f"WARNING: winner {sku} ({slug_s}, {orders} orders) {why}")
            warned+=1
    if warned:
        print(f"WARNING: {warned} top-selling bottles are out of stock or missing a price")
    else:
        print("winners: every bottle with 2 or more orders still has a price on its page")
audit_tracked_product_links()
def audit_title_prices():
    """Title, meta, and h1 use the same price as that page's Buy button.

    The button price is the row after the merchant rule. The h1 used to drop it:
    seller headings fell back to a bare name past 60 characters, and a sold
    bottle outside a seller line printed the name only. The title was still
    formatted from that same row, so a heading could disagree with the button.
    A missing or stale row has no price in the title or the h1. A comparison
    store may appear later in the meta; the first price is the button price.
    """
    price_re=re.compile(r"\$([0-9]{1,4}(?:,[0-9]{3})*\.[0-9]{2})")
    bad=[]
    seen=0
    for rel, d in FRAGRANCE_PAGES:
        path=f"{OUT}/{rel}"
        if not os.path.isfile(path):
            continue
        text=open(path, encoding="utf-8").read()
        title_m=re.search(r"<title>(.*?)</title>", text, re.S)
        h1_m=re.search(r"<h1>(.*?)</h1>", text, re.S)
        desc_m=re.search(r'<meta name="description" content="([^"]*)"', text)
        if not title_m or not h1_m or not desc_m:
            bad.append(f"{rel}: missing title, h1, or meta")
            continue
        title=html.unescape(title_m.group(1))
        h1=html.unescape(h1_m.group(1))
        desc=html.unescape(desc_m.group(1))
        title_amts=[round(float(raw.replace(",","")), 2) for raw in price_re.findall(title)]
        h1_amts=[round(float(raw.replace(",","")), 2) for raw in price_re.findall(h1)]
        desc_amts=[round(float(raw.replace(",","")), 2) for raw in price_re.findall(desc)]
        row_price=_price_of(d)
        fresh=price_is_current(d.get("checked")) and row_price is not None
        transient=d.get("price_kept")=="transient" and row_price is not None
        if not fresh and not transient:
            if title_amts or h1_amts:
                bad.append(f"{rel}: title or h1 has a price but the row is missing or stale")
            continue
        expect=round(float(row_price), 2)
        seen+=1
        if not title_amts or any(abs(amt-expect)>0.001 for amt in title_amts):
            bad.append(f"{rel}: title {title_amts or title!r} is not the buy button ${expect:.2f}")
        if not h1_amts or any(abs(amt-expect)>0.001 for amt in h1_amts):
            bad.append(f"{rel}: h1 {h1!r} is not the buy button ${expect:.2f}")
        if not desc_amts or abs(desc_amts[0]-expect)>0.001:
            bad.append(f"{rel}: meta {desc_amts[:2]} does not lead with the buy button ${expect:.2f}")
        if "<div class='lead-offer'>" in text:
            lead=text.split("<div class='lead-offer'>",1)[1].split("</div>",1)[0]
        else:
            lead=text.split("<h1>",1)[-1][:900]
        lead_amts=[round(float(raw.replace(",","")), 2) for raw in price_re.findall(lead)]
        if not lead_amts or abs(lead_amts[0]-expect)>0.001:
            bad.append(f"{rel}: lead price {lead_amts[:1]} is not the buy button ${expect:.2f}")
        amount_m=re.search(r'property="product:price:amount" content="([0-9.]+)"', text)
        if amount_m and abs(round(float(amount_m.group(1)), 2)-expect)>0.001:
            bad.append(f"{rel}: product price meta {amount_m.group(1)} is not the buy button ${expect:.2f}")
    if bad:
        for line in bad[:25]:
            print("TITLE PRICE", line)
        raise SystemExit(f"{len(bad)} title, meta, or h1 prices do not match the buy button")
    print(f"title prices: {seen} fragrance title, meta, and h1 prices match the buy button")
audit_title_prices()
def audit_noindex_listings_guard():
    """Every noindex page stays out of sitemap.xml, llms.txt, and feed.xml.

    The gift audits check their own slugs; this is the standing guard for
    the whole built site, so a future noindex page of any kind cannot
    slip into a listing file unnoticed.
    """
    listings={}
    for name in ("sitemap.xml", "llms.txt", "feed.xml"):
        path=f"{OUT}/{name}"
        listings[name]=open(path, encoding="utf-8").read() if os.path.isfile(path) else ""
    bad=[]; checked=0
    for dirpath, _, files in os.walk(OUT):
        for fn in files:
            if not fn.endswith(".html"): continue
            path=os.path.join(dirpath, fn)
            text=open(path, encoding="utf-8").read()
            head=text.split("</head>", 1)[0]
            if 'content="noindex' not in head and "content='noindex" not in head: continue
            checked+=1
            rel=os.path.relpath(path, OUT).replace(os.sep, "/")
            url=f"{BASE}{PREFIX}/" if rel=="index.html" else f"{BASE}{PREFIX}/{rel[:-len('index.html')]}" if rel.endswith("/index.html") else f"{BASE}{PREFIX}/{rel}"
            for name, blob in listings.items():
                if url in blob: bad.append(f"{rel}: noindex page is in {name}")
    if bad:
        for line in bad[:25]: print("NOINDEX GUARD", line)
        raise SystemExit(f"{len(bad)} noindex pages are in a listing file")
    print(f"noindex guard: {checked} noindex pages, none in sitemap.xml, llms.txt, or feed.xml")
audit_noindex_listings_guard()
audit_no_empty_sections()
import redirects as _redirects
_redirects.write_redirects(OUT, BASE, PREFIX)
audit_channel_js()
import subprocess, sys
_validator=subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "validate_jsonld.py")])
if _validator.returncode!=0:
    raise SystemExit("JSON-LD validation failed")
