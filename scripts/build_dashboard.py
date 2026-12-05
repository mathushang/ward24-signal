"""Build dashboard/*.json from committed report files only (no raw data, no addresses).

Run after phase1b_explain.py, phase1c_test.py, phase2_scan.py and phase3_test.py.
Every number carries a "source" naming the script that produced it and the file it was read from.
"""
import datetime as dt
import json
import pathlib
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from phase2_chart import SHORT  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
R = ROOT / "reports"
OUT = ROOT / "dashboard"
TODAY = dt.date.today().isoformat()


def src(script, file, where=None):
    s = {"script": f"scripts/{script}", "file": f"reports/{file}"}
    if where:
        s["where"] = where
    return s


def held(r):
    return " and ".join(str(k) for k, pos in ((5, r.position_k5), (10, r.position), (20, r.position_k20)) if pos == r.position)


def failed(r):
    return " and ".join(str(k) for k, pos in ((5, r.position_k5), (10, r.position), (20, r.position_k20)) if pos != r.position)


def num(x, nd=4):
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return None
    return round(float(x), nd)


def times(gap):
    """Plain multiple for large gaps: 'about 10 times' (whole number from 10 up, one decimal below)."""
    n = gap + 1
    return f"about {n:.0f} times" if n >= 9.95 else f"about {n:.1f} times".replace(".0 times", " times")


def phrase(gap, meaning):
    if meaning == "about the same":
        return "about the same as similar places"
    if gap > 2:
        return f"{times(gap)} similar places"
    word = "higher" if gap > 0 else "lower"
    return f"{abs(gap):.0%} {word} than similar places"


# rows already tested in Phases 1b and 1c (see findings.json)
EARLIER = {
    ("M1J", "housing_yellow_red"): "tested in Phase 1c: real building-condition gap, residents do report (finding 1b-1c-M1J-buildings)",
    ("M1J", "311_total"): "tested in Phases 1b and 1c: can't tell yet (finding 1b-M1J-low-311)",
    ("M1J", "311_transportation"): "tested in Phase 1b: likely fewer problems, fewer collisions (finding 1b-M1J-low-311)",
    ("M1J", "311_toronto"): "tested in Phases 1b and 1c: can't tell yet, no independent check (finding 1b-M1J-low-311)",
}


