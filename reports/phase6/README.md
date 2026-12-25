# Phase 6, part A: rent burden results

All area figures are **estimates** from the 2021 Census. Rules were committed first, in `RULES.md`.

## Result

**Rents in Ward 24 are low for Toronto, but in M1E and M1J more tenants are in core housing need than in similar places.**

Core housing need means a home that is unaffordable, too crowded or in need of major repairs, where the household could not afford a suitable local alternative.

| Area | Spend 30%+ of income on rent | Similar places | In core housing need | Similar places | In subsidized housing |
|---|---|---|---|---|---|
| M1E | 31% | 33% | **37%** | 31% | 38% |
| M1G | 28% | 33% | 33% | 34% | 35% |
| M1H | 30% | 35% | 25% | 29% | 16% |
| M1J | 27% | 38% | **33%** | 28% | 8% |
| Toronto (rebuilt the same way) | 39% | | 28% | | 13% |

- **Rent burden is not a Ward 24 gap.** All four areas are lower than similar places and than most of Toronto.
- **Core housing need is a gap in M1E and M1J:** 2 of 2 available checks agree, about 1,880 tenant households in M1E and 800 in M1J.
- **M1G** matches similar places but is above most of Toronto, so it is a shared gap.
- M1M has too few tenants to judge.

## What this does not show

The data does not say which part of core housing need drives the result. In M1J it sits alongside the poor building ratings from Phase 3 and 4, but that link is **not tested**. Next test: major repairs and crowding, which the same census profile publishes for all households, not tenants alone.

## Accuracy checks

- Rebuilt cells match Phase 1 exactly for Ward 24: population, number of census areas, tenure counts and the M1J twins checked.
- Statistics Canada's own Toronto figures are 40.0% (rent burden) and 29.3% (core need). Ours are 38.7% and 27.5%, so this method reads 1 to 2 points low, probably from rounding in very small areas. It applies to every area compared.
- Statistics Canada's own figures for whole postal areas, which can extend past the ward line, agree in direction. Core need: M1E 36.1%, M1G 35.7%, M1H 29.8%, M1J 35.9%, against 29.3% for Toronto.
- No Ward 24 tenant households were lost to blank values.
- Row names were matched. Statistics Canada's web service numbers rows differently from the CSV: 1490, 1491, 1492, 1493 and 1495 in the file are 1476, 1477, 1478, 1479 and 1481 there.

## How it was run

Read on 24 December 2026 from the Statistics Canada 2021 Census Profile web service (`api.statcan.gc.ca/census-recensement/profile/sdmx/rest/`, dataflow `DF_DA`) for all 3,743 Toronto dissemination areas, with ward (2013 federal riding, same lines as the 25 wards) and postal area boundaries from Statistics Canada's map service and City neighbourhood boundaries from Toronto Open Data. The calculation ran in a browser. **A repeatable script is still to be written, and these rows are not in the scorecard yet.**
