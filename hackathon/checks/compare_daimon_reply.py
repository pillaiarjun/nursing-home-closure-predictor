"""Check a pasted Daimon reply.

Usage:
  python3 hackathon/checks/compare_daimon_reply.py REPLY.txt [--group thread-b]   # expected handoff numbers
  python3 hackathon/checks/compare_daimon_reply.py REPLY.txt --mode fit           # model-fit reply
  python3 hackathon/checks/compare_daimon_reply.py REPLY.txt --mode results       # results-package reply

numbers mode: which expected handoff numbers (from "Handoff checks" in
daimon-messages.md) appear, plus near misses within 5%. Numbers marked (~)
were given with "~" there, so only a near match is expected.

fit / results mode: pulls max r-hat, divergences, and per-model hits in the
top 300, recall in the top 300 and PR-AUC; prints a verdict per model and a
final PASS or STOP (exit code 1 on STOP).
"""
import argparse
import re
import sys
from pathlib import Path

# (group, label, value, approx)
EXPECTED = [
    ("thread-b", "homes Jan 2022", 15238, False),
    ("thread-b", "homes Jan 2023", 15107, False),
    ("thread-b", "2022 blanks residents_per_day", 73, False),
    ("thread-b", "2022 blanks overall_rating", 218, False),
    ("thread-b", "2022 blanks nurse_staffing_hours", 496, False),
    ("thread-b", "2022 blanks staff_turnover", 2514, False),
    ("train", "train snapshot homes", 15238, False),
    ("train", "train unmatched", 41, False),
    ("train", "train already closing", 29, False),
    ("train", "train rows (15,238 - 41 - 29; plan said ~15,200)", 15168, False),
    ("train", "train positives", 206, True),
    ("test", "test snapshot homes", 15107, False),
    ("test", "test unmatched", 32, False),
    ("test", "test already closing", 48, False),
    ("test", "test rows (15,107 - 32 - 48; plan said ~15,000)", 15027, False),
    ("test", "test positives", 190, True),
    ("fit", "divergences", 0, False),
    ("fit", "top-N", 300, False),
    ("fit", "chance hits in top 300 (300 x 0.013)", 3.9, True),
]

NUM = re.compile(r"(?<![\w.])(-?)(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?(%?)")

RHAT_MAX = 1.01
TOP_N = 300
IMPLAUSIBLE_RECALL = 0.60
IMPLAUSIBLE_HITS = 120
CHANCE_FLOOR_HITS = 8  # Bayesian model under this = no better than chance (~4)
MODELS = {
    "1 rule of thumb": re.compile(r"rule|occupancy|thumb|model 1\b", re.I),
    "2 Bayesian (PyMC)": re.compile(r"bayes|pymc|logistic|model 2\b", re.I),
    "3 gradient boosting": re.compile(r"boost|gbm|histgradient|model 3\b", re.I),
}


def numbers(text):
    """Every number in the text as float, commas removed; '42%' stays 42.0."""
    text = text.replace("\u2212", "-")  # Unicode minus sign
    return [float(sg + w.replace(",", "") + f) for sg, w, f, _ in NUM.findall(text)]


# ---------- numbers mode ----------

def numbers_mode(text, group):
    found = set(numbers(text))
    expected = [e for e in EXPECTED if group in (None, e[0])]
    exact_values = {v for _, _, v, _ in expected}
    print("Expected numbers:")
    for g, label, value, approx in expected:
        if value in found:
            status = "FOUND  "
        elif approx and any(abs(n - value) <= 0.05 * value for n in found):
            status = "NEAR ~ "
        else:
            status = "MISSING"
        print(f"  {status} {value:>8,g}{' (~)' if approx else '    '}  [{g}] {label}")
    print("\nNear misses (within 5% of an expected number, not exact):")
    hits = 0
    for n in sorted(found - exact_values):
        for g, label, value, approx in expected:
            if value and abs(n - value) <= 0.05 * value:
                tag = "ok, expected was approximate" if approx else "CHECK THIS"
                print(f"  {n:>8,g} vs {value:,g}  [{g}] {label}  ({tag})")
                hits += 1
    if not hits:
        print("  none")


# ---------- fit / results mode ----------

def frac(v):
    """Recall or PR-AUC given as 0.42 or 42% -> 0.42."""
    return v / 100 if v > 1 else v


def parse_table(lines):
    """Markdown-style tables: map header columns to hits / recall / pr_auc per model row."""
    out = {}
    header = None
    for line in lines:
        if "|" not in line:
            header = None
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if all(re.fullmatch(r":?-+:?", c) or not c for c in cells):
            continue
        low = [c.lower() for c in cells]
        if any("hit" in c for c in low) and header is None:
            header = {}
            for i, c in enumerate(low):
                if "hit" in c and "chance" not in c and "hits" not in header:
                    header["hits"] = i
                elif "recall" in c and "recall" not in header:
                    header["recall"] = i
                elif re.search(r"pr.?auc|average precision", c) and "pr_auc" not in header:
                    header["pr_auc"] = i
            continue
        if header is None:
            continue
        model = next((m for m, rx in MODELS.items() if rx.search(cells[0])), None)
        if not model:
            continue
        row = {}
        for key, i in header.items():
            if i < len(cells) and (n := numbers(cells[i])):
                row[key] = n[0]
        out[model] = row
    return out


