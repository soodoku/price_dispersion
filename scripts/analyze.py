"""
Wirecutter price analysis from Internet Archive captures.

Use the last recorded comparison for each article and product pair.
Report the raw basket and the comparison excluding qualified retailer names.
Repeated listings can refer to the same product.
"""

import csv
import re
from collections import defaultdict
from math import isfinite
from pathlib import Path
from statistics import mean, median, quantiles

CSV_PATH = Path(__file__).parent.parent / "data" / "wirecutter_offers.csv"

NON_NEW_RE = re.compile(r"(?i)refurb|renew|used|open[- ]?box|certified|outlet")
DIFFERENT_UNIT_RE = re.compile(r"(?i)pack of|bundle|\bset of\b|\d[- ]pack")


def excluded_retailer(name):
    return bool(NON_NEW_RE.search(name) or DIFFERENT_UNIT_RE.search(name))


def load_all_obs():
    """Returns (slug, snapshot_dt, product) -> {retailer: price} for all snapshots."""
    obs = defaultdict(dict)
    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            slug = row["slug"]
            snap_dt = row["snapshot_dt"]
            product = row["product"].strip()
            retailer = row["retailer"].strip()
            try:
                price = float(row["price"])
            except (ValueError, TypeError):
                continue
            if not isfinite(price) or price <= 0 or excluded_retailer(retailer):
                continue
            key = (slug, snap_dt, product)
            if retailer not in obs[key] or price < obs[key][retailer]:
                obs[key][retailer] = price
    return obs


def latest_per_article_product(obs):
    """For each (slug, product), keep only the entry from the latest snapshot_dt."""
    latest = {}  # (slug, product) -> (snap_dt, prices)
    for (slug, dt, prod), prices in obs.items():
        k = (slug, prod)
        if k not in latest or dt > latest[k][0]:
            latest[k] = (dt, prices)
    return {(slug, dt, prod): prices for (slug, prod), (dt, prices) in latest.items()}


def pct(x, sign=False, dec=1):
    return f"{x*100:+.{dec}f}%" if sign else f"{x*100:.{dec}f}%"


def distinct_stores(prices):
    """Avoid matching a different size or model listed in the store label."""
    stores = {}
    for label, price in prices.items():
        if "(" in label:
            continue
        name = "Home Depot" if label == "The Home Depot" else label
        stores[name] = min(stores.get(name, price), price)
    return stores


