"""Phase 0 go/no-go: how precisely can Ward 24's 311 requests be placed?

Reads data/raw (run fetch_data.py first) and writes:
  data/processed/w24_311_located.csv     Ward 24 requests with location tier
  reports/phase0/metrics.json            every number quoted in the report
  reports/phase0/*.csv                   supporting tables
  reports/phase0/ward24_density.png      first density map
  data/processed/geo/*.geojson           map layers (not committed)
"""
import json
import pathlib
import sys
from itertools import combinations

import geopandas as gpd
import numpy as np
import pandas as pd
from shapely.geometry import Point

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from load_311 import load_311  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
PROC = ROOT / "data" / "processed"
REPORT = ROOT / "reports" / "phase0"
SITE_DATA = ROOT / "data" / "processed" / "geo"
MTM = 2952  # NAD83(CSRS) / MTM zone 10, metres, the City's own projection
WARD = 24
AMBIG_M = 250  # same street pair at several spots further apart than this = ambiguous


def norm(s):
    return " ".join(str(s).upper().replace(".", "").split())


def load_geographies():
    wards = gpd.read_file(RAW / "city-wards__City_Wards_Data_-_4326.geojson").to_crs(MTM)
    wards["ward_num"] = wards["AREA_SHORT_CODE"].astype(int)
    nbhd = gpd.read_file(RAW / "neighbourhoods__Neighbourhoods_-_4326.geojson").to_crs(MTM)
    nbhd = nbhd[["AREA_SHORT_CODE", "AREA_NAME", "geometry"]].rename(
        columns={"AREA_SHORT_CODE": "nbhd_id", "AREA_NAME": "nbhd"})
    nbhd["nbhd_id"] = nbhd["nbhd_id"].astype(int)
    return wards[["ward_num", "AREA_NAME", "geometry"]], nbhd


def intersection_index():
    """Map each unordered pair of street names to the intersections where they meet."""
    ix = pd.read_csv(RAW / "intersection-file-city-of-toronto__Centreline_Intersection_-_4326.csv",
                     usecols=["INTERSECTION_ID", "INTERSECTION_DESC", "DATE_EXPIRY", "geometry"])
    ix = ix[ix["DATE_EXPIRY"].str.startswith("2999")]
    coords = ix["geometry"].map(lambda g: json.loads(g)["coordinates"][0])
    pts = gpd.GeoSeries([Point(c[0], c[1]) for c in coords], crs=4326).to_crs(MTM)
    ix = ix.assign(x=pts.x.values, y=pts.y.values)
    index = {}
    for desc, x, y in zip(ix["INTERSECTION_DESC"], ix["x"], ix["y"]):
        names = sorted({norm(n) for n in str(desc).split(" / ") if n.strip()})
        for a, b in combinations(names, 2):
            index.setdefault((a, b), []).append((x, y))
    # Collapse duplicates (multi-level intersections share a spot)
    return {k: np.unique(np.round(np.array(v), 1), axis=0) for k, v in index.items()}, len(ix)


def geocode(pairs, index, wards):
    """Return one point per (street1, street2, ward_num), or a reason it failed."""
    wgeom = wards.set_index("ward_num").geometry
    out = []
    for s1, s2, wn in pairs:
        key = tuple(sorted((norm(s1), norm(s2))))
        cands = index.get(key)
        if cands is None:
            out.append((s1, s2, wn, None, None, "no_match"))
            continue
        if len(cands) > 1 and wn in wgeom.index:
            # prefer candidates inside (or within 50 m of) the ward the request was filed under
            g = wgeom[wn]
            near = [c for c in cands if g.distance(Point(c)) <= 50]
            if near:
                cands = np.array(near)
        spread = 0.0
        if len(cands) > 1:
            d = np.sqrt(((cands[:, None, :] - cands[None, :, :]) ** 2).sum(-1))
            spread = d.max()
        if spread > AMBIG_M:
            out.append((s1, s2, wn, None, None, "ambiguous"))
            continue
        cx, cy = cands.mean(axis=0)
        out.append((s1, s2, wn, cx, cy, "matched"))
    return pd.DataFrame(out, columns=["street1", "street2", "ward_num", "x", "y", "geo_status"])


