#!/usr/bin/env python3
"""Re-check every deal/dupe price + stock at the retailer, drop dead ones, write data/deals.json.
Source: Perfumania public Shopify product JSON (https://www.perfumania.com/products/<handle>.json).
Free, no API key. Run daily (cron / GitHub Actions)."""
import json, time, urllib.request, urllib.error, datetime, os, sys, copy
import links
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# python3 scripts/refresh.py loads this file as __main__. FragranceShop imports
# refresh to share one circuit; pin that name to this module so both see it.
if __name__=="__main__":
    sys.modules["refresh"]=sys.modules["__main__"]
UA="Mozilla/5.0 (compatible; ScentDealsDailyBot/1.0; +https://scentdealsdaily.com)"
STORE="https://www.perfumania.com"
PAUSE=float(os.environ.get("REFRESH_PAUSE","1.2"))  # seconds between products; keeps us under Perfumania's rate limit
FAIL={"transient":0,"total":0}
# Retailer name for a host the circuit can open. A reader host is not a merchant.
MERCHANT_DOMAINS=(
    ("perfumania.com","Perfumania"),
    ("fragranceshop.com","FragranceShop"),
    ("fragrancenet.com","FragranceNet"),
    ("ecosmetics.com","eCosmetics"),
    ("hottperfume.com","HottPerfume"),
)
class HostCircuit:
    """Stop calling one host for the rest of the run.

    Opens after three consecutive 401/403 responses, four minutes spent failing
    that host, or 60 seconds of backoff. A success clears the streak. One
    summary line is logged when the host opens.
    """
    AUTH=(401,403)
    CONSECUTIVE=3
    BUDGET_S=240.0
    BACKOFF_CAP_S=60.0
    def __init__(self):
        self._open={}
        self._consec={}
        self._fail_start={}
        self._backoff={}
    def host_of(self, url):
        return links.host_of(url) or ""
    def blocked(self, url):
        host=self.host_of(url)
        return bool(host) and host in self._open
    def open_hosts(self):
        return dict(self._open)
    def failing(self, url):
        host=self.host_of(url)
        return bool(host) and host in self._fail_start and host not in self._open
    def remaining(self, url):
        host=self.host_of(url)
        if not host or host in self._open:
            return 0.0
        start=self._fail_start.get(host)
        if start is None:
            return self.BUDGET_S
        return max(0.0, self.BUDGET_S-(time.monotonic()-start))
    def note_ok(self, url):
        host=self.host_of(url)
        if not host or host in self._open:
            return
        self._consec[host]=0
        self._fail_start.pop(host, None)
        self._backoff[host]=0.0
    def begin_failure(self, url):
        host=self.host_of(url)
        if host and host not in self._open:
            self._fail_start.setdefault(host, time.monotonic())
    def note_time(self, url):
        """Open when this failure streak has used the time budget."""
        host=self.host_of(url)
        if not host or host in self._open:
            return host in self._open
        self.begin_failure(url)
        if time.monotonic()-self._fail_start[host]>=self.BUDGET_S:
            self._trip(host, f"time budget {int(self.BUDGET_S)}s")
            return True
        return False
    def note_auth(self, url, code):
        """Record a 401 or 403. The third consecutive one opens the host."""
        host=self.host_of(url)
        if not host or host in self._open:
            return host in self._open
        try:
            code=int(code)
        except (TypeError, ValueError):
            return False
        if code not in self.AUTH:
            return False
        self.begin_failure(url)
        self._consec[host]=self._consec.get(host, 0)+1
        if self._consec[host]>=self.CONSECUTIVE:
            self._trip(host, f"{self._consec[host]} consecutive {code}")
            return True
        self.note_time(url)
        return host in self._open
    def allow_wait(self, url, seconds):
        """How long this host may still sleep. The cap stops the next wait."""
        host=self.host_of(url)
        if not host or host in self._open:
            return 0.0
        try:
            seconds=float(seconds)
        except (TypeError, ValueError):
            seconds=0.0
        if seconds<0:
            seconds=0.0
        room=self.BACKOFF_CAP_S-self._backoff.get(host, 0.0)
        if room<=0:
            self._trip(host, f"backoff cap {int(self.BACKOFF_CAP_S)}s")
            return 0.0
        return min(seconds, room)
    def slept(self, url, seconds):
        host=self.host_of(url)
        if not host or host in self._open:
            return
        try:
            seconds=float(seconds)
        except (TypeError, ValueError):
            return
        if seconds<=0:
            return
        self._backoff[host]=self._backoff.get(host, 0.0)+seconds
        self.note_time(url)
        if host not in self._open and self._backoff[host]>=self.BACKOFF_CAP_S:
            self._trip(host, f"backoff cap {int(self.BACKOFF_CAP_S)}s")
    def _trip(self, host, why):
        if not host or host in self._open:
            return
        self._open[host]=why
        print(f"host circuit open {host}: {why}; skipping this host for the rest of the run", file=sys.stderr)
