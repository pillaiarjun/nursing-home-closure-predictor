"""Scan a text file for nursing home names and CCNs before anything is published.

Names come from "Provider Name" in NH_ProviderInfo_Jan2022/Jan2023.csv (inside the
Care Compare zips in hackathon/data/) and fac_name of nursing homes (type 20) in
the POS Q2 2026 file. A name matches as a whole phrase, case-insensitive, ignoring
punctuation. Names under 6 characters, or that are a single plain English word
(per /usr/share/dict/words), are skipped. 6-character CCN patterns are reported
too; a pattern that is a real nursing home CCN is a hit.

Usage: .venv/bin/python hackathon/checks/scan_names.py FILE [FILE ...]   (.md, .txt, .html)
Exits 1 if any file has a hit.
"""
import html
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_thread_b import fetch, parse_message, read_provider_info  # noqa: E402
from check_joins import POS_PATH, load_pos  # noqa: E402

CCN = re.compile(r"(?<![\w,.$])\d{2}[0-9A-Z]\d{3}(?![\w,]|\.\d)")
DICT = Path("/usr/share/dict/words")


def norm(s):
    return " ".join(re.sub(r"[^a-z0-9]+", " ", s.lower()).split())


def load_names():
    urls, _ = parse_message()
    names, ccns = set(), set()
    for year, url in urls.items():
        df = read_provider_info(fetch(url), year)
        names |= set(df["Provider Name"].dropna())
        ccns |= set(df["Federal Provider Number"].dropna().str.strip())
    pos = pd.read_csv(POS_PATH, dtype=str, encoding="cp1252",
                      usecols=["prvdr_num", "fac_name", "prvdr_type_id"])
    pos = pos[pos["prvdr_type_id"].str.strip() == "20"]
    names |= set(pos["fac_name"].dropna())
    ccns |= set(pos["prvdr_num"].str.strip().str.zfill(6))
    words = {w.strip().lower() for w in DICT.read_text().split()} if DICT.exists() else set()
    keep = set()
    for n in map(norm, names):
        if len(n.replace(" ", "")) < 6 or (" " not in n and n in words):
            continue
        keep.add(n)
    return keep, ccns


def scan(path, names, ccns, max_tokens):
    hits = 0
    for i, line in enumerate(path.read_text(errors="replace").splitlines(), 1):
        if path.suffix.lower() in (".html", ".htm"):
            line = html.unescape(re.sub(r"<[^>]+>", " ", line))
        toks = norm(line).split()
        found = set()
        for a in range(len(toks)):
            for b in range(a + 1, min(a + max_tokens, len(toks)) + 1):
                phrase = " ".join(toks[a:b])
                if phrase in names:
                    found.add(phrase)
        for f in sorted(found):
            print(f"  {path.name}:{i}: NAME  {f!r}")
            hits += 1
        for m in CCN.findall(line):
            real = m in ccns
            print(f"  {path.name}:{i}: {'CCN ' if real else 'ccn-like (not a known CCN)'}  {m}")
            hits += real
    return hits


def main():
    files = [Path(f) for f in sys.argv[1:]]
    if not files:
        sys.exit(__doc__)
    names, ccns = load_names()
    max_tokens = max(len(n.split()) for n in names)
    print(f"{len(names):,} names and {len(ccns):,} CCNs loaded")
    total = 0
    for f in files:
        print(f"\n{f}")
        h = scan(f, names, ccns, max_tokens)
        print(f"  {'CLEAN' if h == 0 else f'{h} HIT(S)'}")
        total += h
    print("\nPASS: no facility names or CCNs" if total == 0 else f"\nSTOP: {total} hit(s); remove before publishing")
    sys.exit(1 if total else 0)


if __name__ == "__main__":
    main()
