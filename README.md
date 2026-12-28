# Wirecutter Price Dispersion Analysis

Analysis of price variation across retailers listed in Wirecutter product recommendations.

## Key Findings

**Scope caveat:** These findings reflect prices among retailers that Wirecutter chose to list—typically major retailers with affiliate programs. The analysis cannot speak to prices at unlisted retailers.

### Amazon Price Position

Among 532 article–product pairs where Amazon was listed alongside at least one other retailer:

| Metric | Value |
|--------|-------|
| At lowest price (total) | 67.7% |
| — Strictly cheapest | 40.8% |
| — Tied for cheapest | 26.9% |
| Basket cost vs. lowest listed price | +5.8% |
| Basket cost vs. lowest price outside Amazon | +0.7% |

Amazon is at or near the lowest listed price most of the time. One of each listing would cost $155,171.77 at Amazon, $146,678.29 at the cheapest listed retailer for each item, and $154,068.89 at the cheapest alternative to Amazon. These prices come from different dates. The basket is illustrative.

### Pricing Asymmetry

| Condition | Average gap relative to the cheapest alternative |
|-----------|------------------------|
| Amazon strictly cheapest | 12.8% below |
| Amazon above the lowest price | 23.6% above |

Both averages exclude ties. Amazon was strictly cheaper in 217 comparisons and more expensive in 172.

### Price Spreads Across Retailers

| Percentile | Spread (max/min − 1) |
|------------|---------------------|
| Median (p50) | 8.3% |
| p75 | 24.9% |
| p90 | 43.0% |
| p95 | 58.4% |

About one in ten of the 621 comparisons has a price spread exceeding 43% across listed retailers.

### Retailer Comparison

Top retailers by frequency of appearance:

| Retailer | Appearances | At Lowest | Strictly Cheapest |
|----------|-------------|-----------|-------------------|
| Amazon | 532 | 67.7% | 40.8% |
| Walmart | 265 | 55.5% | 29.8% |
| Best Buy | 132 | 37.1% | 21.2% |
| Home Depot | 52 | 34.6% | 15.4% |
| REI | 48 | 47.9% | 25.0% |
| Wayfair | 48 | 39.6% | 18.8% |

## Data

- **Source:** Wirecutter articles via Internet Archive (Wayback Machine)
- **Date range:** 2021-05-01 to 2026-05-02
- **Articles:** 73
- **Article–product pairs:** 631 in the archive, 621 after checking retailer labels, including 532 with Amazon
- **Snapshots:** 70 distinct dates

## Methodology

Prices are extracted from JSON-LD structured data embedded in Wirecutter pages. We use the latest archived comparison for each article and product name. A name can appear in more than one article. The archive contains only comparisons with at least two listed sellers. It cannot tell us how often Amazon was the only seller.

The parser screens retailer labels for non-new items and bundles. It removes a low price when the next price is at least three times as high, then excludes comparisons with a price ratio above ten. These rules can remove valid offers as well as financing quotes or mistakes.

Some seller labels identify a different version of the product. For instance, one page compares a 16-inch laptop to a 14-inch model. We exclude offers with parentheses in the retailer label, combine Home Depot and The Home Depot, then require two distinct retailers. This rule can remove valid offers and cannot verify the remaining models. With the original labels, the Amazon basket costs 6.0% more than the cheapest basket across 536 listings.

We calculate spread percentiles by linear interpolation between sorted values, with the minimum and maximum at the endpoints.

## Running the Analysis

```bash
python3 scripts/analyze.py
python3 -m unittest discover -s tests
```
