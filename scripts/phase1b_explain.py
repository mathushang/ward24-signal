"""Phase 1b: try to explain why M1E and M1J report less to 311 than their twins.

Run phase1_census.py and phase1_twins.py first, and fetch_data.py for the RentSafeTO
and police collision files. Writes to reports/phase1b/:
  metrics.json          every number quoted in the report, plus the verdicts
  w24_parts.csv         each Ward 24 cell split by City neighbourhood (ESTIMATE)
  cell_vs_twins.csv     need and reporting measures, Ward 24 cells vs their twins (ESTIMATE)
and, NOT committed (building-level, see ground rules), data/processed/w24_rentsafe_buildings.csv.

Why the split is limited: 87% of Ward 24 requests are known only by postal area (Phase 0),
so they cannot be divided inside a postal area. Only intersection-pinned requests, mostly
street types, can be placed in a part of a cell.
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
from phase1_census import SHARES, add_shares, load_fsas  # noqa: E402
from phase1_twins import STREET_TYPES, place_requests  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
PROC = ROOT / "data" / "processed"
P1 = ROOT / "reports" / "phase1"
OUT = ROOT / "reports" / "phase1b"
MTM = 2952
WARD = 24
FOCUS = ["24-M1E", "24-M1J"]
FEATURES = list(SHARES)
ROAD_CLASSES = ["Local", "Collector", "Minor Arterial", "Major Arterial"]
NEAR_M = 150  # "near a building": an intersection within this distance
ROADS_DIV = "Transportation Services"
BUILDING_DIV = "Municipal Licensing & Standards"


def load_collisions(start, end):
    c = pd.read_csv(RAW / "police-annual-statistical-report-traffic-collisions__Traffic_Collisions_-_2952.csv",
                    usecols=["OCC_DATE", "LONG_WGS84", "LAT_WGS84", "INJURY_COLLISIONS", "FATALITIES"])
    c["date"] = pd.to_datetime(c.OCC_DATE, unit="ms")
    c = c[(c.date >= start) & (c.date <= end)]
    n_all = len(c)
    c = c[(c.LONG_WGS84 != 0) & c.LONG_WGS84.notna()]  # no location (police "NSA") dropped
    g = gpd.GeoDataFrame(c, geometry=gpd.points_from_xy(c.LONG_WGS84, c.LAT_WGS84), crs=4326).to_crs(MTM)
    return g, n_all


def load_buildings():
    a = pd.read_csv(RAW / "apartment-building-evaluation__Apartment_Building_Evaluations_2023_-_current.csv")
    a = a.sort_values("EVALUATION COMPLETED ON").groupby("RSN").tail(1)  # latest evaluation per building
    a = a.rename(columns={"CURRENT BUILDING EVAL SCORE": "score", "CONFIRMED UNITS": "units"})
    return gpd.GeoDataFrame(a, geometry=gpd.points_from_xy(a.LONGITUDE, a.LATITUDE), crs=4326).to_crs(MTM)


def cell_polygons(wards):
    cells = gpd.overlay(load_fsas(), wards[["ward_num", "geometry"]], how="intersection")
    cells["cell"] = cells.ward_num.astype(int).astype(str).str.zfill(2) + "-" + cells.fsa
    return cells[["cell", "geometry"]]


def tag(points, polys, col):
    j = gpd.sjoin(points[["geometry"]], polys[[col, "geometry"]], how="left", predicate="within")
    return j[~j.index.duplicated()][col]


def twin_stats(series, twins_of, target):
    t = series.reindex(twins_of[target]).dropna()
    return {"value": series.get(target, np.nan), "twin_median": t.median(),
            "twin_p25": t.quantile(.25), "twin_p75": t.quantile(.75)}


def position(s):
    if pd.isna(s["value"]):
        return "no data"
    if s["value"] > s["twin_p75"]:
        return "above twins"
    if s["value"] < s["twin_p25"]:
        return "below twins"
    return "in line with twins"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    met = {"note": "All rates and comparisons are ESTIMATES (see reports/phase1/README.md)."}

    wards, nbhd = load_geographies()
    cells_poly = cell_polygons(wards)
    req = place_requests()
    end311 = req.created.max()

    # common window for collisions and 311
    col, n_col_all = load_collisions(pd.Timestamp("2025-01-01"), end311)
    cstart, cend = col.date.min().normalize(), col.date.max()
    months_c = (cend.year - cstart.year) * 12 + cend.month - cstart.month + 1
    met["collision_period"] = [str(cstart.date()), str(cend.date())]
    met["collision_months"] = months_c
    met["collisions_with_location_share"] = round(len(col) / n_col_all, 3)
    col["cell"] = tag(col, cells_poly, "cell")
    col["nbhd_id"] = tag(col, nbhd, "nbhd_id")
    req_c = req[(req.created >= cstart) & (req.created <= cend + pd.Timedelta(days=1))]

    cells = pd.read_csv(P1 / "cell_rates.csv").set_index("cell")
    twins = pd.read_csv(P1 / "w24_cell_twins.csv").set_index("cell")
    twins_of = {c: twins.at[c, "twins"].split("; ") for c in twins.index}
    per_c = 12 / months_c

    # ---------------- cell-level need and reporting measures (all Toronto cells)
    m = pd.DataFrame(index=cells.index)
    m["pop"] = cells["pop"]
    m["collisions"] = col.groupby("cell").size().reindex(m.index).fillna(0)
    m["collisions_per_1000_yr"] = m.collisions / m["pop"] * 1000 * per_c
    m["road_311"] = req_c[req_c.division == ROADS_DIV].groupby("cell").size().reindex(m.index).fillna(0)
    m["road_311_per_100_collisions"] = (m.road_311 / m.collisions * 100).where(m.collisions >= 30)
    b = load_buildings()
    b["cell"] = tag(b, cells_poly, "cell")
    q25 = b.score.quantile(.25)
    met["rentsafe_low_score_threshold"] = f"below {q25:.0f} (lowest quarter of Toronto buildings, latest evaluation)"
    low = b[b.score < q25]
    m["low_score_units"] = low.groupby("cell").units.sum().reindex(m.index).fillna(0)
    m["renter_households"] = cells["ten_renter"]
    m["low_score_units_per_1000_renter_hh"] = m.low_score_units / m.renter_households * 1000
    m["mls_311"] = req[req.division == BUILDING_DIV].groupby("cell").size().reindex(m.index).fillna(0)
    months_all = 22
    m["mls_311_per_1000_yr"] = m.mls_311 / m["pop"] * 1000 * 12 / months_all
    # sensitivity: does the building picture hold at other score cut-offs?
    sens = {}
    for cut in (80, 85, int(b.score.median())):
        u = b[b.score < cut].groupby("cell").units.sum().reindex(m.index).fillna(0) / m.renter_households * 1000
        sens[f"below {cut}"] = {c: position(twin_stats(u, twins_of, c)) for c in twins_of}
    met["low_score_units_position_by_cutoff"] = sens
    m["recent_immigrants"] = cells["recent_immigrants"]
    m["no_official_lang"] = cells["no_official_lang"]
    m["low_income"] = cells["low_income"]
    m["rate_per_1000_yr"] = cells["rate_per_1000_yr"]

    measures = ["rate_per_1000_yr", "collisions_per_1000_yr", "road_311_per_100_collisions",
                "low_score_units_per_1000_renter_hh", "mls_311_per_1000_yr",
                "recent_immigrants", "no_official_lang", "low_income"]
    rows = []
    for c in twins.index:
        for k in measures:
            s = twin_stats(m[k], twins_of, c)
            rows.append({"cell": c, "measure": k, **{x: round(float(v), 4) for x, v in s.items()},
                         "position": position(s)})
    cvt = pd.DataFrame(rows)
    cvt["estimate"] = True
    cvt.to_csv(OUT / "cell_vs_twins.csv", index=False)


    # ---------------- split Ward 24 cells by neighbourhood (parts)
    das = gpd.read_file(PROC / "toronto_da.gpkg")
    dpt = das.copy()
    dpt["geometry"] = das.geometry.representative_point()
    das["nbhd_id"] = tag(dpt, nbhd, "nbhd_id").astype("Int64").values
    das = das[das.ward_num == WARD]
    das["cell"] = "24-" + das.fsa
    counts = ["pop", "age_total", "age_65plus", "ten_total", "ten_renter", "lim_total", "lim_low",
              "imm_total", "imm_recent", "lang_total", "lang_neither", "dw_total", "dw_highrise",
              "age_dw_total", "dw_pre1961", "dw_1961_1980"]
    parts = das.groupby(["cell", "nbhd_id"])[counts].sum().reset_index()
    parts["n_das"] = das.groupby(["cell", "nbhd_id"]).size().values
    parts = parts.merge(nbhd[["nbhd_id", "nbhd"]], on="nbhd_id")
    parts = add_shares(parts)

    # Blend test: match each part to its own 10 twin cells, then weight the twins' rates by the
    # part's population. If the cell's real rate sits close to this blended expectation, the gap
    # came from comparing a mixed area with uniform twins, not from the area itself.
    pool_cells = cells[(cells.ward_num != WARD) & (cells["pop"] >= 5000)].dropna(subset=FEATURES)
    mu, sd = pool_cells[FEATURES].mean(), pool_cells[FEATURES].std()
    Zp = ((pool_cells[FEATURES] - mu) / sd).to_numpy()
    rate = pool_cells.rate_per_1000_yr.to_numpy()
    exp_med, exp_lo, exp_hi, part_twins = [], [], [], []
    for _, r in parts.iterrows():
        z = ((r[FEATURES].astype(float) - mu) / sd).to_numpy()
        idx = np.argsort(np.sqrt(((Zp - z) ** 2).sum(axis=1)))[:10]
        t = rate[idx]
        exp_med.append(np.median(t)); exp_lo.append(np.quantile(t, .25)); exp_hi.append(np.quantile(t, .75))
        part_twins.append("; ".join(pool_cells.index[idx]))
    parts["twin_rate_median"], parts["twin_rate_p25"], parts["twin_rate_p75"] = exp_med, exp_lo, exp_hi
    parts["part_twins"] = part_twins
    blend = {}
    for c, g in parts[parts["pop"] >= 500].groupby("cell"):
        wgt = g["pop"] / g["pop"].sum()
        actual = cells.at[c, "rate_per_1000_yr"]
        e = {k: float((g[k] * wgt).sum()) for k in ["twin_rate_median", "twin_rate_p25", "twin_rate_p75"]}
        blend[c] = {"actual_rate": round(actual, 1), "cell_twins_median": round(float(twins.at[c, "twin_median"]), 1),
                    "blended_part_twins_median": round(e["twin_rate_median"], 1),
                    "blended_p25": round(e["twin_rate_p25"], 1), "blended_p75": round(e["twin_rate_p75"], 1),
                    "ratio_to_blended": round(actual / e["twin_rate_median"], 3),
                    "position": "below" if actual < e["twin_rate_p25"] else
                                "above" if actual > e["twin_rate_p75"] else "in line"}
    met["blend_test"] = blend

    w24 = wards[wards.ward_num == WARD]
    part_poly = gpd.overlay(gpd.overlay(cells_poly[cells_poly.cell.str.startswith("24-")], w24[["geometry"]]),
                            nbhd, how="intersection")
    part_poly["km2"] = part_poly.area / 1e6
    roads = gpd.read_file(RAW / "toronto-centreline-tcl__Centreline_-_Version_2_-_4326.gpkg",
                          columns=["FEATURE_CODE_DESC"], bbox=tuple(w24.to_crs(4326).total_bounds)).to_crs(MTM)
    roads = roads[roads.FEATURE_CODE_DESC.isin(ROAD_CLASSES)]
    rl = gpd.overlay(roads, part_poly[["cell", "nbhd_id", "geometry"]], how="intersection", keep_geom_type=True)
    rl["km"] = rl.length / 1000
    road_km = rl.groupby(["cell", "nbhd_id"]).km.sum()

    pinned = req[(req.geo_status == "matched") & (req.ward_num == WARD)]
    pts = gpd.GeoDataFrame(pinned, geometry=gpd.points_from_xy(pinned.x, pinned.y), crs=MTM)
    pts["part"] = tag(pts, part_poly.assign(part=part_poly.cell + "|" + part_poly.nbhd_id.astype(str)), "part")
    pinned_street = pts[pts["type"].isin(STREET_TYPES)].groupby("part").size()
    pinned_all = pts.groupby("part").size()
    col_w = col[col.cell.astype(str).str.startswith("24-")].copy()
    col_w["part"] = col_w.cell + "|" + col_w.nbhd_id.astype("Int64").astype(str)
    col_part = col_w.groupby("part").size()
    pinned_street_c = pts[pts["type"].isin(STREET_TYPES) & (pts.created >= cstart)
                          & (pts.created <= cend + pd.Timedelta(days=1))].groupby("part").size()

    parts["part"] = parts.cell + "|" + parts.nbhd_id.astype(str)
    parts["road_km"] = [road_km.get((c, n), 0) for c, n in zip(parts.cell, parts.nbhd_id)]
    parts["pinned_street_311"] = parts.part.map(pinned_street).fillna(0)
    parts["pinned_all_311"] = parts.part.map(pinned_all).fillna(0)
    parts["street_311_per_1000_yr"] = parts.pinned_street_311 / parts["pop"] * 1000 * 12 / months_all
    parts["street_311_per_10km_road_yr"] = parts.pinned_street_311 / parts.road_km * 10 * 12 / months_all
    parts["collisions"] = parts.part.map(col_part).fillna(0)
    parts["collisions_per_1000_yr"] = parts.collisions / parts["pop"] * 1000 * per_c
    parts["street_311_per_100_collisions"] = (parts.part.map(pinned_street_c).fillna(0) / parts.collisions
                                              * 100).where(parts.collisions >= 30)
    parts["low_score_units"] = 0.0
    bw = b[b.WARD == WARD].copy()
    bw["nbhd_id"] = tag(bw, nbhd, "nbhd_id")
    bw["part"] = bw.cell + "|" + bw.nbhd_id.astype("Int64").astype(str)
    parts["rentsafe_buildings"] = parts.part.map(bw.groupby("part").size()).fillna(0)
    parts["low_score_units"] = parts.part.map(bw[bw.score < q25].groupby("part").units.sum()).fillna(0)
    parts = parts[parts["pop"] >= 500]
    parts["estimate"] = True
    keep = ["cell", "nbhd", "n_das", "pop", "seniors", "renters", "low_income", "recent_immigrants",
            "no_official_lang", "road_km", "pinned_street_311", "street_311_per_1000_yr",
            "street_311_per_10km_road_yr", "collisions", "collisions_per_1000_yr",
            "street_311_per_100_collisions", "rentsafe_buildings", "low_score_units",
            "twin_rate_median", "twin_rate_p25", "twin_rate_p75", "part_twins", "estimate"]
    parts[keep].sort_values(["cell", "pop"], ascending=[True, False]) \
        .to_csv(OUT / "w24_parts.csv", index=False, float_format="%.3f")
    met["w24_parts"] = parts[keep].round(3).to_dict(orient="records")

    # Ward 24 overall, for reading parts against each other (same ward, same recording habits)
    wp = parts.sum(numeric_only=True)
    met["w24_street_311_per_1000_yr"] = round(wp.pinned_street_311 / wp["pop"] * 1000 * 12 / months_all, 2)
    met["w24_street_311_per_10km_road_yr"] = round(wp.pinned_street_311 / wp.road_km * 10 * 12 / months_all, 2)
    met["w24_collisions_per_1000_yr"] = round(wp.collisions / wp["pop"] * 1000 * per_c, 2)

    # ---------------- building level (kept out of git)
    wreq = req[req.ward_num == WARD]
    met["w24_mls_requests"] = int((wreq.division == BUILDING_DIV).sum())
    met["w24_mls_requests_pinned_share"] = round(
        float((wreq[wreq.division == BUILDING_DIV].geo_status == "matched").mean()), 4)
    near = []
    for _, r in bw.iterrows():
        d = np.hypot(pts.geometry.x - r.geometry.x, pts.geometry.y - r.geometry.y)
        sel = pts[d <= NEAR_M]
        near.append((len(sel), int((sel.division == BUILDING_DIV).sum())))
    bw["pinned_311_within_150m"] = [n[0] for n in near]
    bw["pinned_mls_311_within_150m"] = [n[1] for n in near]
    bw["low_score"] = bw.score < q25
    met["w24_rentsafe_buildings"] = int(len(bw))
    met["w24_rentsafe_low_score_buildings"] = int(bw.low_score.sum())
    met["w24_rentsafe_low_score_by_cell"] = bw[bw.low_score].cell.value_counts().to_dict()
    met["w24_low_score_buildings_with_zero_nearby_mls_311"] = int(
        (bw.low_score & (bw.pinned_mls_311_within_150m == 0)).sum())
    bw[["RSN", "SITE ADDRESS", "PROPERTY TYPE", "YEAR BUILT", "units", "score", "YEAR EVALUATED", "cell",
        "nbhd_id", "low_score", "pinned_311_within_150m", "pinned_mls_311_within_150m"]] \
        .sort_values("score").to_csv(PROC / "w24_rentsafe_buildings.csv", index=False)

    # ---------------- verdicts (rules written out in the report; the blend step was added after
    # seeing that M1E mixes very different places, and is applied to every cell the same way)
    # Each problem type needs an independent sign of need that does not come from 311.
    #   roads:     need = police collisions per resident; reporting = road 311 requests per collision
    #   buildings: need = units in low-scoring RentSafeTO buildings per renter household;
    #              reporting = Municipal Licensing & Standards 311 requests per resident
    #   water:     no independent measure in open data, so always "can't tell yet"
    pos = cvt.set_index(["cell", "measure"]).position
    verdicts = {}
    for c in twins.index:
        road_need, road_rep = pos[(c, "collisions_per_1000_yr")], pos[(c, "road_311_per_100_collisions")]
        bld_need, bld_rep = pos[(c, "low_score_units_per_1000_renter_hh")], pos[(c, "mls_311_per_1000_yr")]
        if road_rep == "below twins" and road_need != "below twins":
            roads = "likely under-reporting"
        elif road_need == "below twins" and road_rep != "below twins":
            roads = "likely fewer problems"
        else:
            roads = "can't tell yet"
        if bld_need == "above twins" and bld_rep != "above twins":
            bld = "likely under-reporting"
        elif bld_need == "below twins":
            bld = "likely fewer problems"
        else:
            bld = "can't tell yet"
        domains = {"roads": roads, "rental buildings": bld, "water and sewers": "can't tell yet"}
        bl = blend.get(c, {}).get("position")
        if pos[(c, "rate_per_1000_yr")] != "below twins":
            overall = "not a low-reporting area"
        elif "likely under-reporting" in (roads, bld):
            overall = "likely under-reporting"
        elif bl in ("in line", "above"):
            overall = "likely fewer problems"  # gap explained by the mix of places inside the cell
        elif roads == bld == "likely fewer problems":
            overall = "likely fewer problems"
        else:
            overall = "can't tell yet"
        verdicts[c] = {
            "overall": overall, "by_problem_type": domains,
            "evidence": {
                "collisions_per_resident": road_need, "road_requests_per_collision": road_rep,
                "low_score_rental_units_per_renter_household": bld_need,
                "building_standards_requests_per_resident": bld_rep,
                "recent_immigrant_share": pos[(c, "recent_immigrants")],
                "no_english_or_french_share": pos[(c, "no_official_lang")],
                "low_income_share": pos[(c, "low_income")],
                "blend_test": bl}}
    met["verdicts"] = verdicts

    (OUT / "metrics.json").write_text(json.dumps(met, indent=2, default=str))
    print(json.dumps(met, indent=2, default=str))


if __name__ == "__main__":
    main()
