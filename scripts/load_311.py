"""Load the 311 Customer Initiated CSVs straight from the downloaded zips.

The published CSVs are not quoted, and some names contain a comma
("Environment, Climate & Forestry", "Transfer, Disposal & Operations"), which
shifts ~8% of rows. Real separators are never followed by a space, so any
field that starts with a space is glued back onto the field before it.
"""
import pathlib
import zipfile

import pandas as pd

RAW = pathlib.Path(__file__).resolve().parent.parent / "data" / "raw"
NCOL = 9
COLS = {
    "Creation Date": "created",
    "Status": "status",
    "First 3 Chars of Postal Code": "fsa",
    "Intersection Street 1": "street1",
    "Intersection Street 2": "street2",
    "Ward": "ward",
    "Service Request Type": "type",
    "Division": "division",
    "Section": "section",
}


def load_311(years=(2025, 2026)):
    frames = []
    for y in years:
        z = RAW / f"311-service-requests-customer-initiated__311_Service_Requests_{y}.zip"
        with zipfile.ZipFile(z) as zf:
            name = [n for n in zf.namelist() if n.lower().endswith(".csv")][0]
            lines = zf.read(name).decode("utf-8", errors="replace").splitlines()
        header = lines[0].split(",")
        rows, dropped = [], 0
        for line in lines[1:]:
            parts = line.split(",")
            if len(parts) > NCOL:
                merged = []
                for part in parts:
                    if merged and part.startswith(" "):
                        merged[-1] += "," + part
                    else:
                        merged.append(part)
                parts = merged
            if len(parts) != NCOL:
                dropped += 1
                continue
            rows.append(parts)
        if dropped:
            print(f"  {y}: dropped {dropped} unparseable rows")
        df = pd.DataFrame(rows, columns=header).rename(columns=COLS)
        frames.append(df)
    df = pd.concat(frames, ignore_index=True)
    df["created"] = pd.to_datetime(df["created"].str[:19])
    for c in ["fsa", "street1", "street2", "ward"]:
        df[c] = df[c].str.strip().replace({"": None})
    df["ward_num"] = df["ward"].str.extract(r"\((\d+)\)")[0].astype("Int64")
    return df
