"""Phase 1c: stress-test the M1J rental-building lead, and the M1G roads and M1H buildings side findings.

Run phase1_census.py, phase1_twins.py and phase1b_explain.py first. Writes:
  reports/phase1c/metrics.json        every number quoted in the report, incl. disproof checks
  reports/phase1c/themes_vs_similar.csv   RentSafeTO themes, focus buildings (anonymised) vs similar buildings
  reports/phase1c/matched_311.csv     building-related 311 types, Ward 24 cells vs their twins (ESTIMATE)
and, NOT committed (building-level), data/processed/phase1c_buildings.csv and
data/processed/m1j_field_check.md.

Buildings in committed outputs are labelled "M1J building A" etc., never by address.
"""
import json
import pathlib
import sys
import warnings

import geopandas as gpd
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore", message=".*keep_geom_type.*")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from phase0_precision import load_geographies  # noqa: E402
from phase1_twins import place_requests  # noqa: E402
from phase1b_explain import ROADS_DIV, cell_polygons, load_collisions, tag  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
PROC = ROOT / "data" / "processed"
P1 = ROOT / "reports" / "phase1"
OUT = ROOT / "reports" / "phase1c"
MTM = 2952
WARD = 24
NEW = RAW / "apartment-building-evaluation__Apartment_Building_Evaluations_2023_-_current.csv"
OLD = RAW / "apartment-building-evaluation__Pre-2023_Apartment_Building_Evaluations.csv"

# City colour bands (toronto.ca RentSafeTO colour-coded signs page, read 5 Dec 2026)
BANDS = [(85, "green: satisfactory"), (70, "yellow: needs improvement"), (0, "red: needs significant improvement")]

# RentSafeTO's 50 categories grouped into themes (our grouping; items scored 1 to 3)
THEMES = {
    "pests": ["COMMON AREA PESTS", "PEST CONTROL LOG"],
    "elevators": ["ELEVATOR MAINTENANCE", "ELEVATOR COSMETICS"],
    "security and lighting": ["INTERCOM", "EXTERIOR DOORS", "MAIL RECEPTACLES",
                              "INT. LOBBY / HALLWAY LIGHTING", "STAIRWELL LIGHTING"],
    "common areas": ["LOBBY - WALLS AND CEILING", "LOBBY FLOORS", "INT. HALLWAY - WALLS / CEILING",
                     "INTERIOR HALLWAY FLOORS", "STAIRWELL - WALLS AND CEILING", "STAIRWELL - LANDING AND STEPS",
                     "INT. HANDRAIL / GUARD - SAFETY", "INT. HANDRAIL / GUARD - MAINT.", "BUILDING CLEANLINESS",
                     "GRAFFITI", "LAUNDRY ROOM", "STORAGE AREAS/LOCKERS MAINT.", "OTHER AMENITIES", "POOLS"],
    "garbage": ["GARBAGE/COMPACTOR ROOM", "CHUTE ROOMS - MAINTENANCE", "INT. RECEPTACLE STORAGE AREA",
                "EXT. RECEPTACLE STORAGE AREA"],
    "mechanical and electrical": ["COMMON AREA VENTILATION", "ELECTRICAL SERVICES / OUTLETS"],
    "exterior and grounds": ["EXTERIOR GROUNDS", "FENCING", "RETAINING WALLS", "CATCH BASINS / STORM DRAINAGE",
                             "BUILDING EXTERIOR", "BALCONY GUARDS", "WINDOWS", "EXTERIOR WALKWAYS",
                             "CLOTHING DROP BOXES", "ACCESSORY BUILDINGS", "PARKING AREAS",
                             "ABANDONED EQUIP./DERELICT VEH."],
    "plans, logs and notices": ["TENANT NOTIFICATION BOARD", "MAINTENANCE LOG", "CLEANING LOG",
                                "VITAL SERVICE PLAN", "ELECTRICAL SAFETY PLAN", "STATE OF GOOD REPAIR PLAN",
                                "TENANT SERVICE REQUEST LOG", "EMERGENCY CONTACT SIGN"],
}
ITEMS = [i for v in THEMES.values() for i in v]

