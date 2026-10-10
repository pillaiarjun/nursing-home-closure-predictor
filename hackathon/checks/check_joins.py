"""Independent check of Arjun's train_2022.csv / test_2023.csv joins.

Rebuilds the closure labels from the Provider of Services (POS) Q2 2026 file
and the Thread B inputs, then checks each join file for counts, leakage,
leftover label/name columns, schema, and cross-year consistency.

Usage:
  .venv/bin/python hackathon/checks/check_joins.py                 # checks hackathon/data/{train_2022,test_2023}.csv
  .venv/bin/python hackathon/checks/check_joins.py --train X --test Y
  .venv/bin/python hackathon/checks/check_joins.py --write-reference DIR   # write our own rebuilt joins
Exits 1 on any STOP. Never loosen an expectation to make it pass.
"""
import argparse
import re
import sys
import urllib.request
from pathlib import Path

import pandas as pd

HACK = Path(__file__).resolve().parents[1]
DATA = HACK / "data"
sys.path.insert(0, str(HACK / "fallback"))
from fit_models import LABEL, REQUIRED, RAW_INPUTS  # noqa: E402

# Found in the data.cms.gov catalog ("Provider of Services File - Internet Quality
# Improvement and Evaluation System : 2026-04-01"); 175,231,227 bytes = 167 MiB.
# If Arjun's Thread A message names a different URL, use his.
POS_URL = ("https://data.cms.gov/sites/default/files/2026-08/"
           "9f345e2d-5199-4630-a08b-9b45581a9a2a/POS_iQIES.DATA.Q2_2026.csv")
POS_PATH = DATA / "POS_iQIES.DATA.Q2_2026.csv"

YEARS = {
    # snapshot date, label window start, label window end
    2022: ("2022-01-27", "2022-04-01", "2023-03-31"),
    2023: ("2023-01-02", "2023-04-01", "2024-03-31"),
}
NAMES = {2022: "train_2022.csv", 2023: "test_2023.csv"}
# From "Handoff checks" in daimon-messages.md; anything more than TOL off is a stop.
# The plan's "~15,200" and "~15,000" rows are rounded; the exact value its own
# numbers imply is snapshot - unmatched - already_closing (15,168 and 15,027).
EXPECTED = {
    2022: {"rows": 15238 - 41 - 29, "positives": 206, "unmatched": 41, "already_closing": 29},
    2023: {"rows": 15107 - 32 - 48, "positives": 190, "unmatched": 32, "already_closing": 48},
}
TOL = 15
FORBIDDEN_COL = re.compile(r"terminat|trmntn|fac_name|name|pgm_|closing", re.I)
NUMERIC = ["certified_beds", "residents_per_day", "overall_rating",
           "nurse_staffing_hours", "staff_turnover", "total_fines_dollars"]


def load_pos(path):
    if not path.exists():
        print(f"downloading {POS_URL}")
        req = urllib.request.Request(POS_URL, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=900) as r, open(path, "wb") as f:
            while chunk := r.read(1 << 20):
                f.write(chunk)
    pos = pd.read_csv(path, dtype=str, encoding="cp1252",
                      usecols=["prvdr_num", "fac_name", "prvdr_type_id",
                               "pgm_trmntn_cd", "trmntn_exprtn_dt"])
    pos = pos[pos["prvdr_type_id"].str.strip() == "20"].copy()
    pos["ccn"] = pos["prvdr_num"].str.strip().str.zfill(6)
    pos["code"] = pos["pgm_trmntn_cd"].str.strip()
    pos["term_date"] = pd.to_datetime(pos["trmntn_exprtn_dt"].str.strip(),
                                      format="%m/%d/%Y", errors="coerce")
    pos.loc[pos["code"] == "00", "term_date"] = pd.NaT  # 00 = active
    assert pos["ccn"].is_unique, "duplicate CCNs among POS type-20 rows"
    return pos.set_index("ccn")[["code", "term_date"]]


