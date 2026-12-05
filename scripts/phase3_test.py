"""Phase 3: test the top Phase 2 signals. Rules: reports/phase3/RULES.md (written before results).

Run phase1_census.py, phase1_twins.py and phase2_scan.py first. Writes reports/phase3/:
  metrics.json      every number quoted in the report, with verdicts
  crime_yearly.csv  yearly area rate vs twin expectation for the tested crime signals (ESTIMATE)
  library.csv       walking distance, hours and size of nearest branch, Ward 24 areas vs twins (ESTIMATE)
  library_parts.csv residents beyond 1.5 km walk by neighbourhood part (rounded hundreds, ESTIMATE)
  canopy.csv        2018 tree canopy share, Ward 24 areas vs twins (ESTIMATE)
No point, street, building or address is written to any committed file.
"""
import json
import pathlib
import re
import sys
import warnings

import geopandas as gpd
import networkx  # noqa: F401  (kept in requirements for future routing work)
import numpy as np
import pandas as pd
from scipy import sparse
from scipy.sparse.csgraph import connected_components, dijkstra
from scipy.spatial import cKDTree
from scipy.stats import poisson

warnings.filterwarnings("ignore")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from phase0_precision import load_geographies  # noqa: E402
from phase1b_explain import cell_polygons, tag  # noqa: E402
from phase2_scan import KS, K_MAIN, MIN_POP, WARD, FEATURES, blended, points_csv, position, w24_parts  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
PROC = ROOT / "data" / "processed"
P1 = ROOT / "reports" / "phase1"
OUT = ROOT / "reports" / "phase3"
MTM = 2952
WALK_CLASSES = ["Local", "Collector", "Minor Arterial", "Major Arterial", "Laneway", "Walkway", "Trail",
                "Access Road"]
FAR_KM = 1.5
CRIME_SIGNALS = [("24-M1J", "Robbery", "worse"), ("24-M1G", "Robbery", "worse"), ("24-M1J", "Auto Theft", "worse")]


def twin_cells(cells, parts, k):
    """Union of the pool cells used as twins by an area's parts."""
    pool = cells[(cells.ward_num != WARD) & (cells["pop"] >= MIN_POP)].dropna(subset=FEATURES)
    mu, sd = pool[FEATURES].mean(), pool[FEATURES].std()
    Zp = ((pool[FEATURES] - mu) / sd).to_numpy()
    out = {}
    for c, g in parts.groupby("cell"):
        s = set()
        for _, r in g.iterrows():
            z = ((r[FEATURES].astype(float) - mu) / sd).to_numpy()
            s |= set(pool.index[np.argsort(np.sqrt(((Zp - z) ** 2).sum(axis=1)))[:k]])
        out[c] = sorted(s)
    return out


def compare(values, cells, parts, label):
    res = {k: blended(values, cells, parts, k) for k in KS}
    rows = []
    for c in sorted(res[K_MAIN]):
        a = values.get(c, np.nan)
        e, lo, hi = res[K_MAIN][c]
        pos = {k: position(a, res[k][c][1], res[k][c][2]) for k in KS}
        rows.append({"cell": c, "measure": label, "value": a, "expected": e, "range_low": lo, "range_high": hi,
                     "gap": a / e - 1 if e else np.nan, "position": pos[K_MAIN],
                     "robust": pos[K_MAIN] != "in range" and len(set(pos.values())) == 1,
                     "position_k5": pos[5], "position_k20": pos[20], "estimate": True})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ crime
