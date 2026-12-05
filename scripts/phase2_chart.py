"""Phase 2 scorecard figure (run phase2_scan.py first). Writes reports/phase2/scorecard.png."""
import json
import pathlib

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import FancyBboxPatch, Rectangle

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "reports" / "phase2"
SHORT = {
    "ksi_per_100k": "Killed/seriously injured collisions, per resident",
    "ksi_per_100km": "Killed/seriously injured collisions, per km of road",
    "crime_assault": "Assault", "crime_break_and_enter": "Break and enter", "crime_auto_theft": "Auto theft",
    "crime_robbery": "Robbery", "crime_theft_over": "Theft over $5,000",
    "housing_yellow_red": "Rental homes in 'needs improvement' or worse buildings",
    "311_total": "All 311 requests", "311_transportation": "Roads and transportation",
    "311_solid": "Garbage and recycling", "311_municipal": "Bylaw (licensing and standards)",
    "311_environment": "Trees and environment", "311_toronto": "Water and sewers", "311_311": "311 contact centre",
    "street_trees": "City street trees per km of road",
    "dist_library": "Distance to a library", "dist_rec_centre": "Distance to a recreation centre",
    "dist_park": "Distance to a park", "child_care": "Child care spaces per child aged 0 to 4",
}


def main():
    sc = pd.read_csv(OUT / "scorecard.csv")
    met = json.loads((OUT / "metrics.json").read_text())

    BG, CARD, INK, INK2, RULE = "#f4f5f7", "#fcfcfb", "#0b0b0b", "#52514e", "#d9dce1"
    MID = "#f0efec"  # diverging neutral midpoint: in normal range
    BLUE = ["#cfe0f6", "#8db6ea", "#2a78d6"]   # better
    RED = ["#f6cccb", "#ee8f8e", "#e34948"]    # worse
    GREY = ["#e2e1dc", "#c3c2b7", "#8f8e87"]   # neutral (311 volumes): higher or lower, not good or bad

    areas = ["M1E", "M1G", "M1H", "M1J", "M1M"]
    measures = list(dict.fromkeys(sc.measure))
    domains = list(dict.fromkeys(sc.domain))


    def fill(r):
        if r.too_few_events:
            return CARD, INK2
        if not r.robust:
            return MID, INK
        ramp = {"better": BLUE, "worse": RED, "higher": GREY, "lower": GREY}[r.meaning]
        step = 0 if r["size"] < 0.25 else 1 if r["size"] < 0.5 else 2
        if pd.isna(r["size"]):
            step = 2
        return ramp[step], ("#ffffff" if step == 2 else INK)


    n_rows = len(measures) + len(domains) + 3
    fig_h = 0.36 * n_rows + 3.2
    fig = plt.figure(figsize=(12.5, fig_h), facecolor=BG)
    ax = fig.add_axes([0.03, 0.10, 0.94, 0.80])
    ax.set_facecolor(BG)
    ax.set_xlim(0, 12.5)
    ax.set_ylim(n_rows, -1.2)
    ax.axis("off")
    X0, CW = 6.3, 1.08
    for i, a in enumerate(areas):
        pop = int(sc[sc.area == a].residents_2021.iloc[0])
        ax.text(X0 + i * CW + CW / 2, -0.55, a, ha="center", va="bottom", fontsize=11, weight="bold", color=INK)
        ax.text(X0 + i * CW + CW / 2, -0.1, f"{pop:,} people" + ("*" if pop < 5000 else ""), ha="center",
                va="bottom", fontsize=7.5, color=INK2)
    ax.text(5.45, -0.1, "Data", ha="center", va="bottom", fontsize=8, color=INK2)

    y = 0.4
    for d in domains:
        ax.text(0.1, y + 0.5, d.upper(), fontsize=8.5, weight="bold", color=INK2, va="center")
        ax.plot([0.1, X0 + 5 * CW], [y + 0.95, y + 0.95], color=RULE, lw=0.6)
        y += 1
        for m in [m for m in measures if sc[sc.measure == m].domain.iloc[0] == d]:
            rows = sc[sc.measure == m].set_index("area")
            ax.text(0.1, y + 0.5, SHORT[m], fontsize=9, color=INK, va="center")
            ax.text(5.45, y + 0.5, rows.quality.iloc[0], fontsize=7.5, color=INK2, va="center", ha="center")
            for i, a in enumerate(areas):
                r = rows.loc[a]
                fc, tc = fill(r)
                ax.add_patch(FancyBboxPatch((X0 + i * CW + 0.04, y + 0.08), CW - 0.08, 0.84,
                                            boxstyle="round,pad=0,rounding_size=0.08", fc=fc, ec=CARD, lw=1.5))
                if r.too_few_events:
                    txt = "too few"
                elif pd.isna(r.gap):
                    txt = "n/a"
                else:
                    txt = f"{r.gap:+.0%}" if abs(r.gap) < 10 else f"{r.gap:+.0f}x"
                if r.robust and not r.too_few_events and r.meaning in ("higher", "lower"):
                    txt = ("▲ " if r.meaning == "higher" else "▼ ") + txt
                ax.text(X0 + i * CW + CW / 2, y + 0.5, txt, ha="center", va="center", fontsize=8.5, color=tc,
                        weight="bold" if r.robust and not r.too_few_events else "normal")
            y += 1

    cap = met["capital"]
    ax.text(0.1, y + 0.5, "CITY INVESTMENT (ward level only)", fontsize=8.5, weight="bold", color=INK2, va="center")
    ax.plot([0.1, X0 + 5 * CW], [y + 0.95, y + 0.95], color=RULE, lw=0.6)
    y += 1
    ax.text(0.1, y + 0.5, "10-year capital plan, ward-specific projects, per resident", fontsize=9, color=INK, va="center")
    ax.text(5.45, y + 0.5, "weak", fontsize=7.5, color=INK2, va="center", ha="center")
    ax.add_patch(FancyBboxPatch((X0 + 0.04, y + 0.08), 5 * CW - 0.08, 0.84,
                                boxstyle="round,pad=0,rounding_size=0.08", fc=RED[1], ec=CARD, lw=1.5))
    ax.text(X0 + 2.5 * CW, y + 0.5,
            f"Ward 24: \\${cap['ward24_capital_per_resident']:,} vs \\${cap['k5']['twin_median']:,} in the 5 most similar wards "
            f"({cap['k5']['gap']:+.0%})", ha="center", va="center", fontsize=8.5, color=INK, weight="bold")

    fig.text(0.03, 0.965, "Ward 24 scan: where each area differs from places like it", fontsize=16, weight="bold", color=INK)
    fig.text(0.03, 0.94, "Gap vs the area's census twins (10 twins, each neighbourhood part matched separately). "
             "Coloured = outside the twins' normal range with 5, 10 and 20 twins. All values are estimates.",
             fontsize=9, color=INK2)
    lx, ly = 0.03, 0.065
    items = [(RED[2], "Worse than twins"), (BLUE[2], "Better than twins"), (GREY[2], "311: higher ▲ / lower ▼"),
             (MID, "About the same, or not robust"), (CARD, "Too few events to judge")]
    for j, (c, lbl) in enumerate(items):
        fig.patches.append(Rectangle((lx + j * 0.185, ly), 0.014, 0.012, transform=fig.transFigure, fc=c, ec=RULE, lw=0.6))
        fig.text(lx + j * 0.185 + 0.02, ly + 0.006, lbl, fontsize=8, color=INK, va="center")
    fig.text(0.03, 0.035, "Shade = size of gap: light under 25%, medium 25 to 50%, dark 50% or more (or double / half).  "
             "* M1M has under 5,000 residents: read with care.", fontsize=7.5, color=INK2)
    fig.text(0.03, 0.008, "Sources: City of Toronto Open Data (KSI collisions, Community Safety Indicators, Apartment Building "
             "Evaluation, 311, Street Trees,\nLibraries, Parks and Recreation, Child Care, Green Spaces, Capital Budget by Ward); "
             "Statistics Canada 2021 Census. 311 volumes are not good or bad: more requests can mean more problems or more reporting.", fontsize=7, color=INK2)
    fig.savefig(OUT / "scorecard.png", dpi=180, facecolor=BG)
    print("wrote", OUT / "scorecard.png")


if __name__ == "__main__":
    main()