def rebuild(year, pos):
    """Our own version of the join from the Thread B inputs and POS."""
    snap, start, end = (pd.Timestamp(d) for d in YEARS[year])
    inputs = pd.read_csv(DATA / f"inputs_{year}.csv", dtype={"ccn": str})
    td = inputs["ccn"].map(pos["term_date"])
    matched = inputs["ccn"].isin(pos.index)
    closing = matched & td.between(snap, start - pd.Timedelta(days=1))
    before = matched & (td < snap)
    keep = matched & ~closing
    ref = inputs[keep].copy()
    ref[LABEL] = td[keep].between(start, end).astype(int)
    stats = {
        "snapshot": len(inputs), "unmatched": int((~matched).sum()),
        "already_closing": int(closing.sum()), "terminated_before_snapshot": int(before.sum()),
        "rows": len(ref), "positives": int(ref[LABEL].sum()),
    }
    return ref, stats


class Report:
    def __init__(self):
        self.stops = []

    def line(self, ok, msg):
        print(f"  [{'PASS' if ok else 'STOP'}] {msg}")
        if not ok:
            self.stops.append(msg)

    def info(self, msg):
        print(f"  [info] {msg}")


def check_file(year, path, pos, ref, stats, rep):
    snap, start, end = (pd.Timestamp(d) for d in YEARS[year])
    exp = EXPECTED[year]
    print(f"\n== {path.name} (Jan {year} snapshot {snap.date()}, window {start.date()} to {end.date()})")
    print(f"  our rebuild: {stats}")
    df = pd.read_csv(path, dtype=str)

    # d. schema
    missing = [c for c in REQUIRED if c not in df.columns]
    rep.line(not missing, f"columns fit_models.py needs are present"
             + (f"; MISSING {missing}; present {list(df.columns)}" if missing else ""))
    if missing and ("ccn" not in df.columns or LABEL not in df.columns):
        return None
    extra = [c for c in df.columns if c not in REQUIRED + ["occupancy"]]
    if extra:
        rep.info(f"extra columns (fit_models.py ignores them): {extra}")
    lab = pd.to_numeric(df[LABEL], errors="coerce")
    rep.line(lab.isin([0, 1]).all(), f"{LABEL} is all 0/1 (values: {sorted(df[LABEL].dropna().unique().tolist())[:5]})")
    lens = df["ccn"].str.len().value_counts().to_dict()
    rep.line(lens == {6: len(df)}, f"ccn is 6-char text with leading zeros (lengths {lens})")
    for c in [c for c in NUMERIC if c in df.columns]:
        bad = int((pd.to_numeric(df[c], errors="coerce").isna() & df[c].notna()).sum())
        rep.line(bad == 0, f"{c} numeric ({bad} non-numeric values)")

    # c. leftover label columns, duplicates
    leftover = [c for c in df.columns if c != LABEL and FORBIDDEN_COL.search(c)]
    rep.line(not leftover, f"no leftover label/name columns" + (f": {leftover}" if leftover else ""))
    dups = int(df["ccn"].duplicated().sum())
    rep.line(dups == 0, f"no duplicate CCNs ({dups})")

    # a. counts
    inputs = set(pd.read_csv(DATA / f"inputs_{year}.csv", dtype={"ccn": str})["ccn"])
    dropped = inputs - set(df["ccn"])
    td_drop = pd.Series(sorted(dropped), dtype=str).map(pos["term_date"])
    in_pos = pd.Series(sorted(dropped)).isin(pos.index)
    unmatched = int((~in_pos).sum())
    closing = int((in_pos & td_drop.between(snap, start - pd.Timedelta(days=1))).sum())
    other = len(dropped) - unmatched - closing
    not_in_inputs = int((~df["ccn"].isin(inputs)).sum())
    got = {"rows": len(df), "positives": int(lab.sum()), "unmatched": unmatched, "already_closing": closing}
    for k, v in got.items():
        rep.line(abs(v - exp[k]) <= TOL, f"{k}: {v:,} (expected ~{exp[k]:,}, ours {stats[k]:,})")
    rep.line(other == 0, f"every dropped home is unmatched or already closing ({other} other drops)")
    rep.line(not_in_inputs == 0, f"every row is in the Thread B inputs ({not_in_inputs} not)")

    # b. leakage
    td = df["ccn"].map(pos["term_date"])
    leak = df[td.between(snap, start - pd.Timedelta(days=1))]
    rep.line(leak.empty, f"no home terminated between snapshot and Mar 31 ({len(leak)} rows)")
    in_window = td.between(start, end)
    pos_bad = df[(lab == 1) & ~in_window]
    neg_bad = df[(lab == 0) & in_window]
    rep.line(pos_bad.empty, f"every positive terminated inside the window ({len(pos_bad)} not)")
    rep.line(neg_bad.empty, f"no negative terminated inside the window ({len(neg_bad)} do)")
    for name, frame in [("snapshot-to-Mar-31", leak), ("positive outside window", pos_bad),
                        ("negative inside window", neg_bad)]:
        if not frame.empty:
            print(f"    {name}, first CCNs: {frame['ccn'].head(5).tolist()} "
                  f"term dates {td[frame.index].head(5).dt.date.tolist()}")
    before = int((td < snap).sum())
    if before:
        rep.info(f"{before} rows terminated BEFORE the snapshot but still listed in it; kept as 0")
    agree = df.drop_duplicates("ccn").set_index("ccn")[LABEL].astype(int).reindex(ref["ccn"]).eq(ref.set_index("ccn")[LABEL]).sum()
    rep.info(f"labels agreeing with our rebuild: {agree:,} of {len(ref):,}")
    return df.assign(**{LABEL: lab.astype(int)})


