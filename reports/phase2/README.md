# Phase 2: ward-wide scan. Where does Ward 24 differ most from places like it?

**All values on this page are estimates.** They come from `scorecard.csv`, `ranked.csv`, `capital_ward.csv` and `metrics.json`, produced by `scripts/phase2_scan.py`. The figure is drawn by `scripts/phase2_chart.py`. No building or address detail appears anywhere in Phase 2.

## Rules (decided before results)

The full rules are in [`RULES.md`](RULES.md). They were committed before any Ward 24 result was computed (commit `5b080a1`). In short:
- **Twins.** Each of Ward 24's five postal areas is compared with census twins elsewhere in Toronto. Each neighbourhood part is matched separately and weighted by population (the Phase 1b fix).
- **Normal range.** "Outside the normal range" means outside the middle half of the twins.
- **Robust.** A gap counts only if it holds with 5, 10 **and** 20 twins.
- **Too few events.** Rows with fewer than 10 actual and fewer than 10 expected events are shown but not judged.
- **Direction.** Fixed per measure in advance. 311 volumes are neutral ("higher" or "lower", never "better" or "worse").
- **Ranking.** Two measured orders: (a) size of gap, where halving and doubling count the same; (b) residents affected.
- **Judgment.** A separate column, written after ranking and never used to order anything.

**Changed after seeing data** (also listed in `RULES.md`):
- M1M's zero child care gets no size rank.
- The residents rank is shown as a 1-to-5 order of area size.
- One label was changed.

No measure, threshold or twin setting was changed.

![Ward 24 scorecard](scorecard.png)

## The five biggest gaps, in plain language

1. **M1J: rental homes in "needs improvement" buildings.**
   - About 41 for every 100 renter households, against about 4 in similar places (estimate). Worse.
   - This rests on 5 buildings, and counts units against households.
   - Phase 1c found residents in M1J do report building problems, at about 1.7 times the rate of similar places. So read this as a building-condition gap, not a silence gap.
2. **M1J: half the road and transportation 311 requests of similar places** (−51%). Lower, not better or worse. Phase 1b found M1J also has fewer collisions per resident than its twins, so fewer road problems is a likely reason.
3. **M1J: about twice the reported robberies of similar places** (+93%; 24 reported in 21 months against about 12 expected). Worse. Auto theft is also higher (+50%).
4. **M1E: about half the collisions that kill or seriously injure someone, per resident** (−47%; 21 in 10 years against about 39 expected). Better. This is the largest area in the ward (33,025 people).
5. **M1J: about half the water and sewer 311 requests of similar places** (−46%). Lower. There is still no open data to tell whether that means fewer problems or fewer reports (Phase 1c).

**Where Ward 24 does better:**
- Break-ins are 36% to 43% lower than similar places in M1E, M1H and M1J.
- Recreation centres are closer than in similar places in four of five areas.
- M1E and M1G have more City street trees per km of road (+24%, +32%).
- M1E has more child care spaces per young child (+40%).

**Gaps touching the most people:**
- **M1E (33,025 people):** fewer serious collisions, break-ins and auto thefts, but libraries are farther (+45%) and assaults slightly higher (+13%).
- **M1G (31,064 people):** libraries are farther (+52%) and robbery is higher (+36%).

**The pattern:** M1J, home to about 15,000 people, carries the most and largest gaps:
- worse rental-building condition, robbery and auto theft;
- lower 311 use in four divisions;
- recreation centres that are closer, and fewer break-ins.

**City investment (weak data, kept separate):**
- Ward-specific projects in the City's 2026 to 2035 capital plan come to about \$171 per Ward 24 resident, against about \$974 in the 5 most census-similar wards (−82%). Ward 24 is below the range at 3, 5 and 10 comparison wards.
- But only 12.7% of the plan's dollars are tagged to a single ward. City-wide programs (transit, water, roads) are not counted, and single large projects swing ward totals.
- Treat it as a question to ask, not a finding.

