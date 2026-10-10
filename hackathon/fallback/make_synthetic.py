"""Write fake train_2022.csv / test_2023.csv (500 rows each) for smoke-testing fit_models.py.

Usage: .venv/bin/python hackathon/fallback/make_synthetic.py [OUT_DIR]
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "synthetic"
STATES = ["CA", "TX", "OH", "PA", "NY", "IL", "FL", "MN", "MA", "IA"]
OWNERSHIP = ["For profit - Corporation", "For profit - Limited Liability company",
             "Non profit - Church related", "Non profit - Corporation",
             "Government - County", "Government - State"]


def fake(n, seed):
    rng = np.random.default_rng(seed)
    beds = rng.integers(20, 300, n)
    rpd = np.round(beds * rng.beta(6, 2, n), 1)
    df = pd.DataFrame({
        "ccn": [f"{rng.integers(0, 999999):06d}" for _ in range(n)],
        "state": rng.choice(STATES, n),
        "certified_beds": beds,
        "residents_per_day": rpd,
        "ownership_type": rng.choice(OWNERSHIP, n),
        "overall_rating": rng.integers(1, 6, n).astype(float),
        "nurse_staffing_hours": np.round(rng.normal(3.8, 0.7, n), 3),
        "staff_turnover": np.round(rng.uniform(20, 80, n), 1),
        "total_fines_dollars": np.where(rng.random(n) < 0.6, 0, np.round(rng.lognormal(9, 1.5, n), 2)),
        "ownership_change_12mo": rng.choice(["Y", "N"], n, p=[0.05, 0.95]),
        "special_focus_status": rng.choice(["", "SFF Candidate", "SFF"], n, p=[0.96, 0.03, 0.01]),
    })
    df["occupancy"] = df["residents_per_day"] / df["certified_beds"]
    logit = -3.5 - 4 * (df["occupancy"] - 0.75) + 0.8 * (df["special_focus_status"] != "")
    df["terminated_next_year"] = (rng.random(n) < 1 / (1 + np.exp(-logit))).astype(int)
    for col, frac in [("residents_per_day", 0.01), ("overall_rating", 0.02),
                      ("nurse_staffing_hours", 0.03), ("staff_turnover", 0.15)]:
        df.loc[rng.random(n) < frac, col] = np.nan
    return df


OUT.mkdir(parents=True, exist_ok=True)
for name, seed in [("train_2022.csv", 1), ("test_2023.csv", 2)]:
    d = fake(500, seed)
    d.to_csv(OUT / name, index=False)
    print(f"{OUT / name}: {len(d)} rows, {d['terminated_next_year'].sum()} positives")
