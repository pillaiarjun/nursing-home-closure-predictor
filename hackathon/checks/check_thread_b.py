"""Independent check of Daimon's Thread B reply.

Downloads the two CMS Care Compare zips named in 03-thread-b.txt (skipped if
already present), applies exactly that message's keep/rename list, and checks
row counts and blanks against the Handoff checks in daimon-messages.md.

Usage: .venv/bin/python hackathon/checks/check_thread_b.py
Exits 1 if any expected number is off. Never edit EXPECTED to make it pass.
"""
import re
import sys
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

HACK = Path(__file__).resolve().parents[1]
MSG = HACK / "messages" / "03-thread-b.txt"
DATA = HACK / "data"

# From "Handoff checks" in daimon-messages.md.
EXPECTED_ROWS = {2022: 15238, 2023: 15107}
EXPECTED_BLANKS_2022 = {
    "residents_per_day": 73,
    "overall_rating": 218,
    "nurse_staffing_hours": 496,
    "staff_turnover": 2514,
}
NUMERIC = [
    "certified_beds", "residents_per_day", "overall_rating",
    "nurse_staffing_hours", "staff_turnover", "total_fines_dollars",
]


def parse_message():
    text = MSG.read_text()
    urls = re.findall(r"https://\S+\.zip", text)
    renames = dict(re.findall(r"^• (.+?) -> (\w+)", text, flags=re.M))
    assert len(urls) == 2, f"expected 2 zip URLs in {MSG.name}, found {urls}"
    assert len(renames) == 11, f"expected 11 renames in {MSG.name}, found {len(renames)}"
    return {2022: urls[0], 2023: urls[1]}, renames


def fetch(url):
    DATA.mkdir(parents=True, exist_ok=True)
    dest = DATA / url.rsplit("/", 1)[1]
    if dest.exists() and zipfile.is_zipfile(dest):
        print(f"present: {dest.name}")
    else:
        print(f"downloading {url}")
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=300) as r, open(dest, "wb") as f:
            while chunk := r.read(1 << 20):
                f.write(chunk)
    return dest


def read_provider_info(zpath, year):
    want = f"NH_ProviderInfo_Jan{year}.csv"
    with zipfile.ZipFile(zpath) as z:
        names = [n for n in z.namelist() if n.rsplit("/", 1)[-1].lower() == want.lower()]
        assert names, f"{want} not in {zpath.name}; files: {z.namelist()}"
        raw = z.read(names[0])
    for enc in ("utf-8-sig", "cp1252"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    from io import StringIO
    return pd.read_csv(StringIO(text), dtype=str)


def main():
    urls, renames = parse_message()
    failures = []

    def check(label, actual, expected, columns):
        ok = actual == expected
        print(f"  [{'PASS' if ok else 'FAIL'}] {label}: actual {actual:,}, expected {expected:,}")
        if not ok:
            failures.append(label)
            print(f"         columns present: {list(columns)}")

    for year, url in urls.items():
        df = read_provider_info(fetch(url), year)
        missing = [c for c in renames if c not in df.columns]
        if missing:
            print(f"\n{year}: MISSING source columns {missing}")
            print(f"  columns present: {list(df.columns)}")
            failures.append(f"{year} columns")
            continue
        df = df[list(renames)].rename(columns=renames)
        blank = df.apply(lambda s: s.isna() | s.str.strip().eq(""))

        print(f"\nJan {year}: {len(df):,} rows")
        print(f"  {'column':<24}{'blank':>8}{'non-numeric':>14}")
        for col in df.columns:
            extra = ""
            if col in NUMERIC:
                num = pd.to_numeric(df[col].str.replace(",", ""), errors="coerce")
                extra = f"{int((num.isna() & ~blank[col]).sum()):>14,}"
            print(f"  {col:<24}{int(blank[col].sum()):>8,}{extra}")
        print(f"  distinct ccn: {df['ccn'].nunique():,}; ccn lengths: "
              f"{sorted(df['ccn'].str.len().unique().tolist())}")

        check(f"{year} rows", len(df), EXPECTED_ROWS[year], df.columns)
        if year == 2022:
            for col, exp in EXPECTED_BLANKS_2022.items():
                check(f"2022 blanks {col}", int(blank[col].sum()), exp, df.columns)

    print("\nALL CHECKS PASS" if not failures else f"\nFAILED: {failures}")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
