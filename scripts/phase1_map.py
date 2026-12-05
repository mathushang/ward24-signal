"""Draw the Phase 1 map: each Ward 24 postal-area cell vs its census twins.

Run phase1_census.py and phase1_twins.py first. Writes reports/phase1/ward24_twins_map.png.
"""
import json
import pathlib

import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import Patch

from phase1_census import load_fsas

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "reports" / "phase1"
MTM = 2952
WARD = 24

BG, CARD = "#f4f5f7", "#ffffff"
INK, INK2, RULE = "#191919", "#666666", "#d9dce1"
COLOURS = {"below twins": "#e8913a", "in line with twins": "#dfe3e8", "above twins": "#257de0"}
WORDS = {"below twins": "Fewer requests than similar places",
         "in line with twins": "About the same as similar places",
         "above twins": "More requests than similar places"}

m = json.loads((OUT / "metrics.json").read_text())
res = pd.read_csv(OUT / "w24_cell_twins.csv")
res["fsa"] = res.cell.str[-3:]

wards = gpd.read_file(RAW / "city-wards__City_Wards_Data_-_4326.geojson").to_crs(MTM)
ward = wards[wards["AREA_SHORT_CODE"].astype(int) == WARD]
cells = gpd.overlay(load_fsas(), ward[["geometry"]], how="intersection")
cells = cells[cells.area > 0.2e6].merge(res, on="fsa", how="left")

roads = gpd.read_file(RAW / "toronto-centreline-tcl__Centreline_-_Version_2_-_4326.gpkg",
                      columns=["FEATURE_CODE_DESC", "LINEAR_NAME_FULL"],
                      where="FEATURE_CODE_DESC IN ('Major Arterial','Expressway')",
                      bbox=tuple(ward.to_crs(4326).total_bounds)).to_crs(MTM)
roads = gpd.clip(roads, ward.buffer(300))

plt.rcParams.update({"font.family": "DejaVu Sans", "text.color": INK})
fig = plt.figure(figsize=(11, 11.6), facecolor=BG)
fig.text(0.05, 0.955, "Ward 24: 311 requests compared with similar parts of Toronto",
         fontsize=17, weight="bold")
fig.text(0.05, 0.928,
         "Each area is a postal area (first 3 characters) within Ward 24. Its 'twins' are the 10 areas elsewhere "
         "in the city\nmost like it on age, renting, building age, high-rises, income, recent immigration "
         "and language.  All rates are estimates.",
         fontsize=10, color=INK2, va="top")

ax = fig.add_axes([0.04, 0.17, 0.92, 0.72], facecolor=CARD)
for s in ax.spines.values():
    s.set_visible(False)
cells.plot(ax=ax, color=cells.verdict.map(COLOURS), edgecolor=CARD, linewidth=2.5, zorder=1)
roads[roads.FEATURE_CODE_DESC == "Major Arterial"].plot(ax=ax, color="#9aa1ab", linewidth=0.7, zorder=2)
roads[roads.FEATURE_CODE_DESC == "Expressway"].plot(ax=ax, color="#7d848e", linewidth=1.6, zorder=2)
ward.boundary.plot(ax=ax, color=INK2, linewidth=1.4, zorder=3)

# label each area on its largest piece (M1E and M1M come in two pieces)
NUDGE = {"M1H": (-15, 40), "M1G": (35, -10), "M1M": (-130, -30)}
for _, r in cells.iterrows():
    parts = getattr(r.geometry, "geoms", [r.geometry])
    c = max(parts, key=lambda g: g.area).representative_point()
    small = "\n(few residents: read with care)" if r.small_population_flag else ""
    txt = (f"{r.fsa}\n{r.rate:.0f} per 1,000 residents a year\n"
           f"similar places: {r.twin_median:.0f}  ({r.ratio_to_twin_median - 1:+.0%}){small}")
    ax.annotate(txt, (c.x, c.y), xytext=NUDGE.get(r.fsa, (0, 0)), textcoords="offset points",
                ha="center", va="center", fontsize=9, zorder=5, linespacing=1.35,
                bbox=dict(boxstyle="round,pad=0.4", fc=CARD, ec=RULE, lw=0.6, alpha=0.95),
                arrowprops=dict(arrowstyle="-", color=INK2, lw=0.7) if r.fsa == "M1M" else None)
for name, xy in [("Hwy 401", None)]:
    hw = roads[roads.FEATURE_CODE_DESC == "Expressway"]
    if len(hw):
        p = hw.union_all().centroid
        ax.annotate(name, (p.x, p.y), fontsize=8, color=INK2, ha="center", va="bottom", zorder=4,
                    xytext=(-30, 14), textcoords="offset points")
minx, miny, maxx, maxy = ward.total_bounds
ax.set_xlim(minx - 500, maxx + 500)
ax.set_ylim(miny - 500, maxy + 500)
ax.set_aspect("equal")
ax.set_xticks([])
ax.set_yticks([])
ax.set_xlabel("")
ax.set_ylabel("")

order = ["below twins", "in line with twins", "above twins"]
handles = [Patch(fc=COLOURS[k], ec=RULE, label=WORDS[k]) for k in order]
ax.legend(handles=handles, loc="lower right", frameon=True, facecolor=CARD, edgecolor=RULE,
          fontsize=9.5, title="Compared with its 10 twins (estimate)", title_fontsize=9.5,
          alignment="left", borderpad=0.8)

fig.text(0.05, 0.135,
         "How to read it: orange means fewer 311 requests per resident than the middle half of its twins. "
         "That can mean fewer problems,\nor problems that are not being reported. It is a prompt to look "
         "closer, not a finding about any street.",
         fontsize=9.5, color=INK, va="top")
fig.text(0.05, 0.075,
         f"Period: {m['period'][0]} to {m['period'][1]} ({m['months']} months), shown as yearly rates. "
         f"Requests are placed by postal area or nearest intersection;\n"
         "residents come from 2021 Census dissemination areas assigned to postal areas, so every rate is an "
         "estimate.\nSources: City of Toronto Open Data (311 Service Requests, City Wards, Centreline); "
         "Statistics Canada 2021 Census Profile and boundary files.\n"
         "Contains information licensed under the Open Government Licence, Toronto, and the Statistics "
         "Canada Open Licence.",
         fontsize=7.8, color=INK2, va="top")
fig.savefig(OUT / "ward24_twins_map.png", dpi=200, facecolor=BG)
print("wrote", OUT / "ward24_twins_map.png")
