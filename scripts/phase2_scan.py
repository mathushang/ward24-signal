"""Phase 2: impartial ward-wide scan. Rules: reports/phase2/RULES.md (written before results).

Run phase1_census.py and phase1_twins.py first, and fetch_data.py for the Phase 2 files.
Writes reports/phase2/scorecard.csv, ranked.csv, capital_ward.csv, metrics.json.
No building- or address-level detail is written anywhere.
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
from phase1_census import SHARES, add_shares  # noqa: E402
from phase1_twins import place_requests  # noqa: E402
from phase1b_explain import cell_polygons, load_buildings, tag  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
PROC = ROOT / "data" / "processed"
P1 = ROOT / "reports" / "phase1"
OUT = ROOT / "reports" / "phase2"
MTM = 2952
WARD = 24
FEATURES = list(SHARES)
KS = (5, 10, 20)
K_MAIN = 10
MIN_POP = 5000
MIN_EVENTS = 10
ROAD_CLASSES = ["Local", "Collector", "Minor Arterial", "Major Arterial"]

# measure id -> (domain, plain label, direction, data quality, unit text)
MEASURES = {}

# JUDGMENT (not measured): can a councillor influence this? One line each, written after ranking.
JUDGMENT = {
    "housing_yellow_red": "Partly: RentSafeTO is City bylaw enforcement, so a councillor can press for audits, inspections and follow-up; repairs remain the owner's job.",
    "311": "Indirectly: volumes reflect residents' reporting as much as problems; a councillor can promote 311 and ask divisions about local service levels.",
    "crime_assault": "Limited: policing is set by the Police Services Board; a councillor can back local safety programs, lighting and youth and community services.",
    "crime_break_and_enter": "Limited: as for assault; prevention programs and environmental design are the City-side levers.",
    "crime_auto_theft": "Limited: mostly a police and provincial matter; the City-side levers are small.",
    "crime_robbery": "Limited: police-led; a councillor can push for community safety partnerships, lighting and transit-stop safety.",
    "crime_theft_over": "Limited: police-led.",
    "ksi_per_100k": "Yes: speed limits, signal timing, safety zones and road redesign are City decisions that local councillors often start.",
    "ksi_per_100km": "Yes: as above.",
    "street_trees": "Yes: street tree planting is City Urban Forestry, and councillors can request plantings and budget.",
    "dist_library": "Partly: branch locations are Toronto Public Library Board decisions over decades; a councillor can advocate in capital planning.",
    "dist_rec_centre": "Partly: set by the City's facilities master plan and capital budget; long time frames.",
    "dist_park": "Partly: parkland comes through planning and development approvals, where councillors have a voice.",
    "child_care": "Limited: licensing is provincial; the City manages subsidies and can seek spaces in new buildings and schools.",
}


def measure(mid, domain, label, direction, quality, unit):
    MEASURES[mid] = dict(domain=domain, label=label, direction=direction, quality=quality, unit=unit)


def points_csv(path, xcol=None, ycol=None, geom_col="geometry", crs=MTM, **kw):
    df = pd.read_csv(path, **kw)
    if geom_col in df:
        xy = df[geom_col].str.extract(r"\[\[?\s*([-\d.]+),\s*([-\d.]+)")
        df["x"], df["y"] = pd.to_numeric(xy[0]), pd.to_numeric(xy[1])
    else:
        df["x"], df["y"] = df[xcol], df[ycol]
    df = df.dropna(subset=["x", "y"])
    df = df[(df.x != 0) & (df.y != 0)]
    return gpd.GeoDataFrame(df, geometry=gpd.points_from_xy(df.x, df.y), crs=crs).to_crs(MTM)


def build_measures(cells, cells_poly, das, road_km):
    """One row per cell, one column per measure value; plus counts and expected-count factors."""
    val, cnt, fac = pd.DataFrame(index=cells.index), pd.DataFrame(index=cells.index), pd.DataFrame(index=cells.index)
    pop = cells["pop"]

    def per(mid, counts, exposure):
        counts = counts.reindex(cells.index).fillna(0)
        val[mid] = counts / exposure
        cnt[mid] = counts
        fac[mid] = exposure  # expected count = expected value * exposure

    # 1. road safety: KSI collisions 2016 to 2025 (10 full years), one row per collision
    k = points_csv(RAW / "motor-vehicle-collisions-involving-killed-or-seriously-injured-persons__"
                   "Motor_Vehicle_Collisions_with_KSI_Data_-_2952.csv",
                   usecols=["collision_id", "accdate", "geometry"])
    k["year"] = pd.to_datetime(k.accdate, errors="coerce").dt.year
    k = k[k.year.between(2016, 2025)].drop_duplicates("collision_id")
    k["cell"] = tag(k, cells_poly, "cell")
    kc = k.groupby("cell").size()
    measure("ksi_per_100k", "Road safety", "Killed or seriously injured collisions, per 100,000 residents a year",
            "worse_high", "strong", "per 100,000 a year")
    per("ksi_per_100k", kc, pop / 1e5 * 10)
    measure("ksi_per_100km", "Road safety", "Killed or seriously injured collisions, per 100 km of road a year",
            "worse_high", "strong", "per 100 km a year")
    per("ksi_per_100km", kc, road_km.reindex(cells.index) / 100 * 10)

    # 2. crime: Community Safety Indicators reported Jan 2025 to latest
    c = pd.read_csv(RAW / "major-crime-indicators__Community_Safety_Indicators.csv",
                    usecols=["EVENT_UNIQUE_ID", "REPORT_DATE", "CSI_CATEGORY", "LONG_WGS84", "LAT_WGS84"])
    c["date"] = pd.to_datetime(c.REPORT_DATE.str[:10])
    c = c[c.date >= "2025-01-01"].drop_duplicates(["EVENT_UNIQUE_ID", "CSI_CATEGORY"])
    cend = c.date.max()
    crime_months = (cend.year - 2025) * 12 + cend.month
    c = c.dropna(subset=["LONG_WGS84"])
    c = gpd.GeoDataFrame(c, geometry=gpd.points_from_xy(c.LONG_WGS84, c.LAT_WGS84), crs=4326).to_crs(MTM)
    c["cell"] = tag(c, cells_poly, "cell")
    for cat in ["Assault", "Break and Enter", "Auto Theft", "Robbery", "Theft Over"]:
        mid = "crime_" + cat.lower().replace(" ", "_")
        measure(mid, "Crime", f"{cat}, reported, per 1,000 residents a year", "worse_high", "usable",
                "per 1,000 a year")
        per(mid, c[c.CSI_CATEGORY == cat].groupby("cell").size(), pop / 1000 * crime_months / 12)

    # 3. housing: share of renter households' worth of units in buildings scoring below 85 (yellow or red)
    b = load_buildings()
    b["cell"] = tag(b, cells_poly, "cell")
    weak_units = b[b.score < 85].groupby("cell").units.sum().reindex(cells.index).fillna(0)
    measure("housing_yellow_red", "Housing", "Rental units in 'needs improvement' or worse buildings, % of renter households",
            "worse_high", "usable", "%")
    val["housing_yellow_red"] = weak_units / cells.ten_renter * 100

    # 5. city services: 311 per 1,000 residents a year, total and six largest divisions
    req = place_requests()
    months_311 = 22
    measure("311_total", "City services (311)", "All 311 requests, per 1,000 residents a year", "neutral", "strong",
            "per 1,000 a year")
    per("311_total", req.groupby("cell").size(), pop / 1000 * months_311 / 12)
    for d in req.division.value_counts().head(6).index:
        mid = "311_" + d.split()[0].lower().strip(",")
        measure(mid, "City services (311)", f"311 requests to {d}, per 1,000 residents a year", "neutral", "strong",
                "per 1,000 a year")
        per(mid, req[req.division == d].groupby("cell").size(), pop / 1000 * months_311 / 12)

    # 6. environment: City street trees per km of road
    t = points_csv(RAW / "street-tree-data__Street_Tree_Data_-_2952.csv", usecols=["geometry"])
    t["cell"] = tag(t, cells_poly, "cell")
    measure("street_trees", "Environment", "City street trees per km of road", "better_high", "usable", "per km")
    val["street_trees"] = t.groupby("cell").size().reindex(cells.index).fillna(0) / road_km.reindex(cells.index)

    # 7. access: population-weighted straight-line distance from homes (DA interior points) to nearest facility
    pts = das.copy()
    pts["geometry"] = das.geometry.representative_point()
    lib = points_csv(RAW / "library-branch-general-information__tpl-branch-general-information_-_2952.csv")
    lib = lib[lib.PhysicalBranch == 1] if "PhysicalBranch" in lib else lib
    rec = points_csv(RAW / "parks-and-recreation-facilities__Parks_and_Recreation_Facilities_-_2952.csv")
    rec = rec[rec.TYPE == "Community Centre"]
    parks = gpd.read_file(RAW / "green-spaces__Green_Spaces_-_2952.gpkg").to_crs(MTM)
    parks = parks[parks.AREA_CLASS == "Park"]
    for mid, fac_gdf, name in [("dist_library", lib, "library branch"),
                               ("dist_rec_centre", rec, "community recreation centre"),
                               ("dist_park", parks, "City park")]:
        j = gpd.sjoin_nearest(pts[["cell", "pop", "geometry"]], fac_gdf[["geometry"]], distance_col="d")
        j = j[~j.index.duplicated()]
        w = j.groupby("cell").apply(lambda g: np.average(g.d, weights=g["pop"].clip(lower=1)) / 1000)
        measure(mid, "Access", f"Distance to nearest {name}, km (straight line, population-weighted)",
                "worse_high", "usable", "km")
        val[mid] = w.reindex(cells.index)
    cc = points_csv(RAW / "licensed-child-care-centres__Child_care_centres_-_2952.csv")
    cc["spaces_0_4"] = cc[["IGSPACE", "TGSPACE", "PGSPACE"]].sum(axis=1)
    cc["cell"] = tag(cc, cells_poly, "cell")
    measure("child_care", "Access", "Licensed child care spaces (infant to preschool) per 100 children aged 0 to 4",
            "better_high", "usable", "per 100 children")
    val["child_care"] = cc.groupby("cell").spaces_0_4.sum().reindex(cells.index).fillna(0) / cells.age_0_4 * 100

    meta = {"crime_period": ["2025-01-01", str(cend.date())], "crime_months": crime_months,
            "ksi_period": [2016, 2025], "ksi_collisions_city": int(len(k)),
            "libraries": int(len(lib)), "rec_centres": int(len(rec)), "parks": int(len(parks)),
            "child_care_centres": int(len(cc)), "street_trees": int(len(t))}
    return val, cnt, fac, meta


def w24_parts(das, nbhd):
    pts = das.copy()
    pts["geometry"] = das.geometry.representative_point()
    das = das.assign(nbhd_id=tag(pts, nbhd, "nbhd_id").astype("Int64").values)
    w = das[das.ward_num == WARD]
    counts = ["pop", "age_total", "age_65plus", "ten_total", "ten_renter", "lim_total", "lim_low", "imm_total",
              "imm_recent", "lang_total", "lang_neither", "dw_total", "dw_highrise", "age_dw_total",
              "dw_pre1961", "dw_1961_1980"]
    p = w.groupby(["cell", "nbhd_id"])[counts].sum().reset_index()
    p = add_shares(p)
    return p[p["pop"] >= 500]


def blended(values, cells, parts, k):
    """Expected value and normal range for each Ward 24 cell, matching each part to its own twins."""
    pool = cells[(cells.ward_num != WARD) & (cells["pop"] >= MIN_POP)].dropna(subset=FEATURES)
    pool = pool[values.reindex(pool.index).notna()]
    mu, sd = pool[FEATURES].mean(), pool[FEATURES].std()
    Zp = ((pool[FEATURES] - mu) / sd).to_numpy()
    v = values.reindex(pool.index).to_numpy()
    out = {}
    for c, g in parts.groupby("cell"):
        e = np.zeros(3)
        wsum = g["pop"].sum()
        for _, r in g.iterrows():
            z = ((r[FEATURES].astype(float) - mu) / sd).to_numpy()
            idx = np.argsort(np.sqrt(((Zp - z) ** 2).sum(axis=1)))[:k]
            tv = v[idx]
            e += np.array([np.median(tv), np.quantile(tv, .25), np.quantile(tv, .75)]) * r["pop"] / wsum
        out[c] = e
    return out


def position(a, lo, hi):
    return "above range" if a > hi else "below range" if a < lo else "in range"


def meaning(direction, pos):
    if pos == "in range":
        return "about the same"
    high = pos == "above range"
    if direction == "neutral":
        return "higher" if high else "lower"
    worse = high if direction == "worse_high" else not high
    return "worse" if worse else "better"


def capital_ward(das):
    """Ward-level: 10-year capital plan per resident vs census-similar wards (weak)."""
    x = pd.read_excel(RAW / "budget-capital-budget-plan-by-ward-10-yr-approved__2026-2035-capital-budget-and-plan-details.xlsx")
    x["ward"] = pd.to_numeric(x["Ward"], errors="coerce")
    total = x.dropna(subset=["ward"]).groupby("ward")["10-Year Total"].sum() * 1000  # published in $ thousands
    counts = ["pop", "age_total", "age_65plus", "ten_total", "ten_renter", "lim_total", "lim_low", "imm_total",
              "imm_recent", "lang_total", "lang_neither", "dw_total", "dw_highrise", "age_dw_total",
              "dw_pre1961", "dw_1961_1980"]
    wp = add_shares(das.dropna(subset=["ward_num"]).groupby("ward_num")[counts].sum())
    wp["capital_per_resident"] = total.reindex(wp.index).fillna(0) / wp["pop"]
    pool = wp.drop(index=WARD)
    mu, sd = pool[FEATURES].mean(), pool[FEATURES].std()
    d = np.sqrt((((pool[FEATURES] - mu) / sd - (wp.loc[WARD, FEATURES] - mu) / sd) ** 2).sum(axis=1)).sort_values()
    res = {"ward_specific_share_of_plan": round(float(total.sum() / (x["10-Year Total"].sum() * 1000)), 3),
           "ward24_capital_per_resident": round(float(wp.at[WARD, "capital_per_resident"]))}
    for k in (3, 5, 10):
        tw = pool.loc[d.index[:k], "capital_per_resident"]
        a = wp.at[WARD, "capital_per_resident"]
        res[f"k{k}"] = {"twin_wards": [int(i) for i in d.index[:k]], "twin_median": round(float(tw.median())),
                        "p25": round(float(tw.quantile(.25))), "p75": round(float(tw.quantile(.75))),
                        "position": position(a, tw.quantile(.25), tw.quantile(.75)),
                        "gap": round(float(a / tw.median() - 1), 3)}
    wp[["pop", "capital_per_resident"]].round(0).to_csv(OUT / "capital_ward.csv")
    return res


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    wards, nbhd = load_geographies()
    cells_poly = cell_polygons(wards)
    cells = pd.read_csv(P1 / "cell_profiles.csv").set_index("cell")
    das = gpd.read_file(PROC / "toronto_da.gpkg")
    das = das.dropna(subset=["ward_num", "fsa"])
    das["cell"] = das.ward_num.astype(int).astype(str).str.zfill(2) + "-" + das.fsa

    roads = gpd.read_file(RAW / "toronto-centreline-tcl__Centreline_-_Version_2_-_4326.gpkg",
                          columns=["FEATURE_CODE_DESC"]).to_crs(MTM)
    roads = roads[roads.FEATURE_CODE_DESC.isin(ROAD_CLASSES)]
    rl = gpd.overlay(roads, cells_poly, how="intersection", keep_geom_type=True)
    road_km = (rl.length / 1000).groupby(rl.cell).sum()

    val, cnt, fac, meta = build_measures(cells, cells_poly, das, road_km)
    parts = w24_parts(das, nbhd)
    w24 = sorted(parts.cell.unique())

    rows = []
    for mid, mt in MEASURES.items():
        res = {k: blended(val[mid], cells, parts, k) for k in KS}
        for c in w24:
            a = val.at[c, mid]
            exp, lo, hi = res[K_MAIN][c]
            pos = {k: position(a, res[k][c][1], res[k][c][2]) for k in KS}
            robust = pos[K_MAIN] != "in range" and len(set(pos.values())) == 1
            n = cnt.at[c, mid] if mid in cnt else np.nan
            n_exp = exp * fac.at[c, mid] if mid in fac else np.nan
            few = mid in cnt and n < MIN_EVENTS and n_exp < MIN_EVENTS
            size = max(a / exp, exp / a) - 1 if a > 0 and exp > 0 else np.nan
            rows.append({"domain": mt["domain"], "measure": mid, "label": mt["label"], "cell": c,
                         "area": c[-3:], "residents_2021": int(cells.at[c, "pop"]),
                         "small_area": cells.at[c, "pop"] < MIN_POP, "value": a, "expected": exp,
                         "range_low": lo, "range_high": hi, "gap": a / exp - 1 if exp else np.nan,
                         "position": pos[K_MAIN], "meaning": meaning(mt["direction"], pos[K_MAIN]),
                         "position_k5": pos[5], "position_k20": pos[20], "robust": robust,
                         "events": n, "expected_events": n_exp, "too_few_events": few,
                         "size": size, "quality": mt["quality"], "unit": mt["unit"], "estimate": True})
    sc = pd.DataFrame(rows)
    sc.to_csv(OUT / "scorecard.csv", index=False, float_format="%.4f")

    ranked = sc[sc.robust & ~sc.too_few_events].copy()
    # rows whose value is zero have no defined size; they are kept, unranked, at the bottom
    ranked["rank_size"] = ranked["size"].rank(ascending=False, method="min").astype("Int64")
    ranked["rank_residents"] = ranked.residents_2021.rank(ascending=False, method="dense").astype(int)
    ranked = ranked.sort_values(["rank_size", "rank_residents"], na_position="last")
    # JUDGMENT, written after ranking and never used to order rows
    ranked["JUDGMENT_can_councillor_influence"] = ranked.measure.map(lambda m: JUDGMENT[m.split("_")[0] if m.startswith("311") else m])
    ranked.to_csv(OUT / "ranked.csv", index=False, float_format="%.4f")

    met = {"note": "All values are ESTIMATES. Rules: reports/phase2/RULES.md.", **meta,
           "measures": MEASURES, "rows": int(len(sc)), "ranked_rows": int(len(ranked)),
           "capital": capital_ward(das)}
    (OUT / "metrics.json").write_text(json.dumps(met, indent=2, default=str))
    pd.set_option("display.width", 250)
    print(sc[["measure", "area", "value", "expected", "range_low", "range_high", "gap", "meaning", "robust",
              "too_few_events", "events"]].round(3).to_string())
    print(json.dumps(met["capital"], indent=1))


if __name__ == "__main__":
    main()
