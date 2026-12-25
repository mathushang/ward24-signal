"""Phase 6A: add rent burden, core housing need, major repairs and crowding rows to dashboard/scorecard.json.

Reads the saved results in reports/phase6/*.csv (rules: reports/phase6/RULES.md). Safe to run again: it replaces
its own rows. It does not download or recompute census data; see reports/phase6/README.md for how that was done.
"""
import csv
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
P6 = ROOT / "reports" / "phase6"
SC = ROOT / "dashboard" / "scorecard.json"
# csv measure: (scorecard id, label)
MEASURES = {
    "rent_burden_pct": ("rent_burden", "Renters spending 30% or more of income on housing"),
    "core_need_tenants_pct": ("core_need", "Renters in core housing need"),
    "major_repairs_pct": ("major_repairs", "Homes needing major repairs"),
    "crowding_pct": ("crowding", "Households short of bedrooms"),
}
CORE_NEED_HH = {"M1E": 1880, "M1G": 1880, "M1H": 700, "M1J": 800}  # rounded to 10, reports/phase6/README.md
NO_TREND = {"direction": "one year only", "trend_periods": None, "own_change": None, "gap_twins_trend": None,
            "gap_city_trend": None, "early": None, "late": None}


def lens(value, low, high):
    return "worse" if value > high else "better" if value < low else "neutral"


def build(fname, residents):
    out = []
    for r in csv.DictReader(open(P6 / fname, encoding="utf-8")):
        if r["measure"] not in MEASURES:
            continue
        mid, label = MEASURES[r["measure"]]
        area = r["area"]
        v, e, lo, hi, city, clo, chi = (float(r[k]) for k in (
            "value", "similar_places", "similar_low", "similar_high", "toronto_rebuilt",
            "toronto_mid_half_low", "toronto_mid_half_high"))
        ks = {r["k5"], r["k10"], r["k20"]}
        robust = len(ks) == 1 and "in range" not in ks
        twins, cityd = lens(v, lo, hi) if robust else "neutral", lens(v, clo, chi)
        assert (twins, cityd) == (r["similar_lens"], r["city_lens"]), (mid, area, twins, cityd)
        dirs = [d for d in (twins, cityd) if d != "neutral"]
        mixed = len(set(dirs)) > 1
        n = 1 if mixed else len(dirs)
        top = "mixed" if mixed else dirs[0] if dirs else "none"
        src = {"script": "scripts/phase6_housing.py", "file": f"reports/phase6/{fname}",
               "where": f"measure={r['measure']}, area={area}"}
        out.append({
            "id": f"{mid}:{area}", "domain": "Housing", "measure": mid, "label": label, "area": area,
            "residents_2021": residents[area], "small_area": False, "value": v, "expected": e,
            "normal_range": [lo, hi], "gap": round(v / e - 1, 4), "unit": "%",
            "direction": twins if twins != "neutral" else "about the same",
            "robust_5_10_20_twins": robust if r["k10"] != "in range" else None,
            "data_quality": "usable", "verdict": "tested in Phase 6",
            "households": int(r["households"]) if r.get("households") else
            CORE_NEED_HH[area] if mid == "core_need" else None,
            "estimate": True, "phase": 6, "source": src,
            "lenses": {"twins": {"direction": twins, "source": src},
                       "city": {"direction": cityd, "city_median": None, "city_p25": clo, "city_p75": chi,
                                "city_total": city, "percentile_among_cells": float(r["percentile"]), "source": src},
                       "standard": {"direction": "no standard"}, "trend": NO_TREND},
            "agreement": n, "agreement_direction": top, "lenses_available": len(dirs), "checks_that_apply": 2,
            "lenses_disagreeing": len(dirs) - n, "shared_gap": twins == "neutral" and cityd == "worse",
            "agreement_note": f"{n} of the 2 checks that apply point {top}" if dirs else "Neither of the 2 checks that apply shows a gap",
            "data_period": "2021 Census", "residents_source": "Statistics Canada 2021 Census"})
    return out


def main():
    d = json.loads(SC.read_text(encoding="utf-8"))
    mine = {m for m, _ in MEASURES.values()}
    base = [r for r in d["rows"] if r["measure"] not in mine]
    residents = {r["area"]: r["residents_2021"] for r in base if r.get("residents_2021")}
    new = build("rent_results.csv", residents) + build("housing_condition.csv", residents)
    d["rows"] = base + new
    SC.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
    print("scorecard rows", len(base), "+", len(new))


if __name__ == "__main__":
    main()
