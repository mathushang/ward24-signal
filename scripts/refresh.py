"""Rerun the Ward 24 Signal pipeline end to end and rebuild dashboard/*.json and site/data/.

Usage:
    python scripts/refresh.py                  # full refresh (downloads open data, reruns every phase)
    python scripts/refresh.py --skip-fetch     # reuse data/raw as is
    python scripts/refresh.py --dashboard-only # only rebuild dashboard JSON and the edition comparison

Before rebuilding, the current dashboard is archived in dashboard/editions/<date>/ so that
dashboard/changes.json can say what moved since the previous edition ("What changed" on the site).

Manual prerequisites (Statistics Canada refuses automated downloads; the canopy file is 436 MB):
    data/raw/98-401-X2021006_Ontario_eng_CSV.zip, data/raw/lda_000b21a_e.zip, data/raw/lfsa000b21a_e.zip
    data/raw/canopy2018/canopy.zip  (open.toronto.ca, forest-and-land-cover, "2018 Tree Canopy Study Geodatabase")
"""
import argparse
import datetime as dt
import json
import pathlib
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DASH = ROOT / "dashboard"
RAW = ROOT / "data" / "raw"
PY = sys.executable
TRACKED = ["scorecard.json", "findings.json", "limits.json"]
COMPARE = ["direction", "verdict", "agreement", "agreement_direction", "shared_gap"]

PIPELINE = [
    "phase1_census.py", "phase1_twins.py", "phase1b_explain.py", "phase1c_test.py",
    "phase2_scan.py", "phase2_chart.py", "phase3_test.py",
    "build_dashboard.py",            # Phase 3 scorecard, needed by Phase 4
    "phase4_lenses.py", "phase4_rank.py",
    "build_dashboard.py",            # merge the Phase 4 lenses
    "phase6_housing.py",             # add saved 2021 Census housing rows
]
PREREQS = [RAW / "98-401-X2021006_Ontario_eng_CSV.zip", RAW / "lda_000b21a_e.zip", RAW / "lfsa000b21a_e.zip",
           RAW / "canopy2018" / "canopy.zip"]


def run(script):
    print(f"\n=== {script}", flush=True)
    subprocess.run([PY, str(ROOT / "scripts" / script)], check=True, cwd=ROOT)


def archive_current():
    """Copy the current edition into dashboard/editions/<generated date>/ and return that folder."""
    cur = DASH / "scorecard.json"
    if not cur.exists():
        return None
    date = json.loads(cur.read_text())["meta"]["generated"]
    dest = DASH / "editions" / date
    dest.mkdir(parents=True, exist_ok=True)
    for f in TRACKED + ["changes.json"]:
        if (DASH / f).exists():
            shutil.copy(DASH / f, dest / f)
    return dest


def latest_previous(today):
    eds = sorted(p for p in (DASH / "editions").glob("*") if p.is_dir() and p.name < today) if (DASH / "editions").exists() else []
    return eds[-1] if eds else None


def write_changes():
    new = json.loads((DASH / "scorecard.json").read_text())
    today = new["meta"]["generated"]
    prev_dir = latest_previous(today)
    if prev_dir is None:
        out = {"edition": 1, "baseline": True, "date": today,
               "note": "Baseline, first edition. Later editions list what changed since the previous one."}
    else:
        prev = json.loads((prev_dir / "scorecard.json").read_text())
        prev_rows = {r["id"]: r for r in prev["rows"]}
        prev_changes = json.loads((prev_dir / "changes.json").read_text()) if (prev_dir / "changes.json").exists() else {}
        changes = []
        for r in new["rows"]:
            p = prev_rows.get(r["id"])
            if p is None:
                changes.append({"id": r["id"], "area": r["area"], "label": r["label"], "field": "row", "before": "absent", "after": "new"})
                continue
            for k in COMPARE:
                if p.get(k) != r.get(k):
                    changes.append({"id": r["id"], "area": r["area"], "label": r["label"], "field": k,
                                    "before": p.get(k), "after": r.get(k)})
        out = {"edition": int(prev_changes.get("edition", 1)) + 1, "baseline": False, "date": today,
               "previous_date": prev_dir.name, "changes": changes,
               "source": {"script": "scripts/refresh.py", "compared": [f"dashboard/editions/{prev_dir.name}/scorecard.json",
                                                                         "dashboard/scorecard.json"]}}
    (DASH / "changes.json").write_text(json.dumps(out, indent=2, ensure_ascii=False))
    print(f"changes.json: edition {out['edition']}, baseline={out['baseline']}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-fetch", action="store_true")
    ap.add_argument("--dashboard-only", action="store_true")
    a = ap.parse_args()

    archive_current()
    if a.dashboard_only:
        run("build_dashboard.py")
        run("phase6_housing.py")
    else:
        missing = [str(p.relative_to(ROOT)) for p in PREREQS if not p.exists()]
        if missing:
            sys.exit("Missing manual downloads (see this script's docstring):\n  " + "\n  ".join(missing))
        if not a.skip_fetch:
            run("fetch_data.py")
        for s in PIPELINE:
            run(s)
    write_changes()
    sys.path.insert(0, str(ROOT / "scripts"))
    from build_dashboard import copy_to_site
    copy_to_site()
    print(f"\nDone {dt.datetime.now():%Y-%m-%d %H:%M}. Site data in site/data/.")


if __name__ == "__main__":
    main()