HOSTS=HostCircuit()
def blocked_merchants():
    """Merchant names whose host this run has stopped calling."""
    found=[]
    for host in HOSTS.open_hosts():
        for domain, name in MERCHANT_DOMAINS:
            if links.host_is(host, domain) and name not in found:
                found.append(name)
    return found
def stamp_checked_stock(rows):
    """Record in_stock on merchant rows this refresh actually checked.

    Comparison rows were being saved without the stock flag, so bottle pages
    treated a checked in-stock offer as unconfirmed.
    """
    stamped=0
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        nodes=[row]
        nodes.extend(c for c in (row.get("comps") or []) if isinstance(c, dict))
        if isinstance(row.get("also"), dict):
            nodes.append(row["also"])
        for node in nodes:
            if node.get("in_stock") is False or node.get("price_kept"):
                continue
            if node.get("retailer") not in ("FragranceShop", "Perfumania", "FragranceNet", "eCosmetics", "HottPerfume"):
                continue
            if not node.get("checked") or not node.get("price") or not node.get("url"):
                continue
            if node.get("in_stock") is not True:
                node["in_stock"]=True
                stamped+=1
    if stamped:
        print(f"stock stamp: {stamped} checked merchant rows marked in stock", file=sys.stderr)
    return stamped
def apply_clone_deal_prices(dupes, deals):
    """Keep a clone_deal_id dupe priced from that live bottle.

    Daily refresh rebuilds dupes from config and clears price/URL. A pair with
    no Perfumania handle then depends on a FragranceShop name lookup, which
    skips when the dupe record has no concentration. The catalog deal named by
    clone_deal_id is already checked, so copy that offer when the clone is
    priced and in stock.
    """
    by_id={row.get("id"): row for row in deals if isinstance(row, dict) and row.get("id")}
    copied=0
    for d in dupes:
        if not isinstance(d, dict):
            continue
        src=by_id.get(d.get("clone_deal_id") or "")
        if not src:
            continue
        for key in ("type", "gender", "size"):
            if src.get(key) and not d.get(key):
                d[key]=src[key]
        if d.get("price") and d.get("url") and d.get("retailer") and d.get("size"):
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
                d[key]=copy.deepcopy(src[key])
        copied+=1
    return copied
def keep_blocked_merchant_rows(deals, gifts, dupes, dropped, previous, live_ids):
    """Copy last-known rows for a merchant this run could not fetch.

    The stored checked time is not changed. A row older than 72 hours still
    follows the build's existing stale handling. live_ids maps a merchant to
    the ids that merchant did price on this run.
    """
    names=blocked_merchants()
    if not names or not isinstance(previous, dict):
        return 0
    live_ids=live_ids or {}
    kept=0
    restored=set()
    by_id={}
    for i, row in enumerate(deals):
        if isinstance(row, dict) and row.get("id"):
            by_id[row["id"]]=i
    for old in previous.get("deals") or []:
        if not isinstance(old, dict):
            continue
        merchant=old.get("retailer")
        rid=old.get("id")
        if merchant not in names or not rid or rid in (live_ids.get(merchant) or ()):
            continue
        if not old.get("price") or not old.get("url"):
            continue
        row=copy.deepcopy(old)
        row["stock_state"]="unknown"
        row["price_kept"]="blocked"
        if rid in by_id:
            deals[by_id[rid]]=row
        else:
            deals.append(row)
            by_id[rid]=len(deals)-1
        restored.add(rid)
        kept+=1
    g_by={}
    for i, row in enumerate(gifts):
        if isinstance(row, dict) and row.get("id"):
            g_by[row["id"]]=i
    for old in previous.get("gifts") or []:
        if not isinstance(old, dict):
            continue
        merchant=old.get("retailer")
        rid=old.get("id")
        if merchant not in names or not rid or rid in (live_ids.get(merchant) or ()):
            continue
        if not old.get("price") or not old.get("url"):
            continue
        row=copy.deepcopy(old)
        row["stock_state"]="unknown"
        row["price_kept"]="blocked"
        if rid in g_by:
            gifts[g_by[rid]]=row
        else:
            gifts.append(row)
            g_by[rid]=len(gifts)-1
        restored.add(rid)
        kept+=1
    d_by={}
    for i, row in enumerate(dupes):
        if isinstance(row, dict) and row.get("dupe"):
            d_by[row["dupe"]]=i
    for old in previous.get("dupes") or []:
        if not isinstance(old, dict):
            continue
        merchant=old.get("retailer")
        key=old.get("dupe")
        if merchant not in names or not key or key in (live_ids.get(merchant) or ()):
            continue
        if not old.get("price") or not old.get("url"):
            continue
        if key in d_by:
            row=copy.deepcopy(old)
            row["stock_state"]="unknown"
            row["price_kept"]="blocked"
            dupes[d_by[key]]=row
            restored.add(key)
            kept+=1
    if restored and isinstance(dropped, list):
        dropped[:]=[item for item in dropped if item not in restored and not (isinstance(item, str) and item.split(" ",1)[0] in restored)]
    if kept:
        stamp=previous.get("updated") or "the previous file"
        who=", ".join(names)
        noun="row" if kept==1 else "rows"
        print(f"kept {kept} {who} {noun} from {stamp} (host blocked; checked times unchanged)", file=sys.stderr)
    return kept
