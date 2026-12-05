# Phase 4: four lenses instead of one

**All values on this page are estimates.**
- **Sources:** `lenses.json`, `trends.csv`, `ranked.csv`, `shared_gaps.csv` and `metrics.json`, produced by `scripts/phase4_lenses.py` and `scripts/phase4_rank.py`. The standards and their citations are in `scripts/phase4_standards.py`.
- **Rules:** [`RULES.md`](RULES.md), committed before any result was computed (commit `8a6dd4d`). One addition made after seeing results is logged there; it changed no lens or verdict.

Until now every finding rested on one comparison: Ward 24 against census twins. Phase 4 adds three more for every scorecard row:
1. **City:** where the area sits among all Toronto areas, and against the city-wide rate.
2. **Standard:** whether it meets an official City or Toronto Public Library target, cited.
3. **Trend:** whether it is getting better or worse, and whether its gaps are widening or narrowing.

**Agreement** counts how many of the four lenses point the same way. It is a plain count, not a weighted score.

## What changed, in plain language

1. **The top finding is now clear: M1J's rental buildings.** It is the only row where all four lenses agree:
   - **Twins:** far above similar places.
   - **City:** in the worst 2% of Toronto areas.
   - **Standard:** misses the City's "satisfactory" band.
   - **Trend:** getting worse. Units in "needs improvement" buildings doubled between the first and latest evaluation cycles, from about 21 to about 41 per 100 renter households (estimate).
2. **The robbery findings weaken.** M1G (Phase 3 "solid gap") and M1J (Phase 3 "real but small") are still above twins and in the city's worst quarter. But over 12 years both rates **fell sharply**:
   - **M1G:** about half (−51%), from 2014–2019 to 2020–2025. Its gap to twins shrank from +25% to +4%, and to the city from +58% to +6%.
   - **M1J:** down 37%.
   The recent rise sits on top of a long fall. **Two of four lenses say worse and one says better.** These move from "gap" to "watch".
3. **M1E's road-safety advantage is shrinking.** M1E still has far fewer serious-injury collisions per resident than its twins and the city. But its own rate **rose 33%** from 2016–2020 to 2021–2025, and its advantage over twins narrowed from 59% to 28% below. A strength to watch, not to bank.
4. **M1E's library problem is the branch, not just the distance.**
   - **Branch size: three lenses agree.** The nearest branch is smaller than twins' and in the city's smallest fifth, and it is below TPL's 10,000 sq ft guideline for a neighbourhood branch.
   - **Walking distance:** two lenses agree.
   - **Hours:** in the city's lowest quarter, but they meet TPL's 40-hour guideline.