def main():
    for d in (PROC, REPORT, SITE_DATA):
        d.mkdir(parents=True, exist_ok=True)
    m = {}

    df = load_311()
    m["period"] = [str(df.created.min().date()), str(df.created.max().date())]
    m["city_requests"] = int(len(df))
    df["tier"] = np.select(
        [df.street1.notna() & df.street2.notna(), df.fsa.str.match(r"^M\d[A-Z]$", na=False)],
        ["intersection", "fsa_only"], "none")

    wards, nbhd = load_geographies()
    index, n_ix = intersection_index()
    m["centreline_intersections_current"] = n_ix

    # ---- geocode every distinct intersection pair city-wide (needed for the twin benchmark too)
    inter = df[df.tier == "intersection"]
    pairs = inter[["street1", "street2", "ward_num"]].drop_duplicates()
    geo = geocode(pairs.itertuples(index=False, name=None), index, wards)
    df = df.merge(geo, on=["street1", "street2", "ward_num"], how="left")
    df.loc[df.tier != "intersection", "geo_status"] = None

    # ---- consistency: does the geocoded point fall in the ward 311 says it is in?
    pts = df[df.geo_status == "matched"]
    gpts = gpd.GeoDataFrame(pts[["x", "y"]], geometry=gpd.points_from_xy(pts.x, pts.y), crs=MTM)
    gpts = gpd.sjoin(gpts, wards[["ward_num", "geometry"]].rename(columns={"ward_num": "geo_ward"}),
                     how="left", predicate="within").drop(columns="index_right")
    gpts = gpts[~gpts.index.duplicated()]
    df.loc[gpts.index, "geo_ward"] = gpts["geo_ward"]
    gn = gpd.sjoin(gpts[["geometry"]], nbhd, how="left", predicate="within").drop(columns="index_right")
    gn = gn[~gn.index.duplicated()]
    df.loc[gn.index, "nbhd_id"] = gn["nbhd_id"]
    df.loc[gn.index, "nbhd"] = gn["nbhd"]
    gw = pd.to_numeric(df["geo_ward"], errors="coerce").fillna(-1).to_numpy(int)
    rw = pd.to_numeric(df["ward_num"], errors="coerce").fillna(-2).to_numpy(int)
    same = pd.Series(gw == rw, index=df.index)
    # boundary roads: an intersection on the ward line may sit just outside the polygon
    wgeom = wards.set_index("ward_num").geometry
    mism = df.index[(df.geo_status == "matched") & ~same & df.ward_num.notna()]
    on_line = [i for i in mism if df.at[i, "ward_num"] in wgeom.index and
               wgeom[df.at[i, "ward_num"]].distance(Point(df.at[i, "x"], df.at[i, "y"])) <= 50]
    df["ward_consistent"] = same
    df.loc[on_line, "ward_consistent"] = True

    # ---- city-wide tiers and geocoding
    city_inter = df[df.tier == "intersection"]
    m["city_tier_share"] = df.tier.value_counts(normalize=True).round(4).to_dict()
    m["city_geocode_status"] = city_inter.geo_status.value_counts(normalize=True).round(4).to_dict()
    cm = city_inter[city_inter.geo_status == "matched"]
    m["city_ward_consistent_share"] = round(float(cm.ward_consistent.mean()), 4)

    # ---- Ward 24
    w = df[df.ward_num == WARD].copy()
    m["w24_requests"] = int(len(w))
    m["w24_by_year"] = w.created.dt.year.value_counts().sort_index().astype(int).to_dict()
    m["w24_tier_count"] = w.tier.value_counts().astype(int).to_dict()
    m["w24_tier_share"] = w.tier.value_counts(normalize=True).round(4).to_dict()
    m["w24_fsa_counts"] = w[w.tier == "fsa_only"].fsa.value_counts().astype(int).to_dict()
    wi = w[w.tier == "intersection"]
    m["w24_geocode_status"] = wi.geo_status.value_counts().astype(int).to_dict()
    wm = wi[wi.geo_status == "matched"]
    m["w24_ward_consistent_share"] = round(float(wm.ward_consistent.mean()), 4)
    placed = wm[wm.ward_consistent]
    m["w24_point_placed"] = int(len(placed))
    m["w24_point_placed_share"] = round(len(placed) / len(w), 4)
    m["w24_distinct_intersections"] = int(placed[["x", "y"]].drop_duplicates().shape[0])
    unmatched = wi[wi.geo_status != "matched"][["street1", "street2", "geo_status"]].value_counts().head(15)
    unmatched.rename("n").reset_index().to_csv(REPORT / "w24_unmatched_intersections.csv", index=False)

    # precision proxy: spacing between neighbouring intersections in the ward
    ward_poly = wgeom[WARD]
    m["w24_area_km2"] = round(ward_poly.area / 1e6, 2)
    allpts = np.array([[x, y] for pts_ in index.values() for x, y in pts_])
    inside = np.array([ward_poly.contains(Point(p)) for p in allpts])
    wp = np.unique(allpts[inside], axis=0)
    d = np.sqrt(((wp[:, None, :] - wp[None, :, :]) ** 2).sum(-1))
    np.fill_diagonal(d, np.inf)
    nn = d.min(axis=1)
    m["w24_intersections_in_ward"] = int(len(wp))
    m["w24_intersection_nn_spacing_m"] = {"median": round(float(np.median(nn))),
                                         "p90": round(float(np.percentile(nn, 90)))}

    # which request types can be placed at all?
    by_type = (w.assign(placed=w.index.isin(placed.index))
                 .groupby("type").placed.agg(n="size", placed_share="mean")
                 .sort_values("n", ascending=False))
    by_type["placed_share"] = by_type["placed_share"].round(3)
    by_type.head(40).to_csv(REPORT / "w24_placeable_by_type.csv")
    top = by_type.head(20)
    m["w24_top20_types_with_<5pct_placed"] = int((top.placed_share < 0.05).sum())

    # ---- neighbourhoods overlapping Ward 24 (fallback small areas)
    ov = gpd.overlay(nbhd, wards[wards.ward_num == WARD][["geometry"]], how="intersection")
    ov["area_in_ward_km2"] = ov.area / 1e6
    ov = ov.merge(nbhd.assign(nbhd_km2=nbhd.area / 1e6)[["nbhd_id", "nbhd_km2"]], on="nbhd_id")
    ov["share_of_nbhd_in_ward"] = ov.area_in_ward_km2 / ov.nbhd_km2
    ov = ov[ov.area_in_ward_km2 > 0.05].sort_values("area_in_ward_km2", ascending=False)
    cnt = placed.groupby("nbhd_id").size().rename("point_placed_requests")
    ov = ov.merge(cnt, left_on="nbhd_id", right_index=True, how="left").fillna({"point_placed_requests": 0})
    ov[["nbhd_id", "nbhd", "nbhd_km2", "area_in_ward_km2", "share_of_nbhd_in_ward", "point_placed_requests"]] \
        .round(3).to_csv(REPORT / "w24_neighbourhoods.csv", index=False)
    m["w24_neighbourhoods_overlapping"] = int(len(ov))
    m["w24_neighbourhoods_mostly_inside"] = int((ov.share_of_nbhd_in_ward >= 0.9).sum())

    # ---- benchmark universe: ward x FSA cells city-wide (every FSA-located request has both)
    cells = df[df.tier == "fsa_only"].groupby(["ward_num", "fsa"]).size()
    m["city_ward_fsa_cells"] = int(len(cells))
    m["city_ward_fsa_cells_ge_500"] = int((cells >= 500).sum())
    m["w24_ward_fsa_cells_ge_500"] = int((cells.loc[WARD] >= 500).sum())

    # ---- bias check: does the intersection share differ by ward?
    share_by_ward = df.groupby("ward_num").apply(lambda g: (g.tier == "intersection").mean(),
                                                include_groups=False)
    m["intersection_share_by_ward_range"] = [round(float(share_by_ward.min()), 3),
                                             round(float(share_by_ward.max()), 3)]
    m["intersection_share_w24"] = round(float(share_by_ward.loc[WARD]), 3)
    share_by_ward.round(4).rename("intersection_share").to_csv(REPORT / "intersection_share_by_ward.csv")

    # ---- outputs
    w.drop(columns=["geo_ward"]).to_csv(PROC / "w24_311_located.csv", index=False)
    (REPORT / "metrics.json").write_text(json.dumps(m, indent=2, default=str))

    agg = (placed.groupby(["x", "y"])
                 .agg(n=("type", "size"), top_type=("type", lambda s: s.value_counts().index[0]),
                      street1=("street1", "first"), street2=("street2", "first"))
                 .reset_index())
    pts_gdf = gpd.GeoDataFrame(agg, geometry=gpd.points_from_xy(agg.x, agg.y), crs=MTM)
    pts_gdf.drop(columns=["x", "y"]).to_crs(4326).to_file(SITE_DATA / "w24_intersections.geojson", driver="GeoJSON")
    wards[wards.ward_num == WARD].to_crs(4326).to_file(SITE_DATA / "ward24.geojson", driver="GeoJSON")
    ov[["nbhd_id", "nbhd", "point_placed_requests", "geometry"]].to_crs(4326) \
        .to_file(SITE_DATA / "w24_neighbourhoods.geojson", driver="GeoJSON")
    pd.Series(m["w24_fsa_counts"]).rename("requests").to_csv(REPORT / "w24_fsa_counts.csv", header=True)
    print(json.dumps(m, indent=2, default=str))
    return w, placed, ov, wards, nbhd


if __name__ == "__main__":
    main()
