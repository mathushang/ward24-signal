# Rent burden: source notes

## Recommended approach

Use the 2021 Census Profile for dissemination areas (Statistics Canada product 98-401-X2021006, Ontario file), which the Phase 1 pipeline already reads.

| Id | Row | Type | Use |
|---|---|---|---|
| 1490 | Tenant households in non-farm, non-reserve private dwellings (25% sample data) | count | denominator |
| 1491 | Tenant households in subsidized housing | percent | context |
| 1492 | Tenant households spending 30% or more of income on shelter costs | percent | main measure |
| 1493 | Tenant households in core housing need | percent | second measure |
| 1494 | Median monthly shelter costs, rented dwellings | dollars | do not combine across areas |
| 1495 | Average monthly shelter costs, rented dwellings | dollars | tenant-weighted mean |

The tenant rows are percentages at this level, not counts. For each dissemination area, derive a count (percent x row 1490), sum the counts to each ward-by-FSA cell, then divide by the summed row 1490. Label the result an estimate.

The profile has no row for tenants spending 50% or more.

## To confirm before publishing

1. The ids came from a university course copy of the file's documentation, not a Statistics Canada page. Match by row name in the real file. The core housing need name also appears at 1485 for owners, so use the one after 1490.
2. The exact denominator of the percent rows. It may leave out households with zero or negative income.
3. Suppression. Treat blanks as missing, not zero, and report the share of tenant households lost in each cell.

## Lenses

- Similar places and whole city: same method as the other measures.
- Official standard: none chosen yet. 30% of income is the census threshold, not a target for an area.
- Trend: none, single year.

A caution on dates: census incomes are for 2020, when pandemic benefits raised some incomes, so rent burden may read lower than usual. State this on the page.

## Cross-checks and alternatives

| Source | Level | Use |
|---|---|---|
| City of Toronto Neighbourhood Profiles 2021 | 158 neighbourhoods | validate derived values |
| City of Toronto Ward Profiles 2021 | 25 wards | validate the Ward 24 total |
| CMHC Rental Market Survey | survey zones, yearly | newer rents, but zones are larger than postal areas and need a boundary match |

No public small-area data was found for eviction filings, Rent Bank or eviction prevention cases.
