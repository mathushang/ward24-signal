"""Phase 4 re-ranking: agreement count first, then Phase 2 size of gap (rules: reports/phase4/RULES.md).

Reads reports/phase4/lenses.json and dashboard/scorecard.json; writes reports/phase4/ranked.csv and shared_gaps.csv.
"""
import json
import pathlib

import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "reports" / "phase4"


def main():
    L = pd.read_json(OUT / "lenses.json")
    sc = pd.DataFrame(json.loads((ROOT / "dashboard" / "scorecard.json").read_text())["rows"])
    sc = sc[["id", "label", "gap", "verdict", "residents_2021", "small_area", "data_quality"]]
    df = L.merge(sc, on="id", how="left")
    # size as in Phase 2: max(ratio, 1/ratio) - 1, so halving and doubling rank the same
    df["size"] = df.gap.map(lambda g: None if g is None or pd.isna(g) else (max(1 + g, 1 / (1 + g)) - 1 if g > -1 else None))
    df = df.sort_values(["agreement", "size"], ascending=[False, False], na_position="last")
    df["rank"] = range(1, len(df) + 1)
    keep = ["rank", "id", "label", "area", "agreement", "agreement_direction", "lenses_available", "lenses_disagreeing",
            "lens_twins", "lens_city", "lens_standard", "lens_trend", "gap", "percentile_among_cells",
            "gap_vs_city_total", "meets_standard", "own_change", "gap_twins_trend", "gap_city_trend",
            "shared_gap", "verdict", "residents_2021", "small_area", "data_quality"]
    df[keep].to_csv(OUT / "ranked.csv", index=False, float_format="%.3f")
    df[df.shared_gap][keep].to_csv(OUT / "shared_gaps.csv", index=False, float_format="%.3f")
    print(df[df.agreement >= 3][["rank", "id", "agreement", "agreement_direction", "gap", "small_area"]].to_string())


if __name__ == "__main__":
    main()
