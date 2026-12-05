"""Phase 1, step 1: census profiles for ward-by-FSA cells and City neighbourhoods.

Inputs (data/raw, downloaded by hand from statcan.gc.ca, plus fetch_data.py):
  98-401-X2021006_Ontario_eng_CSV.zip   2021 Census Profile, Ontario dissemination areas
  lda_000b21a_e.zip                     2021 DA boundaries (cartographic boundary file)
  lfsa000b21a_e.zip                     2021 FSA boundaries
  neighbourhood-profiles-2021-158-model.xlsx   City's own 2021 profile of its 158 neighbourhoods

Outputs:
  data/processed/toronto_da_census.csv    selected counts for every Toronto DA (cached extract)
  data/processed/toronto_da.gpkg          Toronto DA polygons with ward and FSA (estimate)
  reports/phase1/cell_profiles.csv        census profile of every ward-by-FSA cell (ESTIMATE)
  reports/phase1/nbhd_profiles.csv        census profile of every neighbourhood (City figures)

How cells get their census numbers (this is an estimate, and labelled so):
each DA is assigned whole to the ward and the FSA that contain its interior point,
then DA counts are summed per cell. DAs that straddle an FSA line put all their
people on one side. Shares are computed from summed counts, so no averaging of
percentages is involved.
"""
import csv
import io
import pathlib
import zipfile

import geopandas as gpd
import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
PROC = ROOT / "data" / "processed"
OUT = ROOT / "reports" / "phase1"
MTM = 2952
TORONTO_DGUID_PREFIX = "2021S05123520"  # DA level (S0512), Toronto census division 3520

# Census Profile characteristic ids (2021, DA product 98-401-X2021006).
CHARS = {
    1: "pop",
    8: "age_total", 10: "age_0_4", 24: "age_65plus",
    41: "dw_total", 47: "dw_highrise",            # apartment, 5+ storeys
    335: "lim_total", 340: "lim_low",              # LIM-AT low income, persons in private hh
    383: "lang_total", 387: "lang_neither",        # knows neither English nor French
    1414: "ten_total", 1416: "ten_renter",
    1440: "age_dw_total", 1441: "dw_pre1961", 1442: "dw_1961_1980",
    1527: "imm_total", 1536: "imm_recent",         # immigrated 2016 to 2021
}

# Shares used to describe and match areas. numerator / denominator, both counts.
SHARES = {
    "seniors": ("age_65plus", "age_total"),
    "renters": ("ten_renter", "ten_total"),
    "built_pre1981": (["dw_pre1961", "dw_1961_1980"], "age_dw_total"),
    "highrise": ("dw_highrise", "dw_total"),
    "low_income": ("lim_low", "lim_total"),
    "recent_immigrants": ("imm_recent", "imm_total"),
    "no_official_lang": ("lang_neither", "lang_total"),
}
SHARE_LABELS = {
    "seniors": "Aged 65+",
    "renters": "Renter households",
    "built_pre1981": "Homes built before 1981",
    "highrise": "Homes in 5+ storey apartments",
    "low_income": "Low income (LIM-AT)",
    "recent_immigrants": "Immigrated 2016 to 2021",
    "no_official_lang": "Speaks neither English nor French",
}


def extract_da_census():
    """Stream the 8.7 GB Ontario CSV once and keep Toronto DAs and the chosen rows."""
    cache = PROC / "toronto_da_census.csv"
    if cache.exists():
        return pd.read_csv(cache, dtype={"dguid": str})
    rows = []
    prefix = '2021,"' + TORONTO_DGUID_PREFIX
    with zipfile.ZipFile(RAW / "98-401-X2021006_Ontario_eng_CSV.zip") as zf:
        with zf.open("98-401-X2021006_English_CSV_data_Ontario.csv") as fh:
            text = io.TextIOWrapper(fh, encoding="latin-1")
            next(text)
            seen = False
            for line in text:
                if not line.startswith(prefix):
                    if seen:
                        break  # Toronto DAs are one contiguous block
                    continue
                seen = True
                r = next(csv.reader([line]))
                cid = int(r[8])
                if cid in CHARS:
                    val = r[11]
                    rows.append((r[1], cid, float(val) if val not in ("", None) else np.nan))
    df = pd.DataFrame(rows, columns=["dguid", "cid", "value"])
    wide = df.pivot_table(index="dguid", columns="cid", values="value", aggfunc="first")
    wide = wide.rename(columns=CHARS).reset_index()
    wide.to_csv(cache, index=False)
    return wide


def load_das():
    das = gpd.read_file(f"zip://{RAW / 'lda_000b21a_e.zip'}!lda_000b21a_e.shp",
                        where="DGUID LIKE '2021S05123520%'")
    return das[["DAUID", "DGUID", "LANDAREA", "geometry"]].to_crs(MTM)


def load_fsas():
    fsa = gpd.read_file(f"zip://{RAW / 'lfsa000b21a_e.zip'}!lfsa000b21a_e/lfsa000b21a_e.shp",
                        where="CFSAUID LIKE 'M%'")
    return fsa[["CFSAUID", "geometry"]].rename(columns={"CFSAUID": "fsa"}).to_crs(MTM)


