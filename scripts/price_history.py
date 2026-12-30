#!/usr/bin/env python3
"""One checked price per SKU, merchant, and day.

The daily refresh appends rows to data/price-history.json. A second run on the
same day replaces that day's price instead of adding a duplicate. Rows older
than 400 days drop off. A missing or unreadable file starts empty. A SKU that
leaves the price check keeps its older rows and does not fail the refresh.
"""
import datetime
import json
import os
import statistics
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "data", "price-history.json")
CAP_DAYS = 400
MERCHANTS = ("FragranceShop", "Perfumania", "FragranceNet", "eCosmetics")
try:
    from zoneinfo import ZoneInfo
    ET = ZoneInfo("America/New_York")
except Exception:
    ET = datetime.timezone(datetime.timedelta(hours=-5))


def _price(value):
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        return None
    try:
        price = round(float(value), 2)
    except (TypeError, ValueError):
        return None
    if price <= 0:
        return None
    return price


def _day(value):
    text = str(value or "")[:10]
    try:
        datetime.date.fromisoformat(text)
    except ValueError:
        return None
    return text


def sku_of(deal):
    if not isinstance(deal, dict):
        return None
    sku = deal.get("sku")
    if isinstance(sku, str) and sku.strip():
        return sku.strip()
    deal_id = deal.get("id")
    if isinstance(deal_id, str) and deal_id.strip():
        return deal_id.strip()
    return None


def offers_for(deal):
    """Approved-merchant prices already stored on the deal. Ulta stays off this file."""
    found = {}

    def add(merchant, price):
        if merchant not in MERCHANTS or merchant in found:
            return
        amount = _price(price)
        if amount is None:
            return
        found[merchant] = amount

    if isinstance(deal, dict):
        add(deal.get("retailer"), deal.get("price"))
        for comp in deal.get("comps") or []:
            if isinstance(comp, dict):
                add(comp.get("retailer"), comp.get("price"))
        also = deal.get("also") if isinstance(deal.get("also"), dict) else {}
        add(also.get("retailer"), also.get("price"))
    return found


# A recorded low needs a week of this bottle at this store. A one-day dip is not enough.
LOW_MIN_DAYS = 7
# Today's drop is measured against this bottle's own recent prices, not another size or a list price.
DROP_WINDOW = 14
DROP_MIN_DAYS = 2
DROP_MIN_PCT = 0.05
DROP_MIN_DOLLARS = 3.0
DROP_MAX_PCT = 0.60
# Prior prices this far apart look like two sizes recorded under one SKU.
SPAN_RATIO = 1.75


def points_for(rows, sku, merchant):
    """One price per day for this SKU and store, oldest first. A missing series is empty."""
    if not isinstance(sku, str) or not sku.strip() or merchant not in MERCHANTS:
        return []
    sku = sku.strip()
    by_day = {}
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        if row.get("sku") != sku or row.get("merchant") != merchant:
            continue
        day = _day(row.get("date"))
        price = _price(row.get("price"))
        if not day or price is None:
            continue
        by_day[day] = price
    return sorted(by_day.items())


def series_stats(points):
    """Recorded low, high, and day count. An empty series is None."""
    if not points:
        return None
    prices = [price for _day, price in points]
    days = [day for day, _price in points]
    return {"low": min(prices), "high": max(prices), "days": len(points), "first": days[0], "last": days[-1]}


def since_label(day, latest=None):
    """'Nov 27'. A different year keeps the year. Never 'ever'."""
    try:
        stamp = datetime.date.fromisoformat(day)
    except (TypeError, ValueError):
        return ""
    if latest:
        try:
            if stamp.year != datetime.date.fromisoformat(latest).year:
                return f"{stamp:%b} {stamp.day}, {stamp.year}"
        except ValueError:
            pass
    return f"{stamp:%b} {stamp.day}"


def recorded_low(points, price, min_days=LOW_MIN_DAYS):
    """Today's price is at or under every stored price for this SKU and store, with enough days.

    A shorter series, a higher price, or a missing price returns None. It does not raise.
    """
    amount = _price(price)
    if amount is None or not points or len(points) < min_days:
        return None
    low = min(stored for _day, stored in points)
    if amount > low + 1e-9:
        return None
    return {"since": points[0][0], "low": low, "days": len(points)}


def _prior_points(points, price, today):
    """Stored days before today. When today is not labeled, the last matching price is today."""
    amount = _price(price)
    if amount is None:
        return []
    today = _day(today)
    if today:
        for day, stored in points:
            if day == today and abs(stored - amount) > 0.50:
                return None
        return [(day, stored) for day, stored in points if day != today]
    if points and abs(points[-1][1] - amount) < 0.009:
        return points[:-1]
    return list(points)


