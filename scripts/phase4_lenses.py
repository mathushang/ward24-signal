"""Phase 4: three more lenses (city, standard, trend) for every scorecard row, plus agreement and shared gaps.

Rules: reports/phase4/RULES.md (committed before results). Run phases 1 to 3 first.
Writes reports/phase4/lenses.csv, trends.csv, metrics.json. All values are ESTIMATES.
"""
import json
import pathlib
import sys
import warnings

import geopandas as gpd
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from phase0_precision import load_geographies  # noqa: E402
from phase1_twins import place_requests  # noqa: E402
from phase1b_explain import cell_polygons, load_buildings, tag  # noqa: E402
from phase2_scan import (K_MAIN, MEASURES, MIN_POP, ROAD_CLASSES, WARD, blended, build_measures,  # noqa: E402
                         points_csv, w24_parts)
from phase3_test import canopy, library_tests  # noqa: E402
from phase4_standards import STANDARDS  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
PROC = ROOT / "data" / "processed"
OUT = ROOT / "reports" / "phase4"
MTM = 2952
CHANGE = 0.10      # own-trend threshold: 10% change between periods
GAP_STEP = 0.10    # widening / narrowing threshold: 10 percentage points
AREAS = ["24-M1E", "24-M1G", "24-M1H", "24-M1J", "24-M1M"]

DIRECTION = {m: v["direction"] for m, v in MEASURES.items()}
DIRECTION.update({"walk_library": "worse_high", "library_hours": "better_high", "library_size": "better_high",
                  "canopy_2018": "better_high"})


def lens_dir(direction, pos):
    """pos is 'high', 'low' or 'mid'."""
    if pos == "mid" or pos is None:
        return "neutral"
    if direction == "neutral":
        return "higher" if pos == "high" else "lower"
    worse = (pos == "high") == (direction == "worse_high")
    return "worse" if worse else "better"


# ------------------------------------------------------------------ city lens
def city_lens(values, city_total, cells):
    pool = values[(cells["pop"] >= MIN_POP).reindex(values.index).fillna(False)].dropna()
    med, lo, hi = pool.median(), pool.quantile(.25), pool.quantile(.75)
    out = {}
    for c in AREAS:
        v = values.get(c, np.nan)
        pct = float((pool < v).mean() * 100 + (pool == v).mean() * 50) if pd.notna(v) else np.nan
        pos = "high" if v > hi else "low" if v < lo else "mid"
        out[c] = {"city_median": med, "city_p25": lo, "city_p75": hi, "city_total": city_total,
                  "gap_vs_city_median": v / med - 1 if med else np.nan,
                  "gap_vs_city_total": v / city_total - 1 if city_total else np.nan,
                  "percentile_among_cells": pct, "city_pos": pos}
    return out


# ------------------------------------------------------------------ trend helpers
def period_compare(series_by_period, twin_exp_by_period, city_by_period, direction):
    """series_* are dicts {'early': value, 'late': value}."""
    e, l_ = series_by_period["early"], series_by_period["late"]
    own_change = l_ / e - 1 if e else np.nan
    if pd.isna(own_change) or abs(own_change) < CHANGE:
        own = "mid"
    else:
        own = "high" if own_change > 0 else "low"
    out = {"early": e, "late": l_, "own_change": own_change, "trend_pos": own}
    for name, ref in (("twins", twin_exp_by_period), ("city", city_by_period)):
        g1 = e / ref["early"] - 1 if ref["early"] else np.nan
        g2 = l_ / ref["late"] - 1 if ref["late"] else np.nan
        if pd.isna(g1) or pd.isna(g2):
            state = "no data"
        elif abs(g2) >= abs(g1) + GAP_STEP and np.sign(g2) == np.sign(g1 if g1 != 0 else g2):
            state = "widening"
        elif abs(g2) <= abs(g1) - GAP_STEP:
            state = "narrowing"
        elif np.sign(g1) != np.sign(g2) and max(abs(g1), abs(g2)) >= GAP_STEP:
            state = "flipped"
        else:
            state = "stable"
        out[f"gap_{name}_early"], out[f"gap_{name}_late"], out[f"gap_{name}_trend"] = g1, g2, state
    return out


