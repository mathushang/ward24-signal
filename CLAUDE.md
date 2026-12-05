# Ward 24 Signal

A free, independent, monthly briefing for residents of Ward 24 (Scarborough-Guildwood, Toronto) and the councillor's office. It answers one question:

**What will matter in Ward 24 in the next 90 days, and who will it hit?**

Owner: Mathushan (resident, volunteer). This is a personal, non-commercial, public-good project.

## The four sections of every brief

1. **Coming soon (early warning).** Forecast issues before they show up in complaints. Example: pothole and road requests after freeze-thaw cycles; basement flooding after heavy rain; heat risk in older apartment towers.
2. **Who we're not hearing from (silent need).** Small areas that report far less to 311 than statistically similar areas elsewhere in Toronto, especially where newcomer, low-income or non-English-speaking residents are concentrated.
3. **Fair share (benchmarking).** Compare each small area of Ward 24 with its "twins" across the city: same housing age, income, renter share, seniors, newcomers. Where is Ward 24 above or below what similar places see?
4. **Since last month (the loop).** What was flagged last time, and what happened.

## How it works (intelligence cycle)

Direction (what does the office care about) > Collection (open data) > Processing (map everything to small areas) > Analysis (twins, gaps, forecasts) > Dissemination (one-page brief) > Feedback (since last month).

## Data sources

| Source | Use | Notes |
|---|---|---|
| Toronto Open Data: 311 Service Requests, Customer Initiated | Complaints by type, place, date | Located by intersection / postal area, not exact address. Precision is the first thing to verify. |
| Toronto Open Data: City Wards boundaries | Clip everything to Ward 24 | |
| Toronto Open Data: Ward Profiles (25-ward model) | Ward-level context | Ward-level only |
| Statistics Canada 2021 Census Profile, dissemination areas | Small-area profiles for twin matching | Needed for the benchmark |
| Toronto Open Data: TTC bus delay data | Transit reliability | Messy, needs cleaning |
| Environment Canada daily weather (Toronto stations) | Leading indicators | Freeze-thaw days, rainfall, heat |
| Toronto Police Public Safety Data Portal | Collisions, KSI | |
| RentSafeTO apartment building evaluations | Building condition | Verify currency |

Open data API (CKAN): `https://ckan0.cf.opendata.inter.prod-toronto.ca/api/3/action/`

## Phase plan

- **Phase 0, go/no-go:** pull 311, place requests into small areas of Ward 24, report what share can be placed and at what precision. If precision is poor, fall back to larger areas.
- **Phase 1:** twin benchmark and silent-need maps.
- **Phase 2:** one leading indicator (weather > roads/flooding), backtested on last year. Publish only if the backtest is honest and useful.
- **Phase 3:** one-page site and first written brief. Share with a few neighbours first.
- **Phase 4:** monthly refresh, agenda reader, outreach to the councillor's office.

## Ground rules (do not break)

- Nonpartisan. No opinions on candidates, parties or contested policy fights. Present data, not sides.
- Never publish a street-level claim that hasn't been checked in person.
- Keep an "assumptions and limits" page on the site.
- No numbers without a source. Estimates are labelled as estimates.
- Fully independent of any company or startup (including Planitar and Verdestack). No commercial angle, no procurement, no sales.
- Public data only. No resident personal data.

## Style

- Plain language. A resident should understand the brief in three minutes.
- Visual first: maps and simple charts over tables.
- Light, airy design: soft light-grey background, white cards, minimal.
- No em dashes anywhere in copy.

## Stack

Python (pandas, geopandas), DuckDB or SQLite, static site (HTML + Leaflet), GitHub Actions for monthly refresh, Claude API for drafting brief text from structured numbers (human edits every word).