def scorecard(p3):
    sc = pd.read_csv(R / "phase2" / "scorecard.csv")
    rows = []
    tested = {("M1J", "crime_robbery"): p3["crime"]["M1J robbery"],
              ("M1G", "crime_robbery"): p3["crime"]["M1G robbery"],
              ("M1J", "crime_auto_theft"): p3["crime"]["M1J auto theft"]}
    for _, r in sc.iterrows():
        meaning = r.meaning
        if r.too_few_events:
            verdict = "too few events to judge"
        elif (r.area, r.measure) in tested:
            verdict = tested[(r.area, r.measure)]["verdict"]
        elif (r.area, r.measure) in EARLIER:
            verdict = EARLIER[(r.area, r.measure)]
        elif r.measure == "dist_library":
            verdict = "superseded by walking distance (Phase 3)"
        elif r.robust:
            verdict = "screened gap, not yet tested"
        else:
            verdict = "about the same (screened)"
        note = f"{r.area}: {SHORT[r.measure].lower()} {phrase(r.gap, meaning)} (estimate)."
        if r.measure == "child_care" and r.value == 0:
            note = f"{r.area}: no licensed child care spaces inside this small area; families use nearby centres (estimate)."
        elif r.value == 0:
            note = f"{r.area}: none in this area ({SHORT[r.measure].lower()}), against some in similar places (estimate)."
        if r.too_few_events:
            note = f"{r.area}: too few events to compare fairly."
        rows.append({
            "id": f"{r.measure}:{r.area}", "domain": r.domain, "measure": r.measure, "label": SHORT[r.measure],
            "area": r.area, "residents_2021": int(r.residents_2021), "small_area": bool(r.small_area),
            "value": num(r.value), "expected": num(r.expected), "normal_range": [num(r.range_low), num(r.range_high)],
            "gap": num(r.gap, 6), "unit": r.unit,
            "direction": meaning if r.robust and not r.too_few_events else "about the same",
            "robust_5_10_20_twins": bool(r.robust), "data_quality": r.quality, "verdict": verdict,
            "note": note, "estimate": True, "phase": 2,
            "source": src("phase2_scan.py", "phase2/scorecard.csv", f"measure={r.measure}, cell={r.cell}")})
    # Phase 3 additions: walking distance, hours, size; canopy
    lib = pd.read_csv(R / "phase3" / "library.csv")
    keymap = {"walking distance to nearest branch (km)": ("walk_library", "Walking distance to a library", "worse_high", "km"),
              "weekly opening hours of nearest branch": ("library_hours", "Weekly hours of nearest library", "better_high", "hours a week"),
              "size of nearest branch (sq ft)": ("library_size", "Size of nearest library", "better_high", "sq ft")}
    can = pd.read_csv(R / "phase3" / "canopy.csv")
    pops = sc.drop_duplicates("area").set_index("area").residents_2021
    extra = [(lib, keymap, "Access", "usable", "phase3/library.csv"),
             (can, {"tree canopy share of land (2018)": ("canopy_2018", "Tree canopy share of land (2018 data)",
                                                         "better_high", "share")}, "Environment", "usable",
              "phase3/canopy.csv")]
    for df, km, domain, quality, f in extra:
        for _, r in df.iterrows():
            mid, label, direc, unit = km[r.measure]
            area = r.cell[-3:]
            if r.robust:
                high = r.position == "above range"
                meaning = ("worse" if high else "better") if direc == "worse_high" else ("better" if high else "worse")
            else:
                meaning = "about the same"
            if mid == "walk_library" and area in p3["library"]:
                verdict = p3["library"][area]["verdict"]
            elif mid == "canopy_2018":
                verdict = p3["canopy"]["areas"][area]["verdict"]
            else:
                verdict = "screened gap, not yet tested" if r.robust else "about the same (screened)"
            rows.append({
                "id": f"{mid}:{area}", "domain": domain, "measure": mid, "label": label, "area": area,
                "residents_2021": int(pops[area]), "small_area": bool(pops[area] < 5000),
                "value": num(r.value), "expected": num(r.expected), "normal_range": [num(r.range_low), num(r.range_high)],
                "gap": num(r.gap, 6), "unit": unit, "direction": meaning, "robust_5_10_20_twins": bool(r.robust),
                "data_quality": quality, "verdict": verdict,
                "note": (f"{area}: {label.lower()} {abs(r.gap):.0%} {'higher' if r.gap > 0 else 'lower'} than similar places "
                         f"with {held(r)} twins, but not with {failed(r)} (estimate"
                         if not r.robust and r.position != "in range" else
                         f"{area}: {label.lower()} {phrase(r.gap, meaning)} (estimate")
                        + (", 2018 data)." if mid == "canopy_2018" else ")."),
                "estimate": True, "phase": 3, "source": src("phase3_test.py", f, f"measure={r.measure}, cell={r.cell}")})
    p2 = json.loads((R / "phase2" / "metrics.json").read_text())["capital"]
    rows.append({
        "id": "capital_per_resident:ward24", "domain": "City investment", "measure": "capital_per_resident",
        "label": "10-year capital plan, ward-specific projects, per resident", "area": "Ward 24",
        "residents_2021": int(pops.sum()), "small_area": False, "value": p2["ward24_capital_per_resident"],
        "expected": p2["k5"]["twin_median"], "normal_range": [p2["k5"]["p25"], p2["k5"]["p75"]],
        "gap": p2["k5"]["gap"], "unit": "dollars per resident", "direction": "worse",
        "robust_5_10_20_twins": None, "robust_3_5_10_wards": all(p2[k]["position"] == "below range" for k in ("k3", "k5", "k10")),
        "data_quality": "weak", "verdict": "screened gap, weak data",
        "note": f"Ward 24 ward-specific capital is about ${p2['ward24_capital_per_resident']} per resident vs "
                f"${p2['k5']['twin_median']} in similar wards, but only {p2['ward_specific_share_of_plan']:.0%} of the plan is ward-tagged (estimate).",
        "estimate": True, "phase": 2, "source": src("phase2_scan.py", "phase2/metrics.json", "capital")})
    return rows


