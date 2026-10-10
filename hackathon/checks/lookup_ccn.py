"""Spot-check helper: print the raw CMS rows for one or more CCNs.

Usage:  python3 hackathon/checks/lookup_ccn.py 075234 155608 ...
Expects the raw downloads in hackathon/data/raw/ (git-ignored):
  POS_iQIES.DATA.Q2_2026.csv and NH_ProviderInfo_Jan2022.csv
Reads both files as text, so leading zeros in CCNs are kept.
"""
import csv
import sys
from pathlib import Path

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
FILES = [
    # (file, CCN column, columns to show)
    (RAW / "POS_iQIES.DATA.Q2_2026.csv", "prvdr_num",
     ["prvdr_num", "fac_name", "state_cd", "prvdr_type_id", "pgm_trmntn_cd", "trmntn_exprtn_dt"]),
    (RAW / "NH_ProviderInfo_Jan2022.csv", "Federal Provider Number",
     ["Federal Provider Number", "Provider Name", "Provider State",
      "Number of Certified Beds", "Average Number of Residents per Day"]),
]

ccns = {c.strip() for c in sys.argv[1:]}
if not ccns:
    sys.exit("Give at least one CCN, e.g. python3 hackathon/checks/lookup_ccn.py 015009")

for path, key, show in FILES:
    print(f"\n== {path.name}")
    found = set()
    with open(path, newline="", encoding="latin-1") as f:
        for row in csv.DictReader(f):
            ccn = row[key].strip()
            if ccn in ccns:
                found.add(ccn)
                print("  " + " | ".join(f"{c}={row[c].strip()}" for c in show))
    for missing in sorted(ccns - found):
        print(f"  {missing}: not in this file")
