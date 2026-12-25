# Phase 6 rules, part A: rent burden

Written 24 December 2026, **before any Phase 6 result was computed or looked at**. Changes made after seeing results are listed at the bottom.

## Measures (2021 Census Profile, Statistics Canada, dissemination areas)

| Measure | Definition | Direction |
|---|---|---|
| Rent burden (main) | share of tenant households spending 30% or more of income on shelter | higher is worse |
| Core housing need, tenants | share of tenant households in core housing need | higher is worse |
| Average rent | tenant-weighted mean monthly shelter cost, rented homes | neutral, higher or lower |

For the two shares: percent x tenant households per dissemination area, summed to each ward-by-postal-area cell, then divided by the tenant households that have a published percent. Blank or suppressed values are missing, never zero. All results are **estimates**.

## Checks before a result counts

- Rows are matched by **name**, not only by id.
- Our rebuilt cells must match the population in `reports/phase1/cell_profiles.csv`. Differences are reported.
- If more than 20% of an area's tenant households have no published percent, the area is marked "too few to judge".
- Areas with fewer than 500 tenant households are also "too few to judge". M1M has about 55, so it will not be judged.
- Ward 24's total is compared with a figure Statistics Canada or the City publishes for a larger area.

## Lenses

1. **Similar places:** the same twin method as Phase 2. A signal needs the area to be outside the middle half of its 10 twins, and on the same side with 5 and 20 twins.
2. **Whole city:** outside the middle half of all Toronto cells with at least 5,000 residents.
3. **Official standard:** none. The 30% line is a census threshold for a household, not a target for an area.
4. **Trend:** none. One census year.

So the most a rent result can score is 2 agreeing checks. It must be shown as "2 of 2 available", never next to a 4-check result as if they were equal.

## Known limit

2021 Census incomes are for 2020, when pandemic benefits raised some incomes. Rent burden may read lower than in a usual year, everywhere in the city.

## Changes after seeing results

None.
