"""Download Phase 0 datasets from Toronto Open Data (CKAN API) into data/raw/.

Usage:
    python scripts/fetch_data.py            # list resources and download the defaults
    python scripts/fetch_data.py --list     # only list what each dataset offers
"""
import argparse
import pathlib
import requests

BASE = "https://ckan0.cf.opendata.inter.prod-toronto.ca/api/3/action/"
RAW = pathlib.Path(__file__).resolve().parent.parent / "data" / "raw"

# Dataset ids on open.toronto.ca (all three verified against package_show, Dec 2026).
# Each entry lists resource-name substrings; a resource is downloaded if its name
# contains any of them (case-insensitive).
DATASETS = {
    "311-service-requests-customer-initiated": ["Requests 2022", "Requests 2023", "Requests 2024", "Requests 2025",
                                                "Requests 2026", "readme"],
    "city-wards": ["City Wards Data - 4326.geojson"],
    "ward-profiles-25-ward-model": ["WardProfiles", "WardNames"],
    # Phase 0 additions: geocode 311 intersections, and the 158-neighbourhood
    # fallback geography with its 2021 census profile (StatCan's own site
    # refuses automated downloads, so DA boundaries are not fetched here).
    "intersection-file-city-of-toronto": ["Centreline Intersection - 4326.csv"],
    "neighbourhoods": ["Neighbourhoods - 4326.geojson"],
    "neighbourhood-profiles": ["neighbourhood-profiles-2021-158-model"],
    # street lines for map context (the artifact viewer blocks remote map tiles)
    "toronto-centreline-tcl": ["Centreline - Version 2 - 4326.gpkg"],
    # Phase 1b: building condition and road safety context
    "apartment-building-evaluation": ["Apartment Building Evaluations 2023 - current.csv",
                                      "Pre-2023 Apartment Building Evaluations.csv"],
    "police-annual-statistical-report-traffic-collisions": ["Traffic Collisions - 2952.csv"],
    # Phase 2: ward-wide scan
    "motor-vehicle-collisions-involving-killed-or-seriously-injured-persons": ["KSI Data - 2952.csv"],
    "major-crime-indicators": ["Community Safety Indicators.csv"],
    "street-tree-data": ["Street Tree Data - 2952.csv"],
    "library-branch-general-information": ["tpl-branch-general-information - 2952.csv"],
    "parks-and-recreation-facilities": ["Parks and Recreation Facilities - 2952.csv"],
    "licensed-child-care-centres": ["Child care centres - 2952.csv"],
    "green-spaces": ["Green Spaces - 2952.gpkg"],
    "budget-capital-budget-plan-by-ward-10-yr-approved": ["2026-2035-capital-budget-and-plan-details"],
    "basement-flooding-by-ward": ["basement-flooding-by-ward"],
    "ttc-bus-delay-data": ["TTC Bus Delay Data since 2025.csv"],
}


def package(dataset_id):
    r = requests.get(BASE + "package_show", params={"id": dataset_id}, timeout=60)
    r.raise_for_status()
    return r.json()["result"]


def download(url, dest):
    with requests.get(url, stream=True, timeout=300) as r:
        r.raise_for_status()
        with open(dest, "wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args()
    RAW.mkdir(parents=True, exist_ok=True)

    for dataset_id, keywords in DATASETS.items():
        pkg = package(dataset_id)
        print(f"\n== {pkg['title']} ({dataset_id})")
        for res in pkg["resources"]:
            name = res.get("name", "")
            fmt = (res.get("format") or "").lower()
            print(f"  - {name} [{fmt}] datastore={res.get('datastore_active')}")
            if args.list:
                continue
            if any(k.lower() in name.lower() for k in keywords):
                ext = fmt if fmt else "bin"
                stem = name[: -len(ext) - 1] if name.lower().endswith("." + ext) else name
                dest = RAW / f"{dataset_id}__{stem}.{ext}".replace(" ", "_")
                if dest.exists():
                    print(f"    already have {dest.name}")
                    continue
                print(f"    downloading > {dest.name}")
                download(res["url"], dest)


if __name__ == "__main__":
    main()