def _wait_budget(url, default):
    """Socket timeout that cannot run past this host's remaining budget."""
    if not HOSTS.failing(url):
        return default
    rem=HOSTS.remaining(url)
    if rem<=1:
        HOSTS.note_time(url)
        return 0
    return min(default, rem)
def fetch(url, tries=6):
    """GET JSON with backoff. Perfumania rate-limits bursts (HTTP 429) from CI runners, so retry
    with Retry-After / exponential backoff instead of silently dropping live deals.
    A host that keeps returning 401/403, or that has used its backoff cap, is
    skipped for the rest of the run. Tracking and internal redirect URLs are
    never requested; a plain retailer URL is used instead."""
    safe=links.safe_request_url(url)
    if not safe:
        print("  ! refused affiliate tracking url (not requested)", file=sys.stderr)
        return None
    url=safe
    if HOSTS.blocked(url):
        return None
    FAIL["total"]+=1
    for i in range(tries):
        if HOSTS.blocked(url):
            break
        timeout=_wait_budget(url, 20)
        if timeout<=0:
            break
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":UA}),timeout=timeout) as r:
                data=json.load(r)
            HOSTS.note_ok(url)
            return data
        except urllib.error.HTTPError as e:
            if e.code==404: print("  ! 404",url,file=sys.stderr); return None
            if e.code in HOSTS.AUTH:
                HOSTS.note_auth(url, e.code)
            else:
                HOSTS.begin_failure(url)
                HOSTS.note_time(url)
            if HOSTS.blocked(url):
                break
            if e.code in (401,403,429,500,502,503,504) and i<tries-1:
                ra=e.headers.get("Retry-After"); w=float(ra) if ra and str(ra).replace(".","",1).isdigit() else min(60,4*2**i)
                w=HOSTS.allow_wait(url, w)
                if w<=0:
                    break
                print(f"  ~ {e.code} {url.rsplit('/',1)[-1]} retry in {w:.0f}s",file=sys.stderr); time.sleep(w); HOSTS.slept(url, w); continue
            print("  !",url,e,file=sys.stderr); FAIL["transient"]+=1; return None
        except Exception as e:
            HOSTS.begin_failure(url)
            HOSTS.note_time(url)
            if HOSTS.blocked(url) or i>=tries-1:
                print("  !",url,e,file=sys.stderr); FAIL["transient"]+=1; return None
            w=HOSTS.allow_wait(url, min(60,4*2**i))
            if w<=0:
                break
            time.sleep(w); HOSTS.slept(url, w); continue
    FAIL["transient"]+=1
    return None
def get(handle):
    d=fetch(f"{STORE}/products/{handle}.json"); return d["product"] if d else None
def best_variant(p, require_discount=True):
    vs=[v for v in p["variants"] if v.get("available",True) is not False and "tester" not in (v["title"]+p["title"]).lower()]
    out=[]
    for v in vs:
        pr=float(v["price"]); c=float(v["compare_at_price"] or 0)
        if require_discount and c<=pr: continue
        out.append((1-pr/c if c>pr else 0, v, pr, c))
    return max(out,key=lambda x:x[0]) if out else None
def _plain(html_body):
    import html as _html
    import re as _re
    text=_re.sub(r"<[^>]+>"," ", html_body or "")
    text=_html.unescape(text)
    return _re.sub(r"\s+"," ", text).strip()
def _cut_contents(fragment):
    """Stop at a sentence end. Keep decimals (0.25) and the abbreviation oz."""
    out=[]
    for i,ch in enumerate(fragment):
        if len(out)>=420:
            break
        if ch==".":
            prev=fragment[i-1] if i else ""
            if prev.isdigit() or fragment[max(0,i-2):i].lower()=="oz":
                out.append(ch)
                continue
            break
        out.append(ch)
    return "".join(out).strip(" .,;")
