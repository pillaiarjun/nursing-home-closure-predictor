"""Put Daimon's results next to the local fallback fit.

Usage:
  python3 hackathon/checks/compare_fits.py --fallback hackathon/fallback/out/local-1305 \
      [--daimon-dir DIR_WITH_CSVS] [--daimon-reply hackathon/replies/06-results-package.txt]

Daimon's side can be CSVs (any file names containing "comparison", "coef",
"state") or a pasted reply with markdown tables. Either side may be missing;
with only the fallback, it prints our own results. Stdlib only.

Flags: a coefficient whose sign disagrees, and a hit count that differs by more than 10.
"""
import argparse
import csv
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from compare_daimon_reply import MODELS, frac, numbers, parse_prose, parse_table  # noqa: E402

HIT_DIFF = 10


def norm(s):
    s = s.lower().replace("log1p", "log")
    return re.sub(r"[^a-z0-9]", "", s)


def read_csv(path):
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh))


def num(v):
    n = numbers(str(v))
    return n[0] if n else None


def pick(cols, *keys, avoid=()):
    for c in cols:
        lc = c.lower()
        if any(k in lc for k in keys) and not any(a in lc for a in avoid):
            return c
    return None


# ---------- loading ----------

def models_from_rows(rows):
    if not rows:
        return {}
    cols = list(rows[0])
    mcol = cols[0]
    hc = pick(cols, "hit", avoid=("chance",))
    rc = pick(cols, "recall")
    pc = pick(cols, "pr_auc", "pr-auc", "prauc", "average_precision", "pr auc")
    out = {}
    for r in rows:
        m = next((k for k, rx in MODELS.items() if rx.search(r[mcol] or "")), None)
        if m:
            out[m] = {"hits": num(r[hc]) if hc else None,
                      "recall": frac(num(r[rc])) if rc and num(r[rc]) is not None else None,
                      "pr_auc": frac(num(r[pc])) if pc and num(r[pc]) is not None else None}
    return out


def terms_from_rows(rows, two_letter=False):
    """{term: mean} from a coefficient or state table."""
    if not rows:
        return {}
    cols = list(rows[0])
    tcol = cols[0]
    mcol = pick(cols, "mean") or next((c for c in cols[1:] if num(rows[0][c]) is not None), None)
    out = {}
    for r in rows:
        t = (r[tcol] or "").strip()
        if two_letter and not re.fullmatch(r"[A-Z]{2}", t):
            continue
        if mcol and num(r[mcol]) is not None:
            out[t] = num(r[mcol])
    return out


def tables_from_reply(text):
    """Split markdown tables in a reply into lists of row dicts."""
    tables, cur = [], []
    for line in text.splitlines() + [""]:
        if "|" in line:
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if not all(re.fullmatch(r":?-+:?", c) or not c for c in cells):
                cur.append(cells)
        elif cur:
            if len(cur) > 1:
                hdr = cur[0]
                tables.append([dict(zip(hdr, r)) for r in cur[1:]])
            cur = []
    return tables


def load_daimon(args):
    d = {"models": {}, "coefs": {}, "states": {}}
    if args.daimon_dir:
        for f in sorted(args.daimon_dir.glob("*.csv")):
            n = f.name.lower()
            if "compar" in n:
                d["models"] = models_from_rows(read_csv(f))
            elif "coef" in n:
                d["coefs"] = terms_from_rows(read_csv(f))
            elif "state" in n:
                d["states"] = terms_from_rows(read_csv(f), two_letter=True)
    if args.daimon_reply:
        text = args.daimon_reply.read_text(errors="replace")
        lines = text.splitlines()
        found = parse_table(lines)
        for m, row in parse_prose(lines).items():
            for k, v in row.items():
                found.setdefault(m, {}).setdefault(k, v)
        for row in found.values():
            for k in ("recall", "pr_auc"):
                if row.get(k) is not None:
                    row[k] = frac(row[k])
        d["models"] = d["models"] or found
        for t in tables_from_reply(text):
            if any("hit" in k.lower() for k in t[0]):
                continue  # the model comparison table
            first_col = [list(r.values())[0] for r in t]
            if all(re.fullmatch(r"[A-Z]{2}", v or "") for v in first_col) and not d["states"]:
                d["states"] = terms_from_rows(t, two_letter=True)
            elif any(re.search(r"occupancy|rating|turnover|staffing", v or "", re.I) for v in first_col) and not d["coefs"]:
                d["coefs"] = terms_from_rows(t)
    return d


def load_fallback(path):
    return {
        "models": models_from_rows(read_csv(path / "comparison.csv")),
        "coefs": terms_from_rows(read_csv(path / "coefficients.csv")),
        "states": terms_from_rows(read_csv(path / "state_intercepts.csv"), two_letter=True),
    }