def crime_tests(cells, cells_poly, parts, met):
    c = pd.read_csv(RAW / "major-crime-indicators__Community_Safety_Indicators.csv",
                    usecols=["EVENT_UNIQUE_ID", "REPORT_DATE", "CSI_CATEGORY", "PREMISES_TYPE",
                             "LONG_WGS84", "LAT_WGS84"])
    c["date"] = pd.to_datetime(c.REPORT_DATE.str[:10])
    c = c.drop_duplicates(["EVENT_UNIQUE_ID", "CSI_CATEGORY"]).dropna(subset=["LONG_WGS84"])
    c = c[c.LONG_WGS84 != 0]
    c = gpd.GeoDataFrame(c, geometry=gpd.points_from_xy(c.LONG_WGS84, c.LAT_WGS84), crs=4326).to_crs(MTM)
    c["cell"] = tag(c, cells_poly, "cell").values
    c["year"] = c.date.dt.year
    c["pt"] = (c.geometry.x / 25).round().astype(int).astype(str) + "_" + (c.geometry.y / 25).round().astype(int).astype(str)
    win = c[c.date >= "2025-01-01"]
    end = win.date.max()
    months = (end.year - 2025) * 12 + end.month
    pop = cells["pop"]
    tw = twin_cells(cells, parts, K_MAIN)
    yearly_rows, out = [], {}
    for cell, cat, direction in CRIME_SIGNALS:
        key = f"{cell[-3:]} {cat.lower()}"
        sub = c[c.CSI_CATEGORY == cat]
        w = win[win.CSI_CATEGORY == cat]
        rate = w.groupby("cell").size().reindex(cells.index).fillna(0) / pop * 1000 * 12 / months
        cmp_ = compare(rate, cells, parts, cat).set_index("cell").loc[cell]
        O = int((w.cell == cell).sum())
        E = cmp_.expected * pop[cell] / 1000 * months / 12
        p = poisson.sf(O - 1, E) if direction == "worse" else poisson.cdf(O, E)
        # 10-year supporting test
        ten = sub[sub.year.between(2016, 2025)]
        r10 = ten.groupby("cell").size().reindex(cells.index).fillna(0) / pop * 1000 / 10
        c10 = compare(r10, cells, parts, cat).set_index("cell").loc[cell]
        O10 = int((ten.cell == cell).sum())
        E10 = c10.expected * pop[cell] / 1000 * 10
        p10 = poisson.sf(O10 - 1, E10)
        # yearly trend
        ratios = {}
        for y in range(2014, 2026):
            ry = sub[sub.year == y].groupby("cell").size().reindex(cells.index).fillna(0) / pop * 1000
            ey = blended(ry, cells, parts, K_MAIN)[cell][0]
            ratios[y] = ry[cell] / ey if ey > 0 else np.nan
            yearly_rows.append({"signal": key, "year": y, "area_rate_per_1000": round(ry[cell], 3),
                                "twin_expected_per_1000": round(ey, 3), "ratio": round(ratios[y], 3),
                                "estimate": True})
        rs = pd.Series(ratios).dropna()
        same_side = float(((rs > 1) if direction == "worse" else (rs < 1)).mean())
        early, late = rs.loc[2014:2019].mean(), rs.loc[2020:2025].mean()
        trend = "rising" if late > early * 1.25 else "falling" if late < early / 1.25 else "flat"
        # concentration
        pts = w[w.cell == cell].pt.value_counts()
        top1, top3 = (pts.iloc[0] / O if O else np.nan), (pts.head(3).sum() / O if O else np.nan)
        tw_top1 = [w[w.cell == t].pt.value_counts() for t in tw[cell]]
        tw_top1 = [(v.iloc[0] / v.sum(), v.head(3).sum() / v.sum()) for v in tw_top1 if v.sum() >= 5]
        r_wo = (O - (pts.iloc[0] if O else 0)) / pop[cell] * 1000 * 12 / months
        localised = r_wo <= cmp_.range_high if direction == "worse" else r_wo >= cmp_.range_low
        prem = w[w.cell == cell].PREMISES_TYPE.value_counts(normalize=True).round(3).to_dict()
        prem_tw = w[w.cell.isin(tw[cell])].PREMISES_TYPE.value_counts(normalize=True).round(3).to_dict()
        gap = cmp_.gap
        if p >= 0.05:
            verdict = "likely chance or data artefact"
        elif abs(gap) >= 0.25 and same_side >= 0.75 and not localised:
            verdict = "solid gap"
        else:
            verdict = "real but small"
        out[key] = {
            "window": ["2025-01-01", str(end.date())], "months": months,
            "observed": O, "expected": round(E, 1), "gap": round(gap, 3), "robust_phase2_method": bool(cmp_.robust),
            "poisson_p": round(float(p), 4), "ten_year_observed": O10, "ten_year_expected": round(E10, 1),
            "ten_year_gap": round(O10 / E10 - 1, 3), "ten_year_poisson_p": round(float(p10), 4),
            "years_same_side_share": round(same_side, 2), "ratio_2014_2019": round(early, 2),
            "ratio_2020_2025": round(late, 2), "trend": trend,
            "top1_share": round(top1, 3), "top3_share": round(top3, 3),
            "twin_median_top1_share": round(float(np.median([t[0] for t in tw_top1])), 3),
            "twin_median_top3_share": round(float(np.median([t[1] for t in tw_top1])), 3),
            "rate_without_busiest_point": round(r_wo, 3), "twin_range": [round(cmp_.range_low, 3), round(cmp_.range_high, 3)],
            "localised": bool(localised), "premises_mix": prem, "premises_mix_twins": prem_tw,
            "verdict": verdict}
    pd.DataFrame(yearly_rows).to_csv(OUT / "crime_yearly.csv", index=False)
    met["crime"] = out


