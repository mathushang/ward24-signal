# Ward 24 Signal

An independent, volunteer-built monthly briefing on what's coming for Ward 24 (Scarborough-Guildwood), built entirely on public data.

See `CLAUDE.md` for the full project brief, data sources and ground rules.

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python scripts/fetch_data.py --list   # see what's available
python scripts/fetch_data.py          # download Phase 0 data
```

## Status

- [ ] Phase 0: go/no-go on 311 location precision
- [ ] Phase 1: twin benchmark and silent-need maps
- [ ] Phase 2: weather-based early warning, backtested
- [ ] Phase 3: site and first brief
- [ ] Phase 4: monthly refresh and outreach

Data: City of Toronto Open Data, Statistics Canada, Environment Canada. Contains information licensed under the Open Government Licence, Toronto.