def main():
    obs_all = load_all_obs()
    obs = latest_per_article_product(obs_all)

    distinct_articles = len({slug for slug, _, _ in obs})
    distinct_dates = len({dt for _, dt, _ in obs})
    n_obs = len(obs)
    date_min = min(dt for _, dt, _ in obs)
    date_max = max(dt for _, dt, _ in obs)

    print("=" * 82)
    print(f"Wirecutter price comparison ({date_min} to {date_max})")
    print("=" * 82)
    print(f"Articles: {distinct_articles}")
    print(f"Article and product pairs: {n_obs}")
    print("Cross-section uses latest archived comparison per (article, product)")
    print(f"Date range: {date_min} to {date_max}, {distinct_dates} dates")

    raw = [p for p in obs.values() if len(p) > 1 and "Amazon" in p]
    if raw:
        raw_cost = sum(p["Amazon"] for p in raw)
        raw_low = sum(min(p.values()) for p in raw)
        print(
            f"Raw labels (n={len(raw)}): Amazon ${raw_cost:,.2f}, "
            f"lowest ${raw_low:,.2f}, premium {pct(raw_cost/raw_low - 1)}"
        )

    comparable = {}
    for key, prices in obs.items():
        stores = distinct_stores(prices)
        if len(stores) >= 2:
            comparable[key] = stores
    print(f"At least two unqualified retailers: {len(comparable)}")

    amzn_strict = 0
    amzn_tied = 0
    retailer_app = defaultdict(int)
    retailer_at_lowest = defaultdict(int)
    retailer_strict = defaultdict(int)
    retailer_savings = defaultdict(list)
    retailer_overhead = defaultdict(list)
    retailer_vs_avg_alt = defaultdict(list)

    for prices in comparable.values():
        m = min(prices.values())
        cheapest = [r for r, p in prices.items() if p == m]
        for r in prices:
            retailer_app[r] += 1
        for r in cheapest:
            retailer_at_lowest[r] += 1
        if len(cheapest) == 1:
            retailer_strict[cheapest[0]] += 1

        if "Amazon" in prices:
            a = prices["Amazon"]
            if a == m:
                if len(cheapest) == 1:
                    amzn_strict += 1
                else:
                    amzn_tied += 1

        for r, p in prices.items():
            others = {x: q for x, q in prices.items() if x != r}
            if not others:
                continue
            co = min(others.values())
            ao = mean(others.values())
            if p < co:
                retailer_savings[r].append((co - p) / co)
            elif p > co:
                retailer_overhead[r].append((p - co) / co)
            retailer_vs_avg_alt[r].append((ao - p) / ao)

    n_compare = sum(1 for s in comparable.values() if "Amazon" in s)
    if not n_compare:
        raise ValueError("No comparable Amazon listings")
    print(f"\n[Frequency] Amazon vs another retailer (n={n_compare})")
    at_low = amzn_strict + amzn_tied
    print(f"  At the lowest price:    {at_low}/{n_compare}  ({pct(at_low/n_compare)})")
    print(
        f"    strictly cheapest: {amzn_strict}/{n_compare} "
        f"({pct(amzn_strict/n_compare)})"
    )
    print(
        f"    tied for cheapest: {amzn_tied}/{n_compare}  ({pct(amzn_tied/n_compare)})"
    )

    total_lowest = total_amzn = total_min_alt = total_mean_alt = 0.0
    pp_dollar_diff = []
    for prices in comparable.values():
        if "Amazon" not in prices:
            continue
        a = prices["Amazon"]
        others = [p for r, p in prices.items() if r != "Amazon"]
        if not others:
            continue
        am = min(others)
        aa = mean(others)
        total_lowest += min(prices.values())
        total_amzn += a
        total_min_alt += am
        total_mean_alt += aa
        pp_dollar_diff.append(am - a)

    print(f"\n[Basket] One of each of the {n_compare} article and product pairs")
    print(f"  Amazon: ${total_amzn:,.2f}")
    print(f"  Lowest listed including Amazon: ${total_lowest:,.2f}")
    print(f"  Cheapest non-Amazon: ${total_min_alt:,.2f}")
    print(f"  Mean non-Amazon price: ${total_mean_alt:,.2f}")
    premium = total_amzn / total_lowest - 1
    premium_alt = total_amzn / total_min_alt - 1
    print(f"  Amazon vs lowest listed: {pct(premium, sign=True)}")
    print(f"  Amazon vs cheapest non-Amazon: {pct(premium_alt, sign=True)}")
    print(
        f"  Amazon vs mean alternative: {pct(total_amzn/total_mean_alt-1, sign=True)}"
    )
    print("  Savings per listing at Amazon vs the cheapest non-Amazon retailer:")
    print(
        f"    mean = ${mean(pp_dollar_diff):+,.2f}, "
        f"median = ${median(pp_dollar_diff):+,.2f}"
    )
    print("\n[Asymmetry] Relative to the cheapest alternative, ties excluded")
    if retailer_savings["Amazon"]:
        print(f'  Strictly below by {pct(mean(retailer_savings["Amazon"]))}')
    if retailer_overhead["Amazon"]:
        print(
            f'  Amazon sits {pct(mean(retailer_overhead["Amazon"]))} '
            f"above the cheapest on average"
        )

    print("\nRetailer leaderboard (>= 3 appearances).")
    print(
        f'  {"retailer":<22} {"appears":>8} {"at-lowest":>10} {"strict":>8}'
        f' {"vs avg alt":>11} {"wins by":>9} {"loses by":>9}'
    )
    lb = sorted(retailer_app.items(), key=lambda x: -x[1])
    for r, a in lb:
        if a < 3:
            continue
        wins = retailer_at_lowest[r]
        sw = retailer_strict[r]
        vs_avg = mean(retailer_vs_avg_alt[r]) if retailer_vs_avg_alt[r] else 0
        s_str = (
            pct(mean(retailer_savings[r]), sign=True) if retailer_savings[r] else "—"
        )
        o_str = (
            f"+{mean(retailer_overhead[r])*100:.1f}%" if retailer_overhead[r] else "—"
        )
        print(
            f"  {r:<22} {a:>8} {pct(wins/a):>10} {pct(sw/a):>8}"
            f" {pct(vs_avg, sign=True):>11} {s_str:>9} {o_str:>9}"
        )

    spreads = []
    for k, prices in comparable.items():
        lo = min(prices.values())
        hi = max(prices.values())
        spreads.append((hi / lo - 1, k, dict(prices)))
    spreads.sort(reverse=True)
    pcts_only = [s[0] for s in spreads]
    print(
        f"\n[Spread] max retailer / min retailer per cross-section (n={len(pcts_only)})"
    )
    print(f"  median = {pct(median(pcts_only))}")
    cutoffs = (
        quantiles(pcts_only, n=100, method="inclusive")
        if len(pcts_only) > 1
        else pcts_only * 99
    )
    for q in [0.50, 0.75, 0.90, 0.95]:
        v = cutoffs[round(100 * q) - 1]
        print(f"  p{int(q*100):>2}    = {pct(v)}")

    print("\nLargest spreads:")
    for s, (slug, dt, product), prices in spreads[:13]:
        if s < 0.05:
            break
        print(f"  +{s*100:>5.0f}%  {product[:55]:<55}  [{slug}, {dt}]")
        for r, p in sorted(prices.items(), key=lambda x: x[1]):
            print(f"           ${p:>8.2f}  {r}")

    # ---- Markdown tables for key results ----
    print(f'\n{"="*82}')
    print("MARKDOWN TABLES (copy/paste ready)")
    print("=" * 82)

    print("\n**Table 1: Amazon Price Position**\n")
    print("| Metric | Count | Percentage |")
    print("|--------|-------|------------|")
    print(f"| Strictly cheapest | {amzn_strict} | {pct(amzn_strict/n_compare)} |")
    print(f"| Tied for cheapest | {amzn_tied} | {pct(amzn_tied/n_compare)} |")
    print(f"| Total at lowest | {at_low} | {pct(at_low/n_compare)} |")
    print(f"| Basket vs lowest listed | | {pct(premium, sign=True)} |")
    print(f"| Basket vs cheapest non-Amazon | | {pct(premium_alt, sign=True)} |")

    print("\n**Table 2: Amazon Pricing Asymmetry**\n")
    print("| Condition | Avg % Difference |")
    print("|-----------|------------------|")
    amzn_win_pct = (
        pct(mean(retailer_savings["Amazon"])) if retailer_savings["Amazon"] else "N/A"
    )
    amzn_lose_pct = (
        pct(mean(retailer_overhead["Amazon"])) if retailer_overhead["Amazon"] else "N/A"
    )
    print(f"| Strictly below | {amzn_win_pct} |")
    print(f"| Strictly above | {amzn_lose_pct} |")

    print("\n**Table 3: Price Spread Distribution**\n")
    print("| Percentile | Spread |")
    print("|------------|--------|")
    print(f"| Median | {pct(median(pcts_only))} |")
    for q in [0.75, 0.90, 0.95]:
        v = cutoffs[round(100 * q) - 1]
        print(f"| P{int(q*100)} | {pct(v)} |")

    print("\n**Table 4: Retailer Leaderboard**\n")
    print("| Retailer | Appears | At Lowest | Wins By | Loses By |")
    print("|----------|---------|-----------|---------|----------|")
    for r, a in lb:
        if a < 3:
            continue
        wins = retailer_at_lowest[r]
        s_str = (
            pct(mean(retailer_savings[r]), sign=True) if retailer_savings[r] else "—"
        )
        o_str = (
            f"+{mean(retailer_overhead[r])*100:.1f}%" if retailer_overhead[r] else "—"
        )
        print(f"| {r} | {a} | {pct(wins/a)} | {s_str} | {o_str} |")

    # ---- Time-series detail for multi-snapshot articles ----
    print(f'\n{"="*82}')
    print("[Time series] Archived prices before label exclusions")
    print(f'{"="*82}')
    by_slug_dts = defaultdict(set)
    for slug, dt, _ in obs_all:
        by_slug_dts[slug].add(dt)
    for slug in sorted(by_slug_dts):
        if len(by_slug_dts[slug]) < 2:
            continue
        prods = defaultdict(dict)  # product -> {dt: {retailer: price}}
        for (s, dt, prod), prices in obs_all.items():
            if s != slug:
                continue
            if len(prices) < 2:
                continue
            prods[prod][dt] = prices
        if not prods:
            continue
        # only show products with prices in ≥2 snapshots
        prods = {p: d for p, d in prods.items() if len(d) >= 2}
        if not prods:
            continue
        print(f"\n  {slug}:")
        for prod in sorted(prods):
            dts = sorted(prods[prod].keys())
            same_month = len({dt[:7] for dt in dts}) < len(dts)
            all_rs = set()
            for prices in prods[prod].values():
                all_rs.update(prices.keys())
            print(f"    {prod[:60]}")
            for r in sorted(all_rs):
                line = f"      {r:<22}"
                for dt in dts:
                    p = prods[prod][dt].get(r)
                    label = dt if same_month else dt[:7]
                    line += f"  {label}:${p:>7.2f}" if p else f'  {label}:{"—":>8}'
                print(line)


if __name__ == "__main__":
    main()
