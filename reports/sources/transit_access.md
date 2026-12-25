# Transit access: source notes

## Recommended approach

Use the TTC schedule (GTFS, published on Toronto Open Data) and calculate the same three things for every Toronto dissemination area:

1. Scheduled departures per hour, weekdays 7 to 9 am, within a 400 m walk.
2. Number of routes running every 10 minutes or better within that walk.
3. Walking distance to the nearest open subway or LRT station. Line 3 is closed and is not counted. Line 5 Eglinton opened on February 8, 2026 and is counted ([City of Toronto](https://www.toronto.ca/services-payments/streets-parking-transportation/transit-in-toronto/transit-expansion/eglinton-crosstown-and-proposed-extensions/)).

Then combine to ward-by-FSA cells, weighted by population. The street network can come from the City centreline file the project already uses for library walking distance.

This measures scheduled service, not whether buses arrive on time.

The 400 m walk is a working choice, not a confirmed TTC standard.

## To confirm before publishing

1. Feed dates, and that the chosen week has no holiday service.
2. The TTC Service Standards document. It could not be read, so no walking distance or frequency standard is verified. Until then the standard lens is "no standard".

## Lenses

- Similar places and whole city: same method as the other measures.
- Trend: none, single schedule.

## Rejected or secondary

| Source | Why |
|---|---|
| TTC bus delay data | reported by route, and routes cross many areas |
| TTC live vehicle positions | no public history found; we would have to record it ourselves |
| Statistics Canada Proximity Measures and Spatial Access Measures | useful cross-checks, but the access measures predate Line 5 |

## Traffic: dropped

A fair comparison between areas is not possible with the public data found. Vehicle counts are taken at chosen sites, the City's congestion index is not published by small area, and it relies on data from a third-party vendor. Serious-injury collisions stay as the road measure.
