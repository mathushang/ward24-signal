# Ward 24 Signal

An independent, volunteer-built monthly briefing on what's coming for Ward 24 (Scarborough-Guildwood), built entirely on public data.

See `CLAUDE.md` for the full project brief, data sources and ground rules.

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python scripts/fetch_data.py --list   # see what's available
python scripts/fetch_data.py          # download Phase 0 data
python scripts/phase0_precision.py    # location precision metrics
python scripts/phase0_map.py          # Ward 24 density map
python scripts/phase1_census.py       # census profiles (needs StatCan files in data/raw)
python scripts/phase1_twins.py        # twins and 311 rates
python scripts/phase1_map.py          # Phase 1 map
python scripts/phase1b_explain.py     # Phase 1b: what explains the gaps
python scripts/phase1c_test.py        # Phase 1c: stress test of the M1J lead
python scripts/phase2_scan.py         # Phase 2: ward-wide scan
python scripts/phase2_chart.py        # Phase 2 scorecard figure
python scripts/phase3_test.py         # Phase 3: test top signals (needs 2018 canopy zip, see reports/phase3)
python scripts/build_dashboard.py     # dashboard/*.json
python scripts/phase4_lenses.py && python scripts/phase4_rank.py && python scripts/build_dashboard.py  # Phase 4 lenses
```

## Dashboard (local preview)

The insights dashboard is a static site in `site/` (plain HTML, CSS and JavaScript, Leaflet bundled, no build step, no tracking). It reads `site/data/`, a copy of `dashboard/*.json`. It must be served, not opened as a file:

```bash
python3 -m http.server 8024 --directory site
```

Then open http://localhost:8024. It is not published anywhere yet.

### Front page model

The scroll model is a set of Blender (Cycles) stills in `site/model/`, played from one step to the next in `site/c.js`. One scroll is one step. Step 2 shows how the comparison works: it moves through the five postal areas, each with the ten matches of its largest part from `reports/phase1b/w24_parts.csv`, among all 120 areas the matching looks through. It starts and ends on M1H, which is a single neighbourhood. The blocks are in ward order, not a map, and the matches are part of the pictures. So is step 3, where each postal area splits by its share of results: the part ahead of similar places rises on green, the part behind drops behind a soft red wall, and the rest stays level. The size of a part shows how many results, not where they are. Lit windows, pins and every number are drawn live from `site/data/`. If a refresh changes the count of ahead, level or behind results in any postal area, or any area's matches, the frames need rendering again. Houses and trees are decorative.

```bash
blender -b --factory-startup -P scripts/blender/ward_story.py -- render --out FRAMES_DIR --pct 100 --samples 96
python3 scripts/blender/pack.py FRAMES_DIR   # writes site/model/, each move bundled into two files (needs Pillow)
```

A stopped render carries on where it left off: finished frames in `FRAMES_DIR` are kept.

To rebuild the data: `python scripts/refresh.py` (full pipeline; needs the manual Statistics Canada and 2018 canopy downloads listed in that script) or `python scripts/refresh.py --dashboard-only` (rebuild JSON from the existing reports). Each refresh archives the previous edition in `dashboard/editions/` so "What changed" can compare. A GitHub Actions workflow (`.github/workflows/refresh.yml`) runs the same refresh, manual trigger only, and uploads the result for review without pushing or publishing.

## Status

- [x] Phase 0: go/no-go on 311 location precision. No-go on DAs, go on ward-by-FSA cells and neighbourhoods. See `reports/phase0/README.md`.
- [x] Phase 1: twin benchmark. M1E and M1J report about 20% less to 311 than their census twins (estimate). See `reports/phase1/README.md`.
- [x] Phase 1b: M1E gap mostly explained by its mix of places (likely fewer problems); M1J likely under-reporting in rental buildings (estimate, not yet checked in person). See `reports/phase1b/README.md`.
- [x] Phase 1c: stress test. M1J buildings are weak and worsening, but residents report them (1.7x twins on property standards, estimate): not silent need. M1J overall: can't tell yet. See `reports/phase1c/README.md`.
- [x] Phase 2: ward-wide scan across road safety, crime, housing, 311, environment, access and capital. M1J carries the most and largest gaps (rental-building condition, robbery, low 311 use); M1E has about half the expected serious collisions (estimates). See `reports/phase2/README.md`.
- [x] Phase 3: tested the top Phase 2 signals. M1G robbery is a solid gap; M1J robbery and auto theft are real but localised; M1E library access is real but modest (M1G's was an artefact of straight-line distance); M1E and M1G have far more tree canopy than similar places (2018 data). Dashboard data in `dashboard/`. See `reports/phase3/README.md`.
- [x] Phase 4: four lenses per row (twins, whole city, official standard, trend) with an agreement count and shared-gap flags. M1J rental buildings is the only 4-of-4 finding; robbery signals weaken on 12-year trends; M1E's serious-collision advantage is shrinking. See `reports/phase4/README.md`.
- [x] Phase 5: insights dashboard in `site/` (headline findings, scorecard with four-lens dots, ward map filter, findings with why it matters, owners and clearly labelled suggestions, questions for City staff, limits). Local preview only.
- [x] Phase 5b: three-minute summary page in front of the full dashboard, ordered by topics the councillor, the mayor and voters name as priorities. Findings are not changed by that order.
- [ ] Phase 6: rent burden is not a gap, but core housing need is in M1E (repairs) and M1J (repairs and crowding), estimates, on the dashboard, see `reports/phase6/README.md`). Transit access still to do, see `reports/sources/`.
- [ ] Phase 2b: weather-based early warning, backtested
- [ ] Phase 3: site and first brief
- [ ] Phase 4: monthly refresh and outreach

Data: City of Toronto Open Data, Statistics Canada, Environment Canada. Contains information licensed under the Open Government Licence, Toronto.
