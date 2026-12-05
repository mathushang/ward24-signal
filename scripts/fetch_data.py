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

# Dataset ids on open.toronto.ca. Confirm on the portal if a lookup fails.
DATASETS = {
    "311-service-requests-customer-initiated": ["2025", "2026"],
    "city-wards": ["4326", "geojson"],
    "ward-profiles-25-ward-model": ["xlsx", "Ward Profiles"],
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
            haystack = f"{name} {fmt}".lower()
            if any(k.lower() in haystack for k in keywords):
                ext = fmt if fmt else "bin"
                dest = RAW / f"{dataset_id}__{name}.{ext}".replace(" ", "_")
                if dest.exists():
                    print(f"    already have {dest.name}")
                    continue
                print(f"    downloading > {dest.name}")
                download(res["url"], dest)


if __name__ == "__main__":
    main()