5. **M1G's library gap stays an artefact.** It looks far in a straight line (city's worst quarter), but on real walking routes it is in line with twins and not in the city's worst quarter. It also meets TPL's 1.6 km guideline.
6. **Strengths now confirmed by three lenses** (twins, city, trend or standard):
   - Fewer break-ins in M1E, M1H and M1J (falling over time too).
   - Recreation centres closer in M1E, M1G, M1J and M1M (also within the City's 2 km standard).
7. **Tree canopy stays a strength with a caveat.** M1E and M1G are greener than twins and the city. But both are below the City's 40% target for 2050, which only about 1 in 10 Toronto areas meets.
8. **New: shared gaps the twin method hid** (next section). The ones that put a Ward 24 area in the city's worst quarter:
   - M1H: child care, park distance.
   - M1G: rental buildings, serious collisions per km of road.
   - M1E: library hours.

## Shared gaps: where Ward 24 looks like its twins, but both are behind

These are the blind spot of twin matching: Ward 24 is no worse than places like it, but places like it are behind the city or an official standard.

**A. In the city's worst quarter** (the real blind spots):

| Area | What | Where it sits | Standard |
|---|---|---|---|
| M1H | Child care spaces per child aged 0 to 4 | 17th percentile; 43% below the city rate | Misses 50% coverage (as do 77% of Toronto areas) |
| M1H | Distance to a park | 83rd percentile (farther than most); 27% above the city average | No standard |
| M1G | Rental homes in "needs improvement" buildings | 82nd percentile; 82% above the city rate. The gap to the city **widened** between cycles | Misses (as do 77% of areas) |
| M1G | Serious collisions per km of road | 75th percentile, right at the line; 45% above the city rate. The gap is **narrowing** | Vision Zero goal of zero: not discriminating |
| M1E | Weekly hours of the nearest library | 21st percentile | Meets TPL's 40-hour guideline |
| M1M (small) | Walking distance to a library | 80th percentile | Guideline is a radius; see straight line |
| M1E, M1G, M1M | Straight-line distance to a library | 84th to 88th percentile | All meet TPL's 1.6 km radius. On walking routes only M1E (twins and city) and M1M (city) stay far. |

**B. Only an official target is missed, and most of Toronto misses it too:**
- **Rental homes, M1E and M1H:** some rental units are in yellow-band buildings. 77% of Toronto areas have some.
- **Child care, M1G and M1J:** below 50% coverage. 77% of areas are below it.
- **Tree canopy, M1H and M1J:** below 40%. 90% of areas are below it.

These are city-wide shortfalls, not Ward 24 problems, and they are listed for completeness.

## Re-ranked top findings (agreement of 3 or 4)

| Rank | Area | What | Agreement | Direction |
|---|---|---|---|---|
| 1 | M1J | Rental homes in "needs improvement" buildings | **4 of 4** | worse |
| 2 | M1M (small) | Size of nearest library | 3 | worse |
| 3 | M1E | Size of nearest library | 3 | worse |
| 4 | M1G | 311 contact centre requests | 3 | higher |
| 5 | M1M (small) | Distance to a recreation centre | 3 | better |
| 6 | M1H | Break and enter | 3 | better |
| 7 | M1E | Break and enter | 3 | better |
| 8 | M1M (small) | Bylaw (licensing and standards) 311 | 3 | higher |
| 9 | M1J | Break and enter | 3 | better |
| 10 | M1J | Distance to a recreation centre | 3 | better |
| 11 | M1E | 311 contact centre requests | 3 | higher |
| 12 | M1M (small) | Auto theft | 3 | worse |
| 13 | M1G | Distance to a recreation centre | 3 | better |
| 14 | M1E | Distance to a recreation centre | 3 | better |
| 15 | M1M (small) | Child care spaces per child (none inside the area) | 3 | worse |

The full order of all 121 rows is in `ranked.csv`. M1M has 2,257 residents; its rows are real but rest on small numbers.

## Which Phase 2 and Phase 3 conclusions change

| Earlier conclusion | Now |
|---|---|
| M1J rental buildings: building-condition gap, residents report (Phase 1c) | **Stronger.** 4 of 4 lenses, and the gap doubled between evaluation cycles. |
| M1G robbery: solid gap (Phase 3) | **Weaker.** 2 lenses worse, 1 better. Long-run rate halved and the gap to twins and city nearly closed by 2020–2025. The recent rise is the open question. |
| M1J robbery: real but small (Phase 3) | **Weaker.** Same pattern: long-run fall of 37%, gap to twins narrowing. |
| M1J auto theft: real but small (Phase 3) | **Unchanged.** Twins and trend say worse (rate up 83%); the city lens shows nothing unusual. |
| M1E serious collisions: half of twins (Phase 2, a strength) | **Qualified.** Still better than twins and city, but rising and the advantage is narrowing. |
| M1E library: real but small (Phase 3) | **Reframed.** The stronger signal is branch size (3 lenses); distance has 2. |
| M1G library: artefact (Phase 3) | **Unchanged.** |
| M1E, M1G canopy: solid gap, better (Phase 3) | **Unchanged, with context.** Both still miss the City's 40% target, like 90% of Toronto. |
| M1J low 311 use (Phases 1b to 2) | **Unchanged.** Below twins and in the city's lowest eighth (44% below the city rate). 311 use rose everywhere between periods, M1J included (+31%), and its gap stayed stable. |

## The standards used

All are official documents; none are judgment-based. Of all Toronto areas with 5,000+ residents, the share meeting each testable standard is shown, because a target that almost nobody meets says little about Ward 24 specifically.

| Measure | Standard | Source | Toronto areas meeting it |
|---|---|---|---|
| Serious collisions | Zero deaths and serious injuries; earlier goal of 20% fewer by 2026 | Vision Zero Plan Overview; Road Safety Plan 2017–2021 (PW14.1, 2016) | Zero: none (not discriminating). 20%: no stated baseline, not tested |
| Rental buildings | Green band 85+ "satisfactory"; audit for the lowest 2.5% | RentSafeTO Colour-Coded Signs; Evaluations & Audits (City of Toronto, 2026) | 23% (no units in buildings under 85) |
| Library distance | Neighbourhood branch: residents within a 1.6 km radius | TPL Service Delivery Model, 2024 Update, Appendix E | 90% |
| Library hours | Neighbourhood branch: 40 to 69 hours a week | same | 94% |
| Library size | Neighbourhood branch: 10,000 to 20,000 sq ft | same | 69% |
| Recreation centre | 2.0 km service radius (mid-size); 1 per 34,000 residents | Parks and Recreation Facilities Master Plan 2019–2038 | 99% |
| Child care | Licensed spaces for 50% of children aged 0 to 4 by 2026 | Licensed Child Care Growth Strategy 2017–2026 (CD19.2) | 23% |
| Tree canopy | 40% by 2050 | Actions to Reaffirm Toronto's Tree Canopy Target (2021); Strategic Forest Management Plan (2013) | 10% |
| 311 | Potholes repaired in 4 days; bylaw response by priority | City Potholes page; 311 performance report (2026) | Not measurable: no closing dates in open data |
| Parks, crime, street trees, capital | **No standard.** Parkland Strategy defines "low provision" but says no per-person standard exists; the Police Board's 2026–2030 plan sets no crime targets | | |

A few standards come from staff reports and guidelines rather than final Council decisions; the citations say which. TPL's figures are "service guidelines", not mandates.

## Trends: what each domain can show

| Domain | Periods compared | Notes |
|---|---|---|
| Crime | 2014–2019 vs 2020–2025 | Reported incidents, 2021 residents as the base for both periods |
| Serious collisions | 2016–2020 vs 2021–2025 | Small counts per area |
| 311 | 2022–2023 vs Jan 2025 to Oct 2026 | Use rose across the city, so "higher" appears almost everywhere; the gap trends matter more |
| Rental buildings | First 2023+ evaluation vs latest | Two cycles only |
| Street trees, access, child care, library, capital | One year only | No trend claimed |
| Canopy | One comparable year (2018) | The 2008 study exists but was not processed |

## Limits

- Every value is an estimate built on 2021 Census residents. Areas that grew since will look busier.
- Lenses can disagree for good reasons: twins control for who lives there, the city lens does not. A row with 2 of 4 is not "half true".
- The "trend" lens is the area's own change; a city-wide rise or fall moves every area together.
- Shared gaps against standards that most of Toronto misses are city-wide shortfalls, not Ward 24 problems.

## Reproduce

```bash
python scripts/fetch_data.py                                  # now includes 311 for 2022 to 2024
python scripts/phase1_census.py && python scripts/phase1_twins.py
python scripts/phase1b_explain.py && python scripts/phase1c_test.py
python scripts/phase2_scan.py && python scripts/phase3_test.py
python scripts/build_dashboard.py                             # Phase 3 scorecard first
python scripts/phase4_lenses.py && python scripts/phase4_rank.py
python scripts/build_dashboard.py                             # again, to merge the lenses
```