# ------------------------------------------------------------------ library
def weekly_hours(text):
    total = 0.0
    for day in str(text).split(";"):
        m = re.findall(r"(\d{1,2})(?::(\d{2}))?\s*([ap])\.m\.", day)
        if len(m) >= 2:
            def h(t):
                hr = int(t[0]) % 12 + (12 if t[2] == "p" else 0)
                return hr + (int(t[1]) / 60 if t[1] else 0)
            total += max(0.0, h(m[1]) - h(m[0]))
    return total


def walk_graph():
    roads = gpd.read_file(RAW / "toronto-centreline-tcl__Centreline_-_Version_2_-_4326.gpkg",
                          columns=["FEATURE_CODE_DESC"]).to_crs(MTM)
    roads = roads[roads.FEATURE_CODE_DESC.isin(WALK_CLASSES)].explode(index_parts=False)
    starts = np.array([g.coords[0] for g in roads.geometry])
    ends = np.array([g.coords[-1] for g in roads.geometry])
    lengths = roads.length.to_numpy()
    allpts = np.round(np.vstack([starts, ends]), 0)
    uniq, inv = np.unique(allpts, axis=0, return_inverse=True)
    n = len(roads)
    a, b = inv[:n], inv[n:]
    g = sparse.coo_matrix((np.r_[lengths, lengths], (np.r_[a, b], np.r_[b, a])), shape=(len(uniq), len(uniq))).tocsr()
    ncomp, lab = connected_components(g, directed=False)
    main = np.bincount(lab).argmax()
    keep = np.where(lab == main)[0]
    return g, uniq, keep


def library_tests(cells, cells_poly, parts, das, nbhd, met):
    lib = points_csv(RAW / "library-branch-general-information__tpl-branch-general-information_-_2952.csv")
    lib = lib[lib.PhysicalBranch == 1].reset_index(drop=True)
    lib["hours_week"] = lib.Hours.map(weekly_hours)
    g, nodes, keep = walk_graph()
    tree = cKDTree(nodes[keep])
    d_lib, i_lib = tree.query(np.c_[lib.geometry.x, lib.geometry.y])
    lib_nodes = keep[i_lib]
    dist, _, src = dijkstra(g, directed=False, indices=lib_nodes, min_only=True, return_predecessors=True)
    pts = das.copy()
    pts["geometry"] = das.geometry.representative_point()
    d_da, i_da = tree.query(np.c_[pts.geometry.x, pts.geometry.y])
    node = keep[i_da]
    src_branch = pd.Series(range(len(lib)), index=lib_nodes).groupby(level=0).first()
    pts["walk_km"] = (dist[node] + d_da) / 1000
    pts["branch"] = src_branch.reindex(src[node]).to_numpy()
    pts["walk_km"] += d_lib[pts.branch.astype(int).to_numpy()] / 1000
    pts["hours"] = lib.hours_week.to_numpy()[pts.branch.astype(int)]
    pts["sqft"] = lib.SquareFootage.to_numpy()[pts.branch.astype(int)]
    w = pts["pop"].clip(lower=1)
    vals = {}
    for col in ["walk_km", "hours", "sqft"]:
        vals[col] = pts.assign(wv=pts[col] * w, w=w).groupby("cell").apply(lambda g_: g_.wv.sum() / g_.w.sum())
    # straight line for the same points, to compare with Phase 2
    tbl = pd.concat([compare(vals["walk_km"], cells, parts, "walking distance to nearest branch (km)"),
                     compare(vals["hours"], cells, parts, "weekly opening hours of nearest branch"),
                     compare(vals["sqft"], cells, parts, "size of nearest branch (sq ft)")])
    tbl.to_csv(OUT / "library.csv", index=False, float_format="%.3f")
    # who is far: by neighbourhood part
    pp = pts[pts.ward_num == WARD].copy()
    pp["nbhd_id"] = tag(pp, nbhd, "nbhd_id").values
    pp = pp.merge(nbhd[["nbhd_id", "nbhd"]], on="nbhd_id", how="left")
    far = pp[pp.walk_km > FAR_KM].groupby(["cell", "nbhd"])["pop"].sum()
    tot = pp.groupby(["cell", "nbhd"])["pop"].sum()
    parts_tbl = pd.DataFrame({"residents": (tot / 100).round() * 100, "beyond_1_5km_walk": (far.reindex(tot.index).fillna(0) / 100).round() * 100})
    parts_tbl["share_beyond"] = (far.reindex(tot.index).fillna(0) / tot).round(2)
    parts_tbl["estimate"] = True
    parts_tbl.reset_index().to_csv(OUT / "library_parts.csv", index=False)
    lib_out = {}
    t = tbl.set_index(["cell", "measure"])
    for cell in ["24-M1E", "24-M1G"]:
        wk = t.loc[(cell, "walking distance to nearest branch (km)")]
        hr = t.loc[(cell, "weekly opening hours of nearest branch")]
        sz = t.loc[(cell, "size of nearest branch (sq ft)")]
        hours_better = hr.position == "above range"
        size_better = sz.position == "above range"
        if wk.position == "in range":
            verdict = "likely chance or data artefact"
        elif wk.robust and wk.position == "above range" and wk.gap >= 0.25 and not (hours_better or size_better):
            verdict = "solid gap"
        else:
            verdict = "real but small"
        lib_out[cell[-3:]] = {
            "walk_km": round(wk.value, 2), "walk_expected": round(wk.expected, 2), "walk_gap": round(wk.gap, 3),
            "walk_position": wk.position, "walk_robust": bool(wk.robust),
            "hours": round(hr.value, 1), "hours_expected": round(hr.expected, 1), "hours_position": hr.position,
            "sqft": round(sz.value), "sqft_expected": round(sz.expected), "sqft_position": sz.position,
            "residents_beyond_1_5km": int(parts_tbl.loc[cell].beyond_1_5km_walk.sum()),
            "parts": parts_tbl.loc[cell].reset_index().to_dict(orient="records"), "verdict": verdict}
    met["library"] = lib_out
    met["library_network"] = {"walk_classes": WALK_CLASSES, "branches": int(len(lib))}
    w_ = pts["pop"].clip(lower=1)
    vals["_pop_weight"] = pts.groupby("cell")["pop"].sum()
    vals["_city"] = {c: float((pts[c] * w_).sum() / w_.sum()) for c in ["walk_km", "hours", "sqft"]}
    return vals