def findings(p3):
    b = json.loads((R / "phase1b" / "metrics.json").read_text())
    c = json.loads((R / "phase1c" / "metrics.json").read_text())
    out = []
    bl = b["blend_test"]
    out.append({
        "id": "1b-M1E-low-311", "phase": "1b", "date": "2026-12-05", "area": "M1E",
        "question": "Does M1E report less to 311 than similar places?",
        "verdict": "likely fewer problems",
        "summary": "The low 311 rate mostly disappears when each part of M1E is compared with places like it.",
        "evidence": [{"text": "Actual vs part-by-part expected 311 rate per 1,000 a year", "value": bl["24-M1E"]["actual_rate"],
                      "expected": bl["24-M1E"]["blended_part_twins_median"], "source": src("phase1b_explain.py", "phase1b/metrics.json", "blend_test.24-M1E")}],
        "limits": ["87% of requests carry only a postal code and cannot be split inside M1E."], "estimate": True})
    j = c["m1j_summary"]
    out.append({
        "id": "1b-1c-M1J-buildings", "phase": "1b, revised 1c", "date": "2026-12-05", "area": "M1J",
        "question": "Are M1J renters under-reporting building problems?",
        "verdict": "not under-reporting: residents report, problems persist",
        "summary": "M1J's apartment buildings score in the City's 'needs improvement' band and most declined, but property-standards complaints run above similar places.",
        "evidence": [{"text": "Units in 'needs improvement' buildings", "value": j["units_yellow_band"],
                      "source": src("phase1c_test.py", "phase1c/metrics.json", "m1j_summary")},
                     {"text": "Property-standards 311 position vs twins", "value": j["positions"]["property standards (incl. pests, common areas, security)"],
                      "source": src("phase1c_test.py", "phase1c/matched_311.csv")}],
        "limits": ["Rests on 5 buildings.", "311 cannot be tied to a building."], "estimate": True})
    out.append({
        "id": "1b-M1J-low-311", "phase": "1b, revised 1c", "date": "2026-12-05", "area": "M1J",
        "question": "Why does M1J file fewer 311 requests than similar places?",
        "verdict": "can't tell yet",
        "summary": "Roads: likely fewer problems (fewer collisions). Buildings: residents do report. Water and sewers: no independent check.",
        "evidence": [{"text": "Actual vs part-by-part expected 311 rate per 1,000 a year", "value": bl["24-M1J"]["actual_rate"],
                      "expected": bl["24-M1J"]["blended_part_twins_median"], "source": src("phase1b_explain.py", "phase1b/metrics.json", "blend_test.24-M1J")}],
        "limits": ["No open data measures water and sewer problems apart from 311."], "estimate": True})
    m1g = c["m1g_roads"]
    out.append({
        "id": "1c-M1G-roads", "phase": "1c", "date": "2026-12-05", "area": "M1G",
        "question": "Does M1G under-report road problems?", "verdict": "likely not: heavy traffic, not quiet residents",
        "summary": "M1G has about twice the collisions per km of road of similar places and already files more road requests per km.",
        "evidence": [{"text": k.replace("_", " "), "value": v["value"], "expected": v["twin_median"],
                      "source": src("phase1c_test.py", "phase1c/metrics.json", f"m1g_roads.{k}")} for k, v in m1g.items()],
        "limits": ["Concentration of collisions was not compared with twins."], "estimate": True})
    out.append({
        "id": "1c-M1H-buildings", "phase": "1c", "date": "2026-12-05", "area": "M1H",
        "question": "Does M1H under-report building problems?", "verdict": "likely not",
        "summary": "Three of four flagged buildings are in the City's green band; complaints are in line with similar places.",
        "evidence": [{"text": "Buildings checked", "value": len(c["buildings"]["M1H"]),
                      "source": src("phase1c_test.py", "phase1c/metrics.json", "buildings.M1H")}],
        "limits": ["RentSafeTO covers common areas, not units."], "estimate": True})
    for key, v in p3["crime"].items():
        area, crime = key.split(" ", 1)
        out.append({
            "id": f"3-{area}-{crime.replace(' ', '-')}", "phase": "3", "date": TODAY, "area": area,
            "question": f"Is {area}'s {crime} rate really above similar places?", "verdict": v["verdict"],
            "summary": f"{v['observed']} reported in {v['months']} months vs about {v['expected']} expected; "
                       f"trend {v['trend']}; same side of twins in {v['years_same_side_share']:.0%} of years; "
                       f"{'localised' if v['localised'] else 'not localised'} (estimate).",
            "evidence": [{"text": k.replace("_", " "), "value": v[k], "source": src("phase3_test.py", "phase3/metrics.json", f"crime.{key}.{k}")}
                         for k in ["observed", "expected", "gap", "poisson_p", "ten_year_gap", "ten_year_poisson_p",
                                   "years_same_side_share", "trend", "top1_share", "twin_median_top1_share", "localised"]],
            "limits": ["Police move locations to the nearest intersection.", "2021 population used for every year."],
            "estimate": True})
    for area, v in p3["library"].items():
        out.append({
            "id": f"3-{area}-library", "phase": "3", "date": TODAY, "area": area,
            "question": f"Is {area} farther from a library than similar places?", "verdict": v["verdict"],
            "summary": f"Walking distance {v['walk_km']} km vs about {v['walk_expected']} km for similar places; "
                       f"about {v['residents_beyond_1_5km']:,} residents live more than 1.5 km walk away (estimate).",
            "evidence": [{"text": k.replace("_", " "), "value": v[k], "source": src("phase3_test.py", "phase3/metrics.json", f"library.{area}.{k}")}
                         for k in ["walk_km", "walk_expected", "walk_gap", "walk_position", "hours", "hours_expected",
                                   "hours_position", "sqft", "sqft_expected", "sqft_position", "residents_beyond_1_5km"]],
            "limits": ["Transit travel time not measured.", "Walking uses the street and trail network, not building entrances."],
            "estimate": True})
    for area, v in p3["canopy"]["areas"].items():
        if v["verdict"] == "about the same":
            continue
        out.append({
            "id": f"3-{area}-canopy", "phase": "3", "date": TODAY, "area": area,
            "question": f"Does {area} have more or less tree canopy than similar places?", "verdict": v["verdict"],
            "summary": f"Canopy {v['canopy_share']:.0%} of land vs about {v['expected']:.0%} for similar places, 2018 data (estimate).",
            "evidence": [{"text": k, "value": v[k], "source": src("phase3_test.py", "phase3/metrics.json", f"canopy.areas.{area}.{k}")}
                         for k in ["canopy_share", "expected", "gap", "position", "robust"]],
            "limits": ["Canopy data is from 2018."], "estimate": True})
    return out


