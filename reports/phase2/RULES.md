# Phase 2 scan rules

Written 5 December 2026, after checking which datasets exist and what their columns are, and **before computing any Ward 24 result**. The rules are also coded in `scripts/phase2_scan.py`. Any change made after seeing results is listed at the bottom under "Changes after seeing data".

## Units and comparison

1. **Areas.** The five Ward 24 ward-by-postal-area cells: M1E, M1G, M1H, M1J, M1M. M1M has under 5,000 residents and is flagged "small" on every row.
2. **Twin pool.** Ward-by-postal-area cells outside Ward 24 with at least 5,000 residents (Phase 1 pool, 120 cells).
3. **Twin matching (part-by-part, from Phase 1b).**
   - Split each Ward 24 cell into its City-neighbourhood parts, built from census dissemination areas; parts under 500 residents are dropped.
   - Match each part to its k nearest pool cells on the seven Phase 1 census shares, each standardised.
   - **Expected value** = the population-weighted average of each part's twin median. **Normal range** = the same weighting of each part's twin 25th and 75th percentiles.
4. **Gap** = (Ward 24 value − expected) / expected.
5. **Outside normal range** = below the weighted 25th percentile or above the weighted 75th.
6. **Robust** = outside the normal range in the same direction with 5, 10 **and** 20 twins. The headline uses 10 twins.
7. **Too few events.** For measures built on counted events, a row is "too few events to judge" if both the actual count and the expected count are under 10. Those rows are shown but not ranked.

## Direction (set per measure before results)

- **Worse when higher:** collisions with killed or seriously injured people; each crime type; share of rental homes in "needs improvement" or worse buildings; distance to a facility.
- **Better when higher:** street trees per km of road; child care spaces per child; capital spending per resident.
- **Neutral:** 311 request volumes. More requests can mean more problems or more reporting, so these get "higher" or "lower", never "better" or "worse".

## Ranking (measured columns only)

- **(a) Size** = max(actual/expected, expected/actual) − 1, so a halving and a doubling rank the same.
- **(b) Residents affected** = the cell's 2021 population (estimate).
- Only robust, outside-range rows with enough events are ranked. All other rows stay in the scorecard.
- The JUDGMENT column ("can a councillor influence this?") is written after ranking, kept in its own clearly labelled column, and never used to order rows.

## Data quality grades

- **Strong:** city-wide, located at a point or small area, consistent definitions, enough events.
- **Usable:** city-wide but approximated, e.g. straight-line distance, police locations moved to the nearest intersection, or units standing in for households.
- **Weak:** only at ward level (no twin matching inside Toronto possible), or known large gaps.
- **None:** no public data that measures the domain at a usable level.

## Ward-level data (capital spending)

Capital spending is only published by ward, so it cannot use cell twins. Ward 24 is instead compared with the most similar other wards on the same seven census shares: k = 3, 5 and 10 out of the other 24 wards, headline 5. It is graded **weak** and ranked separately.

## Changes after seeing data

1. **Zero values.** When an area's value is zero, "size" cannot be computed. This happened once: M1M has no child care centre inside it. That row stays in the scorecard and the ranked list but gets no size rank. The rules had not anticipated a zero.
2. **Residents rank.** Planned as a rank of each row's population. Shown instead as a simple 1-to-5 order of area size, because rows from the same area tie anyway. No result changes.
3. **Labels.** The City division named "311" (the contact centre's own requests) is labelled "311 contact centre".

No measure, threshold, twin setting or direction was changed after results were seen.
