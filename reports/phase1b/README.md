# Phase 1b: are M1E and M1J under-reporting, or do they just have fewer problems?

> **Update, Phase 1c:** the M1J rental-building verdict below is revised to "not under-reporting: residents report, problems persist", and M1J overall to "can't tell yet". M1J files about 1.7 times its twins' rate of property-standards complaints. Most M1H buildings flagged here are in the City's green band. See `reports/phase1c/README.md`.

**All rates and comparisons on this page are estimates.** Every number comes from `metrics.json`, `w24_parts.csv` or `cell_vs_twins.csv`, produced by `scripts/phase1b_explain.py`. Not for publication yet: nothing here has been checked in person.

## Verdicts

| Area | Verdict | Main reason |
|---|---|---|
| **M1E** | **Likely fewer problems** | The gap mostly disappears when each part of M1E is compared with places like it. Nothing else points to missing reports. |
| **M1J** | **Likely under-reporting, in rental buildings** | 2.4 times its twins' share of homes in low-scoring apartment buildings, but an ordinary number of building complaints. The gap gets bigger, not smaller, under a fairer comparison. |
| M1J roads | Likely fewer problems | Fewer collisions than its twins, and a normal number of road requests per collision. |
| Water and sewers (all areas) | Can't tell yet | No open data measures water and sewer problems independently of 311. |

Side findings in areas that were not low overall: **M1G roads** get fewer 311 requests per collision than twins (and has more collisions per resident), and **M1H** has more homes in low-scoring buildings than its twins without more complaints. Both are "likely under-reporting" for that one problem type and worth a look later.

## M1E in plain language

M1E is not one kind of place. Its three parts are very different (2021 Census, estimates):

| Part of M1E | Residents | Aged 65+ | Renters | Low income | Immigrated 2016 to 2021 |
|---|---|---|---|---|---|
| West Hill (Ward 24 part) | 13,376 | 14% | 55% | 19% | 5.3% |
| Morningside | 11,843 | 15% | 44% | 13% | 8.1% |
| Guildwood | 7,806 | 29% | 22% | 5% | 1.5% |

In Phase 1, M1E was matched to twins on its averages, which describe none of its parts well. This time we matched **each part to its own 10 twins** and weighted their 311 rates by how many people live in each part. Expected rate: **176 requests per 1,000 residents a year** (estimate), not 216. M1E's actual 166 is 5% below that, inside the normal range (148 to 203). Most of the Phase 1 gap came from comparing a mixed area with uniform ones.

**Is Guildwood driving it?** Only part of the picture can be checked, because 87% of requests carry only a postal code and cannot be split inside M1E. What can be checked is street requests pinned to an intersection, between January 2025 and October 2026:
- Guildwood files far fewer street requests per kilometre of road than the rest of M1E (12 vs about 37 a year per 10 km).
- But Guildwood also has far fewer police-reported collisions per resident (7 vs 13 to 20 a year per 1,000).
- Per collision, Guildwood files **more** street requests than the rest of M1E (61 vs 40 to 50 per 100 collisions).

So Guildwood looks like quieter streets, not silent residents. Nothing in the other checks points to under-reporting in M1E:
- Collisions per resident: in line with twins.
- Road requests per collision: in line with twins.
- Homes in low-scoring rental buildings: in line with twins.
- Building complaints: in line with twins.
- Recent immigrants: in line with twins. People who speak neither English nor French: below twins (2.2% vs 3.4%).

## M1J in plain language

M1J reported about 20% less than its Phase 1 twins. Matching each part separately makes the gap **larger**, about 34% below expectation (103 vs 156, estimate). The difference shows up in rental buildings:

- **Homes in low-scoring apartment buildings:** 408 per 1,000 renter households, against a twin median of 170 (estimate). "Low-scoring" means the bottom quarter of Toronto's RentSafeTO evaluations, below 88 out of 100. This holds at cut-offs of 80, 85 and 92 too.
- **Building standards complaints** (Municipal Licensing & Standards) per resident: in line with twins, not higher.
- **Where:** 736 of M1J's 990 units in low-scoring buildings are in its Scarborough Village part. That part also has the highest recent-immigrant share in Ward 24 (13.3%, estimate). M1J overall is above its twins on recent immigrants (9.5% vs 8.4%), though below them on people who speak neither English nor French.
- **Roads look like genuinely fewer problems:** fewer collisions per resident than twins (11.6 vs 15.1 a year per 1,000), and road requests per collision in line.

**Caution:** the building signal rests on 5 buildings. Their scores range from 70 to 84; none is at the City's audit line of 50. Building complaints in 311 also cover houses, not only apartments. Treat this as the place to look first, not a finding.

## What could not be done

**Building-by-building comparison (item 2).** Only 9.5% of Ward 24's building-standards requests come with an intersection. The rest carry only a postal code. So "few requests near this building" is what you would see almost everywhere, whatever is happening inside. 13 of Ward 24's 25 low-scoring buildings have no pinned building request within 150 m. That number says more about the data than about the buildings. The building list is saved locally in `data/processed/w24_rentsafe_buildings.csv` and is **not committed**: naming buildings would be a building-level claim, and the ground rules require an in-person check first. Comparisons on this page are by area instead.

**Splitting all requests inside a postal area (item 1).** Not possible for the same reason. Only street requests pinned to intersections can be split.

## How the verdicts were decided

Each problem type needs a sign of need that does not come from 311:
- **Roads:** police-reported collisions per resident (need) and road 311 requests per collision (reporting). Reporting below twins while need is not lower means likely under-reporting. Need below twins while reporting is normal means likely fewer problems.
- **Rental buildings:** units in low-scoring RentSafeTO buildings per renter household (need) and building standards 311 requests per resident (reporting). Need above twins without reporting above twins means likely under-reporting. Need below twins means likely fewer problems.
- **Water and sewers:** no independent measure, so always "can't tell yet".
- **Overall:** "likely under-reporting" if any problem type is. Otherwise "likely fewer problems" if the gap disappears when each part is matched to its own twins. Otherwise "can't tell yet".

"Above" and "below" twins mean outside the middle half of the 10 twins. The part-by-part matching step was added after seeing how mixed M1E is, and is applied to every cell the same way.

## Limits

- **Every rate is an estimate:**
  - residents are allocated from census areas;
  - requests are placed by postal area or nearest intersection;
  - collisions are placed by the police at the nearest intersection.
- Collisions run January 2025 to June 2026 (18 months), so the collision comparisons use 311 for the same months. 84.5% of collisions in that window have a location; the rest are dropped.
- Collisions measure traffic harm, not potholes or plowing. They are a rough guide to how much road use an area has.
- RentSafeTO covers buildings with 3+ storeys and 10+ units only. Houses, townhouses and small walk-ups are not scored.
- Census figures are from 2021.

## Reproduce

```bash
python scripts/fetch_data.py         # adds RentSafeTO and police collision files
python scripts/phase1_census.py
python scripts/phase1_twins.py
python scripts/phase1b_explain.py
```

Sources: City of Toronto Open Data (311 Service Requests, Apartment Building Evaluation, Police Annual Statistical Report: Traffic Collisions, City Wards, Neighbourhoods, Centreline), Open Government Licence, Toronto. Statistics Canada 2021 Census Profile and boundary files, Statistics Canada Open Licence.
