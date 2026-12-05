# Phase 4 rules

Written 5 December 2026, after checking which data and official standards exist, and **before computing any Phase 4 result**. Coded in `scripts/phase4_lenses.py` and `scripts/phase4_standards.py`. Changes made after seeing results are listed at the bottom.

Every row of `dashboard/scorecard.json` gets four lenses. Each lens says **worse**, **better**, **higher** or **lower** (for neutral 311 volumes), or gives no signal. All values are estimates.

## Lens 1: twins (existing)

- The Phase 2/3 result, unchanged.
  - A row with a robust gap, or a Phase 3 verdict of "solid gap" or "real but small", gives that direction.
  - Rows judged "likely chance or data artefact", "superseded", "about the same" or "too few events" give no signal.

## Lens 2: the whole city

- **Comparison group:** every ward-by-postal-area cell in Toronto with at least 5,000 residents, Ward 24's included.
- **Reported for each row:**
  - the city median of those cells;
  - the city total, a pooled rate such as all events divided by all residents, not an average of areas;
  - the area's gap to both;
  - its percentile among the cells.
- **Signal:** given only when the area is outside the middle half of all cells, i.e. in the top or bottom quarter. Otherwise none.

## Lens 3: an official standard

### When a standard counts

- **Official:** it must be in an official City of Toronto or Toronto Public Library document, and the source is cited on every row.
- **Quantitative:** it must state a number.
- **Nothing invented:** no judgment-based targets. Where none exists the row says **"no standard"**.
- **Not measurable:** a standard that needs data we do not have says **"standard exists, not measurable here"**.

### Signal

- Meets the standard: **better**. Misses it: **worse**.
- **"Not discriminating":** a goal that every area in the city misses by definition (Vision Zero's goal of zero) is shown but gives no signal.

### Standards used

| Measure | Standard (source) | Applied as |
|---|---|---|
| Collisions with killed or seriously injured people | Vision Zero: reduce deaths and serious injuries to zero (City of Toronto, Vision Zero Plan Overview). Also an original goal of 20% fewer KSI collisions by 2026 (Road Safety Plan 2017–2021, staff report PW14.1, June 2016). | Zero goal: every area misses it, so **not discriminating**. 20% goal: no baseline year stated in the source, so **standard exists, not measurable here**. |
| Rental homes in "needs improvement" or worse buildings | RentSafeTO colour bands: green 85–100 "satisfactory", yellow 70–84, red 0–69 (City of Toronto, RentSafeTO Colour-Coded Signs, 2026). Audit: lowest 2.5% each year. | **Meets** if no rental units in the area are in buildings below 85. |
| Distance to a library (straight line) | TPL neighbourhood branch: residents within a 1.6 km radius (TPL Service Delivery Model, 2024 Update, Appendix E, Oct 2023). | **Meets** if the average resident is within 1.6 km in a straight line. The walking-distance row refers to this row. |
| Weekly hours of nearest library | TPL neighbourhood branch: open 40 to 69 hours a week (same source). | **Meets** if the nearest branch averages 40 hours or more. |
| Size of nearest library | TPL neighbourhood branch: 10,000 to 20,000 sq ft (same source). | **Meets** if the nearest branch averages 10,000 sq ft or more. |
| Distance to a recreation centre | One community recreation centre per 34,000 residents; 2.0 km service radius for mid-size centres (Parks and Recreation Facilities Master Plan 2019–2038, 2017). | **Meets** if the average resident is within 2.0 km in a straight line. |
| Child care spaces per child aged 0 to 4 | Licensed child care for 50% of children aged 0 to 4 by 2026 (Licensed Child Care Growth Strategy 2017–2026, CD19.2, 2017). | **Meets** at 50 spaces or more per 100 children aged 0 to 4 inside the area. |
| Tree canopy share (2018) | 40% canopy cover by 2050 (Actions to Reaffirm Toronto's Tree Canopy Target, staff report, Nov 2021; first set in the Strategic Forest Management Plan, 2013). | **Meets** at 40% or more. |
| 311 volumes | Service standards exist, e.g. potholes repaired within 4 days of a report, and bylaw response times by priority (City of Toronto pages and 2026 311 performance report). | All are measured from request to completion. Open data has no closing dates, so **standard exists, not measurable here**. |
| Distance to a park | Parkland Strategy (2019) defines "low provision" as 12 m² or less of parkland per person within 500 m, and says no recognised per-person standard exists. | A classification, not a target, and not what we measure: **no standard**. |
| Crime, street trees, capital per resident | None found (Police Services Board Strategic Plan 2026–2030 sets no crime-rate targets; no ward capital equity standard found). | **No standard.** |

## Lens 4: trend

### Periods compared

| Domain | Earlier period | Later period |
|---|---|---|
| Crime | 2014–2019 | 2020–2025 |
| KSI collisions | 2016–2020 | 2021–2025 |
| 311 | 2022–2023 | Jan 2025 to Oct 2026, annualised (2024 is left out so the periods don't touch) |
| RentSafeTO | Each building's first 2023+ evaluation | Its latest evaluation |

The same 2021 residents are used for both periods.

### Signal and gap trends

- **Own trend:** the area's value changing by 10% or more between periods gives worse, better, higher or lower. Less than 10% is "stable", with no signal.
- **Gap to twins and gap to city:**
  - "widening" if the later gap is at least 10 percentage points bigger and in the same direction;
  - "narrowing" if at least 10 points smaller;
  - "flipped" if it changed sides;
  - otherwise "stable".
- **One year only:** street trees, access, child care, library and capital. The canopy row is "one comparable year". The 2008 canopy study exists but was not processed, so no canopy trend is claimed.

## Agreement

- **Agreement:** the number of lenses (of 4) pointing in the most common direction among lenses that give a signal. A plain count, not a weighted score.
- **Lenses disagreeing** and **lenses available** are reported beside it. A tie between directions is labelled "mixed".

## Shared gap (the twins' blind spot)

A row is flagged when **both** hold:
1. The twins lens gives no signal (Ward 24 looks like its twins).
2. The area is in the city's worst quarter of cells, **or** misses a discriminating official standard.

These are called out separately in the report.

## Re-ranking

- **Order:** agreement count first (highest first), then the Phase 2 size of gap.
- Rows with agreement of 3 or 4 in one direction are the new top findings.
- The report states plainly which Phase 2/3 conclusions change.

## Changes after seeing data

1. **Added context, not a lens input.** After seeing that several areas missed the canopy, child care and rental-building standards, we added the share of all Toronto areas (5,000+ residents) that meet each testable standard (`share_of_toronto_cells_meeting_standard` in `metrics.json`). It changes no lens, agreement count, shared-gap flag or rank. It is used in the report to separate city-wide shortfalls from Ward 24 ones.
2. **New script.** `scripts/phase4_rank.py` writes the re-ranked list using the ordering rule above. No rule changed.