# ------------------------------------------------------------------ canopy
def canopy(cells, cells_poly, parts, met):
    path = f"/vsizip/{RAW / 'canopy2018' / 'canopy.zip'}/LandCover2018.gdb"
    tree = gpd.read_file(path, where="gridcode = 1", columns=["gridcode"])
    tree = tree.set_crs(MTM, allow_override=True) if tree.crs is None else tree.to_crs(MTM)
    tree = tree.explode(index_parts=False)
    tree = tree[tree.geometry.is_valid | True]
    tree["geometry"] = tree.geometry.make_valid()
    sidx = tree.sindex
    area = {}
    for _, r in cells_poly.iterrows():
        cand = tree.iloc[sidx.query(r.geometry, predicate="intersects")]
        area[r.cell] = cand.geometry.intersection(r.geometry).area.sum() if len(cand) else 0.0
    share = pd.Series(area) / cells_poly.set_index("cell").area
    share = share.groupby(level=0).sum()
    tbl = compare(share.reindex(cells.index), cells, parts, "tree canopy share of land (2018)")
    verdicts = {}
    for _, r in tbl.iterrows():
        v = ("solid gap" if r.robust and abs(r.gap) >= 0.25 else "real but small" if r.robust else "about the same")
        verdicts[r.cell[-3:]] = {"canopy_share": round(r.value, 3), "expected": round(r.expected, 3),
                                 "gap": round(r.gap, 3), "position": r.position, "robust": bool(r.robust),
                                 "verdict": v, "direction": ("better" if r.gap > 0 else "worse") if r.robust else "about the same"}
    tbl["data_year"] = 2018
    tbl.to_csv(OUT / "canopy.csv", index=False, float_format="%.4f")
    met["canopy"] = {"data_year": 2018, "city_canopy_share": round(float((share * cells_poly.set_index("cell").area.groupby(level=0).sum()).sum()
                                                                         / cells_poly.area.sum()), 3),
                     "areas": verdicts}
    return share, area


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    wards, nbhd = load_geographies()
    cells_poly = cell_polygons(wards)
    cells = pd.read_csv(P1 / "cell_profiles.csv").set_index("cell")
    das = gpd.read_file(PROC / "toronto_da.gpkg").dropna(subset=["ward_num", "fsa"])
    das["cell"] = das.ward_num.astype(int).astype(str).str.zfill(2) + "-" + das.fsa
    parts = w24_parts(das, nbhd)
    met = {"note": "All values are ESTIMATES. Rules: reports/phase3/RULES.md."}
    crime_tests(cells, cells_poly, parts, met)
    library_tests(cells, cells_poly, parts, das, nbhd, met)
    canopy(cells, cells_poly, parts, met)
    (OUT / "metrics.json").write_text(json.dumps(met, indent=2, default=str))
    print(json.dumps(met, indent=1, default=str))


if __name__ == "__main__":
    main()
