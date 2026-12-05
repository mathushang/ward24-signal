# Phase 0: can we place Ward 24's 311 requests into small areas?

**Verdict: NO-GO on dissemination areas. GO on the fallback in the phase plan: ward-by-postal-area cells for all requests, and City neighbourhoods for street requests.**

Data: 311 Service Requests (Customer Initiated), 1 Jan 2025 to 31 Oct 2026 (the latest month published as of 5 Dec 2026). Every number below comes from `metrics.json`, produced by `scripts/phase0_precision.py`.

![Ward 24 request density](ward24_density.png)

## What the data actually contains

The open 311 file has **no coordinates and no addresses**. Each request carries one of two locations, plus the ward:

| Location given | Ward 24 requests | Share |
|---|---|---|
| Postal area only (first 3 characters, e.g. M1E) | 25,495 | 86.7% |
| Street intersection (two street names) | 3,892 | 13.2% |
| Neither | 25 | 0.1% |
| **Total** | **29,412** | |

City-wide it is similar: 82.6% postal area, 17.2% intersection.

## How precisely can each kind be placed?

**Intersections (13%)**: matched against the City's Centreline Intersection file.
- 96% of Ward 24 intersection requests matched to a single spot (3,737 requests at 466 intersections). The rest have names that are not in the file (mostly Highway 401 ramps) or that meet at several far-apart spots (crescents). See `w24_unmatched_intersections.csv`.
- Sanity check: 100% of matched Ward 24 points fall inside Ward 24 (99.97% city-wide match their reported ward).
- Precision: nearest intersection. Neighbouring intersections in Ward 24 are a median 81 m apart (90th percentile 135 m), so think "within about a block". Small enough for a dissemination area (Statistics Canada targets 400 to 700 people per DA).

**Postal areas (87%)**: the request is somewhere inside the part of that postal area (FSA) that lies in Ward 24. Ward 24 is 26.1 km² and shares five meaningful FSAs (M1E 8,514, M1G 8,321, M1H 5,138, M1J 2,627, M1M 855). As simple arithmetic, that is about 5 km² per cell on average, many times the size of a DA. These requests cannot go below the ward-by-FSA level.

**Overall: 12.7% of Ward 24 requests can be placed at DA precision. That is the number that fails Phase 0.**

## Why the 13% cannot carry the twin benchmark on its own

1. **It is a different kind of request.** Whether a request gets an intersection depends on its type, not on where it is. In Ward 24, 13 of the 20 most common request types are under 5% placeable: bin damage, property standards, garbage and green bin pickup, long grass, sewer service lines (all 0% to 1.6%). Street-asset types are well covered: traffic signals 96%, potholes 52%, sidewalk snow clearing 44%, plowing 31%, catch basins 23%. Full table: `w24_placeable_by_type.csv`.
2. **The share varies by place.** The intersection share ranges from 12.5% to 32.7% across Toronto's 25 wards (Ward 24 is 13.2%, fourth lowest; median 16.2%). Comparing areas on intersection-located requests alone would partly measure how requests get recorded, and would make Scarborough look quieter than it is. That is exactly the false "silent need" signal we must not publish. See `intersection_share_by_ward.csv`.

## What does hold up

**A. Ward-by-FSA cells, for all request types (benchmark and silent need).** Every postal-area request has both a ward and an FSA, so each one lands in a ward-by-FSA cell. City-wide there are 176 such cells, 134 with 500+ requests over the 22 months. Ward 24 contributes 5. That gives each Ward 24 cell a field of over 100 candidate twins. Missing piece: census profiles for these cells, which need Statistics Canada DA boundaries, DA census profiles and FSA boundaries (see blockers).

**B. City neighbourhoods, for street requests (roads, signals, plowing, catch basins).** Intersection points drop cleanly into the City's 158 neighbourhoods, which come with a 2021 census profile from the City itself, so twin matching on housing age, income, renters, seniors and newcomers is possible today. Six neighbourhoods touch Ward 24; four are 90%+ inside it (Woburn North, Golfdale-Cedarbrae-Woburn, Morningside, Guildwood). West Hill (31% inside) and Scarborough Village (59%) are split with other wards. See `w24_neighbourhoods.csv`. This is also the right unit for the Phase 2 roads and flooding early warning, since potholes, plowing and catch basins are the placeable types.

## Plan change for Phase 1 (proposed)

- Replace "each DA vs its twins" with **each ward-by-FSA cell vs its twins**, all request types, rates per 1,000 residents.
- Add **each neighbourhood vs its twins** for street-asset requests only.
- Drop DA-level 311 rates. Keep DAs only as the building block for the cell census profiles.

## Blockers and limits

- **Statistics Canada files could not be fetched from this environment** (their site returned 403 to automated requests). Phase 1 needs, downloaded by hand from statcan.gc.ca: 2021 DA boundary file, 2021 FSA boundary file, and the 2021 Census Profile for Ontario DAs. Put them in `data/raw/`.
- Census-to-cell allocation will be an **estimate** (DA assigned to the FSA its centre falls in) and must be labelled as such.
- Requests filed by phone, app and web all appear the same in the open data; we cannot see channel.
- Intersection placement is "near this intersection", not the exact spot. No street-level claim from it goes into a brief without an in-person check.
- 2026 runs to 31 October only; month-over-month comparisons should use matching months.

## Reproduce

```bash
python scripts/fetch_data.py
python scripts/phase0_precision.py
python scripts/phase0_map.py
```