# 311 types that match building problems. No 311 type exists for common-area pests or elevators
# (pest complaints fall under property standards; "Integrated Pest Management" is a Forestry tree service).
MATCHED_311 = {
    "heat and cooling": ["Adequate Heat", "Excessive Heat in a Rental Unit", "Air Conditioning in a Rental Unit",
                         "Excessive Heat in a Rental Building Shared Space"],
    "garbage storage": ["Waste Storage on a Multi-residential / Commercial Property"],
    "property standards (incl. pests, common areas, security)": ["Property Standards and Maintenance Violations"],
}
THEME_TO_311 = {"pests": "property standards (incl. pests, common areas, security)",
                "common areas": "property standards (incl. pests, common areas, security)",
                "security and lighting": "property standards (incl. pests, common areas, security)",
                "mechanical and electrical": "property standards (incl. pests, common areas, security)",
                "exterior and grounds": "property standards (incl. pests, common areas, security)",
                "garbage": "garbage storage", "elevators": None, "plans, logs and notices": None}


def band(score):
    return next(lbl for lo, lbl in BANDS if score >= lo)


def evaluations():
    a = pd.read_csv(NEW)
    for c in ITEMS:
        a[c] = pd.to_numeric(a[c], errors="coerce")
    a["date"] = pd.to_datetime(a["EVALUATION COMPLETED ON"], errors="coerce")
    a = a.rename(columns={"CURRENT BUILDING EVAL SCORE": "score", "PROACTIVE BUILDING SCORE": "proactive",
                          "CURRENT REACTIVE SCORE": "reactive", "CONFIRMED UNITS": "units",
                          "CONFIRMED STOREYS": "storeys"})
    a["eval_year"] = a.date.dt.year
    # percentile within the year's evaluations, the way the City ranks buildings for audits
    a["pct_in_year"] = a.groupby("eval_year").score.rank(pct=True) * 100
    a["proactive_pct_in_year"] = a.groupby("eval_year").proactive.rank(pct=True) * 100
    return a


def themes(df):
    out = pd.DataFrame(index=df.index)
    for t, cols in THEMES.items():
        out[t] = df[cols].where(df[cols] > 0).mean(axis=1)  # 0 = could not inspect; blank = not applicable
    return out


def building_checks(label, focus, latest, twin_cells, met):
    """Percentiles, weak themes vs similar buildings, and trend for a set of focus buildings."""
    sim = latest[(latest["PROPERTY TYPE"] == "PRIVATE") & latest["YEAR BUILT"].between(1955, 1985)
                 & (latest.storeys >= 8)]
    sim_twin = sim[sim.cell.isin(twin_cells)]
    th_city, th_twin, th_focus = themes(sim), themes(sim_twin), themes(focus)
    rows, weak = [], {}
    for i, (rsn, r) in enumerate(focus.iterrows()):
        name = f"{label} building {chr(65 + i)}"
        weak[name] = []
        for t in THEMES:
            v = th_focus.at[rsn, t]
            if pd.isna(v):
                continue
            pct_city = (th_city[t] < v).mean() * 100 + (th_city[t] == v).mean() * 50
            twin_med = th_twin[t].median()
            # weak = bottom tenth of similar buildings city-wide AND below the twin-area median.
            # (A bottom-quarter cut-off was tried first and flagged nearly every theme, because most
            # buildings score the 3-out-of-3 maximum on most items; see report.)
            is_weak = pct_city <= 10 and v < twin_med
            if is_weak:
                weak[name].append(t)
            rows.append({"building": name, "theme": t, "score_1_to_3": round(v, 2),
                         "percentile_among_similar_city": round(pct_city), "similar_city_median": round(th_city[t].median(), 2),
                         "similar_twin_area_median": round(twin_med, 2), "weak": is_weak})
    tv = pd.DataFrame(rows)
    met[f"{label}_similar_buildings"] = {"definition": "private, built 1955 to 1985, 8+ storeys",
                                         "city": int(len(sim)), "in_twin_areas": int(len(sim_twin))}
    met[f"{label}_weak_themes"] = weak
    counts = pd.Series([t for v in weak.values() for t in v]).value_counts().to_dict()
    met[f"{label}_weak_theme_counts"] = counts
    return tv, weak, counts


LOOK_FOR = {
    "security and lighting": "front door closes and locks; intercom works; lobby, hallway and stairwell lights on",
    "mechanical and electrical": "stuffy or smelly common areas; exposed wiring or broken outlets in common areas",
    "elevators": "elevators out of service; posted elevator certificate and its date",
    "common areas": "lobby, hallway and stairwell walls, floors, handrails, cleanliness, laundry room",
    "garbage": "garbage or compactor room and chute room: overflow, smell, pests, blocked access",
    "pests": "pest notices; signs of pests in lobby and garbage areas",
    "exterior and grounds": "walkways, parking, balcony guards, windows, exterior walls, lighting outside",
    "plans, logs and notices": "tenant notice board posted and current; emergency contact sign",
}


