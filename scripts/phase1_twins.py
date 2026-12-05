"""Phase 1, step 2: find each Ward 24 area's census twins and compare 311 rates.

Run phase1_census.py first. Writes to reports/phase1/:
  metrics.json             every number quoted in the report
  cell_rates.csv           311 requests per 1,000 residents per year, every ward-by-FSA cell (ESTIMATE)
  w24_cell_twins.csv       each Ward 24 cell, its 10 twins, and how its rate compares (ESTIMATE)
  w24_cell_by_division.csv the same comparison split by City division (ESTIMATE)
  nbhd_street_rates.csv    street-asset requests per 1,000 residents per year, every neighbourhood
  w24_nbhd_twins.csv       each Ward 24 neighbourhood vs its 10 twins (ESTIMATE)

Two units, as the Phase 0 report proposed:
  A. Ward-by-FSA cells, all request types. A request counts in a cell if 311 gives its
     postal area (FSA), or if its intersection geocodes to a point inside that FSA.
     Census numbers for cells come from DAs assigned by interior point, so every cell
     rate is an estimate.
  B. City neighbourhoods, street-asset requests that geocode to an intersection only.

Twins: the 10 areas elsewhere in Toronto (outside Ward 24) closest on seven census
shares (seniors, renters, homes built before 1981, high-rise homes, low income, recent
immigrants, no English or French), each standardised so they count equally.
"""
import json
import pathlib
import sys

import geopandas as gpd
import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from load_311 import load_311  # noqa: E402
from phase0_precision import geocode, intersection_index, load_geographies  # noqa: E402
from phase1_census import SHARES, load_fsas  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
PROC = ROOT / "data" / "processed"
OUT = ROOT / "reports" / "phase1"
MTM = 2952
WARD = 24
K = 10
MIN_POP = 5000           # smaller cells give unstable rates; not used as twins
MIN_POP_FLAG = 5000      # Ward 24 cells below this are reported but flagged
FEATURES = list(SHARES)
STREET_TYPES = [
    "Road Pothole / Road Damage",
    "Traffic Signal Repair",
    "Road Plowing Request",
    "Sidewalk Snow Clearing Required",
    "Catch Basin - Blocked / Flooding",
]


def place_requests(years=(2025, 2026)):
    """Every 311 request with a ward-by-FSA cell and, where possible, a neighbourhood."""
    df = load_311(years)
    df["tier"] = np.select(
        [df.street1.notna() & df.street2.notna(), df.fsa.str.match(r"^M\d[A-Z]$", na=False)],
        ["intersection", "fsa_only"], "none")
    wards, nbhd = load_geographies()
    index, _ = intersection_index()
    inter = df[df.tier == "intersection"]
    pairs = inter[["street1", "street2", "ward_num"]].drop_duplicates()
    geo = geocode(pairs.itertuples(index=False, name=None), index, wards)
    df = df.merge(geo, on=["street1", "street2", "ward_num"], how="left")
    df.loc[df.tier != "intersection", "geo_status"] = None

    m = df.geo_status == "matched"
    pts = gpd.GeoDataFrame(df.loc[m, []], geometry=gpd.points_from_xy(df.loc[m, "x"], df.loc[m, "y"]), crs=MTM)
    fsa_join = gpd.sjoin(pts, load_fsas(), how="left", predicate="within")
    fsa_join = fsa_join[~fsa_join.index.duplicated()]
    nb_join = gpd.sjoin(pts, nbhd, how="left", predicate="within")
    nb_join = nb_join[~nb_join.index.duplicated()]
    df["point_fsa"] = fsa_join["fsa"]
    df["nbhd_id"] = nb_join["nbhd_id"]

    df["cell_fsa"] = np.where(df.tier == "fsa_only", df.fsa, df.point_fsa)
    ok = df.ward_num.notna() & df.cell_fsa.notna()
    df["cell"] = None
    df.loc[ok, "cell"] = df.loc[ok, "ward_num"].astype(int).astype(str).str.zfill(2) + "-" + df.loc[ok, "cell_fsa"]
    return df


def standardise(profiles, pool_mask):
    X = profiles[FEATURES].astype(float)
    mu, sd = X[pool_mask].mean(), X[pool_mask].std()
    return (X - mu) / sd