def count_trend(events, years_early, years_late, exposure_per_year, cells, parts, direction):
    """events: DataFrame with cell and year. exposure_per_year: Series per cell (e.g. pop/1000)."""
    res = {}
    rates = {}
    for k, yrs in (("early", years_early), ("late", years_late)):
        n = events[events.year.isin(yrs)].groupby("cell").size().reindex(cells.index).fillna(0)
        rates[k] = n / (exposure_per_year * len(yrs))
        rates[k + "_city"] = n.sum() / (exposure_per_year.sum() * len(yrs))
    tw = {k: blended(rates[k], cells, parts, K_MAIN) for k in ("early", "late")}
    for c in AREAS:
        res[c] = period_compare({"early": rates["early"][c], "late": rates["late"][c]},
                                {"early": tw["early"][c][0], "late": tw["late"][c][0]},
                                {"early": rates["early_city"], "late": rates["late_city"]}, direction)
        res[c]["periods"] = [f"{min(years_early)}-{max(years_early)}", f"{min(years_late)}-{max(years_late)}"]
    return res


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    wards, nbhd = load_geographies()
    cells_poly = cell_polygons(wards)
    cells = pd.read_csv(ROOT / "reports" / "phase1" / "cell_profiles.csv").set_index("cell")
    das = gpd.read_file(PROC / "toronto_da.gpkg").dropna(subset=["ward_num", "fsa"])
    das["cell"] = das.ward_num.astype(int).astype(str).str.zfill(2) + "-" + das.fsa
    parts = w24_parts(das, nbhd)
    roads = gpd.read_file(RAW / "toronto-centreline-tcl__Centreline_-_Version_2_-_4326.gpkg",
                          columns=["FEATURE_CODE_DESC"]).to_crs(MTM)
    roads = roads[roads.FEATURE_CODE_DESC.isin(ROAD_CLASSES)]
    rl = gpd.overlay(roads, cells_poly, how="intersection", keep_geom_type=True)
    road_km = (rl.length / 1000).groupby(rl.cell).sum()

    # all cell-level values used in the scorecard
    val, cnt, fac, meta = build_measures(cells, cells_poly, das, road_km)
    DIRECTION.update({m: v["direction"] for m, v in MEASURES.items()})
    p3 = {}
    lib = library_tests(cells, cells_poly, parts, das, nbhd, p3)
    can_share, can_area = canopy(cells, cells_poly, parts, p3)
    val["walk_library"], val["library_hours"], val["library_size"] = lib["walk_km"], lib["hours"], lib["sqft"]
    val["canopy_2018"] = can_share.reindex(val.index)

    # city totals (pooled rates, not averages of areas)
    pop = cells["pop"]
    city_total = {}
    for m in val.columns:
        if m in fac.columns:
            city_total[m] = cnt[m].sum() / fac[m].sum()
    city_total["housing_yellow_red"] = (val.housing_yellow_red * cells.ten_renter / 100).sum() / cells.ten_renter.sum() * 100
    city_total["street_trees"] = (val.street_trees * road_km.reindex(val.index)).sum() / road_km.sum()
    city_total["child_care"] = (val.child_care * cells.age_0_4 / 100).sum() / cells.age_0_4.sum() * 100
    for m in ["dist_library", "dist_rec_centre", "dist_park"]:
        city_total[m] = float((val[m] * pop).sum() / pop[val[m].notna()].sum())
    city_total["walk_library"], city_total["library_hours"], city_total["library_size"] = (
        lib["_city"]["walk_km"], lib["_city"]["hours"], lib["_city"]["sqft"])
    city_total["canopy_2018"] = p3["canopy"]["city_canopy_share"]

    city = {m: city_lens(val[m], city_total[m], cells) for m in val.columns}

    # ---------------- trend lens
    trend = {}
    # crime: 2014-2019 vs 2020-2025
    c = pd.read_csv(RAW / "major-crime-indicators__Community_Safety_Indicators.csv",
                    usecols=["EVENT_UNIQUE_ID", "REPORT_DATE", "CSI_CATEGORY", "LONG_WGS84", "LAT_WGS84"])
    c = c.drop_duplicates(["EVENT_UNIQUE_ID", "CSI_CATEGORY"]).dropna(subset=["LONG_WGS84"])
    c = c[c.LONG_WGS84 != 0]
    c["year"] = pd.to_datetime(c.REPORT_DATE.str[:10]).dt.year
    c = gpd.GeoDataFrame(c, geometry=gpd.points_from_xy(c.LONG_WGS84, c.LAT_WGS84), crs=4326).to_crs(MTM)
    c["cell"] = tag(c, cells_poly, "cell").values
    for cat in ["Assault", "Break and Enter", "Auto Theft", "Robbery", "Theft Over"]:
        m = "crime_" + cat.lower().replace(" ", "_")
        trend[m] = count_trend(c[c.CSI_CATEGORY == cat], range(2014, 2020), range(2020, 2026), pop / 1000, cells,
                               parts, DIRECTION[m])
    # KSI: 2016-2020 vs 2021-2025
    k = points_csv(RAW / "motor-vehicle-collisions-involving-killed-or-seriously-injured-persons__"
                   "Motor_Vehicle_Collisions_with_KSI_Data_-_2952.csv", usecols=["collision_id", "accdate", "geometry"])
    k["year"] = pd.to_datetime(k.accdate, errors="coerce").dt.year
    k = k.drop_duplicates("collision_id")
    k["cell"] = tag(k, cells_poly, "cell").values
    trend["ksi_per_100k"] = count_trend(k, range(2016, 2021), range(2021, 2026), pop / 1e5, cells, parts, "worse_high")
    trend["ksi_per_100km"] = count_trend(k, range(2016, 2021), range(2021, 2026),
                                         road_km.reindex(cells.index) / 100, cells, parts, "worse_high")
    # 311: 2022-2023 vs Jan 2025 to Oct 2026 (annualised)
    r_all = place_requests(years=(2022, 2023, 2024, 2025, 2026))
    r_all["year"] = r_all.created.dt.year
    early = r_all[r_all.year.isin([2022, 2023])]
    late = r_all[r_all.year.isin([2025, 2026])]
    late_years = (late.created.max() - pd.Timestamp("2025-01-01")).days / 365.25
    divs = {m: m.split("_", 1)[1] for m in val.columns if m.startswith("311_")}
    div_names = r_all.division.unique()
    for m, short in divs.items():
        if short == "total":
            e_, l_ = early, late
        else:
            d = [x for x in div_names if x.split()[0].lower().strip(",") == short][0]
            e_, l_ = early[early.division == d], late[late.division == d]
        rates = {}
        for key, dfp, yrs in (("early", e_, 2.0), ("late", l_, late_years)):
            n = dfp.groupby("cell").size().reindex(cells.index).fillna(0)
            rates[key] = n / (pop / 1000) / yrs
            rates[key + "_city"] = n.sum() / (pop.sum() / 1000) / yrs
        tw = {kk: blended(rates[kk], cells, parts, K_MAIN) for kk in ("early", "late")}
        trend[m] = {cc: {**period_compare({"early": rates["early"][cc], "late": rates["late"][cc]},
                                          {"early": tw["early"][cc][0], "late": tw["late"][cc][0]},
                                          {"early": rates["early_city"], "late": rates["late_city"]}, "neutral"),
                         "periods": ["2022-2023", "2025-Oct 2026"]} for cc in AREAS}
    # RentSafeTO: first 2023+ evaluation cycle vs latest, units in buildings scoring under 85
    ev = pd.read_csv(RAW / "apartment-building-evaluation__Apartment_Building_Evaluations_2023_-_current.csv")
    ev["date"] = pd.to_datetime(ev["EVALUATION COMPLETED ON"], errors="coerce")
    ev = ev.sort_values("date")
    gb = gpd.GeoDataFrame(ev, geometry=gpd.points_from_xy(ev.LONGITUDE, ev.LATITUDE), crs=4326).to_crs(MTM)
    ev["cell"] = tag(gb, cells_poly, "cell").values
    first = ev.groupby("RSN").head(1)
    lastv = ev.groupby("RSN").tail(1)
    rates = {}
    for key, dfp in (("early", first), ("late", lastv)):
        u = dfp[dfp["CURRENT BUILDING EVAL SCORE"] < 85].groupby("cell")["CONFIRMED UNITS"].sum().reindex(cells.index).fillna(0)
        rates[key] = u / cells.ten_renter * 100
        rates[key + "_city"] = u.sum() / cells.ten_renter.sum() * 100
    tw = {kk: blended(rates[kk], cells, parts, K_MAIN) for kk in ("early", "late")}
    trend["housing_yellow_red"] = {cc: {**period_compare({"early": rates["early"][cc], "late": rates["late"][cc]},
                                                         {"early": tw["early"][cc][0], "late": tw["late"][cc][0]},
                                                         {"early": rates["early_city"], "late": rates["late_city"]},
                                                         "worse_high"),
                                        "periods": ["first evaluation 2023-2024", "latest evaluation 2025-2026"]}
                                   for cc in AREAS}

    # ---------------- assemble rows
    sc = json.loads((ROOT / "dashboard" / "scorecard.json").read_text())["rows"]
    rows, trend_rows = [], []
    for r in sc:
        m, area = r["measure"], r["area"]
        cell = f"24-{area}"
        row = {"id": r["id"], "measure": m, "area": area, "domain": r["domain"]}
        d = DIRECTION.get(m, "neutral")
        # lens 1: twins (from the existing scorecard verdict)
        if r["direction"] in ("better", "worse", "higher", "lower") and r["verdict"] not in ("too few events to judge",):
            row["lens_twins"] = r["direction"]
        else:
            row["lens_twins"] = "neutral"
        if r.get("verdict") in ("solid gap", "real but small") and r["direction"] == "about the same":
            # tested in Phase 3 and judged real although the Phase 2 screen was not robust
            row["lens_twins"] = lens_dir(d, "high" if r["gap"] > 0 else "low")
        if r.get("verdict", "").startswith("likely chance") or r.get("verdict", "").startswith("superseded"):
            row["lens_twins"] = "neutral"
        if r["verdict"] == "too few events to judge":
            row["lens_twins"] = "too few"
        # lens 2: city
        if m in city and cell in city[m]:
            cl = city[m][cell]
            row.update({k: (None if pd.isna(v) else round(float(v), 4)) for k, v in cl.items() if k != "city_pos"})
            row["lens_city"] = lens_dir(d, cl["city_pos"])
            if r["verdict"] == "too few events to judge":
                row["lens_city"] = "too few"
        elif m == "capital_per_resident":
            row["lens_city"] = "see ward comparison"
        else:
            row["lens_city"] = "no data"
        # lens 3: standard
        st = STANDARDS.get(m)
        if st is None:
            row["lens_standard"], row["standard"] = "no standard", None
        else:
            v = r["value"] if m != "capital_per_resident" else None
            res = st["test"](v) if (st.get("test") and v is not None) else None
            row["standard"] = {k: st[k] for k in ("text", "source", "url", "applies_as")}
            if res is None:
                row["lens_standard"] = st.get("status_if_untestable", "standard exists, not measurable here")
                row["meets_standard"] = None
            else:
                row["meets_standard"] = bool(res)
                row["lens_standard"] = ("better" if res else "worse") if st.get("discriminates", True) else "neutral"
        # lens 4: trend
        if m in trend and cell in trend[m]:
            t = trend[m][cell]
            trend_rows.append({"id": r["id"], **{k: (round(float(v), 4) if isinstance(v, (int, float, np.floating)) and not pd.isna(v) else v)
                                                for k, v in t.items()}})
            row["trend_periods"] = t["periods"]
            row["own_change"] = None if pd.isna(t["own_change"]) else round(float(t["own_change"]), 3)
            row["gap_twins_trend"], row["gap_city_trend"] = t["gap_twins_trend"], t["gap_city_trend"]
            row["lens_trend"] = lens_dir(d, t["trend_pos"])
            if r["verdict"] == "too few events to judge":
                row["lens_trend"] = "too few"
        else:
            row["lens_trend"] = "one year only"
        # agreement
        dirs = [row[k] for k in ("lens_twins", "lens_city", "lens_standard", "lens_trend")
                if row[k] in ("better", "worse", "higher", "lower")]
        if dirs:
            counts = pd.Series(dirs).value_counts()
            top = counts.index[0]
            tie = len(counts) > 1 and counts.iloc[0] == counts.iloc[1]
            row["agreement"] = int(counts.iloc[0])
            row["agreement_direction"] = "mixed" if tie else top
            row["lenses_disagreeing"] = int(len(dirs) - counts.iloc[0])
        else:
            row["agreement"], row["agreement_direction"], row["lenses_disagreeing"] = 0, "none", 0
        row["lenses_available"] = len(dirs)
        # shared gap: twins see nothing, but the area is in the worst quarter city-wide or misses a discriminating standard
        row["shared_gap"] = bool(row["lens_twins"] == "neutral" and r["verdict"] != "too few events to judge" and
                                 (row["lens_city"] == "worse" or row["lens_standard"] == "worse"))
        rows.append(row)
    lenses = pd.DataFrame(rows)
    lenses.to_json(OUT / "lenses.json", orient="records", indent=1)
    pd.DataFrame(trend_rows).to_csv(OUT / "trends.csv", index=False)
    # context (not a lens input): how many Toronto cells meet each testable standard
    meet_share = {}
    big = cells["pop"] >= MIN_POP
    for m, st in STANDARDS.items():
        test = st.get("test")
        if test and m in val.columns:
            v = val.loc[big, m].dropna()
            meet_share[m] = round(float(v.map(test).mean()), 3)
    met = {"note": "All values are ESTIMATES. Rules: reports/phase4/RULES.md.",
           "share_of_toronto_cells_meeting_standard": meet_share,
           "city_totals": {m: round(float(v), 4) for m, v in city_total.items()},
           "agreement_counts": lenses.agreement.value_counts().sort_index().to_dict(),
           "shared_gaps": lenses[lenses.shared_gap].id.tolist()}
    (OUT / "metrics.json").write_text(json.dumps(met, indent=2, default=str))
    print(lenses[["id", "lens_twins", "lens_city", "lens_standard", "lens_trend", "agreement", "agreement_direction",
                  "shared_gap"]].to_string())


if __name__ == "__main__":
    main()