def limits():
    return [
        {"domain": "Transit", "status": "none", "detail": "TTC delay logs are per route and incident with no trips or riders to divide by; a route serves many areas. Transit travel time to libraries was not modelled.", "source": "reports/phase2/README.md, reports/phase3/README.md"},
        {"domain": "311 time to resolve", "status": "none", "detail": "311 open data has a status but no closing date.", "source": "reports/phase2/README.md"},
        {"domain": "Heat vulnerability", "status": "none", "detail": "No public heat-vulnerability dataset found on Toronto Open Data.", "source": "reports/phase2/README.md"},
        {"domain": "Basement flooding outcomes", "status": "none usable", "detail": "Ward-level only, mixes 44-ward and 25-ward boundaries, ends June 2023.", "source": "reports/phase2/README.md"},
        {"domain": "Tree canopy currency", "status": "usable but dated", "detail": "Processed in Phase 3 from the 2018 Land Cover study; about 8 years old.", "source": "reports/phase3/README.md"},
        {"domain": "City investment detail", "status": "weak", "detail": "Only about 13% of capital plan dollars are tagged to one ward.", "source": "reports/phase2/metrics.json"},
        {"domain": "311 location", "status": "limit", "detail": "87% of Ward 24 requests carry only a 3-character postal code, so nothing finer than postal area can be said for most request types.", "source": "reports/phase0/README.md"},
        {"domain": "Inside apartment units", "status": "none", "detail": "RentSafeTO evaluates common areas and systems, not units.", "source": "reports/phase1c/README.md"},
        {"domain": "Official standards", "status": "limit", "detail": "Several City targets are missed by most of Toronto (40% canopy by 2050: 10% of areas meet it; 50% child care coverage: 23%; no rental units in yellow-band buildings: 23%), so missing them is not specific to Ward 24. Vision Zero's goal is zero, which every area misses; its 20% reduction goal has no stated baseline. 311 service standards need closing dates the open data lacks.", "source": "reports/phase4/metrics.json"},
        {"domain": "Trends", "status": "limit", "detail": "Trends exist only for crime (2014-2025), serious collisions (2016-2025), 311 (2022-2026) and RentSafeTO (two evaluation cycles). Street trees, access, child care, library, canopy (2018 only; the 2008 study was not processed) and capital are single snapshots.", "source": "reports/phase4/RULES.md"},
        {"domain": "Population since 2021", "status": "limit", "detail": "All rates use 2021 Census residents; areas that grew since will look busier than they are.", "source": "reports/phase1/README.md"},
    ]


