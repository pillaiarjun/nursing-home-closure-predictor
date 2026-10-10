"""Compare the integers in a pasted Daimon reply with the expected handoff numbers.

Usage:
  python3 hackathon/checks/compare_daimon_reply.py hackathon/replies/thread-b.txt
  python3 hackathon/checks/compare_daimon_reply.py REPLY.txt --group thread-b

Expected numbers come from "Handoff checks" in daimon-messages.md. Numbers
marked approx were given with "~" there, so only a near match is expected.
"""
import argparse
import re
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
    ("train", "train rows", 15200, True),
    ("train", "train positives", 206, True),
    ("test", "test snapshot homes", 15107, False),
    ("test", "test unmatched", 32, False),
    ("test", "test already closing", 48, False),
    ("test", "test rows", 15000, True),
    ("test", "test positives", 190, True),
    ("fit", "divergences", 0, False),
    ("fit", "top-N", 300, False),
    ("fit", "chance hits in top 300", 4, True),
]

NUM = re.compile(r"(?<![\d.])(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?(?![\d])")


def integers(text):
    out = []
    for whole, frac in NUM.findall(text):
        if not frac:  # skip decimals such as 1.01 or 0.013
            out.append(int(whole.replace(",", "")))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("reply", type=Path)
    ap.add_argument("--group", choices=sorted({g for g, *_ in EXPECTED}))
    args = ap.parse_args()

    found = integers(args.reply.read_text(errors="replace"))
    found_set = set(found)
    expected = [e for e in EXPECTED if args.group in (None, e[0])]
    exact_values = {v for _, _, v, _ in expected}

    print(f"{args.reply}: {len(found)} integers, {len(found_set)} distinct\n")
    print("Expected numbers:")
    for group, label, value, approx in expected:
        if value in found_set:
            status = "FOUND  "
        elif approx and any(abs(n - value) <= 0.05 * value for n in found_set):
            status = "NEAR ~ "
        else:
            status = "MISSING"
        print(f"  {status} {value:>8,}{' (~)' if approx else '    '}  [{group}] {label}")

    print("\nNear misses (within 5% of an expected number, not exact):")
    hits = 0
    for n in sorted(found_set - exact_values):
        for group, label, value, approx in expected:
            if value and abs(n - value) <= 0.05 * value:
                tag = "ok, expected was approximate" if approx else "CHECK THIS"
                print(f"  {n:>8,} vs {value:,}  [{group}] {label}  ({tag})")
                hits += 1
    if not hits:
        print("  none")


if __name__ == "__main__":
    main()
