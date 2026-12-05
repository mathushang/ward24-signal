# Phase 1c: stress test of the M1J rental-building lead

**All rates and comparisons on this page are estimates.** Numbers come from `metrics.json`, `themes_vs_similar.csv` and `matched_311.csv`, produced by `scripts/phase1c_test.py`. Buildings are called "M1J building A" to "E" here; names and addresses stay in a local file that is never committed. Nothing here has been checked in person.

## Verdict: the under-reporting lead is weaker. The building problem is stronger.

**In plain language:** the five M1J buildings really are among the weakest in Toronto on the City's inspections, and most got worse at their latest evaluation. But residents are not quiet about it. M1J files about 1.7 times as many property-standards complaints per renter household as its twins (estimate). That is the 311 type that covers the common-area, security and pest problems these buildings score poorly on. So this is not "silent need". It is "known problems in ageing buildings, being reported, and getting worse." That belongs in the brief's "coming soon" or "fair share" sections, not "who we're not hearing from".

**What changes from Phase 1b:**
- **M1J rental buildings:** from "likely under-reporting" to **"not under-reporting: residents report, problems persist"**.
- **M1J overall:** from "likely under-reporting" to **"can't tell yet"**.
  - The 34% overall gap (Phase 1b estimate) is still there.
  - Its road part is explained by fewer collisions.
  - Its building part is now explained the other way (residents are reporting).
  - What remains unexplained is mainly water and sewer requests, which have no independent check in open data.

## 1. Is "low-scoring" a fair label?

Partly. It is fair compared with other buildings, but too strong compared with the City's own scale.

| | Score | City band | Percentile, all Toronto buildings | Percentile in its evaluation year |
|---|---|---|---|---|
| M1J building A | 70 | Yellow: needs improvement | 1st | 0th |
| M1J building B | 73 | Yellow: needs improvement | 2nd | 1st |
| M1J building C | 73 | Yellow: needs improvement | 2nd | 1st |
| M1J building D | 79 | Yellow: needs improvement | 6th | 7th |
| M1J building E | 84 | Yellow: needs improvement | 14th | 14th |

- **City bands** (City colour-sign bands): green 85 to 100 "satisfactory", yellow 70 to 84 "needs improvement", red 0 to 69 "needs significant improvement". All five are yellow; none is red. City-wide, 84.8% of buildings are green, 14.6% yellow and 0.6% red.
- **Audit range:** the City audits buildings in the bottom 2.5% of that year's evaluations. Buildings A, B and C are in that range for their year.
- **New label:** "in the City's 'needs improvement' band and in the bottom 15% of Toronto buildings". Phase 1b's cut-off ("below 88", the bottom quarter) overstated things for M1H, where three of four flagged buildings are actually green (see section 7).
- **Building A is a special case.** Its inspection score is 86 (green). It drops to 70 because of a 16-point deduction for City orders and notices. Only 12.4% of Toronto buildings carry any such deduction. Orders follow investigations, so building A is under active enforcement, not ignored.

## 2. Which parts of the evaluation pull them down?

Each RentSafeTO item is scored 1 to 3. We grouped the 50 items into eight themes and compared each building with similar buildings: private, built 1955 to 1985, 8+ storeys (820 city-wide, 106 in M1J's twin areas). A theme counts as **weak** if the building is in the bottom tenth of similar buildings city-wide **and** below the median of similar buildings in the twin areas.

| Theme | M1J buildings weak on it (of 5) |
|---|---|
| Security and lighting (intercom, doors, mail, lobby and stairwell lighting) | 4 |
| Mechanical and electrical (common-area ventilation, electrical) | 4 |
| Elevators | 2 |
| Common areas (walls, floors, stairs, cleanliness, laundry) | 2 |
| Garbage rooms and chutes | 2 |
| Plans, logs and notices | 2 |
| Pests | 1 |
| Exterior and grounds | 1 |

- **Items at the lowest score:** buildings B and C each have 12 or more items scored 1 out of 3. A typical similar building has 1. Buildings A and D have 5 each; building E has 1.
- **Method change:** a bottom-quarter cut-off was tried first and flagged nearly every theme. That happens because most buildings score the maximum on most items, so we tightened it to the bottom tenth. This change was made after seeing results.

## 3. Trend

Three of the five (515 of 990 units) dropped at their latest inspection:

| Building | Change in inspection score | City-wide percentile of that change |
|---|---|---|
| B | -6 | 15th |
| C | -5 | 17th |
| E | -9 | 9th |
| A | 0 (its drop came from orders) | |
| D | +5 | |

The typical Toronto building rose 3 points, and 34.7% declined. Since 2017 (ranked within each year, because the City changed its scoring in 2023):
- Building C has been in the bottom sixth every year.
- Buildings A and B have swung between the middle and the bottom.
- Buildings D and E were mid-pack or better until 2022, then fell sharply.
- Some of that fall may come from the 2023 method change rather than the buildings. We cannot separate the two.

## 4. Do residents complain about the specific problems?

311 requests by type, per 1,000 renter households a year, Jan 2025 to Oct 2026 (estimates; `matched_311.csv`):

| Problem | Matching 311 type | M1J | Twins median | Result |
|---|---|---|---|---|
| Security, common areas, mechanical, pests | Property Standards and Maintenance Violations | 65.0 (289 requests) | 37.7 (about 168 expected) | **Above twins**, also per resident |
| Heat and cooling | Adequate Heat, Excessive Heat, AC in a Rental Unit | 5.2 | 4.3 | In line |
| Garbage rooms | Waste Storage on a Multi-residential Property | 0.2 (1 request) | 0.7 (about 3 expected) | Below, but too few requests to mean anything |
| Elevators | none | | | Not testable: no 311 type for elevators (in Ontario, elevator safety is regulated by the provincial Technical Standards and Safety Authority) |

Two limits apply:
- 311 has no separate type for building pests. They fall under property standards. ("Integrated Pest Management Inspection" is a Forestry tree service.)
- Property-standards requests also cover houses, and we cannot tell which requests came from these buildings. The above-twins rate is for M1J as a whole.

## 5. How evaluations are triggered

From the City's RentSafeTO pages (read 5 December 2026; the City's "evaluation tool" page returned "not found"):
- Evaluations run on a **cycle**: at least every two years, according to the dataset notes. We found **nothing saying a tenant complaint or 311 request triggers an evaluation**. Owners can pay for a re-evaluation. Audits go to the bottom 2.5% of each year's scores.
- Complaints lead to bylaw investigations. Those can produce **orders and notices, which are deducted from the score** (1 point per order, 2 for an emergency order).

