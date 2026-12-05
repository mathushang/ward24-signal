"""Pack Ward 24 311 data into one JSON file for the interactive map.

Run after phase0_precision.py. Writes reports/phase0/map/data.json.
"""
import json
import re
import pathlib

import geopandas as gpd
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
PROC = ROOT / "data" / "processed"
GEO = PROC / "geo"
OUT = ROOT / "reports" / "phase0" / "map"
YEARS = [2025, 2026]

# Plain-language groups. First match wins, so order matters.
CATS = [
    ("snow", "Snow and ice", r"snow|plow|plough|ice|icy|salt|sanding|windrow"),
    ("water", "Flooding, sewers, water", r"catch basin|flood\w*|sewer|water|drain\w*|hydrant|ditch|ponding"),
    ("waste", "Garbage, bins, dumping", r"bins?|garbage|dumping|litter|recycl\w*|solid waste|organic"),
    ("roads", "Roads and sidewalks", r"pothole|road|sidewalk|curb|boulevard|debris|pavement|walkway|sink hole"
                                     r"|maintenance holes?|driveway|restoration"),
    ("traffic", "Signals, signs, lights", r"signals?|signs?|lights?|traffic|parking|camera|crossover|sight line"),
    ("animals", "Animals and wildlife", r"wildlife|dogs?|cats?|stray|injured|bees|coyotes?|raccoons?|animals?"),
    ("trees", "Trees", r"trees?|pruning|leaves|forestry"),
    ("bylaw", "Property and bylaw", r"property|zoning|grass|noise|graffiti|licensing|bylaw"),
]
OTHER = ("other", "Parks and everything else")


RULES = [(k, re.compile(rf"\b(?:{pat})")) for k, _, pat in CATS]


def category(row):
    # the request type decides first; division and section only break ties
    for text in (row["type"], f'{row["section"]} {row["division"]}'):
        text = str(text).lower()
        for key, rx in RULES:
            if rx.search(text):
                return key
    return OTHER[0]