## Scorecard: every domain and area

Gap vs expected from twins. **Bold** = outside the normal range with 5, 10 and 20 twins. Each row's data quality (strong, usable, weak, none) follows the rules. M1M has 2,257 residents: read with care.

| Domain | Measure | Data | M1E | M1G | M1H | M1J | M1M |
|---|---|---|---|---|---|---|---|
| Road safety | Killed/seriously injured collisions, per resident | strong | **-47% better** | +29% | -18% | +17% | too few |
| Road safety | Killed/seriously injured collisions, per km of road | strong | -37% | +20% | +10% | +26% | too few |
| Crime | Assault | usable | **+13% worse** | -5% | **-29% better** | -23% | **-16% better** |
| Crime | Break and enter | usable | **-40% better** | +18% | **-43% better** | **-36% better** | -17% |
| Crime | Auto theft | usable | **-35% better** | +21% | -21% | **+50% worse** | **+32% worse** |
| Crime | Robbery | usable | -13% | **+36% worse** | +28% | **+93% worse** | too few |
| Crime | Theft over $5,000 | usable | -28% | +38% | -41% | -33% | too few |
| Housing | Rental homes in 'needs improvement' or worse buildings | usable | -17% | +23% | -53% | **+879% worse** | -100% |
| City services (311) | All 311 requests | strong | -5% | +8% | -3% | **-34% lower** | +2% |
| City services (311) | Roads and transportation | strong | -12% | +9% | -15% | **-51% lower** | -21% |
| City services (311) | Garbage and recycling | strong | -2% | +12% | +11% | **-23% lower** | +6% |
| City services (311) | Bylaw (licensing and standards) | strong | +9% | +8% | -2% | -11% | **+62% higher** |
| City services (311) | Trees and environment | strong | -10% | +10% | **+28% higher** | **-42% lower** | **-29% lower** |
| City services (311) | Water and sewers | strong | **-35% lower** | +6% | -14% | **-46% lower** | **-16% lower** |
| City services (311) | 311 contact centre | strong | **+42% higher** | **+78% higher** | +50% | **-26% lower** | **+56% higher** |
| Environment | City street trees per km of road | usable | **+24% better** | **+32% better** | +14% | +8% | **-44% worse** |
| Access | Distance to a library | usable | **+45% worse** | **+52% worse** | -4% | **+35% worse** | +24% |
| Access | Distance to a recreation centre | usable | **-18% better** | **-21% better** | +3% | **-35% better** | **-43% better** |
| Access | Distance to a park | usable | -4% | +1% | +38% | +16% | -5% |
| Access | Child care spaces per child aged 0 to 4 | usable | **+40% better** | -4% | -25% | +37% | **-100% worse** |

City investment (ward level, **weak**): Ward 24 is **−82%** against the 5 most similar wards, below range at 3, 5 and 10 wards. Detail in `metrics.json` and `capital_ward.csv`.

## Ranked gaps

Only robust gaps with enough events are ranked: 39 rows. The size and residents columns are measured. The last column is **judgment**, written after ranking and never used to order anything.

