# Phase 3 rules

Written 5 December 2026, after checking which data exists and what its columns are, and **before computing any Phase 3 result**. Coded in `scripts/phase3_test.py`. Changes made after seeing results are listed at the bottom.

## Common method (unchanged from Phase 2)

- Each Ward 24 postal area is compared with its census twins, built part by part and weighted by population (Phase 1b fix), 10 twins for the headline.
- The normal range is the weighted 25th to 75th percentile of the twins.
- A result is robust if it holds with 5, 10 and 20 twins.
- All values are estimates.

## Signals tested

M1J robbery, M1G robbery, M1J auto theft (Phase 2 crime); library access for M1E and M1G; tree canopy for all five areas (the domain missing from Phase 2).

## Crime tests

1. **Chance.** In the Phase 2 window (reported Jan 2025 to Sep 2026), the expected count E is the twin-expected rate times the area's residents and months. With O the observed count, the one-sided Poisson p-value is P(X ≥ O | E) for a "worse" gap (P(X ≤ O | E) for "better"). **Passes if p < 0.05.** As supporting evidence, the same test is run on 2016 to 2025 combined (10 full years).
2. **Trend.** For each full year from 2014 to 2025: the area's rate (2021 residents as the denominator for every year) against the twin-expected rate for that year. **Persistent** if the area is on the same side of the twin expectation in at least 75% of years. Direction of the trend: the slope of yearly gap ratios, labelled rising or falling if the ratio changes by more than 25% between 2014–2019 and 2020–2025, otherwise flat.
3. **Concentration.** Police locations are already moved to the nearest intersection, so incidents are grouped by their reported point (rounded to 25 m). We report the share of the area's incidents at its single busiest point and at its top 3 points, compared with the median of the twin areas. We also report the premises-type mix (outside, apartment, commercial, transit, other). **Localised** if removing the busiest point brings the area back inside the twins' normal range. Only area-level shares are published; no point, street or building is named in committed files.

**Crime verdicts:**
- **Likely chance or data artefact:** fails the chance test (p ≥ 0.05).
- **Solid gap:** passes the chance test, gap of 25% or more, persistent, and not localised.
- **Real but small:** passes the chance test but fails at least one of: gap of 25% or more, persistent, not localised.

## Library tests

1. **Walking distance** along the City Centreline, using walkable classes only (local, collector, arterials, laneways, walkways, trails, access roads; not expressways, ramps, rail, rivers or hydro lines). Measured from each census block's interior point to the nearest physical library branch, both snapped to the nearest network point, and population-weighted per area. Twin-compared as in Phase 2.
2. **Opening hours** per week of the nearest branch (by walking), population-weighted. Twin-compared.
3. **Branch size** (square feet) of the nearest branch, population-weighted. Twin-compared.
4. **Who is far.** Residents living more than 1.5 km walk (about 20 minutes) from a branch, per neighbourhood part of M1E and M1G. Reported in rounded hundreds, at part level only.
5. **Transit travel time** would need TTC schedules and a routing engine. **Not attempted in this pass**, and stated as a limit.

**Library verdicts:**
- **Likely chance or data artefact:** walking distance is inside the twins' normal range, i.e. the straight-line gap does not survive real paths.
- **Solid gap:** walking distance is robustly outside the range, the gap is 25% or more, and neither hours nor size offset it (both not "better" than twins).
- **Real but small:** anything else outside the range.

## Tree canopy

- Share of land area under tree canopy in the 2018 Land Cover study (class "tree"), per ward-by-postal-area cell. Twin-compared as in Phase 2; more canopy is better.
- The data is from 2018, about 8 years old at the time of writing, and is labelled as such on every row.

**Canopy verdict:** robust and gap of 25% or more = solid gap; robust and under 25% = real but small; not robust = about the same. Chance tests do not apply because canopy is measured, not counted.

## Verdicts for what would change them

Each verdict states the result that would move it, e.g. "a 2027 drop back to the twin rate" or "transit travel times inside the twins' range".

## Dashboard files

- `dashboard/scorecard.json`, `findings.json` and `limits.json` are built by `scripts/build_dashboard.py` from committed report files only.
- Every number carries a `source` field naming the script and file it came from.
- Rows not tested in Phase 3 keep their Phase 2 status, with verdict "screened only".
- No street, building or address detail.

## Changes after seeing data

None to the tests or verdict rules. Two wording fixes in the dashboard builder: notes for gaps that hold with only some twin counts now say which counts, and rows already tested in Phases 1b and 1c point to those findings instead of reading "not yet tested".
