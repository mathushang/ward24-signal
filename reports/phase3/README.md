# Phase 3: testing the top Phase 2 signals

**All values on this page are estimates.** Numbers come from `metrics.json`, `crime_yearly.csv`, `library.csv`, `library_parts.csv` and `canopy.csv`, produced by `scripts/phase3_test.py`. Rules are in [`RULES.md`](RULES.md); they were committed before any result was computed (commit `6f0285f`). No rule was changed after seeing results. No point, street, building or address appears in any committed file.

## Verdicts at a glance

| Signal | Verdict | In one line |
|---|---|---|
| M1G robbery (+36%) | **Solid gap** | More than chance, above twins in 10 of 12 years, spread across the area. Falling over time. |
| M1J robbery (+93%) | **Real but small** | More than chance, but much of the recent excess is at one spot, and it is above twins in only 8 of 12 years. |
| M1J auto theft (+50%) | **Real but small** | A recent rise (2024 to 2025), concentrated at a few spots. Over 10 years M1J is *below* its twins. |
| M1E library access (+45% straight line) | **Real but small** | About 30% farther on foot (estimate). The nearest branch is also smaller, with fewer hours. It does not hold with 5 twins. |
| M1G library access (+52% straight line) | **Likely chance or data artefact** | Measured on real walking routes, M1G is inside the twins' normal range. |
| Tree canopy, M1E and M1G (2018 data) | **Solid gap, better** | About half again as much canopy as similar places. |
| Tree canopy, M1H, M1J, M1M (2018 data) | About the same | Not robust across twin counts. |

"Real but small" is the rules' label for a gap that is more than chance but **narrow**: localised to one spot, intermittent over the years, or under 25%. For M1J robbery and auto theft the percentage gap is large, but it is narrow in that sense.

## 1. Crime signals

Reported January 2025 to September 2026 (21 months). The chance test asks how likely the observed count would be if the area matched its twins. Trends use 2021 residents for every year.