| Size rank | Residents rank | Area | Measure | Ward 24 (est.) | Twins expect (est.) | Gap | Direction | Residents | Data | JUDGMENT (not measured): can a councillor influence this? |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 4 | M1J | Rental homes in 'needs improvement' or worse buildings | 40.8 % | 4.17 | +879% | worse | 15,230 | usable | Partly: RentSafeTO is City bylaw enforcement, so a councillor can press for audits, inspections and follow-up; repairs remain the owner's job. |
| 2 | 4 | M1J | Roads and transportation | 21.6 per 1,000 a year | 44.2 | -51% | lower | 15,230 | strong | Indirectly: volumes reflect residents' reporting as much as problems; a councillor can promote 311 and ask divisions about local service levels. |
| 3 | 4 | M1J | Robbery | 0.9 per 1,000 a year | 0.466 | +93% | worse | 15,230 | usable | Limited: police-led; a councillor can push for community safety partnerships, lighting and transit-stop safety. |
| 4 | 1 | M1E | Killed/seriously injured collisions, per resident | 6.36 per 100,000 a year | 11.9 | -47% | better | 33,025 | strong | Yes: speed limits, signal timing, safety zones and road redesign are City decisions that local councillors often start. |
| 5 | 4 | M1J | Water and sewers | 6.88 per 1,000 a year | 12.7 | -46% | lower | 15,230 | strong | Indirectly: volumes reflect residents' reporting as much as problems; a councillor can promote 311 and ask divisions about local service levels. |
| 6 | 5 | M1M (small) | City street trees per km of road | 58.3 per km | 104 | -44% | worse | 2,257 | usable | Yes: street tree planting is City Urban Forestry, and councillors can request plantings and budget. |
| 7 | 2 | M1G | 311 contact centre | 3.04 per 1,000 a year | 1.71 | +78% | higher | 31,064 | strong | Indirectly: volumes reflect residents' reporting as much as problems; a councillor can promote 311 and ask divisions about local service levels. |
| 8 | 5 | M1M (small) | Distance to a recreation centre | 0.444 km | 0.783 | -43% | better | 2,257 | usable | Partly: set by the City's facilities master plan and capital budget; long time frames. |
| 9 | 3 | M1H | Break and enter | 0.913 per 1,000 a year | 1.59 | -43% | better | 21,902 | usable | Limited: as for assault; prevention programs and environmental design are the City-side levers. |
| 10 | 4 | M1J | Trees and environment | 6.77 per 1,000 a year | 11.7 | -42% | lower | 15,230 | strong | Indirectly: volumes reflect residents' reporting as much as problems; a councillor can promote 311 and ask divisions about local service levels. |
| 11 | 1 | M1E | Break and enter | 1.18 per 1,000 a year | 1.95 | -40% | better | 33,025 | usable | Limited: as for assault; prevention programs and environmental design are the City-side levers. |
| 12 | 5 | M1M (small) | Bylaw (licensing and standards) | 63.6 per 1,000 a year | 39.2 | +62% | higher | 2,257 | strong | Indirectly: volumes reflect residents' reporting as much as problems; a councillor can promote 311 and ask divisions about local service levels. |
| 13 | 4 | M1J | Break and enter | 1.01 per 1,000 a year | 1.58 | -36% | better | 15,230 | usable | Limited: as for assault; prevention programs and environmental design are the City-side levers. |
| 14 | 5 | M1M (small) | 311 contact centre | 3.63 per 1,000 a year | 2.33 | +56% | higher | 2,257 | strong | Indirectly: volumes reflect residents' reporting as much as problems; a councillor can promote 311 and ask divisions about local service levels. |
| 15 | 4 | M1J | Distance to a recreation centre | 0.405 km | 0.628 | -35% | better | 15,230 | usable | Partly: set by the City's facilities master plan and capital budget; long time frames. |
| 16 | 1 | M1E | Water and sewers | 10.1 per 1,000 a year | 15.5 | -35% | lower | 33,025 | strong | Indirectly: volumes reflect residents' reporting as much as problems; a councillor can promote 311 and ask divisions about local service levels. |
| 17 | 1 | M1E | Auto theft | 1.76 per 1,000 a year | 2.7 | -35% | better | 33,025 | usable | Limited: mostly a police and provincial matter; the City-side levers are small. |
| 18 | 2 | M1G | Distance to a library | 1.34 km | 0.883 | +52% | worse | 31,064 | usable | Partly: branch locations are Toronto Public Library Board decisions over decades; a councillor can advocate in capital planning. |
| 19 | 4 | M1J | All 311 requests | 103 per 1,000 a year | 156 | -34% | lower | 15,230 | strong | Indirectly: volumes reflect residents' reporting as much as problems; a councillor can promote 311 and ask divisions about local service levels. |
| 20 | 4 | M1J | Auto theft | 2.63 per 1,000 a year | 1.76 | +50% | worse | 15,230 | usable | Limited: mostly a police and provincial matter; the City-side levers are small. |
| 21 | 1 | M1E | Distance to a library | 1.42 km | 0.978 | +45% | worse | 33,025 | usable | Partly: branch locations are Toronto Public Library Board decisions over decades; a councillor can advocate in capital planning. |
| 22 | 1 | M1E | 311 contact centre | 2.81 per 1,000 a year | 1.98 | +42% | higher | 33,025 | strong | Indirectly: volumes reflect residents' reporting as much as problems; a councillor can promote 311 and ask divisions about local service levels. |
| 23 | 5 | M1M (small) | Trees and environment | 19.8 per 1,000 a year | 28.1 | -29% | lower | 2,257 | strong | Indirectly: volumes reflect residents' reporting as much as problems; a councillor can promote 311 and ask divisions about local service levels. |
| 24 | 3 | M1H | Assault | 4.96 per 1,000 a year | 6.94 | -29% | better | 21,902 | usable | Limited: policing is set by the Police Services Board; a councillor can back local safety programs, lighting and youth and community services. |
| 25 | 1 | M1E | Child care spaces per child aged 0 to 4 | 40.1 per 100 children | 28.7 | +40% | better | 33,025 | usable | Limited: licensing is provincial; the City manages subsidies and can seek spaces in new buildings and schools. |
| 26 | 2 | M1G | Robbery | 0.938 per 1,000 a year | 0.691 | +36% | worse | 31,064 | usable | Limited: police-led; a councillor can push for community safety partnerships, lighting and transit-stop safety. |
| 27 | 4 | M1J | 311 contact centre | 0.895 per 1,000 a year | 1.21 | -26% | lower | 15,230 | strong | Indirectly: volumes reflect residents' reporting as much as problems; a councillor can promote 311 and ask divisions about local service levels. |
| 28 | 4 | M1J | Distance to a library | 1.1 km | 0.816 | +35% | worse | 15,230 | usable | Partly: branch locations are Toronto Public Library Board decisions over decades; a councillor can advocate in capital planning. |
| 29 | 2 | M1G | City street trees per km of road | 113 per km | 85.7 | +32% | better | 31,064 | usable | Yes: street tree planting is City Urban Forestry, and councillors can request plantings and budget. |
| 30 | 5 | M1M (small) | Auto theft | 3.04 per 1,000 a year | 2.3 | +32% | worse | 2,257 | usable | Limited: mostly a police and provincial matter; the City-side levers are small. |
| 31 | 4 | M1J | Garbage and recycling | 32.8 per 1,000 a year | 42.8 | -23% | lower | 15,230 | strong | Indirectly: volumes reflect residents' reporting as much as problems; a councillor can promote 311 and ask divisions about local service levels. |
| 32 | 3 | M1H | Trees and environment | 13.8 per 1,000 a year | 10.8 | +28% | higher | 21,902 | strong | Indirectly: volumes reflect residents' reporting as much as problems; a councillor can promote 311 and ask divisions about local service levels. |
| 33 | 2 | M1G | Distance to a recreation centre | 0.499 km | 0.633 | -21% | better | 31,064 | usable | Partly: set by the City's facilities master plan and capital budget; long time frames. |
| 34 | 1 | M1E | City street trees per km of road | 117 per km | 94.4 | +24% | better | 33,025 | usable | Yes: street tree planting is City Urban Forestry, and councillors can request plantings and budget. |
| 35 | 1 | M1E | Distance to a recreation centre | 0.537 km | 0.656 | -18% | better | 33,025 | usable | Partly: set by the City's facilities master plan and capital budget; long time frames. |
| 36 | 5 | M1M (small) | Water and sewers | 16.9 per 1,000 a year | 20.1 | -16% | lower | 2,257 | strong | Indirectly: volumes reflect residents' reporting as much as problems; a councillor can promote 311 and ask divisions about local service levels. |
| 37 | 5 | M1M (small) | Assault | 2.53 per 1,000 a year | 3.01 | -16% | better | 2,257 | usable | Limited: policing is set by the Police Services Board; a councillor can back local safety programs, lighting and youth and community services. |
| 38 | 1 | M1E | Assault | 8.84 per 1,000 a year | 7.83 | +13% | worse | 33,025 | usable | Limited: policing is set by the Police Services Board; a councillor can back local safety programs, lighting and youth and community services. |
| - | 5 | M1M (small) | Child care spaces per child aged 0 to 4 | 0 per 100 children | 35.3 | -100% | worse | 2,257 | usable | Limited: licensing is provincial; the City manages subsidies and can seek spaces in new buildings and schools. |