def add_shares(df):
    for name, (num, den) in SHARES.items():
        n = df[num].sum(axis=1) if isinstance(num, list) else df[num]
        df[name] = (n / df[den]).where(df[den] > 0)
    return df


def neighbourhood_profiles():
    """Read the City's 158-neighbourhood 2021 profile, same measures as the DA profile."""
    x = pd.read_excel(RAW / "neighbourhood-profiles__neighbourhood-profiles-2021-158-model.xlsx",
                      header=None)
    names = x.iloc[0, 1:].tolist()
    ids = x.iloc[1, 1:].astype(int).tolist()
    label = x.iloc[:, 0].astype(str).str.strip()

    def row_after(section, item, nth=0):
        start = label[label.str.startswith(section)].index[nth]
        if item is None:
            return start
        sub = label.loc[start + 1:]
        return sub[sub == item].index[0]

    pick = {
        "pop": row_after("Total - Age groups of the population", None),
        "age_total": row_after("Total - Age groups of the population", None),
        "age_65plus": row_after("Total - Age groups of the population", "65 years and over"),
        "dw_total": row_after("Total - Occupied private dwellings by structural type", None),
        "dw_highrise": row_after("Total - Occupied private dwellings by structural type",
                                 "Apartment in a building that has five or more storeys"),
        "lim_total": row_after("Total - LIM low-income status", None),
        "lim_low": row_after("Total - LIM low-income status",
                             "In low income based on the Low-income measure, after tax (LIM-AT)"),
        "lang_total": row_after("Total - Knowledge of official languages", None),
        "lang_neither": row_after("Total - Knowledge of official languages", "Neither English nor French"),
        "ten_total": row_after("Total - Private households by tenure", None),
        "ten_renter": row_after("Total - Private households by tenure", "Renter"),
        "age_dw_total": row_after("Total - Occupied private dwellings by period of construction", None),
        "dw_pre1961": row_after("Total - Occupied private dwellings by period of construction", "1960 or before"),
        "dw_1961_1980": row_after("Total - Occupied private dwellings by period of construction", "1961 to 1980"),
        "imm_total": row_after("Total - Immigrant status and period of immigration", None),
        "imm_recent": row_after("Total - Immigrant status and period of immigration", "2016 to 2021"),
    }
    out = pd.DataFrame({"nbhd_id": ids, "nbhd": names})
    for k, r in pick.items():
        out[k] = pd.to_numeric(x.iloc[r, 1:], errors="coerce").values
    return add_shares(out)


def main():
    PROC.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)

    census = extract_da_census()
    das = load_das().merge(census, left_on="DGUID", right_on="dguid", how="left").drop(columns="dguid")
    print(f"Toronto DAs: {len(das)}, with census rows: {das["pop"].notna().sum()}, "
          f"population {das['pop'].sum():,.0f}")

    wards = gpd.read_file(RAW / "city-wards__City_Wards_Data_-_4326.geojson").to_crs(MTM)
    wards["ward_num"] = wards["AREA_SHORT_CODE"].astype(int)
    fsas = load_fsas()

    # ESTIMATE: each DA goes whole to the ward and FSA containing its interior point.
    pts = das[["DGUID"]].copy()
    pts = gpd.GeoDataFrame(pts, geometry=das.geometry.representative_point(), crs=MTM)
    pts = gpd.sjoin(pts, wards[["ward_num", "geometry"]], how="left", predicate="within").drop(columns="index_right")
    pts = gpd.sjoin(pts, fsas, how="left", predicate="within").drop(columns="index_right")
    pts = pts[~pts.DGUID.duplicated()]
    das = das.merge(pd.DataFrame(pts[["DGUID", "ward_num", "fsa"]]), on="DGUID", how="left")
    das.to_file(PROC / "toronto_da.gpkg", driver="GPKG")

    counts = list(CHARS.values())
    cells = das.dropna(subset=["ward_num", "fsa"]).groupby(["ward_num", "fsa"])[counts].sum(min_count=1)
    cells["n_das"] = das.dropna(subset=["ward_num", "fsa"]).groupby(["ward_num", "fsa"]).size()
    cells = add_shares(cells.reset_index())
    cells["ward_num"] = cells["ward_num"].astype(int)
    cells["cell"] = cells["ward_num"].astype(str).str.zfill(2) + "-" + cells["fsa"]
    cells["estimate"] = True  # DA-to-cell allocation by interior point
    cells.to_csv(OUT / "cell_profiles.csv", index=False, float_format="%.4f")
    print(f"cells: {len(cells)}, population assigned {cells['pop'].sum():,.0f}")

    nb = neighbourhood_profiles()
    nb.to_csv(OUT / "nbhd_profiles.csv", index=False, float_format="%.4f")
    print(f"neighbourhoods: {len(nb)}, population {nb['pop'].sum():,.0f}")


if __name__ == "__main__":
    main()