def contents_from(html_body):
    """Piece list copied from the retailer description. Empty when the page does not list pieces."""
    import re as _re
    items=[]
    for raw in _re.findall(r"<li>(.*?)</li>", html_body or "", _re.I|_re.S):
        line=_plain(raw).strip(" .,;")
        if line and len(line)<=160:
            items.append(line)
    if len(items)>=2 and not any(_re.search(r"\bnotes?\b", line, _re.I) for line in items):
        return "; ".join(items)
    text=_plain(html_body)
    for pat in (r"gift set includes\b", r"\d+\s*-?\s*(?:pc|piece)\s+gift set\b"):
        m=_re.search(pat, text, _re.I)
        if not m:
            continue
        cut=_cut_contents(text[m.start():])
        if len(cut)>=12:
            return cut
    return ""
def _oz_in(title):
    import re as _re
    m=_re.search(r"([0-9]*\.?[0-9]+)\s*oz", title or "", _re.I)
    return float(m.group(1)) if m else None
def collect_gifts(cfg, now, avail_fn):
    """In-stock minis and boxed sets from config gift_catalog. Prices come from the product JSON.

    Minis are one sealed 0.3–1.0 oz spray. Sets must be gift sets on the retailer page.
    No 15% rule: these pages list a checked price, not only a deep discount.
    """
    import re as _re
    gifts=[]
    for item in cfg.get("gift_catalog") or []:
        h=item.get("handle")
        kind=item.get("kind")
        if not h or kind not in ("mini","set"):
            continue
        p=get(h); time.sleep(PAUSE)
        if not p:
            print("  ! gift miss", h, file=sys.stderr); continue
        stock=avail_fn(h) or {}
        want=item.get("size")
        want_f=float(want) if want not in (None,"") else None
        cands=[]
        for v in p.get("variants") or []:
            title=v.get("title") or ""
            blob=(title+" "+(p.get("title") or "")).lower()
            if any(x in blob for x in ("tester","unboxed","decant")):
                continue
            if stock.get(v["id"]) is not True:
                continue
            if want_f is not None:
                got=_oz_in(title)
                if got is None or abs(got-want_f)>0.02:
                    continue
            try:
                pr=float(v["price"])
            except (TypeError, ValueError):
                continue
            if pr<=0:
                continue
            try:
                compare=float(v.get("compare_at_price") or 0)
            except (TypeError, ValueError):
                compare=0
            cands.append((pr, compare, v))
        if not cands:
            print("  ! gift out of stock or size miss", h, file=sys.stderr); continue
        pr, compare, v=min(cands, key=lambda row: row[0])
        title_blob=" ".join((p.get("title") or "", p.get("product_type") or "", p.get("handle") or "")).lower()
        if kind=="set":
            set_ok=(p.get("product_type") or "").lower()=="gift set" or any(s in title_blob for s in ("gift set","gift-set","coffret","discovery set","mini set")) or _re.search(r"\b\d+\s*-?\s*(pc|piece|pcs)\b", title_blob)
            if not set_ok:
                print("  ! gift not a set", h, file=sys.stderr); continue
        else:
            got=_oz_in(v.get("title") or "")
            if got is None or got<0.3 or got>1.05:
                print("  ! gift mini size", h, got, file=sys.stderr); continue
            if "gift set" in (p.get("title") or "").lower() or "gift set" in (p.get("product_type") or "").lower():
                print("  ! gift mini is a set", h, file=sys.stderr); continue
        row={"id":h,"brand":p.get("vendor") or "","name":p.get("title") or "","size":(v.get("title") or "").strip(),
             "type":p.get("product_type") or "","gender":gift_gender(p),"price":round(pr,2),
             "pct_off":round((1-pr/compare)*100) if compare>pr else 0,
             "retailer":"Perfumania","url":f"{STORE}/products/{h}?variant={v['id']}",
             "image":(p.get("image") or {}).get("src"),"checked":now,"in_stock":True,"kind":kind}
        if compare>pr:
            row["was"]=round(compare,2)
        if kind=="set":
            contents=contents_from(p.get("body_html") or "")
            if contents:
                row["contents"]=contents
        gifts.append(row)
    return gifts
def gift_gender(p):
    """Read GENDER_Men / GENDER_Women tags. Titles of sets often omit who the set is for."""
    import re as _re
    tags=p.get("tags") or []
    if isinstance(tags, str):
        tags=[t.strip() for t in tags.split(",")]
    for tag in tags:
        tl=tag.lower().replace("_"," ")
        if "gender" not in tl:
            continue
        if "women" in tl:
            return "women"
        if _re.search(r"\bmen\b", tl):
            return "men"
        if "unisex" in tl:
            return "unisex"
    return gender(p)
def gender(p):
    t=(p["title"]+" "+p.get("handle","").replace("-"," ")+" "+" ".join(p.get("tags",[]) if isinstance(p.get("tags"),list) else [p.get("tags","")])).lower()  # handle catches e.g. "ck-one-...-unisex-fragrance" tagged GENDER_Women
    if "unisex" in t: return "unisex"
    if "cologne" in t or " men" in t or "for men" in t: return "men"
    if "perfume" in t or "women" in t: return "women"
    return "unisex"