## What we can't see

| Domain | What exists | Why it isn't used |
|---|---|---|
| **Transit** | TTC bus, streetcar and subway delay logs | Logged per route and incident, with no trips or riders to divide by, and a route serves many areas. No fair per-area rate without a weak proxy. **None.** |
| **311 time to resolve** | 311 open data | Has a status but no closing date. **None.** |
| **Heat vulnerability** | No public heat-vulnerability dataset found on Toronto Open Data | **None.** (A cooling-centre list exists; distance to it would be a proxy, not vulnerability.) |
| **Basement flooding outcomes** | "Basement flooding by ward" | Ward-level only, mixes the old 44-ward and current 25-ward maps, ends June 2023. **None usable.** 311 water and sewer requests are in the scorecard as a volume, not as flooding. |
| **Tree canopy** | 2018 Tree Canopy Study (large geodatabase) | Usable in principle but **not processed in this pass.** City street trees are used instead; they cover road allowances only, not private or park trees. A candidate for the next pass. |
| **City investment detail** | Capital plan by ward | Only 12.7% of dollars are ward-tagged. **Weak.** |

## How each measure was built (all estimates)

- **Road safety:** City and police KSI collisions, 2016 to 2025 (10 years, 3,286 collisions city-wide), counted once per collision, placed at the reported point. Per resident and per km of local, collector and arterial road.
- **Crime:** Toronto Police Community Safety Indicators, reported January 2025 to September 2026 (21 months), counted once per incident and category. Locations are moved by police to the nearest intersection; incidents with no location are dropped. Sexual assaults are not in this dataset.
- **Housing:** RentSafeTO latest evaluations. Units in buildings scoring under 85 (the City's yellow and red bands), divided by 2021 renter households. Only buildings with 3+ storeys and 10+ units are scored.
- **City services:** 311 requests January 2025 to October 2026, placed as in Phase 1, per 1,000 residents a year, for the six largest divisions and in total.
- **Street trees:** City street tree inventory per km of road.
- **Access:** straight-line distance from each census block's interior point to the nearest library branch (100), community recreation centre (280) or City park (1,630), averaged with population weights. Child care: licensed infant, toddler and preschool spaces at centres inside the area, per 100 children aged 0 to 4. Families also use centres outside their own area.
- **City investment:** 2026 to 2035 capital plan, ward-specific sub-projects only (amounts published in thousands of dollars), per resident. Compared with the most census-similar wards.

## Reproduce

```bash
python scripts/fetch_data.py
python scripts/phase1_census.py && python scripts/phase1_twins.py
python scripts/phase2_scan.py
python scripts/phase2_chart.py
```

Sources: City of Toronto Open Data (Motor Vehicle Collisions involving KSI, Community Safety Indicators, Apartment Building Evaluation, 311 Service Requests, Street Tree Data, Library Branch General Information, Parks and Recreation Facilities, Licensed Child Care Centres, Green Spaces, Capital Budget & Plan by Ward, Basement flooding by ward, TTC delay data, Centreline, City Wards, Neighbourhoods), Open Government Licence, Toronto. Statistics Canada 2021 Census Profile and boundary files, Statistics Canada Open Licence.
