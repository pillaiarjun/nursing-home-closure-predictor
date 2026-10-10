"""Compare Daimon's inputs_2022.csv / inputs_2023.csv cell by cell with the raw CMS files.

Usage: .venv/bin/python hackathon/checks/check_inputs_csv.py [DIR]   (default hackathon/data)
Exits 1 on any mismatch.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_thread_b import DATA, NUMERIC, fetch, parse_message, read_provider_info

TEXT = ["ccn", "state", "ownership_type", "ownership_change_12mo", "special_focus_status"]


def main():
    d = Path(sys.argv[1]) if len(sys.argv) > 1 else DATA
    urls, renames = parse_message()
    bad = 0
    for year, url in urls.items():
        ours = read_provider_info(fetch(url), year)[list(renames)].rename(columns=renames)
        theirs = pd.read_csv(d / f"inputs_{year}.csv", dtype=str)
        print(f"\ninputs_{year}.csv: {len(theirs):,} rows, columns {list(theirs.columns)}")
        expected_cols = list(renames.values()) + ["occupancy"]
        if list(theirs.columns) != expected_cols:
            print(f"  [FAIL] columns differ from expected {expected_cols}"); bad += 1
        lens = theirs["ccn"].str.len().value_counts().to_dict()
        ok = lens == {6: len(theirs)}
        print(f"  [{'PASS' if ok else 'FAIL'}] ccn all 6 chars with leading zeros: {lens}"); bad += not ok
        ok = set(ours["ccn"]) == set(theirs["ccn"]) and theirs["ccn"].is_unique
        print(f"  [{'PASS' if ok else 'FAIL'}] same unique CCN set as raw file"); bad += not ok

        m = ours.merge(theirs, on="ccn", suffixes=("_raw", "_d"))
        for c in TEXT[1:]:
            a = m[f"{c}_raw"].fillna("").str.strip(); b = m[f"{c}_d"].fillna("").str.strip()
            n = int((a != b).sum())
            print(f"  [{'PASS' if n == 0 else 'FAIL'}] {c}: {n} mismatches"); bad += n > 0
        for c in NUMERIC:
            a = pd.to_numeric(m[f"{c}_raw"].str.replace(",", ""), errors="coerce")
            b = pd.to_numeric(m[f"{c}_d"], errors="coerce")
            n = int(((a.isna() != b.isna()) | (~np.isclose(a, b, rtol=1e-9, equal_nan=True))).sum())
            print(f"  [{'PASS' if n == 0 else 'FAIL'}] {c}: {n} mismatches, {int(b.isna().sum())} blank"); bad += n > 0
        beds = pd.to_numeric(m["certified_beds_d"], errors="coerce")
        occ = pd.to_numeric(m["residents_per_day_d"], errors="coerce") / beds
        got = pd.to_numeric(m["occupancy"], errors="coerce")
        n = int((~np.isclose(occ, got, rtol=1e-9, equal_nan=True)).sum())
        print(f"  [{'PASS' if n == 0 else 'FAIL'}] occupancy = residents_per_day / certified_beds: {n} mismatches; "
              f"range {got.min():.3f}..{got.max():.3f}, {int((got > 1.2).sum())} above 1.2, {int((beds == 0).sum())} zero-bed homes")
        bad += n > 0
    print("\nALL CHECKS PASS" if not bad else f"\n{bad} FAILED CHECK(S)")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
