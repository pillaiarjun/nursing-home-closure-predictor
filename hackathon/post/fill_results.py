"""Replace the [TABLE: ...] markers in the post draft with markdown tables.

[CHART: ...] and [FILL: ...] markers are left alone. Stdlib only.

Usage:
  python3 hackathon/post/fill_results.py --dir hackathon/fallback/out
  python3 hackathon/post/fill_results.py --comparison a.csv --calibration b.csv \
      --coefficients c.csv --states d.csv [--test-rows N --test-positives K]

Writes nursing-home-closures-post-filled.md next to the draft (the draft is
not modified) and prints chance hits in the top 300. Also fills the
[FILL: auto.<key>] markers in demo_notes.md into demo-notes-filled.md; the
post's human [FILL: ...] markers are never touched.
"""
import argparse
import csv
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DRAFT = HERE / "nursing-home-closures-post-draft.md"
OUT = HERE / "nursing-home-closures-post-filled.md"
DEMO = HERE / "demo_notes.md"
DEMO_OUT = HERE / "demo-notes-filled.md"
sys.path.insert(0, str(HERE.parent / "checks"))
from compare_fits import models_from_rows, num, pick, read_csv, terms_from_rows  # noqa: E402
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


def demo_values(files, test_rows, test_pos):
    """Values for the demo notes' [FILL: auto.<key>] markers, from the same four CSVs."""
    v = {}
    pct = lambda x: "?" if x is None else f"{x:.0%}" if x >= 0.1 else f"{x:.1%}"
    if "comparison" in files:
        rows = read_csv(files["comparison"])
        models = models_from_rows(rows)
        for key, m in [("rule", "1 rule of thumb"), ("bayes", "2 Bayesian (PyMC)"), ("gbm", "3 gradient boosting")]:
            r = models.get(m, {})
            v[f"{key}_hits"] = "?" if r.get("hits") is None else f"{r['hits']:.0f}"
            v[f"{key}_recall"] = pct(r.get("recall"))
            v[f"{key}_prauc"] = "?" if r.get("pr_auc") is None else f"{r['pr_auc']:.3f}"
        first = rows[0]
        test_rows = test_rows or (num(first["test_rows"]) if "test_rows" in first else None)
        test_pos = test_pos or (num(first["test_positives"]) if "test_positives" in first else None)
    if test_pos is not None:
        v["test_positives"] = f"{test_pos:,.0f}"
    if test_rows and test_pos is not None:
        v["chance_hits"] = f"{TOP_N * test_pos / test_rows:.0f}"
    else:
        v["chance_hits"] = f"{TOP_N * 0.013:.0f}"
    if "calibration" in files:
        rows = read_csv(files["calibration"])
        cols = list(rows[0])
        pc = pick(cols, "mean_pred", "predicted", avoid=("min", "max"))
        oc = pick(cols, "observed", "obs_rate", "obs")
        cc = pick(cols, "count", "n_homes", "homes") or ("n" if "n" in cols else None)
        def band(r):
            return (f"predicted {num(r[pc]):.1%}, observed {num(r[oc]):.1%}"
                    + (f" across {num(r[cc]):,.0f} homes" if cc else ""))
        if pc and oc:
            rows = sorted(rows, key=lambda r: num(r[pc]))
            v["calib_low"], v["calib_high"] = band(rows[0]), band(rows[-1])
    if "coefficients" in files:
        rows = read_csv(files["coefficients"])
        cols = list(rows[0])
        tc, mc = cols[0], pick(cols, "mean")
        lo = pick(cols, "q05", "p05", "5%", "lower", "hdi_5", "low")
        hi = pick(cols, "q95", "p95", "95%", "upper", "hdi_95", "high")
        terms = [r for r in rows if r[tc] not in ("intercept", "state_sd") and "intercept" not in r[tc].lower()]
        if mc:
            terms.sort(key=lambda r: abs(num(r[mc])), reverse=True)
            show = lambda r: f"{r[tc]} {num(r[mc]):+.2f}"
            v["top_coefs"] = "; ".join(show(r) for r in terms[:3])
            if lo and hi:
                weak = [r[tc] for r in terms if num(r[lo]) < 0 < num(r[hi])]
                v["weak_coefs"] = ", ".join(weak) or "none"
    if "states" in files:
        st = sorted(terms_from_rows(read_csv(files["states"]), two_letter=True).items(),
                    key=lambda kv: kv[1], reverse=True)
        if st:
            v["states_high"] = ", ".join(f"{k} ({x:+.2f})" for k, x in st[:3])
            v["states_low"] = ", ".join(f"{k} ({x:+.2f})" for k, x in st[-3:])
    return v


def fill_demo(values):
    text = DEMO.read_text()
    missing = []

    def repl(m):
        key = m.group(1)
        if key in values:
            return values[key]
        missing.append(key)
        return m.group(0)

    text = re.sub(r"\[FILL: auto\.(\w+)\]", repl, text)
    DEMO_OUT.write_text(text)
    print(f"Demo notes: filled {len(re.findall(r'\[FILL: auto\.\w+\]', DEMO.read_text())) - len(missing)} auto marker(s) -> {DEMO_OUT}")
    if missing:
        print(f"  still unfilled: {sorted(set(missing))}")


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
    fill_demo(demo_values(files, args.test_rows, args.test_positives))


if __name__ == "__main__":
    main()