def find_twins(profiles, target_mask, pool_mask, id_col):
    Z = standardise(profiles, pool_mask)
    pool = profiles[pool_mask]
    Zp = Z[pool_mask].to_numpy()
    out = []
    for i in profiles.index[target_mask]:
        d = np.sqrt(((Zp - Z.loc[i].to_numpy()) ** 2).sum(axis=1))
        order = np.argsort(d)[:K]
        for rank, j in enumerate(order, 1):
            out.append({"target": profiles.at[i, id_col], "rank": rank,
                        "twin": pool.iloc[j][id_col], "distance": round(float(d[j]), 3)})
    return pd.DataFrame(out)


def compare(targets, twins, rates, id_col, rate_col):
    """Ward 24 rate vs the median and middle half (25th to 75th percentile) of its twins."""
    r = rates.set_index(id_col)[rate_col]
    rows = []
    for t, g in twins.groupby("target", sort=False):
        tr = r.loc[g.twin]
        own = r.get(t, np.nan)
        med, lo, hi = tr.median(), tr.quantile(0.25), tr.quantile(0.75)
        verdict = "above twins" if own > hi else "below twins" if own < lo else "in line with twins"
        rows.append({id_col: t, "rate": own, "twin_median": med, "twin_p25": lo, "twin_p75": hi,
                     "ratio_to_twin_median": own / med if med else np.nan, "verdict": verdict,
                     "twins": "; ".join(g.twin.astype(str))})
    return pd.DataFrame(rows)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    met = {"note": "All rates are ESTIMATES: census populations are allocated to cells from "
                   "dissemination areas, and 311 locations are postal areas or nearest intersections."}

    df = place_requests()
    months = (df.created.max().year - df.created.min().year) * 12 + df.created.max().month - df.created.min().month + 1
    per_year = 12 / months
    met["period"] = [str(df.created.min().date()), str(df.created.max().date())]
    met["months"] = months
    met["city_requests"] = int(len(df))
    met["city_share_in_a_cell"] = round(float(df.cell.notna().mean()), 4)
    w = df[df.ward_num == WARD]
    met["w24_requests"] = int(len(w))
    met["w24_share_in_a_cell"] = round(float(w.cell.notna().mean()), 4)
    met["w24_requests_by_cell"] = w.cell.value_counts().astype(int).to_dict()

    # ---------- A. ward-by-FSA cells, all request types
    prof = pd.read_csv(OUT / "cell_profiles.csv")
    counts = df.groupby("cell").size().rename("requests")
    cells = prof.merge(counts, left_on="cell", right_index=True, how="left").fillna({"requests": 0})
    cells["rate_per_1000_yr"] = cells.requests / cells["pop"] * 1000 * per_year
    met["requests_in_cells_without_census_population"] = int(counts[~counts.index.isin(prof.cell)].sum())
    cells.to_csv(OUT / "cell_rates.csv", index=False, float_format="%.4f")

    is_w24 = cells.ward_num == WARD
    pool = (~is_w24) & (cells["pop"] >= MIN_POP) & cells[FEATURES].notna().all(axis=1)
    target = is_w24 & cells[FEATURES].notna().all(axis=1)
    met["cell_twin_pool_size"] = int(pool.sum())
    twins = find_twins(cells, target, pool, "cell")
    res = compare(cells[target], twins, cells, "cell", "rate_per_1000_yr")
    res = res.merge(cells[["cell", "pop", "requests"] + FEATURES], on="cell")
    res["small_population_flag"] = res["pop"] < MIN_POP_FLAG
    res["estimate"] = True
    res.to_csv(OUT / "w24_cell_twins.csv", index=False, float_format="%.4f")
    met["w24_cells"] = res[["cell", "pop", "requests", "rate", "twin_median", "twin_p25", "twin_p75",
                            "ratio_to_twin_median", "verdict", "small_population_flag"]] \
        .round(3).to_dict(orient="records")
    met["city_cell_rate_median"] = round(float(cells.loc[pool, "rate_per_1000_yr"].median()), 1)

    # sensitivity 1: does the verdict survive a different number of twins?
    global K
    sens = {}
    for k in (5, 10, 20):
        K, saved = k, K
        r = compare(cells[target], find_twins(cells, target, pool, "cell"), cells, "cell", "rate_per_1000_yr")
        sens[k] = dict(zip(r.cell, r.verdict))
        K = saved
    met["cell_verdict_by_number_of_twins"] = sens

    # sensitivity 2: split each DA's population by area instead of giving it whole to one cell
    das = gpd.read_file(PROC / "toronto_da.gpkg")[["DGUID", "pop", "geometry"]]
    wards, _ = load_geographies()
    w24 = wards[wards.ward_num == WARD]
    parts = gpd.overlay(gpd.overlay(das.assign(da_area=das.area), w24[["ward_num", "geometry"]]),
                        load_fsas(), how="intersection")
    parts["pop_part"] = parts["pop"] * parts.area / parts.da_area
    alt = parts.groupby("fsa").pop_part.sum()
    alt_rows = []
    for _, r in res.iterrows():
        fsa = r.cell.split("-")[1]
        p2 = alt.get(fsa, np.nan)
        rate2 = r.requests / p2 * 1000 * per_year
        alt_rows.append({"cell": r.cell, "pop_interior_point": r["pop"], "pop_area_weighted": round(p2),
                         "rate_area_weighted": round(rate2, 1),
                         "verdict_area_weighted": "above twins" if rate2 > r.twin_p75 else
                         "below twins" if rate2 < r.twin_p25 else "in line with twins"})
    met["w24_cell_population_sensitivity"] = alt_rows

    # split by division: where does each cell sit relative to its twins?
    div = df[df.cell.notna()].groupby(["cell", "division"]).size().rename("n").reset_index()
    div = div.merge(cells[["cell", "pop"]], on="cell")
    div["rate"] = div.n / div["pop"] * 1000 * per_year
    top_divs = df[df.ward_num == WARD].division.value_counts().head(6).index
    rows = []
    for d in top_divs:
        rd = cells[["cell"]].merge(div[div.division == d][["cell", "rate"]], on="cell", how="left").fillna({"rate": 0})
        c = compare(cells[target], twins, rd, "cell", "rate").assign(division=d)
        rows.append(c)
    bydiv = pd.concat(rows)[["cell", "division", "rate", "twin_median", "twin_p25", "twin_p75",
                             "ratio_to_twin_median", "verdict"]]
    bydiv["estimate"] = True
    bydiv.to_csv(OUT / "w24_cell_by_division.csv", index=False, float_format="%.3f")

    # ---------- B. neighbourhoods, street-asset requests pinned to an intersection
    nb = pd.read_csv(OUT / "nbhd_profiles.csv")
    st = df[df.type.isin(STREET_TYPES)]
    placed = st[st.nbhd_id.notna()]
    nb_counts = placed.groupby(placed.nbhd_id.astype(int)).size().rename("street_requests")
    nb = nb.merge(nb_counts, left_on="nbhd_id", right_index=True, how="left").fillna({"street_requests": 0})
    nb["street_rate_per_1000_yr"] = nb.street_requests / nb["pop"] * 1000 * per_year
    nb.to_csv(OUT / "nbhd_street_rates.csv", index=False, float_format="%.4f")

    w24_nb = pd.read_csv(ROOT / "reports" / "phase0" / "w24_neighbourhoods.csv")
    nb_target = nb.nbhd_id.isin(w24_nb.nbhd_id)
    nb_pool = ~nb_target
    nb_twins = find_twins(nb, nb_target, nb_pool, "nbhd")
    nres = compare(nb[nb_target], nb_twins, nb, "nbhd", "street_rate_per_1000_yr")
    nres = nres.merge(w24_nb[["nbhd", "share_of_nbhd_in_ward"]], on="nbhd")
    nres["estimate"] = True
    nres.to_csv(OUT / "w24_nbhd_twins.csv", index=False, float_format="%.4f")
    met["w24_nbhds"] = nres[["nbhd", "share_of_nbhd_in_ward", "rate", "twin_median", "ratio_to_twin_median",
                             "verdict"]].round(3).to_dict(orient="records")

    # bias check: how often do street requests get an intersection, by ward?
    share = st.groupby("ward_num").apply(lambda g: g.nbhd_id.notna().mean(), include_groups=False)
    met["street_types"] = STREET_TYPES
    met["street_pinned_share_w24"] = round(float(share.loc[WARD]), 3)
    met["street_pinned_share_ward_median"] = round(float(share.median()), 3)
    met["street_pinned_share_ward_range"] = [round(float(share.min()), 3), round(float(share.max()), 3)]

    (OUT / "metrics.json").write_text(json.dumps(met, indent=2, default=str))
    print(json.dumps(met, indent=2, default=str))


if __name__ == "__main__":
    main()
