#!/usr/bin/env python3
"""Live FragranceShop prices for products we already track.

FragranceShop is WooCommerce. Per-size prices come from the public Store API
(a variation is one sealed size). Direct requests often meet a Cloudflare
challenge (403); we retry with backoff, then read the same JSON through a
browser reader. Testers, unboxed bottles, oils and body products are ignored.
Nothing here estimates a price: a miss stays Perfumania-only.
"""
import json, os, re, time, urllib.parse, urllib.request, urllib.error, sys
import links

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STORE = "https://www.fragranceshop.com"
API = STORE + "/wp-json/wc/store/v1/products"
UA = "Mozilla/5.0 (compatible; ScentDealsDailyBot/1.0; +https://scentdealsdaily.com)"
PAUSE = float(os.environ.get("FS_PAUSE", "3.2"))  # jina free tier is ~20/min; direct calls are faster
JINA = "https://r.jina.ai/"
RETAILER = "FragranceShop"

# Variation labels we will not price. Sealed retail fragrance sprays only.
_BLOCK = re.compile(
    r"tester|\bunboxed\b|un-boxed|without box|no box|\boil\b|roll-?on|deodorant|"
    r"lotion|\bbalm\b|shower|body cream|body wash|\bsoap\b|gift set|coffret|\bset\b|"
    r"\bsample\b|\bvial\b|decant|aftershave|after shave|after-shave|body spray|"
    r"hair mist|body mist|miniature|\bmini\b|\bsplash\b",
    re.I,
)
_GENERIC = {
    "eau", "de", "toilette", "parfum", "perfume", "cologne", "spray", "for", "men", "man",
    "mens", "men's", "women", "woman", "womens", "women's", "by", "the", "a", "an", "of",
    "oz", "fragrance", "unisex", "edt", "edp", "edc", "pour", "homme", "femme", "new",
    "ml", "and", "in", "le", "la", "el", "du", "des", "scent",
}
# Extra words that mean a different fragrance when only one side has them.
_FLANKER = {
    "absolu", "absolute", "absolue", "air", "blossom", "coral", "elixir", "extreme",
    "flame", "fresh", "gold", "intense", "intensely", "legend", "light", "night",
    "noir", "oud", "parfum", "profondo", "profumo", "sport", "summer", "tonic",
    "unlimited", "winter", "elixir", "fantasy", "neroli", "wood",
}


def _log(msg):
    print(msg, file=sys.stderr)


STATS = {"transient": 0, "total": 0}
# Deal and gift ids priced from a live store response this run.
LIVE = set()
# Last result for a store API URL: ok, missing, oos, or transient (403 / 429 / 5xx).
OUTCOMES = {}


def _circuit():
    """The refresh run's per-host circuit. One object shared with refresh.py."""
    import refresh
    return refresh.HOSTS


def retry_wait(attempt, retry_after=None):
    """Seconds to wait before another try. Retry-After wins. Otherwise 4, 8, 16, 32, 60."""
    if retry_after is not None:
        try:
            return min(60.0, float(retry_after))
        except (TypeError, ValueError):
            pass
    try:
        step = int(attempt)
    except (TypeError, ValueError):
        step = 0
    if step < 0:
        step = 0
    return float(min(60, 4 * 2 ** step))