**What that means here:** inspection scores do not depend on complaints, so quiet buildings are not under-inspected. But a quiet building would collect fewer deductions and so look *better* than it is. M1J's low scores come mostly from the inspection itself, and building A carries large deductions. Both point to buildings that are inspected and reported on, not overlooked.

## 6. What would disprove the lead, and did we hit it?

Written before the results were read:

| If this were true... | ...it would mean | Result |
|---|---|---|
| D1. The buildings sit at or above the city median | Ordinary buildings, no lead | **Not hit.** All in the bottom 15% |
| D2. No category is weak against similar buildings | Score drops are spread thin, nothing specific | **Not hit.** Security and mechanical are weak in 4 of 5 |
| D3. Most units are in buildings whose inspection score rose | Problems already being fixed | **Not hit.** 515 of 990 units declined |
| D4. Residents file matching 311 types at or above twins | Residents are not quiet: **no under-reporting** | **Hit in substance.** Property standards is 1.7 times twins. Our coded test marks it "not hit" only because garbage storage is below twins, which rests on 1 request against about 3 expected |
| D5. Most low-score units are low because of City orders | Enforcement already active | **Partly.** True for building A (254 of 990 units), not the others |

D4 is the test that decides "under-reporting", and it was hit. The other four confirm the buildings have real, specific and worsening problems.

## 7. Side findings, checked briefly

**M1G roads: weaker.** "More collisions, fewer road requests per collision" is better explained by traffic than by quiet residents:
- **Collisions:** M1G has about twice the collisions per kilometre of road of its twins (138 vs 68 a year per 10 km, excluding highways), and 63% of its 1,316 collisions happen at just 10 spots. We did not compare that concentration with the twins.
- **Requests:** it files *more* road requests per kilometre of road than its twins (215 vs 200 a year per 10 km).
- **Highways don't explain it:** almost none of its collisions are next to Highway 401 (1.1%).

The low requests per collision reflect busy arterial intersections, not under-reporting.

**M1H buildings: weaker.** Of the four buildings flagged in Phase 1b:
- Three score 85 or 86, the City's green "satisfactory" band. The "low-scoring" label overstated them.
- One small building (48 units) is yellow at 79, with weak pests, security, common areas, garbage and mechanical scores.
- Property-standards and heat requests are in line with twins per renter household.

There is no sign of under-reporting. The one yellow building is worth a look on the same field visit.

## 8. Field check

A field sheet for the five M1J buildings, with addresses, the items the City scored lowest and what to look for, is saved locally at `data/processed/m1j_field_check.md`. It is git-ignored and must not be shared. It asks for public-area observation only:
- Is the RentSafeTO colour sign posted, and does it match?
- Notice board: is it current, and in which languages are notices written?
- Are City orders or audit notices posted?
- Are maintenance notices posted?
- Is a tenant association visible?
- How are tenants told to report problems?
- Lobby, door and intercom condition.
- Garbage areas and grounds.

## Limits

- Scores are the City's. Our themes and the "weak" cut-off are our own grouping, labelled as such.
- RentSafeTO looks at common areas and building systems, not inside units.
- 311 cannot be tied to a building: 87% of requests carry only a postal code.
- Pre-2023 and post-2023 scores use different methods. We compare them only as within-year rankings.
- **Re-identification:** anyone holding the City's public RentSafeTO data could match buildings A to E from their scores. This page only restates the City's published scores and adds no new claim about any building.

## Reproduce

```bash
python scripts/fetch_data.py      # adds pre-2023 RentSafeTO evaluations
python scripts/phase1_census.py && python scripts/phase1_twins.py
python scripts/phase1b_explain.py
python scripts/phase1c_test.py
```

Sources: City of Toronto Open Data (Apartment Building Evaluation 2023 to current and pre-2023, 311 Service Requests, Police Annual Statistical Report: Traffic Collisions, City Wards, Centreline), Open Government Licence, Toronto. City of Toronto RentSafeTO web pages (audits and evaluations, colour-coded signs, tenant service requests). Statistics Canada 2021 Census Profile and boundary files.