def parse_prose(lines):
    """Fallback: a line naming a model, with 'hits', 'recall', 'PR-AUC' nearby."""
    out = {}
    # Drop attachment names such as chart1_top300_hits.png before reading numbers.
    lines = [re.sub(r"\S+\.(?:png|csv|jpg|txt)\b", " ", l) for l in lines]
    segments = [seg for line in lines for seg in re.split(r";|(?<=\D)\.\s", line)]
    for line in segments:
        model = next((m for m, rx in MODELS.items() if rx.search(line)), None)
        if not model:
            continue
        row = out.setdefault(model, {})
        if "hits" not in row and (m := re.search(r"(\d+)\s*(?:of the\s*\d+\s*)?(?:hits?)|hits?\D{0,25}?(\d+)", line, re.I)):
            row["hits"] = float(m.group(1) or m.group(2))
        if "recall" not in row and (m := re.search(r"recall\D{0,30}?(\d+(?:\.\d+)?)\s*(%?)", line, re.I)):
            row["recall"] = float(m.group(1))
        if "pr_auc" not in row and (m := re.search(r"pr.?auc\D{0,15}?(\d*\.\d+|\d+)", line, re.I)):
            row["pr_auc"] = float(m.group(1))
    return {k: v for k, v in out.items() if v}


def fit_mode(text, mode):
    lines = text.splitlines()
    stops = []

    rhats = [float(m) for m in re.findall(r"r[\s_-]?hat\D{0,40}?(\d+\.\d+)", text, re.I)]
    div = re.findall(r"(\d[\d,]*)\s+divergen|divergen\w*\D{0,25}?(\d[\d,]*)", text, re.I)
    divs = [int((a or b).replace(",", "")) for a, b in div]
    if re.search(r"\bno divergen", text, re.I):
        divs.append(0)

    print("Sampler diagnostics:")
    if rhats:
        ok = max(rhats) <= RHAT_MAX
        print(f"  [{'PASS' if ok else 'STOP'}] max r-hat {max(rhats):.3f} (target <= {RHAT_MAX}; all found: {rhats})")
        stops += [] if ok else ["r-hat"]
    else:
        print("  [STOP] r-hat not found in the reply" if mode == "fit" else "  [info] r-hat not in reply")
        stops += ["r-hat missing"] if mode == "fit" else []
    if divs:
        ok = max(divs) == 0
        print(f"  [{'PASS' if ok else 'STOP'}] divergences {max(divs)} (target 0; all found: {divs})")
        stops += [] if ok else ["divergences"]
    else:
        print("  [STOP] divergences not found in the reply" if mode == "fit" else "  [info] divergences not in reply")
        stops += ["divergences missing"] if mode == "fit" else []

    models = parse_table(lines)
    for m, row in parse_prose(lines).items():
        for k, v in row.items():
            models.setdefault(m, {}).setdefault(k, v)

    print(f"\nPer model (top {TOP_N}):")
    if not models:
        print("  [STOP] no per-model results found; read the reply by eye")
        stops.append("no model results")
    for m in MODELS:
        row = models.get(m)
        if not row:
            print(f"  {m:<22} not found in reply")
            continue
        hits, recall, prauc = row.get("hits"), row.get("recall"), row.get("pr_auc")
        recall = frac(recall) if recall is not None else None
        prauc = frac(prauc) if prauc is not None else None
        verdict = "ok"
        if (recall is not None and recall > IMPLAUSIBLE_RECALL) or (hits is not None and hits > IMPLAUSIBLE_HITS):
            verdict = "IMPLAUSIBLE, suspect leakage"
            stops.append(f"{m} implausible")
        elif m.startswith("2") and hits is not None and hits < CHANCE_FLOOR_HITS:
            verdict = "NO BETTER THAN CHANCE"
            stops.append(f"{m} at chance")
        if hits is None:
            verdict += " (hits not found)"
        show = lambda v, f: "?" if v is None else format(v, f)
        print(f"  {m:<22} hits {show(hits, '.0f'):>4}  recall {show(recall, '.1%'):>6}  "
              f"PR-AUC {show(prauc, '.3f'):>6}  -> {verdict}")
    if "2 Bayesian (PyMC)" not in models:
        stops.append("Bayesian model results missing")

    print("\nPASS" if not stops else f"\nSTOP: {', '.join(stops)}")
    return not stops


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("reply", type=Path)
    ap.add_argument("--mode", choices=["numbers", "fit", "results"], default="numbers")
    ap.add_argument("--group", choices=sorted({g for g, *_ in EXPECTED}))
    args = ap.parse_args()

    text = args.reply.read_text(errors="replace")
    print(f"{args.reply} ({args.mode} mode)\n")
    if args.mode == "numbers":
        numbers_mode(text, args.group)
    else:
        sys.exit(0 if fit_mode(text, args.mode) else 1)


if __name__ == "__main__":
    main()
