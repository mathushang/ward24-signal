# Phase 1: how does Ward 24 compare with similar parts of Toronto?

**All rates and comparisons on this page are estimates.** Every number comes from `metrics.json` or the CSV files in this folder, produced by `scripts/phase1_census.py` and `scripts/phase1_twins.py`.

![Ward 24 compared with its twins](ward24_twins_map.png)

## In plain language

We split Ward 24 into five areas by postal code (the first three characters: M1E, M1G, M1H, M1J, M1M). For each one we found the 10 places elsewhere in Toronto whose residents look most alike in the 2021 Census: same mix of seniors, renters, older homes, high-rise living, low income, recent immigrants, and people who speak neither English nor French. We call those its "twins". Then we compared how many 311 requests each area makes per 1,000 residents per year (estimate), from January 2025 to October 2026. (Neighbourhood names in brackets below are the City neighbourhoods each postal area mostly covers, by land area.)

- **M1E (Guildwood, the Ward 24 part of West Hill, east Morningside): about 23% fewer requests than its twins** (estimate: 166 vs 216 per 1,000 residents a year). The biggest gaps are in Toronto Water requests (about half of what twins file) and road and street requests (about a quarter lower).
- **M1J (south Golfdale-Cedarbrae-Woburn and Scarborough Village): about 20% fewer requests than its twins** (estimate: 103 vs 129). Road and street requests and Toronto Water requests are each about a third lower than twins.
- **M1G (Golfdale-Cedarbrae-Woburn, west Morningside, south Woburn North): about the same as its twins**, slightly higher (estimate: 166 vs 137, within the normal range of its twins). Waste and tree requests run above twins.
- **M1H (mostly Woburn North): about the same as its twins** (estimate: 144 vs 148).
- **M1M (a small corner of Scarborough Village): about the same**, but only about 2,300 residents, so read it with care.

**What this means:** M1E and M1J are the first candidates for the "who we're not hearing from" section. Lower request rates can mean fewer problems, or problems that go unreported. This data cannot tell which. The next step is to look at what kinds of requests are missing and to check in person before saying anything about a street.

**How sure are we?** The two "fewer requests" findings held up in both checks we ran:
- With 5, 10 or 20 twins instead of 10, M1E and M1J stay "fewer than twins" every time. M1G moves between "about the same" (10 and 20 twins) and "more" (5 twins), so we call it "about the same".
- Splitting each census block's residents by area instead of giving each block to one postal area changes no Ward 24 population by more than 1%, and no verdict changes.

## The numbers

Requests per 1,000 residents per year, Jan 2025 to Oct 2026 (estimate). "Twins" shows the median and the middle half of the 10 twins. Full table with each cell's twins: `w24_cell_twins.csv`.

| Area | Residents (2021, est.) | Rate (est.) | Twins: median (middle half) | Compared with twins |
|---|---|---|---|---|
| M1E | 33,025 | 166 | 216 (182 to 231) | Fewer, about 23% lower |
| M1G | 31,064 | 166 | 137 (108 to 169) | About the same |
| M1H | 21,902 | 144 | 148 (119 to 178) | About the same |
| M1J | 15,230 | 103 | 129 (107 to 151) | Fewer, about 20% lower |
| M1M | 2,257 | 244 | 240 (197 to 276) | About the same (few residents) |

City-wide, the median area makes about 187 requests per 1,000 residents a year (estimate).

By City division (six largest in Ward 24): `w24_cell_by_division.csv`.

## Second view: City neighbourhoods, street requests only

For potholes, traffic signals, road plowing, sidewalk snow clearing and blocked catch basins, about half of requests come with a street intersection, so they can be placed in one of the City's 158 neighbourhoods. The City publishes its own 2021 Census profile for those, so twins are matched the same way. Table: `w24_nbhd_twins.csv`.

| Neighbourhood | Share inside Ward 24 | Street requests per 1,000 a year (est.) | Twins median | Compared with twins |
|---|---|---|---|---|
| Guildwood | 90% | 4.1 | 9.7 | Fewer |
| Golfdale-Cedarbrae-Woburn | 97% | 5.4 | 9.6 | Fewer |
| Morningside | 100% | 5.9 | 9.8 | Fewer |
| West Hill | 31% | 6.9 | 9.4 | About the same |
| Scarborough Village | 59% | 8.5 | 7.2 | About the same |
| Woburn North | 100% | 10.8 | 7.1 | More |

Read this view more cautiously than the postal-area view:
- It counts only street requests that came with an intersection, roughly half of them.
- Street requests depend on how many kilometres of road an area has, not just how many people live there. The census does not capture that. A road-length adjustment is a Phase 2 task.
- Recording bias does not explain the low numbers: Ward 24 street requests get an intersection 51.7% of the time, above the ward median of 46.5% (range 38.0% to 61.2%). If anything this view slightly flatters Ward 24.

## How it was built

1. **Census profiles for cells (estimate).** 3,743 Toronto dissemination areas (DAs) from the 2021 Census Profile, population 2,794,356. Each DA goes whole to the ward and postal area (FSA) that contain its interior point; counts are summed per ward-by-FSA cell (148 cells). Shares are computed from summed counts. File: `cell_profiles.csv`.
2. **Census profiles for neighbourhoods.** From the City's 2021 neighbourhood profiles (158 model). File: `nbhd_profiles.csv`.
3. **Placing requests.** A request counts in a cell if 311 gives its postal area, or if its intersection geocodes to a point inside that postal area (Phase 0 method). 98.5% of all requests and 99.4% of Ward 24 requests land in a cell. 7,166 requests (0.7%) land in cells with no census population (tiny slivers where a postal area barely crosses a ward line) and are left out.
4. **Twins.** Seven census shares, each standardised so they count equally; the 10 nearest cells outside Ward 24 with at least 5,000 residents (120 candidates). Ward 24 is "fewer" or "more" only when it falls outside the middle half of its twins.

## Assumptions and limits

- **Every rate is an estimate.** Residents per cell come from DAs assigned to postal areas; requests are located by postal area or nearest intersection.
- 311 counts requests, not problems. Several people can report the same pothole; one person can report many things.
- Census numbers are from May 2021; 311 is from 2025 and 2026. Areas that grew since 2021 (new towers) will look busier than they are.
- Neighbourhood profiles use 25% sample counts (2,761,290 people city-wide vs 2,794,356 in the 100% count). Shares are unaffected; rates per resident run about 1% high.
- Twins are matched on who lives there, not on roads, parks, trees or sewer age, which also drive some request types.
- No street-level claim from this page goes into a brief without an in-person check.

## Reproduce

Needs the three Statistics Canada files in `data/raw/` (2021 Census Profile for Ontario DAs, 2021 DA boundary file, 2021 FSA boundary file).

```bash
python scripts/fetch_data.py
python scripts/phase1_census.py
python scripts/phase1_twins.py
python scripts/phase1_map.py
```

Sources: City of Toronto Open Data (311 Service Requests Customer Initiated, City Wards, Neighbourhoods, Neighbourhood Profiles, Centreline, Intersection file), Open Government Licence, Toronto. Statistics Canada 2021 Census Profile (98-401-X2021006) and 2021 boundary files, Statistics Canada Open Licence.
