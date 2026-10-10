"""Check the published blog page before submission.

Usage: .venv/bin/python hackathon/checks/check_blog.py URL_OR_HTML_FILE
PASS needs: 31, 17 and 20 inside a table; "pymc-labs.com"; no [CHART]/[TABLE]/[FILL]
markers; zero facility name or CCN hits. Prints one PASS/STOP line.
"""
import html as htmllib
import re
import sys
import tempfile
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from scan_names import load_names, scan  # noqa: E402


def main():
    src = sys.argv[1]
    if re.match(r"https?://", src):
        req = urllib.request.Request(src, headers={"User-Agent": "Mozilla/5.0"})
        page = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace")
    else:
        page = Path(src).read_text(errors="replace")
    problems = []
    tables = " ".join(re.findall(r"<table.*?</table>", page, re.S | re.I))
    cells = set(re.findall(r">\s*(\d+)\s*<", tables))
    missing = [n for n in ("31", "17", "20") if n not in cells]
    if missing:
        problems.append(f"table missing {missing}" if tables else "no <table> on page")
    if "pymc-labs.com" not in page:
        problems.append("no pymc-labs.com link")
    text = htmllib.unescape(re.sub(r"<[^>]+>", " ", page))
    left = re.findall(r"\[(?:CHART|TABLE|FILL)[^\]]*\]", text)
    if left:
        problems.append(f"{len(left)} leftover marker(s)")
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False) as f:
        f.write(page.replace(">", ">\n"))
    names, ccns = load_names()
    hits = scan(Path(f.name), names, ccns, max(len(n.split()) for n in names))
    if hits:
        problems.append(f"{hits} facility name/CCN hit(s)")
    print("PASS: blog page OK" if not problems else "STOP: " + "; ".join(problems))
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
