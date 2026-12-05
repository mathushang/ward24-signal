"""Draw the Phase 0 Ward 24 request-density figure (run phase0_precision.py first)."""
import json
import pathlib

import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap

ROOT = pathlib.Path(__file__).resolve().parent.parent
REPORT = ROOT / "reports" / "phase0"
SITE_DATA = ROOT / "data" / "processed" / "geo"
MTM = 2952

BG, CARD = "#f4f5f7", "#ffffff"
INK, INK2, RULE = "#191919", "#666666", "#d9dce1"
BLUE = "#257de0"
blues = LinearSegmentedColormap.from_list("w24", ["#dbeafb", "#8fbdf0", BLUE, "#0f4c92"])

m = json.loads((REPORT / "metrics.json").read_text())
ward = gpd.read_file(SITE_DATA / "ward24.geojson").to_crs(MTM)
nb = gpd.read_file(SITE_DATA / "w24_neighbourhoods.geojson").to_crs(MTM)
pts = gpd.read_file(SITE_DATA / "w24_intersections.geojson").to_crs(MTM)
fsa = pd.read_csv(REPORT / "w24_fsa_counts.csv", index_col=0)["requests"]

plt.rcParams.update({"font.family": "DejaVu Sans", "text.color": INK, "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK2})
fig = plt.figure(figsize=(13, 8.2), facecolor=BG)
fig.text(0.04, 0.95, "Ward 24 311 requests, Jan 2025 to Oct 2026", fontsize=18, weight="bold")
fig.text(0.04, 0.915,
         f"{m['w24_requests']:,} requests. Only {m['w24_point_placed_share']:.0%} can be pinned to a street "
         f"intersection (map). The other {m['w24_tier_share']['fsa_only']:.0%} are known only by postal area (right).",
         fontsize=11, color=INK2)

# ---- map card
ax = fig.add_axes([0.03, 0.06, 0.60, 0.82], facecolor=CARD)
for s in ax.spines.values():
    s.set_visible(False)
nb.boundary.plot(ax=ax, color=RULE, linewidth=0.8, zorder=1)
ward.boundary.plot(ax=ax, color=INK2, linewidth=1.4, zorder=3)
GRID = 22
hex_w = (pts.geometry.x.max() - pts.geometry.x.min()) / GRID
hb = ax.hexbin(pts.geometry.x, pts.geometry.y, C=pts["n"], reduce_C_function=sum,
               gridsize=GRID, cmap=blues, mincnt=1, linewidths=0.6, edgecolors=CARD, zorder=2)
inside = ward.geometry.iloc[0]
# neighbourhood labels, nudged (points offsets) so they do not sit on the busiest hexagons
NUDGE = {"Golfdale-Cedarbrae-Woburn": (-40, 40), "West Hill": (0, 22)}
for _, r in nb.iterrows():
    c = r.geometry.intersection(inside).representative_point()
    ax.annotate(r["nbhd"], (c.x, c.y), xytext=NUDGE.get(r["nbhd"], (0, 0)), textcoords="offset points",
                ha="center", va="center", fontsize=8.5, color=INK2, zorder=4,
                bbox=dict(boxstyle="round,pad=0.2", fc=CARD, ec="none", alpha=0.85))
# busiest intersections, each label pushed to its own clear side
OFFS = [(-150, -55), (-60, -70), (55, 30), (60, -40)]
for (_, r), off in zip(pts.nlargest(4, "n").iterrows(), OFFS):
    ax.annotate(f"{r['street1']} / {r['street2']}\n{r['n']} requests",
                (r.geometry.x, r.geometry.y), xytext=off, textcoords="offset points",
                fontsize=7.5, color=INK, zorder=5,
                bbox=dict(boxstyle="round,pad=0.25", fc=CARD, ec=RULE, lw=0.5),
                arrowprops=dict(arrowstyle="-", color=INK2, lw=0.6))
minx, miny, maxx, maxy = ward.total_bounds
pad = 600
ax.set_xlim(minx - pad, maxx + pad)
ax.set_ylim(miny - pad, maxy + pad)
ax.set_aspect("equal")
ax.set_xticks([])
ax.set_yticks([])
ax.set_xlabel("")
ax.set_ylabel("")
cax = fig.add_axes([0.06, 0.10, 0.18, 0.015])
cb = fig.colorbar(hb, cax=cax, orientation="horizontal")
cb.outline.set_visible(False)
cb.ax.tick_params(labelsize=8, length=0)
cax.set_title(f"Requests per hexagon (about {round(hex_w, -1):.0f} m across)", fontsize=8, color=INK2, loc="left")
ax.text(0.02, 0.98, f"Pinned to an intersection: {m['w24_point_placed']:,} requests at "
        f"{m['w24_distinct_intersections']} intersections", transform=ax.transAxes,
        fontsize=10, weight="bold", va="top")
ax.text(0.02, 0.945, "Mostly roads, signals, plowing and wildlife. Grey lines: City neighbourhoods.",
        transform=ax.transAxes, fontsize=8.5, color=INK2, va="top")

# ---- right card: how located + FSA bars
ax2 = fig.add_axes([0.67, 0.50, 0.30, 0.36], facecolor=CARD)
fsa = fsa.sort_values()
ax2.barh(fsa.index, fsa.values, color=BLUE, height=0.6, zorder=2)
for y, v in enumerate(fsa.values):
    ax2.text(v + 120, y, f"{v:,}", va="center", fontsize=8.5, color=INK)
ax2.set_xlim(0, fsa.max() * 1.18)
ax2.xaxis.grid(True, color=RULE, lw=0.6, zorder=0)
ax2.tick_params(length=0, labelsize=9)
for s in ax2.spines.values():
    s.set_visible(False)
ax2.set_xticklabels([])
ax2.set_title("Known only by postal area (first 3 characters)", fontsize=10, weight="bold",
              loc="left", pad=8)

ax3 = fig.add_axes([0.67, 0.17, 0.30, 0.22], facecolor=CARD)
tiers = [("Postal area only", m["w24_tier_share"]["fsa_only"]),
         ("Pinned to intersection", m["w24_point_placed_share"]),
         ("Not placeable", 1 - m["w24_tier_share"]["fsa_only"] - m["w24_point_placed_share"])]
labels = [t[0] for t in tiers][::-1]
vals = [t[1] for t in tiers][::-1]
ax3.barh(labels, vals, color=["#c4c8cf", BLUE, "#9aa1ab"], height=0.55, zorder=2)
for y, v in enumerate(vals):
    ax3.text(v + 0.015, y, f"{v:.1%}", va="center", fontsize=9)
ax3.set_xlim(0, 1.12)
ax3.tick_params(length=0, labelsize=9)
ax3.set_xticks([])
for s in ax3.spines.values():
    s.set_visible(False)
ax3.set_title("How each request is located", fontsize=10, weight="bold", loc="left", pad=8)

fig.text(0.67, 0.05, "Source: City of Toronto Open Data: 311 Service Requests\n"
         "(Customer Initiated), Centreline Intersection file, City Wards,\n"
         "Neighbourhoods (158). Open Government Licence, Toronto.\n"
         "Not placeable: street names not found, or matched to several\n"
         "far-apart spots.",
         fontsize=7.5, color=INK2, va="bottom")
fig.savefig(REPORT / "ward24_density.png", dpi=200, facecolor=BG)
print("wrote", REPORT / "ward24_density.png")