LENS_FIELDS = ["lens_twins", "lens_city", "lens_standard", "lens_trend", "agreement", "agreement_direction",
               "lenses_available", "lenses_disagreeing", "shared_gap"]
CITY_FIELDS = ["city_median", "city_p25", "city_p75", "city_total", "gap_vs_city_median", "gap_vs_city_total",
               "percentile_among_cells"]
TREND_FIELDS = ["trend_periods", "own_change", "gap_twins_trend", "gap_city_trend"]


def add_lenses(rows):
    """Phase 4: merge the four lenses into each scorecard row (if phase4_lenses.py has run)."""
    path = R / "phase4" / "lenses.json"
    if not path.exists():
        return rows
    L = {r["id"]: r for r in json.loads(path.read_text())}
    tr = pd.read_csv(R / "phase4" / "trends.csv").set_index("id") if (R / "phase4" / "trends.csv").exists() else None
    s4 = src("phase4_lenses.py", "phase4/lenses.json")
    for r in rows:
        l_ = L.get(r["id"])
        if not l_:
            continue
        r["lenses"] = {
            "twins": {"direction": l_["lens_twins"], "source": r["source"]},
            "city": {"direction": l_["lens_city"], **{k: l_.get(k) for k in CITY_FIELDS},
                     "source": {**s4, "where": f"id={r['id']}"}},
            "standard": {"direction": l_["lens_standard"], "meets": l_.get("meets_standard"),
                         "standard": l_.get("standard"), "source": {**s4, "where": f"id={r['id']}"}},
            "trend": {"direction": l_["lens_trend"], **{k: l_.get(k) for k in TREND_FIELDS},
                      "early": None if tr is None or r["id"] not in tr.index else num(tr.at[r["id"], "early"]),
                      "late": None if tr is None or r["id"] not in tr.index else num(tr.at[r["id"], "late"]),
                      "source": src("phase4_lenses.py", "phase4/trends.csv", f"id={r['id']}")}}
        for k in ["agreement", "agreement_direction", "lenses_available", "lenses_disagreeing", "shared_gap"]:
            r[k] = l_[k]
        r["agreement_note"] = (f"{l_['agreement']} of 4 lenses point {l_['agreement_direction']}"
                               if l_["agreement_direction"] not in ("none", "mixed") else
                               ("lenses disagree" if l_["agreement_direction"] == "mixed" else "no lens shows a difference"))
    return rows


