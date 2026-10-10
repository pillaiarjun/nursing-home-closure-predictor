"""Expected label counts for one January snapshot, computed from the raw CMS files.

Usage:  python3 hackathon/checks/count_labels.py NH_ProviderInfo_Jan2021.csv 2021-01-27
Expects the raw downloads in hackathon/data/raw/ (git-ignored).

Rules (same as the Daimon messages): a home is labeled 1 if CMS terminated it from
April 1 of the snapshot year through March 31 of the next year. Dropped first:
homes with no nursing-home row in the Provider of Services file, homes terminated
before the snapshot date, and homes terminated between the snapshot and March 31.
Reproduces Daimon's 2022 counts exactly: 41 / 61 / 29 dropped, 15,107 kept, 206 positive.
"""
import csv
import sys
from datetime import date
from pathlib import Path

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"


def parse(d):
    return date(int(d[6:]), int(d[:2]), int(d[3:5])) if len(d) == 10 else None


term, nursing_homes = {}, set()
with open(RAW / "POS_iQIES.DATA.Q2_2026.csv", newline="", encoding="latin-1") as f:
    for r in csv.DictReader(f):
        if r["prvdr_type_id"].strip() != "20":
            continue
        ccn = r["prvdr_num"].strip()
        nursing_homes.add(ccn)
        if r["pgm_trmntn_cd"].strip() != "00":
            term[ccn] = parse(r["trmntn_exprtn_dt"].strip())

snapshot_file, snap = sys.argv[1], date.fromisoformat(sys.argv[2])
start, end = date(snap.year, 4, 1), date(snap.year + 1, 3, 31)
with open(RAW / snapshot_file, newline="", encoding="latin-1") as f:
    rows = list(csv.DictReader(f))

unmatched = before = closing = kept = positives = 0
for r in rows:
    ccn = r["Federal Provider Number"].strip()
    if ccn not in nursing_homes:
        unmatched += 1
        continue
    t = term.get(ccn)
    if t and t < snap:
        before += 1
    elif t and t < start:
        closing += 1
    else:
        kept += 1
        positives += bool(t and t <= end)

print(f"{snapshot_file}: {len(rows):,} homes; dropped {unmatched} unmatched, "
      f"{before} terminated before the snapshot, {closing} already closing; "
      f"kept {kept:,}, {positives} labeled 1")