| | M1J robbery | M1G robbery | M1J auto theft |
|---|---|---|---|
| Reported vs expected (21 months) | 24 vs 12.4 | 51 vs 37.6 | 70 vs 46.8 |
| Chance of this many or more if it matched twins | 0.2% | 2.1% | 0.1% |
| 2016 to 2025, reported vs expected | 125 vs 91 (+37%) | 344 vs 288 (+19%) | 220 vs 264 (**−17%**) |
| Years above twins, 2014 to 2025 | 8 of 12 | 10 of 12 | 4 of 12 |
| Ratio to twins, 2014–19 vs 2020–25 | 1.49 vs 1.24 (flat) | 1.39 vs 1.07 (falling) | 1.01 vs 0.83 (flat) |
| Share at busiest single spot (twins' median) | 29% (18%) | 10% (19%) | 21% (10%) |
| Share at top 3 spots (twins' median) | 46% (43%) | 25% (37%) | 51% (24%) |
| Inside twins' range without the busiest spot? | Yes: **localised** | No | Yes: **localised** |
| Outdoors / apartment premises (twins) | 63% / 13% (47% / 10%) | 51% / 8% (49% / 13%) | 64% / 23% (57% / 5%) |

**In plain language:**
- **M1G robbery** is the most solid crime signal. It is not chance, it is spread out rather than tied to one place, and M1G has been above its twins almost every year since 2014. But the gap is shrinking: from about 40% above twins in 2014–2019 to about 7% above in 2020–2025, before rising again in the last 21 months.
- **M1J robbery** is not chance either; over 10 years M1J is 37% above its twins. But the recent doubling leans heavily on one spot. Take that spot out, and M1J falls back inside the twins' normal range. It also swings year to year: below twins in 2021 and 2022, nearly double in 2025.
- **M1J auto theft** is a recent and concentrated rise. Half of the recent thefts are at three spots, and apartment settings make up 23%, against 5% for twins. Over 2016 to 2025 as a whole, M1J has *fewer* auto thefts than its twins. This looks like a current hotspot, not a lasting feature of the area.

The spots themselves stay out of committed files. Police locations are already rounded to the nearest intersection, and the ground rules forbid street-level claims that have not been checked in person.

## 2. Library access

Phase 2 measured a straight line. Here, each census block's walking distance runs along the City's street and trail network to the nearest of Toronto's 100 physical branches. Expressways, ramps, rail and hydro corridors are excluded. Each area is then compared with its twins measured the same way.

| | M1E | M1G |
|---|---|---|
| Walking distance to nearest branch | 2.26 km vs 1.74 km (+30%) | 1.98 km vs 1.70 km (+17%) |
| Outside twins' range? | Yes with 10 and 20 twins, not with 5 | No |
| Weekly hours of that branch | 55 vs 62 (below range with 10 twins, not 5) | 69 vs 65 (in range) |
| Size of that branch | 8,390 vs 15,014 sq ft (**smaller, robust**) | 26,640 vs 15,697 sq ft (in range) |

**Who is farther than 1.5 km on foot** (about 20 minutes; rounded to hundreds):

| Area | Part | Residents | Beyond 1.5 km |
|---|---|---|---|
| M1E | West Hill (Ward 24 part) | 13,400 | 13,400 |
| M1E | Morningside | 11,800 | 11,800 |
| M1E | Guildwood | 7,800 | 1,300 |
| M1G | Golfdale-Cedarbrae-Woburn | 20,000 | 11,500 |
| M1G | Morningside | 5,900 | 5,900 |
| M1G | Woburn North | 5,200 | 5,200 |

**In plain language:**
- **M1G's library gap was mostly an artefact of straight-line distance.** On real walking routes it is inside the normal range for places like it, and its nearest branch is larger and open longer than average.
- **M1E's gap is real but modest.** Its residents walk about 30% farther than in similar places. The branch they reach is about half the typical size, with somewhat fewer hours.
- **Where:** almost everyone in the West Hill and Morningside parts of M1E (about 25,000 people) lives more than 1.5 km on foot from a branch. In Guildwood, which has its own branch nearby, few do.
- **Transit:** travel time by bus was not modelled. It would need TTC schedules and a routing engine, and is listed as a limit.

## 3. Tree canopy (2018 data)

The 2018 Toronto Land Cover study is the City's latest published canopy map, about 8 years old as of this report. Canopy share of land is compared with twins exactly as in Phase 2.

| Area | Canopy share | Twins expect | Gap | Verdict |
|---|---|---|---|---|
| M1E | 36% | 24% | +48% | **Solid gap, better** |
| M1G | 35% | 23% | +52% | **Solid gap, better** |
| M1H | 19% | 20% | −7% | About the same |
| M1J | 35% | 24% | +45% | About the same (holds with 10 twins only) |
| M1M | 43% | 36% | +21% | About the same |

City-wide canopy in this data is 26.2% of land. M1E and M1G are clearly greener than places with similar people and housing. That is a strength to protect, not a gap to fix, and it only holds as of 2018.

## 4. What would change each verdict

| Signal | Would become stronger if... | Would become weaker if... |
|---|---|---|
| M1G robbery (solid) | 2026 full-year stays at or above 1.25 times twins | the falling trend continues and 2026 lands under 1.25 times twins → "real but small" |
| M1J robbery (real but small) | the excess persists *without* the busiest spot in 2026 data → "solid gap" | 2026 falls back to the twin rate → "likely chance" |
| M1J auto theft (real but small) | the rise continues in 2026 and spreads beyond the top 3 spots | 2026 returns below twins, matching the 10-year picture → "likely chance or data artefact" |
| M1E library (real but small) | transit travel times also show a gap, or the gap holds with 5 twins | transit times put M1E inside the twins' range |
| M1G library (artefact) | transit travel times show a gap that walking does not | (already the weakest verdict) |
| M1E, M1G canopy (solid, better) | newer canopy data confirms it | newer data shows major canopy loss since 2018 |

## 5. Dashboard data

`dashboard/` holds three files built by `scripts/build_dashboard.py` from committed report files only:
- `scorecard.json`: 121 rows. Every Phase 2 domain and area, plus Phase 3's walking distance, library hours and size, tree canopy, and the ward-level capital row. Each row has its gap vs twins, direction, data quality, verdict, a plain one-line note, `estimate: true`, and a `source` naming the script, file and row.
- `findings.json`: 12 tested findings from Phases 1b, 1c and 3, each with verdict, evidence (each item with its own `source`), limits and date.
- `limits.json`: 9 "what we can't see" items, each pointing to the report that explains it.

Rows not tested beyond Phase 2 say "screened gap, not yet tested" or "about the same (screened)". No file contains a street, building or address.

## Limits

- **Crime:** counts are reported incidents. Police move locations to the nearest intersection. Yearly rates use 2021 residents throughout.
- **Library walking distance:** runs from census-block centres along streets and trails, not door to door. It ignores hills, crossings and safety.
- **Canopy:** dated 2018. The study's classes come from aerial imagery.
- **Twins:** M1M (2,257 residents) remains a small area and is flagged throughout.

## Reproduce

```bash
python scripts/fetch_data.py
# 2018 canopy (not in fetch_data.py; 436 MB): "2018 Tree Canopy Study Geodatabase" from
# open.toronto.ca dataset forest-and-land-cover, saved as data/raw/canopy2018/canopy.zip
python scripts/phase1_census.py && python scripts/phase1_twins.py
python scripts/phase1b_explain.py && python scripts/phase1c_test.py
python scripts/phase2_scan.py
python scripts/phase3_test.py
python scripts/build_dashboard.py
```

Sources: Toronto Police Service Community Safety Indicators; City of Toronto Open Data (Library Branch General Information, Centreline, Forest and Land Cover 2018, Green Spaces, City Wards, Neighbourhoods), Open Government Licence, Toronto. Statistics Canada 2021 Census Profile and boundary files.