def main():
    cfg=json.load(open(f"{ROOT}/data/config.json"))
    now=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    # stock status needs storefront availability; products/<h>.json omits 'available', so use .js endpoint
    def avail(handle):
        d=fetch(f"{STORE}/products/{handle}.js")
        return {v["id"]:v["available"] for v in d["variants"]} if d else {}
    deals=[]; dropped=[]; pm_live=set()
    for h in cfg["deals"]:
        p=get(h); time.sleep(PAUSE)
        if not p: dropped.append(h); continue
        a=avail(h)
        for v in p["variants"]: v["available"]=a.get(v["id"],False)
        b=best_variant(p)
        if not b or b[0]<0.15: dropped.append(h); continue
        pct,v,pr,c=b
        deals.append({"id":h,"brand":p["vendor"],"name":p["title"],"size":v["title"].strip(),"type":p.get("product_type",""),
          "gender":gender(p),"price":round(pr,2),"was":round(c,2),"pct_off":round(pct*100),
          "retailer":"Perfumania","url":f"{STORE}/products/{h}?variant={v['id']}",
          "image":(p.get("image") or {}).get("src"),"checked":now,"in_stock":True})
        pm_live.add(h)
    # price-comparison deals: Perfumania >=15% below another authorized retailer (Muse.ai sources; eBay/marketplace excluded upstream)
    import re
    for cd in cfg.get("compare_deals",[]):
        h=cd["handle"]
        if any(x["id"]==h for x in deals): continue
        p=get(h); time.sleep(PAUSE)
        if not p: dropped.append(h); continue
        a=avail(h)
        vs=[v for v in p["variants"] if a.get(v["id"]) and "tester" not in v["title"].lower() and re.match(r"\s*"+re.escape(cd["size"])+r"\b",v["title"])]
        if not vs: dropped.append(h); continue
        v=vs[0]; pr=float(v["price"]); ref=max(cd["comps"],key=lambda c:c["price"])
        if pr>ref["price"]*0.85: dropped.append(h+" (<15% below "+ref["retailer"]+")"); continue
        comps=[{"retailer":"Perfumania","price":pr,"url":f"{STORE}/products/{h}?variant={v['id']}","checked":now,"in_stock":True}]+cd["comps"]
        deals.append({"id":h,"brand":p["vendor"],"name":p["title"],"size":v["title"].strip(),"type":p.get("product_type",""),
          "gender":gender(p),"price":round(pr,2),"was":ref["price"],"was_label":ref["retailer"],"pct_off":round((1-pr/ref["price"])*100),
          "retailer":"Perfumania","url":comps[0]["url"],"image":(p.get("image") or {}).get("src"),"checked":now,"in_stock":True,"comps":comps})
        pm_live.add(h)
    # FragranceShop is a second CJ retailer. A miss leaves the deal Perfumania-only.
    # FragranceNet is Rakuten. A blocked fetch keeps the last checked FragranceNet price.
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from fragranceshop import attach as attach_fragranceshop
    attach_fragranceshop(deals)
    from fragrancenet import attach as attach_fragrancenet, restore as restore_fragrancenet
    fn=attach_fragrancenet(deals, now)
    if fn.get("blocked"):
        try:
            prev_fn=json.load(open(f"{ROOT}/data/deals.json"))
        except Exception:
            prev_fn={}
        restore_fragrancenet(deals, prev_fn.get("deals") or [], fn["blocked"])
    # only true 15%+ discounts get published, whichever store ends up selling it
    for d in [d for d in deals if (d.get("pct_off") or 0)<15]:
        deals.remove(d); dropped.append(d["id"]+f" (only {d.get('pct_off')}% off after store merge)")
    deals.sort(key=lambda d:-d["pct_off"])
    dupes=[]
    for d in cfg["dupes"]:
        d=dict(d); d["price"]=None; d["url"]=None; d["checked"]=None
        if d.get("handle"):
            p=get(d["handle"]); time.sleep(PAUSE)
            if p:
                a=avail(d["handle"])
                for v in p["variants"]: v["available"]=a.get(v["id"],False)
                b=best_variant(p,require_discount=False)
                if b:
                    _,v,pr,c=b
                    d.update(price=round(pr,2),was=round(c,2) if c>pr else None,size=v["title"].strip(),retailer="Perfumania",
                             url=f"{STORE}/products/{d['handle']}?variant={v['id']}",image=(p.get("image") or {}).get("src"),checked=now)
        if d.get("comps") and d["price"]: d["comps"]=[{"retailer":"Perfumania","price":d["price"],"url":d["url"],"checked":now,"in_stock":True}]+d["comps"]
        if d.get("retailer")=="Perfumania" and d.get("checked")==now and d.get("price") and d.get("dupe"):
            pm_live.add(d["dupe"])
        if not d.get("size") and d.get("seed_size"):
            d["size"]=d["seed_size"]
        dupes.append(d)
    attach_fragranceshop([], dupes)
    out=f"{ROOT}/data/deals.json"
    # Degraded-run guard: if many fetches still failed after retries (rate limit / outage), don't publish a
    # half-empty site. Keep the last fully verified file (its own 'updated' time stays visible) unless it's >48h old.
    if FAIL["total"] and FAIL["transient"]/FAIL["total"]>0.2 and os.path.exists(out):
        try:
            prev=json.load(open(out)); age=datetime.datetime.now(datetime.timezone.utc)-datetime.datetime.strptime(prev["updated"],"%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)
        except Exception: age=None
        if age is not None and age<datetime.timedelta(hours=48):
            print(f"DEGRADED refresh: {FAIL['transient']}/{FAIL['total']} fetches failed; keeping previous deals.json from {prev['updated']}",file=sys.stderr)
            return
    # A FragranceShop outage should not wipe prices we already checked today.
    import fragranceshop as _fs
    st=_fs.STATS
    if st["total"] and st["transient"]/st["total"]>0.5 and os.path.exists(out):
        try:
            prev=json.load(open(out))
            age=datetime.datetime.now(datetime.timezone.utc)-datetime.datetime.strptime(prev["updated"],"%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)
        except Exception:
            prev, age=None, None
        if prev and age is not None and age<datetime.timedelta(hours=48):
            def _restore(rows, olds, key):
                old={x.get(key):x for x in olds}
                for row in rows:
                    src=old.get(row.get(key))
                    if not src or not src.get("fs") or row.get("fs"): continue
                    if (src.get("size") or "").strip()!= (row.get("size") or "").strip(): continue
                    checked=src.get("checked")
                    _fs._apply(row, {"retailer":"FragranceShop","price":src["fs"]["price"],"was":src["fs"].get("was"),"url":src["fs"]["url"],"matched":src["fs"].get("name"),"variation":src["fs"].get("variation"),"checked":checked})
                    # The kept FragranceShop price was not re-checked. Leave its stamp.
                    if checked:
                        if row.get("retailer")=="FragranceShop":
                            row["checked"]=checked
                        for comp in row.get("comps") or []:
                            if isinstance(comp, dict) and comp.get("retailer")=="FragranceShop":
                                comp["checked"]=checked
            _restore(deals, prev.get("deals") or [], "id")
            _restore(dupes, prev.get("dupes") or [], "dupe")
            print(f"fragranceshop fetch degraded ({st['transient']}/{st['total']}); kept same-day FragranceShop prices", file=sys.stderr)
    deals=[d for d in deals if (d.get("pct_off") or 0)>=15]
    deals.sort(key=lambda d:-d["pct_off"])
    # Gift pages read this list. A failed pass keeps the previous list so a blip
    # does not empty stocking and gift-set pages that were already checked.
    gifts=collect_gifts(cfg, now, avail) if cfg.get("gift_catalog") else []
    for g in gifts:
        if isinstance(g, dict) and g.get("retailer")=="Perfumania" and g.get("checked")==now and g.get("id"):
            pm_live.add(g["id"])
    if cfg.get("gift_catalog") and not gifts:
        try:
            prev_gifts=(json.load(open(out)).get("gifts") or [])
        except Exception:
            prev_gifts=[]
        if prev_gifts:
            gifts=prev_gifts
            print(f"gift catalog fetch returned nothing; kept {len(gifts)} previous gift rows", file=sys.stderr)
    # FragranceShop-only bottles and gift sets. A miss is skipped; the price is never filled in.
    catalog_before=(_fs.STATS["transient"], _fs.STATS["total"])
    added, added_gifts=_fs.merge_catalog(deals, gifts, now)
    try:
        prev_keep=json.load(open(out))
    except Exception:
        prev_keep={}
    kept_prices=_fs.preserve_transient(deals, gifts, prev_keep)
    if kept_prices:
        print(f"fragranceshop transient: kept {kept_prices} last verified prices", file=sys.stderr)
    catalog_tried=_fs.STATS["total"]-catalog_before[1]
    catalog_failed=_fs.STATS["transient"]-catalog_before[0]
    if catalog_tried and catalog_failed/catalog_tried>0.5 and os.path.exists(out):
        try:
            prev_cat=json.load(open(out))
        except Exception:
            prev_cat={}
        oos_ids=set()
        for spec in _fs._catalog_items():
            if not isinstance(spec, dict):
                continue
            raw_id=spec.get("product") if spec.get("kind")=="set" else spec.get("vid")
            if not raw_id:
                continue
            if _fs.OUTCOMES.get(f"{_fs.API}/{int(raw_id)}")=="oos":
                oos_ids.add(spec.get("id"))
        have={d.get("id") for d in deals}
        for old in prev_cat.get("deals") or []:
            if not str(old.get("id") or "").startswith("fs-") or old.get("id") in have:
                continue
            if old.get("id") in oos_ids:
                continue
            if old.get("retailer")!="FragranceShop" or not old.get("price") or not old.get("url"):
                continue
            old=dict(old)
            old["price_kept"]="transient"
            deals.append(old)
            have.add(old.get("id"))
        ghave={g.get("id") for g in gifts}
        for old in prev_cat.get("gifts") or []:
            if not str(old.get("id") or "").startswith("fs-") or old.get("id") in ghave:
                continue
            if old.get("kind")!="set" or old.get("retailer")!="FragranceShop":
                continue
            gifts.append(old)
        print(f"fragranceshop catalog degraded ({catalog_failed}/{catalog_tried}); kept previous catalog rows", file=sys.stderr)
    keep_blocked_merchant_rows(deals, gifts, dupes, dropped, prev_keep, {
        "Perfumania": pm_live,
        "FragranceShop": _fs.LIVE,
    })
    deals=[d for d in deals if (d.get("pct_off") or 0)>=15 or d.get("price_kept")]
    deals.sort(key=lambda d:-d["pct_off"])
    # Same brand, name, size, and concentration across the three feeds.
    # A miss leaves the single row. A dropped feed row just is not added.
    # A lookup error must not block the price file or the Pages deploy.
    try:
        import multi_retailer
        multi_retailer.attach(deals, now)
    except Exception as exc:
        print(f"multi-retailer skipped: {exc}", file=sys.stderr)
    deals=[d for d in deals if (d.get("pct_off") or 0)>=15 or d.get("price_kept")]
    deals.sort(key=lambda d:-d["pct_off"])
    try:
        import ecosmetics
        ecosmetics.attach(deals)
    except Exception as exc:
        print(f"ecosmetics skipped: {exc}", file=sys.stderr)
    try:
        import hottperfume_refresh
        hottperfume_refresh.update()
    except Exception as exc:
        print(f"hottperfume refresh skipped: {exc}", file=sys.stderr)
    try:
        import hottperfume
        hottperfume.attach(deals)
    except Exception as exc:
        print(f"hottperfume skipped: {exc}", file=sys.stderr)
    stamp_checked_stock(deals)
    cloned=apply_clone_deal_prices(dupes, deals)
    if cloned:
        print(f"clone deal prices: {cloned} dupes filled from clone_deal_id", file=sys.stderr)
    sku_n=links.attach_image_skus(deals)+links.attach_image_skus(gifts)+links.attach_image_skus(dupes)
    if sku_n:
        print(f"image sku: {sku_n} rows tagged from an fs###### photo", file=sys.stderr)
    print(f"fragranceshop catalog: +{added} bottles, +{added_gifts} gift sets", file=sys.stderr)
    json.dump({"updated":now,"deals":deals,"dupes":dupes,"dropped":dropped,"gifts":gifts},open(out,"w"),indent=1)
    try:
        import price_history
        price_history.record(deals, now)
    except Exception as exc:
        print(f"price history skipped: {exc}", file=sys.stderr)
    print(f"{len(deals)} live deals, {len(gifts)} gift rows, {len(dropped)} dropped {dropped}, {sum(1 for d in dupes if d['price'])}/{len(dupes)} dupes priced, {FAIL['transient']}/{FAIL['total']} fetch failures")
    offers=0
    refreshed=0
    for row in list(deals)+list(gifts):
        if not isinstance(row, dict):
            continue
        offers+=1
        if row.get("checked")==now and not row.get("price_kept"):
            refreshed+=1
        for comp in row.get("comps") or []:
            if not isinstance(comp, dict) or not comp.get("retailer"):
                continue
            offers+=1
            if comp.get("checked")==now and not comp.get("price_kept"):
                refreshed+=1
    if offers and refreshed/offers<0.5:
        print(f"REFRESH FAILED: refreshed {refreshed}/{offers} offers, under 50%", file=sys.stderr)
        raise SystemExit(1)
def _self_check():
    """Circuit and kept-row behavior. No network."""
    url="https://www.fragranceshop.com/wp-json/wc/store/v1/products?search=test"
    c=HostCircuit()
    assert not c.blocked(url)
    assert c.note_auth(url, 403) is False
    assert c.note_auth(url, 401) is False
    assert c.note_auth(url, 403) is True
    assert c.blocked(url)
    assert c.allow_wait(url, 30)==0.0
    c2=HostCircuit()
    pm="https://www.perfumania.com/products/valentino.json"
    assert c2.allow_wait(pm, 40)==40
    c2.slept(pm, 40)
    assert not c2.blocked(pm)
    assert c2.allow_wait(pm, 30)==20
    c2.slept(pm, 20)
    assert c2.blocked(pm)
    c3=HostCircuit()
    c3.note_auth(url, 403)
    c3.slept(url, 4)
    c3.note_ok(url)
    assert c3.allow_wait(url, 50)==50
    assert c3.note_auth(url, 403) is False
    assert not c3.blocked(url)
    global HOSTS
    saved=HOSTS
    HOSTS=HostCircuit()
    try:
        HOSTS.note_auth(url, 403)
        HOSTS.note_auth(url, 403)
        HOSTS.note_auth(url, 403)
        old={"updated":"2026-12-13T02:52:23Z","deals":[
            {"id":"fs-a","retailer":"FragranceShop","price":19.95,"url":"https://www.fragranceshop.com/product/a","checked":"2026-12-13T02:52:23Z","pct_off":80},
            {"id":"pm-b","retailer":"Perfumania","price":10,"url":"https://www.perfumania.com/products/b","checked":"2026-12-13T02:52:23Z","pct_off":40},
        ],"gifts":[
            {"id":"fs-set","retailer":"FragranceShop","price":30,"url":"https://www.fragranceshop.com/product/set","checked":"2026-12-13T02:52:23Z","kind":"set"},
        ],"dupes":[]}
        new=[{"id":"fs-a","retailer":"Perfumania","price":50,"url":"https://www.perfumania.com/products/a","checked":"2026-12-14T16:00:00Z","pct_off":20}]
        gifts=[]; dupes=[]; dropped=["fs-a"]
        n=keep_blocked_merchant_rows(new, gifts, dupes, dropped, old, {"FragranceShop":set(),"Perfumania":{"pm-b"}})
        assert n==2, n
        assert new[0]["checked"]=="2026-12-13T02:52:23Z"
        assert new[0]["price"]==19.95 and new[0]["retailer"]=="FragranceShop"
        assert new[0]["price_kept"]=="blocked" and new[0]["stock_state"]=="unknown"
        assert gifts[0]["checked"]=="2026-12-13T02:52:23Z"
        assert dropped==[]
        assert all(row["id"]!="pm-b" or row["retailer"]=="Perfumania" for row in new)
        fresh=[{"id":"fs-a","retailer":"FragranceShop","price":18.0,"url":"https://www.fragranceshop.com/product/a","checked":"2026-12-14T16:00:00Z","pct_off":80}]
        g2=[]
        n2=keep_blocked_merchant_rows(fresh, g2, [], [], old, {"FragranceShop":{"fs-a"}})
        assert n2==1, n2
        assert fresh[0]["price"]==18.0 and fresh[0]["checked"]=="2026-12-14T16:00:00Z"
        assert g2[0]["id"]=="fs-set" and g2[0]["checked"]=="2026-12-13T02:52:23Z"
        clone={"id":"fs-barakkat-rouge-540-edp-3-4","brand":"Barakkat","name":"Rouge 540 Perfume",
               "size":"3.4 oz.","type":"Eau de Parfum","gender":"unisex","price":14.95,"was":33.0,
               "pct_off":55,"retailer":"FragranceShop",
               "url":"https://www.fragranceshop.com/product/barakkat-rouge-540-for-unisex/?attribute_pa_size=eau-de-parfum-spray-3-4-oz",
               "checked":"2026-12-22T17:58:00Z","in_stock":True,
               "image":"https://www.fragranceshop.com/wp-content/uploads/2024/06/fs90358.jpg","sku":"FS90358"}
        bare={"dupe":"Barakkat Rouge 540","clone_deal_id":"fs-barakkat-rouge-540-edp-3-4",
              "handle":None,"price":None,"url":None,"checked":None,"size":"3.4 oz."}
        nclone=apply_clone_deal_prices([bare], [clone])
        assert nclone==1, nclone
        assert bare["price"]==14.95 and bare["retailer"]=="FragranceShop"
        assert bare["url"]==clone["url"] and bare["gender"]=="unisex" and bare["type"]=="Eau de Parfum"
        kept={"dupe":"Barakkat Rouge 540","clone_deal_id":"fs-barakkat-rouge-540-edp-3-4",
              "price":12.0,"url":"https://www.perfumania.com/products/barakkat","retailer":"Perfumania","size":"3.4 oz."}
        assert apply_clone_deal_prices([kept], [clone])==0
        assert kept["price"]==12.0 and kept["retailer"]=="Perfumania"
        oos=dict(clone); oos["in_stock"]=False
        missed={"dupe":"Barakkat Rouge 540","clone_deal_id":"fs-barakkat-rouge-540-edp-3-4","price":None,"url":None}
        assert apply_clone_deal_prices([missed], [oos])==0
        assert missed["price"] is None
    finally:
        HOSTS=saved
    print("host circuit self-check ok")
if __name__=="__main__":
    if "--self-check" in sys.argv:
        _self_check()
    else:
        main()