def write_field_check(rows):
    """Local-only field sheet (data/processed is git-ignored). Never commit this file."""
    lines = ["# M1J field check (LOCAL ONLY, do not commit or share)", "",
             "Public areas only: lobby, entrance, outside grounds, notice board. Do not enter private",
             "areas, photograph residents, or interview anyone without consent. Record what you see,",
             "not who you saw.", "",
             "## For every building", "",
             "- [ ] RentSafeTO colour sign posted at entrance? Colour matches City data?",
             "- [ ] Tenant notice board: present, current, what languages are notices in?",
             "- [ ] Any City orders, notices of violation or audit notices posted? Dates?",
             "- [ ] Building maintenance or repair notices posted (elevator, water shut-off, pest treatment)? Dates and languages",
             "- [ ] Visible tenant association: posters, meeting notices, contact details?",
             "- [ ] How tenants are told to report problems: landlord service request process posted? In which languages?",
             "- [ ] Lobby condition: lighting, cleanliness, door lock and intercom working",
             "- [ ] Garbage area and grounds visible from outside: overflow, dumping, lighting",
             "- [ ] Anything that contradicts the City score (much better or much worse than expected)", ""]
    for r in rows:
        lines += [f"## {r['building']}: {r['address']}", "",
                  f"Score {r['score']:.0f} ({r['city_band']}); inspection {r['proactive']:.0f}, "
                  f"deduction for City orders {r['reactive']}; previous inspection {r['previous_proactive']}; "
                  f"{r['units']} units, {r['storeys']} storeys, built {r['year_built']}.", "",
                  "Weakest areas vs similar buildings: " + (", ".join(r["weak_themes"]) or "none"), "",
                  "Items scored 1 of 3 by the City: " + (r["items_scored_1_names"] or "none"), ""]
        for t in r["weak_themes"]:
            lines.append(f"- [ ] {t}: {LOOK_FOR[t]}")
        lines.append("")
    (PROC / "m1j_field_check.md").write_text("\n".join(lines))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    met = {"note": "All rates and comparisons are ESTIMATES. Buildings are anonymised (A, B, C...) in committed files."}

    wards, nbhd = load_geographies()
    cells_poly = cell_polygons(wards)
    twins = pd.read_csv(P1 / "w24_cell_twins.csv").set_index("cell")
    twins_of = {c: twins.at[c, "twins"].split("; ") for c in twins.index}
    cells = pd.read_csv(P1 / "cell_rates.csv").set_index("cell")

    ev = evaluations()
    g = gpd.GeoDataFrame(ev, geometry=gpd.points_from_xy(ev.LONGITUDE, ev.LATITUDE), crs=4326).to_crs(MTM)
    ev["cell"] = tag(g, cells_poly, "cell").values
    latest = ev.sort_values("date").groupby("RSN").tail(1).set_index("RSN")
    first = ev.sort_values("date").groupby("RSN").head(1).set_index("RSN")
    latest["pct_all_latest"] = latest.score.rank(pct=True) * 100
    q25 = latest.score.quantile(.25)
    met["city_buildings"] = int(len(latest))
    met["city_score_quartiles"] = latest.score.quantile([.25, .5, .75]).round(1).tolist()
    met["city_band_shares"] = latest.score.map(band).value_counts(normalize=True).round(3).to_dict()
    met["city_share_with_reactive_deduction"] = round(float((latest.reactive < 0).mean()), 3)
    met["audit_rule"] = "bottom 2.5 percent of buildings evaluated that year (toronto.ca audits page)"

    # citywide change between a building's two most recent evaluations (both on the 2023+ scale)
    two = ev.sort_values("date").groupby("RSN").filter(lambda x: len(x) >= 2).groupby("RSN")
    chg = (two.proactive.last() - two.proactive.nth(-2).values)
    met["city_proactive_change_median"] = float(chg.median())
    met["city_share_proactive_declined"] = round(float((chg < 0).mean()), 3)

    # ---------------- M1J focus buildings: the low scorers from Phase 1b
    def focus_set(cell):
        f = latest[(latest.cell == cell) & (latest.score < q25)].sort_values("score")
        return f

    old = pd.read_csv(OLD)
    old["date"] = pd.to_datetime(old.EVALUATION_COMPLETED_ON, errors="coerce")
    old["year"] = old.date.dt.year
    old["pct_in_year"] = old.groupby("year").SCORE.rank(pct=True) * 100

    all_rows, local_rows, results, unit_count = [], [], {}, {}
    for cell, label in (("24-M1J", "M1J"), ("24-M1H", "M1H")):
        f = focus_set(cell)
        tv, weak, counts = building_checks(label, f, latest, twins_of[cell], met)
        all_rows.append(tv)
        bl = []
        for i, (rsn, r) in enumerate(f.iterrows()):
            name = f"{label} building {chr(65 + i)}"
            hist_new = ev[ev.RSN == rsn].sort_values("date")
            hist_old = old[old.RSN == rsn].sort_values("date")
            trend_pct = hist_old.pct_in_year.round().tolist() + hist_new.pct_in_year.round().tolist()
            d = {"building": name, "units": int(r.units), "year_built": int(r["YEAR BUILT"]),
                 "storeys": int(r.storeys), "score": r.score, "proactive": r.proactive, "reactive": r.reactive,
                 "city_band": band(r.score), "proactive_band": band(r.proactive),
                 "percentile_all_buildings": round(r.pct_all_latest), "percentile_in_eval_year": round(r.pct_in_year),
                 "previous_score": hist_new.score.iloc[-2] if len(hist_new) > 1 else None,
                 "previous_proactive": hist_new.proactive.iloc[-2] if len(hist_new) > 1 else None,
                 "proactive_change": (r.proactive - hist_new.proactive.iloc[-2]) if len(hist_new) > 1 else None,
                 "proactive_change_percentile_city": round(float((chg < (r.proactive - hist_new.proactive.iloc[-2])).mean() * 100))
                 if len(hist_new) > 1 else None,
                 "percentile_history_2017_to_now": trend_pct,
                 "items_scored_1": int((r[ITEMS] == 1).sum()),
                 "weak_themes": weak[name]}
            local_rows.append({**d, "RSN": rsn, "address": r["SITE ADDRESS"],
                               "items_scored_1_names": "; ".join(c for c in ITEMS if r[c] == 1)})
            # committed copy drops size and age, which would identify the building in the City's data
            bl.append({k: v for k, v in d.items() if k not in ("units", "year_built", "storeys")})
            unit_count[name] = int(r.units)
        sim = latest[(latest["PROPERTY TYPE"] == "PRIVATE") & latest["YEAR BUILT"].between(1955, 1985)
                     & (latest.storeys >= 8)]
        met[f"{label}_similar_items_scored_1_median"] = float((sim[ITEMS] == 1).sum(axis=1).median())
        results[label] = bl
    met["buildings"] = results
    pd.concat(all_rows).to_csv(OUT / "themes_vs_similar.csv", index=False)
    pd.DataFrame(local_rows).to_csv(PROC / "phase1c_buildings.csv", index=False)
    write_field_check([r for r in local_rows if r["building"].startswith("M1J")])

    # ---------------- matched 311 types per 1,000 renter households, cells vs twins
    req = place_requests()
    months = 22
    rows = []
    for grp, types in MATCHED_311.items():
        n = req[req.type.isin(types)].groupby("cell").size().reindex(cells.index).fillna(0)
        rate = n / cells.ten_renter * 1000 * 12 / months
        rate_pop = n / cells["pop"] * 1000 * 12 / months
        for c in ("24-M1J", "24-M1H", "24-M1E", "24-M1G"):
            t = rate.reindex(twins_of[c])
            v = rate[c]
            tp = rate_pop.reindex(twins_of[c])
            vp = rate_pop[c]
            rows.append({"cell": c, "request_group": grp, "requests": int(n[c]),
                         "per_1000_renter_hh_yr": round(v, 2), "twin_median": round(t.median(), 2),
                         "twin_p25": round(t.quantile(.25), 2), "twin_p75": round(t.quantile(.75), 2),
                         "position": "above twins" if v > t.quantile(.75) else
                                     "below twins" if v < t.quantile(.25) else "in line with twins",
                         "per_1000_residents_yr": round(vp, 2), "twin_median_per_resident": round(tp.median(), 2),
                         "position_per_resident": "above twins" if vp > tp.quantile(.75) else
                                                  "below twins" if vp < tp.quantile(.25) else "in line with twins",
                         "expected_requests_at_twin_median": round(t.median() * cells.at[c, "ten_renter"] / 1000 * months / 12, 1),
                         "estimate": True})
    m311 = pd.DataFrame(rows)
    m311.to_csv(OUT / "matched_311.csv", index=False)
    met["matched_311"] = m311.to_dict(orient="records")

    # ---------------- disproof checks for the M1J lead (criteria written in the report before results)
    j = results["M1J"]
    units = sum(unit_count[b["building"]] for b in j)
    in_yellow_or_red = [b for b in j if b["score"] < 85]
    weak_units = sum(unit_count[b["building"]] for b in j if b["weak_themes"])
    declined = [b for b in j if b["proactive_change"] is not None and b["proactive_change"] < 0]
    pos311 = m311[m311.cell == "24-M1J"].set_index("request_group").position
    matched_weak = {THEME_TO_311[t] for b in j for t in b["weak_themes"] if THEME_TO_311.get(t)}
    met["m1j_disproof"] = {
        "D1_ordinary_buildings: all five at or above the city median": all(b["percentile_all_buildings"] >= 50 for b in j),
        "D2_no_weak_theme: no building has a theme in the bottom tenth of similar buildings": weak_units == 0,
        "D3_improving: most units in buildings whose inspection score rose": sum(unit_count[b["building"]] for b in j if b["proactive_change"] and b["proactive_change"] > 0) > units / 2,
        "D4_residents_not_quiet: matched 311 types at or above twins for every weak theme with a 311 match":
            bool(matched_weak) and all(pos311[g] != "below twins" for g in matched_weak),
        "D5_deductions_show_reporting: most low-score units are low because of City orders, not the inspection":
            sum(unit_count[b["building"]] for b in j if b["proactive"] >= 85) > units / 2,
    }
    met["m1j_summary"] = {"units": units, "units_yellow_band": sum(unit_count[b["building"]] for b in in_yellow_or_red),
                          "units_with_weak_theme": weak_units,
                          "units_inspection_score_declined": sum(unit_count[b["building"]] for b in declined),
                          "weak_311_groups_tested": sorted(matched_weak),
                          "positions": {g: pos311[g] for g in pos311.index}}

    # ---------------- M1G roads, brief
    col, _ = load_collisions(pd.Timestamp("2025-01-01"), req.created.max())
    col["cell"] = tag(col, cells_poly, "cell")
    roads = gpd.read_file(RAW / "toronto-centreline-tcl__Centreline_-_Version_2_-_4326.gpkg",
                          columns=["FEATURE_CODE_DESC"]).to_crs(MTM)
    hw = roads[roads.FEATURE_CODE_DESC.isin(["Expressway", "Expressway Ramp"])]
    near_hw = gpd.sjoin_nearest(col[["geometry"]], hw[["geometry"]], how="left", max_distance=100, distance_col="d")
    near_hw = near_hw[~near_hw.index.duplicated()]
    col["near_highway"] = near_hw.d.notna()
    local = roads[roads.FEATURE_CODE_DESC.isin(["Local", "Collector", "Minor Arterial", "Major Arterial"])]
    rl = gpd.overlay(local, cells_poly, how="intersection", keep_geom_type=True)
    road_km = (rl.length / 1000).groupby(rl.cell).sum()
    cstart, cend = col.date.min().normalize(), col.date.max()
    mc = (cend.year - cstart.year) * 12 + cend.month - cstart.month + 1
    rq = req[(req.created >= cstart) & (req.created <= cend + pd.Timedelta(days=1)) & (req.division == ROADS_DIV)]
    road_311 = rq.groupby("cell").size().reindex(cells.index).fillna(0)
    c_all = col.groupby("cell").size().reindex(cells.index).fillna(0)
    c_local = col[~col.near_highway].groupby("cell").size().reindex(cells.index).fillna(0)
    measures = {
        "share_of_collisions_within_100m_of_highway": col.groupby("cell").near_highway.mean().reindex(cells.index),
        "road_311_per_100_collisions_excluding_highway": (road_311 / c_local * 100).where(c_local >= 30),
        "road_311_per_10km_road_yr": road_311 / road_km.reindex(cells.index) * 10 * 12 / mc,
        "collisions_excluding_highway_per_10km_road_yr": c_local / road_km.reindex(cells.index) * 10 * 12 / mc,
    }
    top = col[col.cell == "24-M1G"].assign(k=lambda d: d.geometry.x.round(-1).astype(str) + d.geometry.y.round(-1).astype(str))
    met["m1g_collisions"] = int(c_all["24-M1G"])
    met["m1g_share_at_top_10_spots"] = round(float(top.k.value_counts().head(10).sum() / len(top)), 3)
    m1g = {}
    for k, s in measures.items():
        t = s.reindex(twins_of["24-M1G"])
        v = s["24-M1G"]
        m1g[k] = {"value": round(float(v), 3), "twin_median": round(float(t.median()), 3),
                  "twin_p25": round(float(t.quantile(.25)), 3), "twin_p75": round(float(t.quantile(.75)), 3),
                  "position": "above twins" if v > t.quantile(.75) else "below twins" if v < t.quantile(.25)
                  else "in line with twins"}
    met["m1g_roads"] = m1g

    (OUT / "metrics.json").write_text(json.dumps(met, indent=2, default=str))
    print(json.dumps(met, indent=1, default=str))


if __name__ == "__main__":
    main()