def phase4_findings():
    path = R / "phase4" / "ranked.csv"
    if not path.exists():
        return []
    rk = pd.read_csv(path)
    out = []
    s4 = src("phase4_rank.py", "phase4/ranked.csv")
    for _, r in rk[rk.agreement >= 3].iterrows():
        out.append({"id": f"4-agree-{r.id}", "phase": "4", "date": TODAY, "area": r.area,
                    "question": f"Do the four lenses agree on {r.label.lower()} in {r.area}?",
                    "verdict": f"{int(r.agreement)} of 4 lenses: {r.agreement_direction}",
                    "summary": f"Twins {r.lens_twins}, city {r.lens_city}, standard {r.lens_standard}, trend {r.lens_trend} (estimate).",
                    "evidence": [{"text": "re-ranked position", "value": int(r["rank"]), "source": {**s4, "where": f"id={r.id}"}}],
                    "limits": (["Small area (under 5,000 residents)."] if r.small_area else []) +
                              ["Agreement is a count of lenses, not a weighted score."],
                    "estimate": True})
    for _, r in rk[rk.shared_gap].iterrows():
        out.append({"id": f"4-shared-{r.id}", "phase": "4", "date": TODAY, "area": r.area,
                    "question": f"Is {r.area} behind on {r.label.lower()} even though it matches its twins?",
                    "verdict": "shared gap (twins hide it)",
                    "summary": f"Matches its twins, but city lens {r.lens_city} and standard lens {r.lens_standard} (estimate).",
                    "evidence": [{"text": "percentile among Toronto cells", "value": None if pd.isna(r.percentile_among_cells) else round(r.percentile_among_cells),
                                  "source": {**s4, "where": f"id={r.id}"}}],
                    "limits": ["See reports/phase4/README.md for how strict each standard is city-wide."],
                    "estimate": True})
    return out


def data_period(measure):
    """Time span each scorecard number covers (read from phase metrics; residents are always 2021 Census)."""
    p1 = json.loads((R / "phase1" / "metrics.json").read_text())
    p2 = json.loads((R / "phase2" / "metrics.json").read_text())
    c0, c1 = p2["crime_period"]
    k0, k1 = p2["ksi_period"]
    q0, q1 = p1["period"]
    month = lambda d: dt.date.fromisoformat(d).strftime("%b %Y")
    if measure.startswith("crime_"):
        return f"Reported {month(c0)} to {month(c1)}"
    if measure.startswith("ksi_"):
        return f"Collisions {k0} to {k1}"
    if measure.startswith("311_"):
        return f"Requests {month(q0)} to {month(q1)}"
    return {"housing_yellow_red": "Latest RentSafeTO evaluations, 2023 to 2026",
            "street_trees": "City street tree inventory, Dec 2026 extract",
            "canopy_2018": "2018 Land Cover study (about 8 years old)",
            "capital_per_resident": "2026 to 2035 capital plan"}.get(measure, "Facility lists as of Dec 2026")


