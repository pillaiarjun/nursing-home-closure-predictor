"""Replace the [TABLE: ...] markers in the post draft with markdown tables.

[CHART: ...] and [FILL: ...] markers are left alone. Stdlib only.

Usage:
  python3 hackathon/post/fill_results.py --dir hackathon/fallback/out
  python3 hackathon/post/fill_results.py --comparison a.csv --calibration b.csv \
      --coefficients c.csv --states d.csv [--test-rows N --test-positives K]

Writes nursing-home-closures-post-filled.md next to the draft (the draft is
not modified) and prints chance hits in the top 300.
"""
import argparse
import csv
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DRAFT = HERE / "nursing-home-closures-post-draft.md"
OUT = HERE / "nursing-home-closures-post-filled.md"
TOP_N = 300

# Marker text keyword -> table key. Order matters: first match wins.
MARKERS = [
    ("comparison", "comparison"),
    ("calibration", "calibration"),
    ("coefficient", "coefficients"),
    ("state", "states"),
]
DEFAULT_FILES = {
    "comparison": "comparison.csv",
    "calibration": "calibration.csv",
    "coefficients": "coefficients.csv",
    "states": "state_intercepts.csv",
}
# Columns that would identify a facility. The post must not name homes.
FORBIDDEN = re.compile(r"ccn|provider|facility|name|address|city", re.I)


def fmt(v):
    try:
        f = float(v)
    except ValueError:
        return v
    if f.is_integer() and "." not in v:
        return f"{int(f):,}"
    return f"{f:.3f}" if abs(f) >= 0.001 or f == 0 else f"{f:.2e}"


def to_markdown(path):
    with open(path, newline="") as fh:
        rows = list(csv.reader(fh))
    header, body = rows[0], rows[1:]
    bad = [h for h in header if FORBIDDEN.search(h)]
    if bad:
        sys.exit(f"{path}: refusing, column(s) {bad} could identify facilities")
    lines = ["| " + " | ".join(header) + " |",
             "|" + "|".join("---" for _ in header) + "|"]
    lines += ["| " + " | ".join(fmt(c) for c in r) + " |" for r in body]
    return "\n".join(lines)


def chance_hits(args, comparison):
    rows, pos = args.test_rows, args.test_positives
    if (rows is None or pos is None) and comparison:
        with open(comparison, newline="") as fh:
            first = next(csv.DictReader(fh))
        rows = rows or (int(first["test_rows"]) if "test_rows" in first else None)
        pos = pos or (int(first["test_positives"]) if "test_positives" in first else None)
    print(f"Chance hits in top {TOP_N} at the stated 1.3% base rate: "
          f"{TOP_N} x 0.013 = {TOP_N * 0.013:.1f}")
    if rows and pos is not None:
        rate = pos / rows
        print(f"Chance hits in top {TOP_N} at the test base rate: "
              f"{TOP_N} x {pos:,}/{rows:,} ({rate:.2%}) = {TOP_N * rate:.1f}")
    else:
        print("Test base rate unknown: pass --test-rows and --test-positives.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", type=Path, help="folder holding the four default-named CSVs")
    for key in DEFAULT_FILES:
        ap.add_argument(f"--{key}", type=Path)
    ap.add_argument("--test-rows", type=int)
    ap.add_argument("--test-positives", type=int)
    args = ap.parse_args()

    files = {}
    for key, default in DEFAULT_FILES.items():
        p = getattr(args, key) or (args.dir / default if args.dir else None)
        if p and p.exists():
            files[key] = p

    text = DRAFT.read_text()
    filled, left = 0, []

    def repl(m):
        nonlocal filled
        label = m.group(1).lower()
        key = next((k for word, k in MARKERS if word in label), None)
        if key in files:
            filled += 1
            return to_markdown(files[key])
        left.append(m.group(0)[:70])
        return m.group(0)

    text = re.sub(r"\[TABLE: ([^\]]*)\]", repl, text)
    OUT.write_text(text)
    print(f"Filled {filled} table marker(s) -> {OUT}")
    for m in left:
        print(f"  still unfilled: {m}")
    remaining = re.findall(r"\[(CHART|FILL|CONFIRM|ONE SENTENCE)[^\]]*\]", text)
    print(f"Markers left for humans: {len(remaining)} ({', '.join(sorted(set(remaining)))})")
    chance_hits(args, files.get("comparison"))


if __name__ == "__main__":
    main()