# ---------- printing ----------

def fmt(v, f):
    return "-" if v is None else format(v, f)


def match_term(ours, theirs):
    """Map each of our coefficient names to Daimon's, exact first, then longest containment."""
    tn = {norm(t): t for t in theirs}
    out = {}
    for o in ours:
        no = norm(o)
        if no in tn:
            out[o] = tn[no]
            continue
        cands = [t for n, t in tn.items() if no in n or n in no]
        cands = [t for t in cands if not (norm(t).endswith("missing") ^ no.endswith("missing"))]
        if cands:
            out[o] = max(cands, key=lambda t: len(norm(t)))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fallback", type=Path, help="hackathon/fallback/out/<tag>")
    ap.add_argument("--daimon-dir", type=Path)
    ap.add_argument("--daimon-reply", type=Path)
    args = ap.parse_args()

    fb = load_fallback(args.fallback) if args.fallback and (args.fallback / "comparison.csv").exists() else None
    dm = load_daimon(args) if (args.daimon_dir or args.daimon_reply) else None
    if fb is None and dm is None:
        sys.exit("nothing to compare: pass --fallback and/or --daimon-dir / --daimon-reply")
    if args.fallback and fb is None:
        print(f"(fallback {args.fallback} has no comparison.csv yet; is the fit still running?)")
    if dm is None:
        print("(no Daimon results given; showing the fallback only)")
    dm = dm or {"models": {}, "coefs": {}, "states": {}}
    fb = fb or {"models": {}, "coefs": {}, "states": {}}
    flags = []

    print("\n== Models, top 300 (Daimon | fallback)")
    print(f"  {'model':<22}{'hits':>12}{'recall':>18}{'PR-AUC':>18}")
    for m in MODELS:
        a, b = dm["models"].get(m, {}), fb["models"].get(m, {})
        if not a and not b:
            continue
        ha, hb = a.get("hits"), b.get("hits")
        flag = ""
        if ha is not None and hb is not None and abs(ha - hb) > HIT_DIFF:
            flag = f"  <-- hits differ by {abs(ha - hb):.0f}"
            flags.append(f"{m} hits differ by {abs(ha - hb):.0f}")
        print(f"  {m:<22}{fmt(ha, '.0f'):>5} | {fmt(hb, '.0f'):<4}"
              f"{fmt(a.get('recall'), '.1%'):>9} | {fmt(b.get('recall'), '.1%'):<6}"
              f"{fmt(a.get('pr_auc'), '.3f'):>9} | {fmt(b.get('pr_auc'), '.3f'):<6}{flag}")

    print("\n== Coefficients, posterior mean on the standardized scale (Daimon | fallback)")
    ours = [t for t in fb["coefs"] if t not in ("intercept", "state_sd")] or list(dm["coefs"])
    mapping = match_term(ours, dm["coefs"]) if fb["coefs"] else {t: t for t in ours}
    for o in ours:
        t = mapping.get(o)
        a = dm["coefs"].get(t) if t else None
        b = fb["coefs"].get(o)
        flag = ""
        if a is not None and b is not None and a * b < 0:
            flag = "  <-- SIGN DISAGREES"
            flags.append(f"coefficient {o} sign disagrees")
        agree = "" if a is None or b is None or flag else "  same sign"
        print(f"  {o:<30}{fmt(a, '+.3f'):>8} | {fmt(b, '+.3f'):<8}{flag}{agree}")
    unmatched = sorted(set(dm["coefs"]) - set(mapping.values()))
    if unmatched and fb["coefs"]:
        print(f"  Daimon terms not matched to ours: {unmatched}")

    print("\n== State intercepts: five highest and five lowest")
    for name, st in [("Daimon", dm["states"]), ("fallback", fb["states"])]:
        if not st:
            print(f"  {name}: none")
            continue
        s = sorted(st.items(), key=lambda kv: kv[1], reverse=True)
        top = ", ".join(f"{k} {v:+.2f}" for k, v in s[:5])
        bot = ", ".join(f"{k} {v:+.2f}" for k, v in s[-5:])
        print(f"  {name:<9} high: {top}\n  {'':<9} low:  {bot}")
    if dm["states"] and fb["states"]:
        hi = lambda st: {k for k, _ in sorted(st.items(), key=lambda kv: kv[1])[-5:]}
        print(f"  overlap in top five: {sorted(hi(dm['states']) & hi(fb['states']))}")

    if dm["models"] and fb["models"]:
        print("\nAGREE" if not flags else "\nDISAGREE:\n  - " + "\n  - ".join(flags))
    sys.exit(1 if flags else 0)


if __name__ == "__main__":
    main()