def coords(geom, nd=5):
    gj = json.loads(gpd.GeoSeries([geom]).to_json())["features"][0]["geometry"]

    def r(c):
        return [r(x) for x in c] if isinstance(c[0], list) else [round(c[0], nd), round(c[1], nd)]
    return {"type": gj["type"], "coordinates": r(gj["coordinates"])}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    w = pd.read_csv(PROC / "w24_311_located.csv", parse_dates=["created"], low_memory=False)
    w["cat"] = w.apply(category, axis=1)
    w["year"] = w.created.dt.year
    w["month"] = w.created.dt.strftime("%Y-%m")
    keys = [c[0] for c in CATS] + [OTHER[0]]
    placed = w[(w.geo_status == "matched") & (w.ward_consistent == True)].copy()  # noqa: E712

    # intersections: lon/lat, label, counts[cat][year]
    pts = gpd.GeoDataFrame(placed, geometry=gpd.points_from_xy(placed.x, placed.y), crs=2952).to_crs(4326)
    placed["lon"], placed["lat"] = pts.geometry.x.round(5), pts.geometry.y.round(5)
    inters = []
    for (lon, lat), g in placed.groupby(["lon", "lat"]):
        c = g.groupby(["cat", "year"]).size()
        inters.append({
            "lon": lon, "lat": lat,
            "name": f"{g.street1.iloc[0]} / {g.street2.iloc[0]}",
            "nb": g.nbhd.mode().iloc[0] if g.nbhd.notna().any() else "",
            "c": {k: [int(c.get((k, y), 0)) for y in YEARS] for k in keys if k in c.index.get_level_values(0)},
            "top": [[t, int(n)] for t, n in g.type.value_counts().head(3).items()],
        })

    # postal-area-only counts
    f = w[w.tier == "fsa_only"]
    fc = f.groupby(["fsa", "cat", "year"]).size()
    fsa = {a: {k: [int(fc.get((a, k, y), 0)) for y in YEARS] for k in keys} for a in sorted(f.fsa.unique())}

    # monthly totals and placeable share by category
    months = sorted(w.month.unique())
    mc = w.groupby(["cat", "month"]).size()
    monthly = {k: [int(mc.get((k, m), 0)) for m in months] for k in keys}
    tot = w.groupby(["cat", "year"]).size()
    plc = placed.groupby(["cat", "year"]).size()
    totals = {k: {"all": [int(tot.get((k, y), 0)) for y in YEARS], "placed": [int(plc.get((k, y), 0)) for y in YEARS]}
              for k in keys}
    top_types = {k: [[t, int(n)] for t, n in w[w.cat == k].type.value_counts().head(5).items()] for k in keys}

    # geography
    ward = gpd.read_file(GEO / "ward24.geojson").to_crs(2952)
    nb_all = gpd.read_file(RAW / "neighbourhoods__Neighbourhoods_-_4326.geojson").to_crs(2952)
    nbo = pd.read_csv(ROOT / "reports" / "phase0" / "w24_neighbourhoods.csv")
    nb = nb_all[nb_all.AREA_NAME.isin(nbo.nbhd)].merge(nbo, left_on="AREA_NAME", right_on="nbhd")
    # simplify in metres before reprojecting
    nbhds = []
    for r in nb.itertuples():
        g = gpd.GeoSeries([r.geometry.simplify(8)], crs=2952).to_crs(4326).iloc[0]
        nbhds.append({"name": r.nbhd, "share_in_ward": round(r.share_of_nbhd_in_ward, 2), "geom": coords(g)})
    wg = gpd.GeoSeries([ward.geometry.iloc[0].simplify(5)], crs=2952).to_crs(4326).iloc[0]

    # streets inside a 400 m buffer of the ward
    area = ward.geometry.iloc[0].buffer(400)
    cl = gpd.read_file(RAW / "toronto-centreline-tcl__Centreline_-_Version_2_-_4326.gpkg",
                       columns=["LINEAR_NAME_FULL", "FEATURE_CODE_DESC"],
                       bbox=tuple(gpd.GeoSeries([area], crs=2952).to_crs(4326).total_bounds)).to_crs(2952)
    keep = {"Expressway": "x", "Expressway Ramp": "x", "Major Arterial": "a", "Minor Arterial": "a",
            "Major Arterial Ramp": "a", "Collector": "c", "Local": "l", "Major Railway": "r",
            "Major Shoreline": "s", "River": "w", "Creek/Tributary": "w"}
    cl = cl[cl.FEATURE_CODE_DESC.isin(keep)]
    cl = cl[cl.intersects(area)]
    cl["k"] = cl.FEATURE_CODE_DESC.map(keep)
    cl["geometry"] = cl.geometry.simplify(4)
    cl = cl.to_crs(4326)
    streets = {}
    for k, g in cl.groupby("k"):
        lines = []
        for geom in g.geometry:
            parts = geom.geoms if geom.geom_type.startswith("Multi") else [geom]
            lines += [[[round(x, 5), round(y, 5)] for x, y in p.coords] for p in parts]
        streets[k] = lines
    arterial_names = []
    for name, g in cl[cl.k == "a"].groupby("LINEAR_NAME_FULL"):
        if g.to_crs(2952).length.sum() > 1500:
            mid = g.to_crs(2952).union_all().interpolate(0.5, normalized=True)
            p = gpd.GeoSeries([mid], crs=2952).to_crs(4326).iloc[0]
            arterial_names.append([name, round(p.x, 5), round(p.y, 5)])

    data = {
        "years": YEARS, "months": months,
        "cats": [{"key": k, "label": lab} for k, lab, _ in CATS] + [{"key": OTHER[0], "label": OTHER[1]}],
        "totals": totals, "topTypes": top_types, "monthly": monthly,
        "inters": inters, "fsa": fsa,
        "tiers": json.loads((ROOT / "reports" / "phase0" / "metrics.json").read_text()),
        "ward": coords(wg), "nbhds": nbhds, "streets": streets, "streetNames": arterial_names,
    }
    path = OUT / "data.json"
    path.write_text(json.dumps(data, separators=(",", ":")))
    print("wrote", path, f"{path.stat().st_size / 1e6:.2f} MB")
    print(w.cat.value_counts())
    print(w[w.cat == "other"].type.value_counts().head(15))


if __name__ == "__main__":
    main()