def write_geometry():
    """Area outlines for the site map: ward-by-postal-area pieces of Ward 24, simplified. No names of streets."""
    import geopandas as gpd
    sys.path.insert(0, str(ROOT / "scripts"))
    from phase1_census import load_fsas
    raw = ROOT / "data" / "raw"
    wards = gpd.read_file(raw / "city-wards__City_Wards_Data_-_4326.geojson").to_crs(2952)
    w24 = wards[wards["AREA_SHORT_CODE"].astype(int) == 24][["geometry"]]
    cells = gpd.overlay(load_fsas(), w24, how="intersection")
    cells = cells[cells.area > 0.2e6].rename(columns={"fsa": "area"})
    cells["geometry"] = cells.geometry.simplify(15)
    # label point: well inside the largest piece of each area, so labels never sit on an edge
    lab = {}
    for a, g in cells.groupby("area"):
        geom = g.geometry.union_all()
        big = max(getattr(geom, "geoms", [geom]), key=lambda x: x.area)
        pt = gpd.GeoSeries([big.buffer(-150).representative_point() if not big.buffer(-150).is_empty
                            else big.representative_point()], crs=2952).to_crs(4326).iloc[0]
        lab[a] = (round(pt.x, 6), round(pt.y, 6))
    cells["label_lon"] = cells["area"].map(lambda a: lab[a][0])
    cells["label_lat"] = cells["area"].map(lambda a: lab[a][1])
    cells[["area", "label_lon", "label_lat", "geometry"]].to_crs(4326).to_file(OUT / "areas.geojson", driver="GeoJSON")
    w24.assign(geometry=w24.geometry.simplify(15)).to_crs(4326).to_file(OUT / "ward24.geojson", driver="GeoJSON")
    roads = gpd.read_file(raw / "toronto-centreline-tcl__Centreline_-_Version_2_-_4326.gpkg",
                          columns=["FEATURE_CODE_DESC"], bbox=tuple(w24.buffer(800).to_crs(4326).total_bounds)).to_crs(2952)
    roads = roads[roads.FEATURE_CODE_DESC.isin(["Major Arterial", "Expressway"])]
    roads = gpd.clip(roads, w24)
    roads = roads[roads.geom_type.isin(["LineString", "MultiLineString"])]  # clipping can leave stray points
    roads["kind"] = roads.FEATURE_CODE_DESC.map({"Major Arterial": "arterial", "Expressway": "expressway"})
    roads["geometry"] = roads.geometry.simplify(10)
    roads[["kind", "geometry"]].to_crs(4326).to_file(OUT / "roads.geojson", driver="GeoJSON")


def copy_to_site():
    """The static site reads its own copy so site/ can be served on its own."""
    import shutil
    dest = ROOT / "site" / "data"
    dest.mkdir(parents=True, exist_ok=True)
    for f in ["scorecard.json", "findings.json", "limits.json", "editorial.json", "changes.json",
              "areas.geojson", "ward24.geojson", "roads.geojson"]:
        if (OUT / f).exists():
            shutil.copy(OUT / f, dest / f)


def main():
    OUT.mkdir(exist_ok=True)
    p3 = json.loads((R / "phase3" / "metrics.json").read_text())
    meta = {"generated": TODAY, "estimate": True, "note": "All values are estimates. Built by scripts/build_dashboard.py from reports/.",
            "areas": ["M1E", "M1G", "M1H", "M1J", "M1M"]}
    for name, data in [("scorecard", add_lenses(scorecard(p3))), ("findings", findings(p3) + phase4_findings()),
                       ("limits", limits())]:
        if name == "scorecard":
            for r in data:
                r["data_period"] = data_period(r["measure"])
                r["residents_source"] = "Statistics Canada 2021 Census"
        (OUT / f"{name}.json").write_text(json.dumps({"meta": meta, "rows": data}, indent=2, ensure_ascii=False))
        print(name, len(data))
    write_geometry()
    copy_to_site()


if __name__ == "__main__":
    main()
