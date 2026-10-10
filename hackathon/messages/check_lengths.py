"""Print the character count of every message file; fail if any exceeds 1,900."""
import sys
from pathlib import Path

LIMIT = 1900  # Discord's hard limit is 2,000

failed = False
for f in sorted(Path(__file__).resolve().parent.glob("*.txt")):
    n = len(f.read_text().rstrip("\n"))
    flag = "TOO LONG" if n > LIMIT else "ok"
    failed |= n > LIMIT
    print(f"{n:>6}  {flag:<8}  {f.name}")
sys.exit(1 if failed else 0)