def today_drop(points, price, today=None):
    """A drop versus this series' own median. Data-error rows return None.

    The baseline is the last 14 stored days before today. The price has to be
    under the previous stored day, and at least 5% and $3 under that median.
    A drop over 60%, or a baseline whose high and low look like two sizes, is rejected.
    """
    amount = _price(price)
    if amount is None or not points:
        return None
    prior = _prior_points(points, amount, today)
    if prior is None:
        return None
    window = prior[-DROP_WINDOW:]
    if len(window) < DROP_MIN_DAYS:
        return None
    values = [stored for _day, stored in window]
    if min(values) <= 0 or max(values) / min(values) > SPAN_RATIO:
        return None
    median = statistics.median(values)
    if median <= 0:
        return None
    drop_amt = round(median - amount, 2)
    drop_pct = drop_amt / median
    if drop_pct > DROP_MAX_PCT or amount < window[-1][1] * (1 - DROP_MAX_PCT):
        return None
    if drop_pct + 1e-12 < DROP_MIN_PCT or drop_amt + 1e-9 < DROP_MIN_DOLLARS:
        return None
    if amount >= window[-1][1] - 0.009:
        return None
    return {"median": round(median, 2), "drop_amt": drop_amt, "drop_pct": drop_pct, "days": len(window)}


HISTORY_WINDOW_DAYS = 60
HISTORY_MIN_POINTS = 3


def best_daily_points(rows, keys, days=HISTORY_WINDOW_DAYS, as_of=None):
    """Best recorded price per day for this bottle, oldest first.

    keys are the SKU and deal id already stored on history rows. Each day keeps
    the lowest merchant price. Days outside the window, or a missing series,
    are left off. This does not invent a price.
    """
    wanted = []
    for key in keys or []:
        if isinstance(key, str) and key.strip() and key.strip() not in wanted:
            wanted.append(key.strip())
    if not wanted:
        return []
    by_day = {}
    latest = None
    for row in rows or []:
        if not isinstance(row, dict) or row.get("sku") not in wanted:
            continue
        if row.get("merchant") not in MERCHANTS:
            continue
        day = _day(row.get("date"))
        price = _price(row.get("price"))
        merchant = row.get("merchant")
        if not day or price is None or not isinstance(merchant, str):
            continue
        prev = by_day.get(day)
        if prev is None or price < prev[0] - 1e-9 or (abs(price - prev[0]) <= 1e-9 and merchant < prev[1]):
            by_day[day] = (price, merchant)
        if latest is None or day > latest:
            latest = day
    if not by_day:
        return []
    end = _day(as_of) or latest
    try:
        end_date = datetime.date.fromisoformat(end)
        start = (end_date - datetime.timedelta(days=max(int(days), 1) - 1)).isoformat()
    except (TypeError, ValueError):
        start = None
    points = []
    for day in sorted(by_day):
        if start and day < start:
            continue
        if end and day > end:
            continue
        price, merchant = by_day[day]
        points.append((day, price, merchant))
    return points


def lowest_checked(points):
    """Lowest recorded best-price day. A tie keeps the earliest date. Empty is None."""
    if not points:
        return None
    day, price, merchant = min(points, key=lambda row: (row[1], row[0], row[2]))
    return {"date": day, "price": price, "merchant": merchant}


def sparkline_svg(points, width=120, height=28):
    """Inline SVG of stored prices. Fewer than two days is an empty string. No script and no remote URL."""
    if not points or len(points) < 2:
        return ""
    values = [row[1] for row in points]
    low, high = min(values), max(values)
    span = high - low or 1.0
    coords = []
    last = len(values) - 1
    for i, value in enumerate(values):
        x = 2 + (width - 4) * (i / last)
        y = 2 + (height - 4) * (1 - (value - low) / span)
        coords.append(f"{x:.1f},{y:.1f}")
    label = f"Recorded prices from ${low:.2f} to ${high:.2f}"
    return (
        f"<svg class='spark' width='{width}' height='{height}' viewBox='0 0 {width} {height}' "
        f"role='img' aria-label='{label}'><polyline fill='none' stroke='#6b2d5c' stroke-width='1.5' "
        f"points='{' '.join(coords)}'/></svg>"
    )


def badges_for(rows, sku, merchant, price, today=None):
    """Stats, recorded-low, and drop for one offer. A missing SKU is an empty result."""
    try:
        points = points_for(rows, sku, merchant)
        return {
            "stats": series_stats(points),
            "low": recorded_low(points, price),
            "drop": today_drop(points, price, today),
            "spark": sparkline_svg(points),
        }
    except Exception:
        return {"stats": None, "low": None, "drop": None, "spark": ""}