def cross_year(train, test, pos, rep):
    print("\n== cross-year: train positives that appear in test_2023.csv")
    snap23, start23, _ = (pd.Timestamp(d) for d in YEARS[2023])
    tp = set(train.loc[train[LABEL] == 1, "ccn"])
    both = test[test["ccn"].isin(tp)]
    td = both["ccn"].map(pos["term_date"])
    jan_mar = both[td.between(snap23, start23 - pd.Timedelta(days=1))]
    earlier = both[td < snap23]
    rep.info(f"{len(tp)} train positives; {len(both)} of them in test_2023.csv")
    if len(both):
        print(f"    first: {list(zip(both['ccn'].head(5), td.head(5).dt.date))}")
    # Terminated Jan 2 to Mar 31, 2023: legitimate train positives, but they must
    # have been dropped from test as already closing. Terminated before Jan 2, 2023:
    # the home was gone before the test snapshot, so it should not be in test at all.
    rep.line(jan_mar.empty, f"none terminated Jan 2-Mar 31, 2023 left in test ({len(jan_mar)}; should be dropped as already closing)")
    rep.line(earlier.empty, f"none terminated before the Jan 2, 2023 snapshot left in test ({len(earlier)})")
    unexplained = len(both) - len(jan_mar) - len(earlier)
    rep.line(unexplained == 0, f"no other train positives in test ({unexplained})")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--train", type=Path, default=DATA / NAMES[2022])
    ap.add_argument("--test", type=Path, default=DATA / NAMES[2023])
    ap.add_argument("--pos", type=Path, default=POS_PATH)
    ap.add_argument("--write-reference", type=Path, metavar="DIR",
                    help="write our rebuilt train/test joins to DIR and exit")
    args = ap.parse_args()

    pos = load_pos(args.pos)
    print(f"POS type 20: {len(pos):,} homes, {int(pos['term_date'].notna().sum()):,} terminated")
    built = {y: rebuild(y, pos) for y in YEARS}

    if args.write_reference:
        args.write_reference.mkdir(parents=True, exist_ok=True)
        for y, (ref, stats) in built.items():
            ref.to_csv(args.write_reference / NAMES[y], index=False)
            print(f"wrote {args.write_reference / NAMES[y]}: {stats}")
        return

    rep = Report()
    frames = {}
    for y, path in [(2022, args.train), (2023, args.test)]:
        if not path.exists():
            rep.line(False, f"{path} not found")
            continue
        frames[y] = check_file(y, path, pos, *built[y], rep)
    if all(frames.get(y) is not None for y in YEARS):
        cross_year(frames[2022], frames[2023], pos, rep)

    print("\nPASS" if not rep.stops else f"\nSTOP: {len(rep.stops)} check(s) failed")
    for s in rep.stops:
        print(f"  - {s}")
    sys.exit(1 if rep.stops else 0)


if __name__ == "__main__":
    main()
