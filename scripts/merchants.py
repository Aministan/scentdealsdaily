"""Which approved store gets the buy button for one bottle.

The buy button is the lowest fresh in-stock offer. An unconfirmed offer is
used only when no confirmed in-stock offer exists. On an exact price tie,
HottPerfume wins, then FragranceShop, Perfumania, FragranceNet, eCosmetics.
Commission does not move the button off a lower price.
"""
AFFILIATE_COMMISSION = {
    "HottPerfume": 12.5,
    "FragranceShop": 5.0,
    "Perfumania": 4.0,
    "FragranceNet": 0.10,
    "eCosmetics": 0.0,
}
CLOSE_RATIO = 0.05
_TIE = ("HottPerfume", "FragranceShop", "Perfumania", "FragranceNet", "eCosmetics")


def commission(retailer):
    return AFFILIATE_COMMISSION.get(retailer or "", 0.0)


def _price(offer):
    try:
        price = float(offer.get("price"))
    except (TypeError, ValueError):
        return None
    if price <= 0:
        return None
    return price


def _confirmed(offer):
    if not isinstance(offer, dict):
        return False
    if offer.get("in_stock") is False:
        return False
    if offer.get("price_kept") or str(offer.get("stock_state") or "").lower() in ("unknown", "blocked", "transient"):
        return False
    return offer.get("in_stock") is True or offer.get("in_stock") is None


def prefer(offers):
    """Return the offer dict that should be the buy button, or None.

    Non-affiliate rows are ignored. The returned object is one of the inputs.
    Confirmed in-stock offers rank ahead of unconfirmed ones. Among the
    remaining pool the lowest price wins.
    """
    rows = []
    for offer in offers or []:
        if not isinstance(offer, dict) or not offer.get("url"):
            continue
        if offer.get("retailer") not in AFFILIATE_COMMISSION:
            continue
        if _price(offer) is None:
            continue
        if offer.get("in_stock") is False:
            continue
        rows.append(offer)
    if not rows:
        return None
    confirmed = [offer for offer in rows if _confirmed(offer) and offer.get("in_stock") is True]
    pool = confirmed or rows

    def rank(offer):
        retailer = offer.get("retailer") or ""
        tie = _TIE.index(retailer) if retailer in _TIE else len(_TIE)
        return (round(_price(offer), 2), tie, offer.get("url") or "")

    pool.sort(key=rank)
    return pool[0]


def apply_deal(deal):
    """Point a deal at the lowest confirmed in-stock affiliate offer.

    Returns True when the buy button moves. Does not invent a price.
    """
    if not isinstance(deal, dict):
        return False
    offers = []
    seen = set()

    def add(node):
        if not isinstance(node, dict):
            return
        retailer = node.get("retailer")
        price = node.get("price")
        url = node.get("url")
        if retailer not in AFFILIATE_COMMISSION or price is None or not url:
            return
        key = (retailer, url)
        if key in seen:
            # The same store can appear once without a stock flag and again confirmed.
            # Keep the confirmed in-stock copy so a lower price is not dropped.
            for i, prev in enumerate(offers):
                if (prev.get("retailer"), prev.get("url")) != key:
                    continue
                if prev.get("in_stock") is not True and node.get("in_stock") is True:
                    offers[i] = node
                break
            return
        seen.add(key)
        offers.append(node)

    add(deal)
    for comp in deal.get("comps") or []:
        add(comp)
    also = deal.get("also") if isinstance(deal.get("also"), dict) else {}
    add(also)
    chosen = prefer(offers)
    if not chosen:
        return False
    current = _price(deal)
    same_store = chosen.get("retailer") == deal.get("retailer")
    same_price = current is not None and abs(_price(chosen) - current) < 0.009
    if same_store and same_price:
        if chosen.get("in_stock") is True:
            deal["in_stock"] = True
        if chosen.get("checked"):
            deal["checked"] = chosen["checked"]
        return False
    previous = {
        "retailer": deal.get("retailer"),
        "price": deal.get("price"),
        "url": deal.get("url"),
        "checked": deal.get("checked"),
        "in_stock": deal.get("in_stock"),
    }
    deal["retailer"] = chosen["retailer"]
    deal["price"] = round(_price(chosen), 2)
    deal["url"] = chosen["url"]
    if chosen.get("checked"):
        deal["checked"] = chosen["checked"]
    if chosen.get("in_stock") is True:
        deal["in_stock"] = True
    elif chosen.get("in_stock") is False:
        deal["in_stock"] = False
    was = deal.get("was")
    new_price = _price(chosen)
    if isinstance(was, (int, float)) and not isinstance(was, bool) and was > new_price:
        deal["pct_off"] = round((1 - new_price / float(was)) * 100)
    if previous.get("url") and previous.get("retailer") != chosen["retailer"]:
        deal["also"] = {
            "retailer": previous["retailer"],
            "price": round(float(previous["price"]), 2) if previous.get("price") is not None else previous.get("price"),
            "url": previous["url"],
            "checked": previous.get("checked"),
            "in_stock": previous.get("in_stock"),
        }
    return True


def apply_rows(rows):
    return sum(1 for deal in (rows or []) if apply_deal(deal))


if __name__ == "__main__":
    cheap = {"retailer": "FragranceNet", "price": 40.00, "url": "https://www.fragrancenet.com/a", "in_stock": True}
    close = {"retailer": "FragranceShop", "price": 41.50, "url": "https://www.fragranceshop.com/a", "in_stock": True}
    far = {"retailer": "Perfumania", "price": 55.00, "url": "https://www.perfumania.com/a", "in_stock": True}
    picked = prefer([cheap, close, far])
    if picked["retailer"] != "FragranceNet":
        raise SystemExit(f"lowest in-stock store should win, got {picked['retailer']}")
    ck_pm = {"retailer": "Perfumania", "price": 19.95, "url": "https://www.perfumania.com/ck", "in_stock": True}
    ck_fs = {"retailer": "FragranceShop", "price": 20.95, "url": "https://www.fragranceshop.com/ck", "in_stock": True}
    picked = prefer([ck_pm, ck_fs])
    if picked["retailer"] != "Perfumania":
        raise SystemExit("CK Free should use the lower Perfumania price")
    hp = {"retailer": "HottPerfume", "price": 68.95, "url": "https://hottperfume.com/a", "in_stock": True}
    fs = {"retailer": "FragranceShop", "price": 99.99, "url": "https://www.fragranceshop.com/a", "in_stock": False}
    picked = prefer([hp, fs])
    if picked["retailer"] != "HottPerfume":
        raise SystemExit("an out-of-stock row should not take the button")
    confirmed = {"retailer": "HottPerfume", "price": 70.00, "url": "https://hottperfume.com/b", "in_stock": True}
    unconfirmed = {"retailer": "FragranceShop", "price": 60.00, "url": "https://www.fragranceshop.com/b"}
    picked = prefer([confirmed, unconfirmed])
    if picked["retailer"] != "HottPerfume":
        raise SystemExit("a confirmed in-stock offer should rank ahead of an unconfirmed cheaper one")
    hp_eq = {"retailer": "HottPerfume", "price": 19.50, "url": "https://hottperfume.com/c", "in_stock": True}
    close_fs = {"retailer": "FragranceShop", "price": 19.50, "url": "https://www.fragranceshop.com/c", "in_stock": True}
    picked = prefer([hp_eq, close_fs])
    if picked["retailer"] != "HottPerfume":
        raise SystemExit("an equal HottPerfume price should take the button")
    print("merchants ok")