def load(path=PATH):
    """Rows already on disk. Missing, unreadable, or the wrong shape is an empty list."""
    try:
        raw = json.load(open(path, encoding="utf-8"))
    except Exception:
        return []
    if isinstance(raw, dict):
        raw = raw.get("rows")
    if not isinstance(raw, list):
        return []
    rows = []
    for row in raw:
        if not isinstance(row, dict):
            continue
        sku = row.get("sku")
        merchant = row.get("merchant")
        day = _day(row.get("date"))
        price = _price(row.get("price"))
        if not isinstance(sku, str) or not sku.strip() or merchant not in MERCHANTS or not day or price is None:
            continue
        rows.append({"sku": sku.strip(), "merchant": merchant, "price": price, "date": day})
    return rows


def _date_of(now_iso):
    if isinstance(now_iso, str) and now_iso:
        try:
            stamp = datetime.datetime.strptime(now_iso[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=datetime.timezone.utc)
            return stamp.astimezone(ET).date().isoformat()
        except ValueError:
            day = _day(now_iso)
            if day:
                return day
    return datetime.datetime.now(ET).date().isoformat()


def record(deals, now_iso, path=PATH):
    """Append today's rows. Returns the row count. Never raises."""
    try:
        day = _date_of(now_iso)
        keyed = {}
        for row in load(path):
            keyed[(row["sku"], row["merchant"], row["date"])] = row
        for deal in deals or []:
            sku = sku_of(deal)
            if not sku:
                continue
            for merchant, price in offers_for(deal).items():
                keyed[(sku, merchant, day)] = {"sku": sku, "merchant": merchant, "price": price, "date": day}
        rows = list(keyed.values())
        dates = []
        for row in rows:
            try:
                dates.append(datetime.date.fromisoformat(row["date"]))
            except ValueError:
                continue
        if dates:
            cutoff = max(dates) - datetime.timedelta(days=CAP_DAYS - 1)
            rows = [row for row in rows if datetime.date.fromisoformat(row["date"]) >= cutoff]
        rows.sort(key=lambda row: (row["date"], row["sku"], row["merchant"]))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        json.dump(rows, open(path, "w", encoding="utf-8"), indent=1)
        print(f"price history: {len(rows)} rows through {day}", file=sys.stderr)
        return len(rows)
    except Exception as exc:
        print(f"price history skipped: {exc}", file=sys.stderr)
        return 0


def _self_check():
    import tempfile
    deals = [
        {"id": "keep", "sku": "FS1", "retailer": "FragranceShop", "price": 10.0,
         "comps": [{"retailer": "Perfumania", "price": 11.5}, {"retailer": "Ulta", "price": 20}]},
        {"id": "other", "retailer": "FragranceNet", "price": 8.0},
    ]
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "price-history.json")
        n1 = record(deals, "2026-11-27T15:24:37Z", path)
        n2 = record(deals, "2026-11-27T18:00:00Z", path)
        rows = load(path)
        if n1 != n2 or n1 != len(rows) or len(rows) != 3:
            raise SystemExit(f"same-day rerun was not idempotent ({n1}, {n2}, {len(rows)})")
        if any(row["merchant"] == "Ulta" for row in rows):
            raise SystemExit("Ulta was stored")
        dropped = [deals[1]]
        n3 = record(dropped, "2026-11-27T19:00:00Z", path)
        rows = load(path)
        if n3 != 3 or not any(row["sku"] == "FS1" for row in rows):
            raise SystemExit("a dropped SKU removed history or failed the write")
        open(path, "w", encoding="utf-8").write("{not json")
        n4 = record(dropped, "2026-11-28T15:00:00Z", path)
        rows = load(path)
        if n4 != 1 or rows[0]["date"] != "2026-11-28":
            raise SystemExit(f"a malformed file did not start fresh ({n4}, {rows})")
        old = datetime.date(2024, 1, 1).isoformat()
        json.dump([
            {"sku": "OLD", "merchant": "FragranceShop", "price": 1, "date": old},
            {"sku": "NEW", "merchant": "FragranceShop", "price": 2, "date": "2026-11-27"},
        ], open(path, "w", encoding="utf-8"))
        record([{"sku": "NEW", "retailer": "FragranceShop", "price": 3}], "2026-11-27T15:00:00Z", path)
        rows = load(path)
        if any(row["sku"] == "OLD" for row in rows):
            raise SystemExit("a row older than 400 days was kept")
        if not any(row["sku"] == "NEW" and row["price"] == 3 for row in rows):
            raise SystemExit("today's price was not replaced")
        os.remove(path)
        if load(path):
            raise SystemExit("a missing file did not read as empty")
    flat = [(f"2026-11-{day:02d}", 10.0) for day in range(27, 31)]
    flat += [(f"2026-12-{day:02d}", 10.0) for day in range(1, 4)]
    if recorded_low(flat, 10) is None or len(flat) < 7:
        raise SystemExit("a flat week should be the recorded low")
    if recorded_low(flat[:6], 10) is not None:
        raise SystemExit("six days is not a recorded low")
    if recorded_low(flat, 10.50) is not None:
        raise SystemExit("a higher price was called the recorded low")
    drop_days = [(f"2026-12-{day:02d}", 23.95) for day in range(1, 11)]
    fell = today_drop(drop_days + [("2026-12-11", 19.95)], 19.95, "2026-12-11")
    if not fell or fell["drop_amt"] < 3 or fell["drop_pct"] < 0.05:
        raise SystemExit(f"a $4 drop under the bottle's own median was rejected ({fell})")
    if today_drop(drop_days + [("2026-12-11", 21.95)], 21.95, "2026-12-11") is not None:
        raise SystemExit("a drop under $3 was kept")
    if today_drop([(f"2026-12-{day:02d}", 100.0) for day in range(1, 11)] + [("2026-12-11", 96.0)], 96.0, "2026-12-11") is not None:
        raise SystemExit("a drop under 5% was kept")
    cliff = [(f"2026-12-{day:02d}", 100.0) for day in range(1, 11)] + [("2026-12-11", 30.0)]
    if today_drop(cliff, 30.0, "2026-12-11") is not None:
        raise SystemExit("a drop over 60% was kept")
    mixed = [("2026-12-01", 20.0), ("2026-12-02", 20.0), ("2026-12-03", 50.0), ("2026-12-04", 18.0)]
    if today_drop(mixed, 18.0, "2026-12-04") is not None:
        raise SystemExit("a size-span history was kept as a drop")
    held = drop_days + [("2026-12-11", 19.95), ("2026-12-12", 19.95)]
    if today_drop(held, 19.95, "2026-12-12") is not None:
        raise SystemExit("a drop that already happened yesterday was called today's drop")
    gone = badges_for([], "MISSING", "FragranceShop", 10, "2026-12-11")
    if gone["stats"] or gone["low"] or gone["drop"] or gone["spark"]:
        raise SystemExit("a SKU missing from price history did not come back empty")
    rows = [{"sku": "KEEP", "merchant": "FragranceShop", "price": 10, "date": f"2026-12-{day:02d}"} for day in range(1, 11)]
    rows.append({"sku": "DROP", "merchant": "FragranceShop", "price": 10, "date": "2026-12-01"})
    deals = [{"sku": "KEEP", "price": 8}, {"sku": "DROP", "price": 10}]
    deals = [deal for deal in deals if deal["sku"] != "DROP"]
    rows = [row for row in rows if row["sku"] != "DROP"]
    if any(deal["sku"] == "DROP" for deal in deals) or any(row["sku"] == "DROP" for row in rows):
        raise SystemExit("the removed SKU was still in the test inputs")
    kept = badges_for(rows, "KEEP", "FragranceShop", 8, "2026-12-11")
    missing = badges_for(rows, "DROP", "FragranceShop", 10, "2026-12-11")
    if not kept["stats"] or missing["stats"] or missing["low"] or missing["drop"]:
        raise SystemExit("removing a SKU from the deals and the history failed the other bottle or raised")
    if "lowest ever" in sparkline_svg(drop_days).lower() or "<script" in sparkline_svg(drop_days):
        raise SystemExit("the sparkline is not a plain inline chart")
    if not sparkline_svg(drop_days).startswith("<svg"):
        raise SystemExit("two stored days did not draw a sparkline")
    series = [
        {"sku": "FS9", "merchant": "FragranceShop", "price": 40.0, "date": "2026-11-01"},
        {"sku": "FS9", "merchant": "Perfumania", "price": 38.5, "date": "2026-11-02"},
        {"sku": "FS9", "merchant": "FragranceShop", "price": 39.0, "date": "2026-11-02"},
        {"sku": "FS9", "merchant": "FragranceShop", "price": 37.0, "date": "2026-12-20"},
        {"sku": "OTHER", "merchant": "FragranceShop", "price": 10.0, "date": "2026-12-20"},
    ]
    best = best_daily_points(series, ["FS9"], days=60, as_of="2026-12-20")
    if [row[0] for row in best] != ["2026-11-01", "2026-11-02", "2026-12-20"]:
        raise SystemExit(f"best daily points missed a recorded day ({best})")
    if best[1] != ("2026-11-02", 38.5, "Perfumania"):
        raise SystemExit(f"best daily price was not the lower store ({best[1]})")
    low = lowest_checked(best)
    if not low or low["price"] != 37.0 or low["merchant"] != "FragranceShop" or low["date"] != "2026-12-20":
        raise SystemExit(f"lowest checked did not match the series ({low})")
    short = best_daily_points(series[:1], ["FS9"], days=60, as_of="2026-12-20")
    if len(short) >= HISTORY_MIN_POINTS:
        raise SystemExit("a one-day series was treated as a chart")
    print("price history ok")


if __name__ == "__main__":
    _self_check()