class Client:
    """GET JSON with the same backoff shape as the Perfumania fetcher."""

    def __init__(self):
        self.transient = 0
        self.total = 0
        self._next = 0.0
        self._cache = {}

    def _wait(self):
        d = self._next - time.time()
        if d > 0:
            time.sleep(d)

    def _pace(self, seconds):
        self._next = time.time() + seconds

    def _fail(self, url, last, hosts):
        if not hosts.blocked(url):
            _log(f"  ! fs failed {url} ({last})")
        self.transient += 1
        STATS["transient"] += 1
        OUTCOMES[url] = "transient"
        self._pace(0.4)
        return None

    def get_json(self, url, tries=6):
        hosts = _circuit()
        safe = links.safe_request_url(url)
        if not safe:
            _log("  ! fs refused affiliate tracking url (not requested)")
            return None
        url = safe
        if url in self._cache:
            return self._cache[url]
        self.total += 1
        STATS["total"] += 1
        if hosts.blocked(url):
            self.transient += 1
            STATS["transient"] += 1
            OUTCOMES[url] = "transient"
            return None
        self._wait()
        last = None
        for i in range(tries):
            if hosts.blocked(url):
                break
            timeout = 25
            if hosts.failing(url):
                timeout = hosts.remaining(url)
                if timeout <= 1:
                    hosts.note_time(url)
                    break
                timeout = min(25, timeout)
            body, code, wait = self._direct(url, timeout=timeout)
            if body is not None:
                self._pace(0.4)
                self._cache[url] = body
                OUTCOMES[url] = "ok"
                hosts.note_ok(url)
                return body
            if code == 404:
                _log(f"  ! fs 404 {url}")
                self._pace(0.4)
                self._cache[url] = None
                OUTCOMES[url] = "missing"
                return None
            if code in (401, 403):
                hosts.note_auth(url, code)
            else:
                hosts.begin_failure(url)
                hosts.note_time(url)
            if hosts.blocked(url):
                break
            # Cloudflare often answers 403. One reader pass, then backoff. A success clears the streak.
            if code in (403, None) and i in (0, 2, 4) and not hosts.blocked(JINA):
                parsed, status, ra = self._via_reader(url, hosts)
                if parsed is not None:
                    self._pace(PAUSE)
                    self._cache[url] = parsed
                    OUTCOMES[url] = "ok"
                    hosts.note_ok(url)
                    hosts.note_ok(JINA)
                    return parsed
                if status in (401, 403):
                    hosts.note_auth(JINA, status)
                elif status is not None:
                    hosts.begin_failure(JINA)
                    hosts.note_time(JINA)
                if status == 429 and ra is not None:
                    wait = ra
                last = status or code
            if hosts.blocked(url):
                break
            if code in (401, 403, 429, 500, 502, 503, 504, None) and i < tries - 1:
                w = hosts.allow_wait(url, retry_wait(i, wait))
                if w <= 0:
                    break
                _log(f"  ~ fs {code} retry in {w:.0f}s")
                time.sleep(w)
                hosts.slept(url, w)
                last = code
                continue
            last = code
            break
        return self._fail(url, last, hosts)

    def _direct(self, url, timeout=25):
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                raw = r.read()
                if _challenged(raw):
                    return None, 403, None
                return json.loads(raw.decode("utf-8")), r.status, None
        except urllib.error.HTTPError as e:
            ra = e.headers.get("Retry-After") if e.headers else None
            wait = float(ra) if ra and str(ra).replace(".", "", 1).isdigit() else None
            return None, e.code, wait
        except Exception as e:
            _log(f"  ! fs direct {e}")
            return None, None, None

    def _via_reader(self, url, hosts=None):
        hosts = hosts or _circuit()
        if hosts.blocked(JINA):
            return None, 403, None
        timeout = 70
        if hosts.failing(JINA):
            timeout = hosts.remaining(JINA)
            if timeout <= 1:
                hosts.note_time(JINA)
                return None, 403, None
            timeout = min(70, timeout)
        req = urllib.request.Request(
            JINA + url,
            headers={"User-Agent": UA, "Accept": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                raw = r.read().decode("utf-8", "replace")
                ra = r.headers.get("Retry-After")
                wait = float(ra) if ra and str(ra).replace(".", "", 1).isdigit() else None
                rem = r.headers.get("x-ratelimit-remaining") or ""
                if rem.startswith("0"):
                    self._pace(max(PAUSE, 15))
                return _reader_json(raw), r.status, wait
        except urllib.error.HTTPError as e:
            ra = e.headers.get("Retry-After") if e.headers else None
            wait = float(ra) if ra and str(ra).replace(".", "", 1).isdigit() else None
            _log(f"  ! fs reader {e.code} {url.split('?',1)[0][-48:]}")
            return None, e.code, wait
        except Exception as e:
            _log(f"  ! fs reader {e}")
            return None, None, None


def _challenged(raw):
    head = raw[:800].lower()
    return b"just a moment" in head or b"cf-challenge" in head or b"cdn-cgi/challenge" in head


def _reader_json(raw):
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return None
    if isinstance(data, list) or (isinstance(data, dict) and "id" in data and "prices" in data):
        return data
    content = ""
    if isinstance(data, dict):
        inner = data.get("data") if isinstance(data.get("data"), dict) else data
        content = (inner or {}).get("content") or (inner or {}).get("text") or ""
    text = content.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1].rsplit("```", 1)[0].strip()
    # reader sometimes prepends a title line
    start = min((i for i in (text.find("["), text.find("{")) if i >= 0), default=-1)
    if start < 0:
        return None
    try:
        return json.loads(text[start:])
    except json.JSONDecodeError:
        return None


def money(prices):
    """Store API amounts are minor units (cents) as strings."""
    if not prices:
        return None, None
    unit = int(prices.get("currency_minor_unit") or 2)
    scale = 10 ** unit
    code = (prices.get("currency_code") or "USD").upper()
    if code != "USD":
        return None, None

    def conv(key):
        v = prices.get(key)
        if v in (None, "", "0", 0):
            return None
        try:
            return round(int(v) / scale, 2)
        except (TypeError, ValueError):
            return None

    price = conv("price")
    regular = conv("regular_price")
    if price is None:
        return None, None
    if regular is None or regular < price:
        regular = price
    return price, regular


_ITEM_SKU = re.compile(r"^(?:FS|FL)\d+$", re.I)


def payload_sku(raw):
    """Product SKU already on the variation, as CJ writes it (FS191154, FL608).

    Empty when the payload has no FS/FL sku. Does not invent one from the name.
    """
    sku = str((raw or {}).get("sku") or "").strip().upper()
    if _ITEM_SKU.fullmatch(sku):
        return sku
    return ""


def size_oz(text):
    t = (text or "").lower().replace("–", "-").replace("—", "-")
    m = re.search(r"(\d+)\.(\d+)\s*oz", t)
    if m:
        return round(float(f"{m.group(1)}.{m.group(2)}"), 2)
    m = re.search(r"(\d+)-(\d+)-oz", t)
    if m:
        return round(float(f"{m.group(1)}.{m.group(2)}"), 2)
    m = re.search(r"(\d+)\s*oz", t)
    if m:
        return float(m.group(1))
    return None


def concentration(text):
    t = (text or "").lower().replace("-", " ").replace(".", " ")
    t = re.sub(r"\s+", " ", t)
    # "Eau de Parfum Intense" is its own concentration, not a plain EDP.
    if "eau de parfum intense" in t or re.search(r"\bedp intense\b", t):
        return "edp-intense"
    if "parfum intense" in t:
        return "parfum-intense"
    if "eau de parfum" in t or re.search(r"\bedp\b", t):
        return "edp"
    if "eau de toilette" in t or re.search(r"\bedt\b", t):
        return "edt"
    if "eau de cologne" in t or re.search(r"\bedc\b", t):
        return "edc"
    if "extrait" in t:
        return "extrait"
    if re.search(r"\bparfum\b", t):
        return "parfum"
    return None


def _conc_ok(deal_conc, label, sig):
    got = concentration(label)
    if got == deal_conc:
        return True
    # Perfumania often files an "Intense" flanker under plain Eau de Parfum.
    if "intense" in (sig or []) and {got, deal_conc} == {"edp", "edp-intense"}:
        return True
    return False


def _fold(text):
    import unicodedata
    t = unicodedata.normalize("NFKD", text or "")
    t = "".join(c for c in t if not unicodedata.combining(c))
    return t.lower().replace("&", " and ").replace("no.", " no ")


def _tokens(text):
    t = re.sub(r"[^a-z0-9]+", " ", _fold(text))
    return [w for w in t.split() if w and w not in _GENERIC and w != "no" and not w.isdigit()]


def _brand_tokens(brand):
    b = (brand or "").lower()
    extra = []
    if "calvin klein" in b or b == "ck":
        extra = ["calvin", "klein", "ck"]
    if "jean paul gaultier" in b or b == "jpg":
        extra += ["jean", "paul", "gaultier", "jpg"]
    if "giorgio armani" in b:
        extra += ["giorgio", "armani", "emporio"]
    if "hugo boss" in b or b == "boss":
        extra += ["hugo", "boss"]
    if "paco rabanne" in b or "rabanne" in b:
        extra += ["paco", "rabanne"]
    if "elizabeth arden" in b:
        extra += ["elizabeth", "arden"]
    if "juicy couture" in b:
        extra += ["juicy", "couture"]
    if "tom ford" in b:
        extra += ["tom", "ford"]
    if "billie eilish" in b:
        extra += ["billie", "eilish"]
    if "bvlgari" in b or "bulgari" in b:
        extra += ["bvlgari", "bulgari"]
    if "lanc" in b:
        extra += ["lancome", "lancôme"]
    return set(_tokens(brand)) | set(extra)


_CONC_WORDS = {"parfum", "extrait"}
_GENDER_WORDS = {"men", "man", "mens", "women", "woman", "womens", "femme", "homme", "male", "female", "pour"}


def signature(text, brand, drop_gender=False):
    ban = _brand_tokens(brand) | _CONC_WORDS
    if drop_gender:
        ban |= _GENDER_WORDS
    out = [w for w in _tokens(text) if w not in ban]
    for n in _numbers(text):
        tok = "no" + n
        if tok not in out:
            out.append(tok)
    return out


def _numbers(text):
    return re.findall(r"\bno\s*\.?\s*(\d+)\b", _fold(text))


def identity(deal):
    """Name tokens, plus flankers that live only in the product handle ('wanted by night')."""
    brand = deal.get("brand") or ""
    name = deal.get("name") or deal.get("dupe") or ""
    handle = (deal.get("id") or deal.get("handle") or "").replace("-", " ")
    sig = signature(name, brand, drop_gender=False)
    # 'for women' in a handle is gender, not the fragrance name. Keep real name words
    # like Woman / Pour Homme when they are in the title itself.
    for w in signature(handle, brand, drop_gender=True):
        if w not in sig:
            sig.append(w)
    return sig


def queries_for(deal):
    """A few searches. The brand is often absent from the FragranceShop title."""
    brand = deal.get("brand") or ""
    name = deal.get("name") or deal.get("dupe") or ""
    sig = identity(deal)
    nums = _numbers(f"{name} {(deal.get('id') or deal.get('handle') or '')}")
    qs = []

    def add(q):
        q = re.sub(r"\s+", " ", q or "").strip()
        if q and q.lower() not in [x.lower() for x in qs]:
            qs.append(q)

    add(f"{brand} {name}")
    add(name)
    add(" ".join(sig + [f"no {n}" for n in nums]))
    bl = brand.lower()
    if "calvin klein" in bl:
        add("ck " + " ".join(sig))
    if bl in ("hugo boss", "boss"):
        add("boss " + " ".join(sig))
    if "bvlgari" in bl or "bulgari" in bl:
        add("bulgari " + " ".join(sig))
    if "lanc" in bl:
        add("lancome " + name)
    if "jean paul" in bl:
        add(" ".join(sig))
    return qs[:4]


def _blocked(label):
    return bool(_BLOCK.search(label or ""))


def _gender_ok(deal_gender, product_name):
    if deal_gender in (None, "", "any"):
        return True
    n = _fold(product_name)
    women = bool(re.search(r"\b(women|woman|femme)\b", n))
    men = bool(re.search(r"\b(men|man|homme)\b", n))
    uni = "unisex" in n
    if deal_gender == "women" and men and not women and not uni:
        return False
    if deal_gender == "men" and women and not men and not uni:
        return False
    if deal_gender == "unisex" and (men or women) and not uni:
        # CK One and CK Everyone are unisex; a gendered title is a different bottle
        return False
    return True


def _has_number(name, n):
    folded = _fold(name)
    return n in re.findall(r"\bno\s*\.?\s*(\d+)\b", folded) or f"n {n}" in folded


def _matching_variation(product, conc, oz, sig):
    pname = product.get("name") or ""
    variations = product.get("variations") or []
    if variations:
        for v in variations:
            attrs = v.get("attributes") or []
            label = " ".join(a.get("value") or "" for a in attrs)
            if _blocked(label):
                continue
            if not _conc_ok(conc, label, sig) or size_oz(label) != oz:
                continue
            if not v.get("id"):
                continue
            return label, v["id"]
        return None, None
    if _blocked(pname):
        return None, None
    if _conc_ok(conc, pname, sig) and size_oz(pname) == oz and product.get("id"):
        return pname, product["id"]
    return None, None


def pick_product(deal, products):
    """Return (product, variation label, variation id, reason)."""
    brand = deal.get("brand") or ""
    handle = (deal.get("id") or deal.get("handle") or "").replace("-", " ")
    name = deal.get("name") or deal.get("dupe") or ""
    conc = concentration(f"{deal.get('type') or ''} {name} {handle}")
    oz = size_oz(deal.get("size") or "")
    if oz is None or conc is None:
        return None, None, None, "no size or concentration"
    sig = identity(deal)
    nums = _numbers(f"{name} {handle}")
    cands = []
    for p in products or []:
        if p.get("type") not in (None, "variable", "simple", "variation"):
            continue
        pname = p.get("name") or ""
        if _blocked(pname):
            continue
        if not _gender_ok(deal.get("gender"), pname):
            continue
        psig = signature(pname, brand, drop_gender=False)
        # "Azzaro Cologne" / "Coach for Men" have no name token left after the brand.
        # Only the house namesake (no extra words, no "No. 2") is safe to pair with those.
        if not sig and (signature(pname, brand, drop_gender=True) or _numbers(pname)):
            continue
        if any(w not in psig for w in sig):
            continue
        # a leftover word is a different fragrance (Flora, Profondo, Shock, No.2)
        extra = [w for w in psig if w not in sig and w not in _GENDER_WORDS]
        if extra:
            continue
        if nums and not all(_has_number(pname, n) for n in nums):
            continue
        label, vid = _matching_variation(p, conc, oz, sig)
        if not label:
            continue
        score = abs(len(psig) - len(sig))
        cands.append((score, len(psig), p, label, vid))
    if not cands:
        return None, None, None, "no exact sealed match"
    cands.sort(key=lambda c: (c[0], c[1], c[2].get("name") or ""))
    def sig_key(p):
        return tuple(sorted(signature(p.get("name") or "", brand, drop_gender=True)))
    # Woman vs Femme can share a score with different names. Two listings of one name cannot.
    if len(cands) > 1 and sig_key(cands[0][2]) != sig_key(cands[1][2]) and (cands[0][0], cands[0][1]) == (cands[1][0], cands[1][1]):
        return None, None, None, "ambiguous: " + " | ".join(c[2]["name"] for c in cands[:3])
    best = cands[0]
    return best[2], best[3], best[4], None


def search(client, query):
    q = urllib.parse.urlencode({"search": query, "per_page": 20})
    data = client.get_json(f"{API}?{q}")
    if isinstance(data, dict) and data.get("id"):
        return [data]
    return data if isinstance(data, list) else []


def variation(client, vid):
    url = f"{API}/{int(vid)}"
    data = client.get_json(url)
    if not isinstance(data, dict) or not data.get("prices"):
        return None
    if data.get("is_in_stock") is False or data.get("is_purchasable") is False:
        why = "out of stock" if data.get("is_in_stock") is False else "not purchasable"
        _log(f"  fs {why} {data.get('id')} {(data.get('name') or '')[:48]} {(data.get('variation') or '')[:48]}")
        OUTCOMES[url] = "oos"
        return None
    label = data.get("variation") or data.get("name") or ""
    if _blocked(label) or _blocked(data.get("slug") or ""):
        return None
    price, regular = money(data.get("prices"))
    if price is None:
        return None
    url = (data.get("permalink") or "").split("&add-to-cart")[0]
    # permalink already selects the size; drop an add-to-cart that the API sometimes appends
    url = url.replace("&variation_id=" + str(data.get("id")), "")
    if "add-to-cart" in url:
        url = data.get("permalink") or url
        url = re.sub(r"[&?](variation_id|add-to-cart)=[^&]*", "", url).rstrip("?&")
    if not url.startswith(STORE):
        return None
    offer = {
        "retailer": RETAILER,
        "price": price,
        "was": regular,
        "url": url,
        "in_stock": True,
        "variation": data.get("variation") or "",
        "name": data.get("name") or "",
        "id": data.get("id"),
    }
    sku = payload_sku(data)
    if sku:
        offer["sku"] = sku
    return offer


def lookup(client, deal):
    """Find the same brand, name, concentration and size. None if it isn't reliable."""
    if _circuit().blocked(API):
        return None
    qs = queries_for(deal)
    product = label = vid = why = None
    used = None
    seen = []
    for q in qs:
        if _circuit().blocked(API):
            return None
        products = search(client, q)
        # pages we already considered stay in the pool so a later query can add the right one
        for p in products:
            if all(p.get("id") != s.get("id") for s in seen):
                seen.append(p)
        product, label, vid, why = pick_product(deal, seen)
        used = q
        if product and vid:
            break
        if why and str(why).startswith("ambiguous"):
            break
    if not product or not vid:
        if why and not _circuit().blocked(API):
            _log(f"  fs skip {deal.get('brand')} {deal.get('name')}: {why}")
        return None
    offer = variation(client, vid)
    if not offer:
        return None
    deal_conc = concentration(f"{deal.get('type') or ''} {deal.get('name') or ''} {deal.get('id') or deal.get('handle') or ''}")
    if not _conc_ok(deal_conc, offer.get("variation") or label, identity(deal)):
        return None
    if size_oz(offer.get("variation") or label) != size_oz(deal.get("size") or ""):
        return None
    offer["matched"] = product.get("name")
    offer["query"] = used
    return offer


def _clone_catalog_spec(clone_deal_id):
    """Catalog row for a dupe that points at a FragranceShop deal id."""
    if not clone_deal_id:
        return None
    for item in _catalog_items():
        if isinstance(item, dict) and item.get("id") == clone_deal_id:
            return item
    return None


def dupe_as_deal(d):
    name = d.get("dupe") or ""
    brand = name.split()[0]
    for prefix in ("Ariana Grande", "Al Haramain", "Jean Paul Gaultier", "Club de Nuit"):
        if name.lower().startswith(prefix.lower()):
            brand = prefix
            break
    spec = _clone_catalog_spec(d.get("clone_deal_id"))
    size = d.get("size") or (spec.get("size") if spec else None)
    typ = d.get("type") or (spec.get("type") if spec else "") or ""
    gender = d.get("gender") if d.get("gender") is not None else (spec.get("gender") if spec else None)
    if spec and spec.get("brand"):
        brand = spec.get("brand")
    return {
        "brand": brand,
        "name": name,
        "dupe": name,
        "handle": d.get("handle") or "",
        "id": d.get("handle") or "",
        "size": size,
        "type": typ,
        "gender": gender,
    }


def attach(deals, dupes=None):
    """Add a FragranceShop offer where the exact bottle can be priced. Mutates deals."""
    client = Client()
    matched = 0
    for d in deals:
        offer = lookup(client, d)
        if not offer:
            if not _circuit().blocked(API):
                _log(f"  fs miss {d.get('brand')} {d.get('name')} {d.get('size')}")
            continue
        if d.get("id"):
            LIVE.add(d["id"])
        matched += 1
        _log(f"  fs {d.get('brand')} {d.get('name')} {d.get('size')}: ${offer['price']:.2f} (was ${offer['was']:.2f}) {offer['matched']} / {offer.get('variation')}")
        _apply(d, offer)
    dupe_matched = 0
    for d in dupes or []:
        if not d.get("size") and d.get("seed_size"):
            d["size"]=d.get("seed_size")
        if not d.get("size"):
            continue
        offer = lookup(client, dupe_as_deal(d))
        if not offer:
            if not _circuit().blocked(API):
                _log(f"  fs dupe miss {d.get('dupe')} {d.get('size')}")
            continue
        if d.get("dupe"):
            LIVE.add(d["dupe"])
        dupe_matched += 1
        _log(f"  fs dupe {d.get('dupe')} {d.get('size')}: ${offer['price']:.2f} (was ${offer['was']:.2f}) {offer['matched']}")
        _apply(d, offer)
    _log(f"fragranceshop: {matched}/{len(deals)} deals and {dupe_matched} dupes priced, {client.transient}/{client.total} fetch failures")
    return matched


def _apply(d, offer):
    """Point the deal at the buy-button store and keep the other store as also-at.

    The lower price wins, except when the two affiliate prices are within $2.
    Then the higher-commission store is the buy button. See scripts/merchants.py.
    """
    import merchants
    ours = {
        "retailer": d.get("retailer") or "Perfumania",
        "price": d.get("price"),
        "was": d.get("was"),
        "url": d.get("url"),
        "in_stock": True,
        "checked": d.get("checked"),
    }
    if ours["price"] is None or not ours["url"]:
        primary, other = offer, None
    else:
        chosen = merchants.prefer([
            {"retailer": ours["retailer"], "price": ours["price"], "url": ours["url"], "_src": ours},
            {"retailer": offer["retailer"], "price": offer["price"], "url": offer["url"], "_src": offer},
        ])
        primary = chosen["_src"] if chosen else ours
        other = offer if primary is ours else ours
    comps = [c for c in (d.get("comps") or []) if c.get("retailer") not in (RETAILER, ours["retailer"])]
    # rebuild comps from the two live affiliate offers plus any third-party reference (Ulta, etc.)
    base = []
    for src in (ours, offer):
        if src.get("price") is None or not src.get("url"):
            continue
        base.append({
            "retailer": src["retailer"],
            "price": src["price"],
            "url": src["url"],
            "checked": src.get("checked") or d.get("checked"),
            "in_stock": src.get("in_stock") is not False,
        })
    d["comps"] = base + comps
    d["price"] = round(float(primary["price"]), 2)
    d["retailer"] = primary["retailer"]
    d["url"] = primary["url"]
    # "was" stays the selling store's own compare-at, never a guessed number
    was = primary.get("was")
    if was and float(was) > float(primary["price"]):
        d["was"] = round(float(was), 2)
        if primary["retailer"] == RETAILER:
            d.pop("was_label", None)
        d["pct_off"] = round((1 - float(d["price"]) / float(d["was"])) * 100)
    # If the store's own compare-at is under 15% off, fall back to the highest price another authorized,
    # non-affiliate retailer charges for the same bottle (e.g. Ulta via Muse.ai), labeled as such.
    # refresh.py drops anything still under 15%.
    if (d.get("pct_off") or 0) < 15:
        refs = [c for c in comps if c.get("price") and float(c["price"]) > d["price"]]
        if refs:
            ref = max(refs, key=lambda c: float(c["price"]))
            pct = round((1 - d["price"] / float(ref["price"])) * 100)
            if pct > (d.get("pct_off") or 0):
                d["was"], d["was_label"], d["pct_off"] = round(float(ref["price"]), 2), ref["retailer"], pct
    if other and other.get("price") is not None:
        d["also"] = {
            "retailer": other["retailer"],
            "price": round(float(other["price"]), 2),
            "url": other["url"],
        }
    d["fs"] = {
        "price": offer["price"],
        "was": offer["was"],
        "url": offer["url"],
        "name": offer.get("matched") or offer.get("name"),
        "variation": offer.get("variation"),
    }
    # The photo often stays the other store's file, so the image name has no FS sku.
    # The variation's own sku is still the one CJ recorded. An image sku for a different
    # file is left for attach_image_skus.
    sku = (offer.get("sku") or "").strip().upper()
    if _ITEM_SKU.fullmatch(sku):
        imaged = links.image_sku(d.get("image") or "")
        if not imaged or imaged == sku:
            d["sku"] = sku


def _catalog_items():
    path = os.path.join(ROOT, "data", "fs_catalog.json")
    data = json.load(open(path, encoding="utf-8"))
    items = data.get("items") if isinstance(data, dict) else None
    return items or []


def _pct(price, was):
    if not was or was <= price:
        return 0
    return round((1 - float(price) / float(was)) * 100)


def _store_image(raw):
    images = raw.get("images") if isinstance(raw, dict) else None
    if not images or not isinstance(images, list):
        return ""
    src = (images[0] or {}).get("src") or ""
    if not src.startswith(STORE + "/"):
        return ""
    return src


def _plain_html(raw):
    import html as _html
    text = re.sub(r"<[^>]+>", " ", raw or "")
    return re.sub(r"\s+", " ", _html.unescape(text)).strip()


def _deal_from_variation(spec, client, now):
    """One sealed bottle. Price, compare-at, and photo come from the variation payload."""
    offer = variation(client, spec["vid"])
    if not offer:
        _log(f"  fs catalog miss {spec.get('id')}")
        return None
    url = offer.get("url") or ""
    if spec.get("expect") not in url or not url.startswith(STORE):
        _log(f"  fs catalog url mismatch {spec.get('id')} {url}")
        return None
    if size_oz(offer.get("variation") or "") != size_oz(spec.get("size") or ""):
        _log(f"  fs catalog size mismatch {spec.get('id')} {offer.get('variation')}")
        return None
    raw = client.get_json(f"{API}/{int(spec['vid'])}") or {}
    blob = _fold(f"{offer.get('name') or ''} {_plain_html(raw.get('description') or '')} {url}")
    need = re.sub(r"[^a-z0-9]+", "", (spec.get("text_has") or "").lower())
    if need and need not in re.sub(r"[^a-z0-9]+", "", blob):
        _log(f"  fs catalog text mismatch {spec.get('id')}")
        return None
    price, was = offer.get("price"), offer.get("was")
    pct = _pct(price, was)
    if pct < 15:
        _log(f"  fs catalog {spec.get('id')} only {pct}% off")
        return None
    image = _store_image(raw)
    if not image:
        _log(f"  fs catalog no photo {spec.get('id')}")
        return None
    row = {
        "id": spec["id"],
        "brand": spec["brand"],
        "name": spec["name"],
        "size": spec["size"],
        "type": spec.get("type") or "",
        "gender": spec.get("gender") or "unisex",
        "price": round(float(price), 2),
        "was": round(float(was), 2),
        "pct_off": pct,
        "retailer": RETAILER,
        "url": url,
        "image": image,
        "checked": now,
        "in_stock": True,
        "comps": [{"retailer": RETAILER, "price": round(float(price), 2), "url": url, "checked": now}],
        "fs": {
            "price": round(float(price), 2),
            "was": round(float(was), 2),
            "url": url,
            "name": offer.get("name") or offer.get("matched"),
            "variation": offer.get("variation"),
        },
    }
    if spec.get("url_size"):
        row["url_size"] = True
    # Image file wins when it is already fs######. Otherwise keep the variation's product sku
    # (the 1 Million Lucky photo is a webp and would otherwise stay untagged).
    sku = links.image_sku(image) or payload_sku(raw)
    if sku:
        row["sku"] = sku
    return row


def _gift_from_set(spec, client, now):
    """A boxed set. Testers stay out. The piece list is copied from the product text."""
    data = client.get_json(f"{API}/{int(spec['product'])}")
    if not isinstance(data, dict) or not data.get("prices"):
        _log(f"  fs catalog set miss {spec.get('id')}")
        return None
    if data.get("is_in_stock") is False or data.get("is_purchasable") is False:
        return None
    url = (data.get("permalink") or "").split("?")[0]
    if spec.get("expect") not in url or not url.startswith(STORE):
        _log(f"  fs catalog set url mismatch {spec.get('id')} {url}")
        return None
    title = data.get("name") or ""
    if not re.search(r"\bset\b", title, re.I):
        return None
    if re.search(r"tester|unboxed|\boil\b", title, re.I):
        return None
    price, was = money(data.get("prices"))
    pct = _pct(price, was)
    if price is None or pct < 15:
        _log(f"  fs catalog set {spec.get('id')} only {pct}% off")
        return None
    image = _store_image(data)
    if not image:
        return None
    text = _plain_html(data.get("description") or "")
    contents = ""
    match = re.search(r"includes\s*:?\s*(.+)", text, re.I)
    if match:
        contents = match.group(1).strip(" .")
    size_match = re.search(r"(\d+(?:\.\d+)?)\s*oz", contents or text, re.I)
    size = f"{size_match.group(1)} oz." if size_match else "Gift set"
    row = {
        "id": spec["id"],
        "brand": spec["brand"],
        "name": spec["name"],
        "size": size,
        "type": "Gift Set",
        "gender": spec.get("gender") or "unisex",
        "price": round(float(price), 2),
        "was": round(float(was), 2),
        "pct_off": pct,
        "retailer": RETAILER,
        "url": url,
        "image": image,
        "checked": now,
        "in_stock": True,
        "kind": "set",
        "fs": {"price": round(float(price), 2), "was": round(float(was), 2), "url": url, "name": title},
    }
    if contents:
        row["contents"] = contents
    return row


def catalog_rows(client, now):
    """Live FragranceShop bottles and gift sets listed in data/fs_catalog.json.

    A row is returned only when the store API prices that exact product in USD.
    """
    deals, gifts = [], []
    for spec in _catalog_items():
        if not isinstance(spec, dict) or not spec.get("id"):
            continue
        if _circuit().blocked(API):
            continue
        if spec.get("kind") == "set":
            row = _gift_from_set(spec, client, now)
            if row:
                LIVE.add(row["id"])
                gifts.append(row)
                _log(f"  fs set {row['brand']} {row['name']}: ${row['price']:.2f} (was ${row['was']:.2f})")
            continue
        row = _deal_from_variation(spec, client, now)
        if row:
            LIVE.add(row["id"])
            deals.append(row)
            _log(f"  fs catalog {row['brand']} {row['name']} {row['size']}: ${row['price']:.2f} (was ${row['was']:.2f})")
    _log(f"fragranceshop catalog: {len(deals)} bottles, {len(gifts)} gift sets")
    return deals, gifts


def merge_catalog(deals, gifts, now, client=None):
    """Append catalog rows that are not already in the file. Returns (bottles, sets)."""
    client = client or Client()
    new_deals, new_gifts = catalog_rows(client, now)
    seen_ids = {d.get("id") for d in deals}
    seen_urls = {d.get("url") for d in deals}
    added = 0
    for row in new_deals:
        if row["id"] in seen_ids or row["url"] in seen_urls:
            continue
        deals.append(row)
        seen_ids.add(row["id"])
        seen_urls.add(row["url"])
        added += 1
    gift_ids = {g.get("id") for g in gifts}
    gift_urls = {g.get("url") for g in gifts}
    added_gifts = 0
    for row in new_gifts:
        if row["id"] in gift_ids or row["url"] in gift_urls:
            continue
        gifts.append(row)
        gift_ids.add(row["id"])
        gift_urls.add(row["url"])
        added_gifts += 1
    return added, added_gifts


def preserve_transient(deals, gifts, previous):
    """Keep the last verified price when FragranceShop answered 403, 429, or 5xx.

    A confirmed out-of-stock variation is not put back. The stored checked time
    stays, so a price older than 48 hours still shows that date.
    """
    if not isinstance(previous, dict):
        return 0
    kept = 0
    old_deals = {}
    for row in previous.get("deals") or []:
        if isinstance(row, dict) and row.get("id"):
            old_deals[row["id"]] = row
    have = {row.get("id") for row in deals or []}
    for spec in _catalog_items():
        if not isinstance(spec, dict) or spec.get("kind") == "set" or not spec.get("vid"):
            continue
        url = f"{API}/{int(spec['vid'])}"
        if OUTCOMES.get(url) != "transient":
            continue
        old = old_deals.get(spec.get("id"))
        if not isinstance(old, dict) or spec.get("id") in have:
            continue
        price = old.get("price")
        if isinstance(price, bool) or not isinstance(price, (int, float)) or price <= 0 or not old.get("url"):
            continue
        row = dict(old)
        row["price_kept"] = "transient"
        deals.append(row)
        have.add(row.get("id"))
        kept += 1
        _log(f"  fs kept last price {row.get('id')} ${float(price):.2f} checked {row.get('checked')}")
    old_gifts = {}
    for row in previous.get("gifts") or []:
        if isinstance(row, dict) and row.get("id"):
            old_gifts[row["id"]] = row
    ghave = {row.get("id") for row in gifts or []}
    for spec in _catalog_items():
        if not isinstance(spec, dict) or spec.get("kind") != "set" or not spec.get("product"):
            continue
        url = f"{API}/{int(spec['product'])}"
        if OUTCOMES.get(url) != "transient":
            continue
        old = old_gifts.get(spec.get("id"))
        if not isinstance(old, dict) or spec.get("id") in ghave:
            continue
        if not old.get("price") or not old.get("url"):
            continue
        row = dict(old)
        row["price_kept"] = "transient"
        gifts.append(row)
        ghave.add(row.get("id"))
        kept += 1
    if kept:
        _log(f"fragranceshop: kept {kept} last verified prices after a transient fetch failure")
    return kept


if __name__ == "__main__":
    # Refresh only the FragranceShop catalog: python3 scripts/fragranceshop.py --catalog
    if len(sys.argv) > 1 and sys.argv[1] == "--catalog":
        import datetime
        now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        path = os.path.join(ROOT, "data", "deals.json")
        data = json.load(open(path, encoding="utf-8"))
        deals = data.get("deals") or []
        gifts = data.get("gifts") or []
        added, added_gifts = merge_catalog(deals, gifts, now)
        deals = [d for d in deals if (d.get("pct_off") or 0) >= 15]
        deals.sort(key=lambda d: -d["pct_off"])
        data["deals"] = deals
        data["gifts"] = gifts
        data["updated"] = now
        json.dump(data, open(path, "w"), indent=1)
        print(f"catalog merged {added} bottles, {added_gifts} gift sets; {len(deals)} deals")
    else:
        # manual check: python3 scripts/fragranceshop.py 'Calvin Klein' 'Free Cologne' '3.4 oz.' 'Eau De Toilette' men
        brand, name, size, typ, gender = sys.argv[1:6]
        deal = {"brand": brand, "name": name, "size": size, "type": typ, "gender": gender, "id": name}
        c = Client()
        print(json.dumps(lookup(c, deal), indent=2))
