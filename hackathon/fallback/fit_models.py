"""Local fallback for 05-model-fit.txt, in case Daimon dies or the credit never lands.

Same preprocessing, models, priors and scoring as the Daimon message. Reads
train_2022.csv and test_2023.csv (Arjun's joined tables) and writes
comparison.csv, calibration.csv, coefficients.csv, state_intercepts.csv,
test_predictions.csv and summary.md to the output directory.

Usage:
  .venv/bin/python hackathon/fallback/fit_models.py              # full fit: 4 chains, 500/500
  .venv/bin/python hackathon/fallback/fit_models.py --no-gbm     # 1:30 deadline variant (05b)
  .venv/bin/python hackathon/fallback/fit_models.py --smoke      # 1 chain, 50 tune, 50 draws
  hackathon/fallback/run_background.sh local-1305                # full fit in the background
"""
import argparse
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import average_precision_score

HACK = Path(__file__).resolve().parents[1]
LABEL = "terminated_next_year"
TOP_N = 300
STATED_BASE_RATE = 0.013  # "vs the 1.3% base rate" in the message
CONTINUOUS = [
    "occupancy", "log_certified_beds", "log_total_fines_dollars",
    "overall_rating", "nurse_staffing_hours", "staff_turnover",
]
MISSING_FLAGS = ["nurse_staffing_hours", "staff_turnover"]
RAW_INPUTS = [
    "certified_beds", "residents_per_day", "ownership_type", "overall_rating",
    "nurse_staffing_hours", "staff_turnover", "total_fines_dollars",
    "ownership_change_12mo", "special_focus_status",
]
REQUIRED = ["ccn", "state", LABEL] + RAW_INPUTS


# ---------- preprocessing ----------

def to_num(s):
    return pd.to_numeric(s.astype("string").str.replace(",", "", regex=False), errors="coerce")


def ownership_group(s):
    s = s.astype("string").str.strip().str.lower()
    out = pd.Series("for-profit", index=s.index)  # reference level; also catches blanks
    out[s.str.startswith("non", na=False)] = "non-profit"
    out[s.str.startswith("gov", na=False)] = "government"
    return out


def raw_features(df):
    beds = to_num(df["certified_beds"])
    rpd = to_num(df["residents_per_day"])
    occ = (rpd / beds.where(beds > 0)).clip(0, 1.2)
    own = ownership_group(df["ownership_type"])
    sff = df["special_focus_status"].astype("string").str.strip().str.upper()
    return pd.DataFrame({
        "occupancy": occ,
        "log_certified_beds": np.log1p(beds),
        "log_total_fines_dollars": np.log1p(to_num(df["total_fines_dollars"])),
        "overall_rating": to_num(df["overall_rating"]),
        "nurse_staffing_hours": to_num(df["nurse_staffing_hours"]),
        "staff_turnover": to_num(df["staff_turnover"]),
        "non_profit": (own == "non-profit").astype(float),
        "government": (own == "government").astype(float),
        "special_focus": sff.isin(["SFF", "SFF CANDIDATE"]).astype(float).to_numpy(),
        "ownership_change_12mo": df["ownership_change_12mo"].astype("string").str.strip()
            .str.upper().eq("Y").fillna(False).astype(float).to_numpy(),
    }, index=df.index)


class Preprocessor:
    """Median-impute, add _missing flags, z-score: all fit on train only."""

    def fit(self, raw):
        self.median = raw[CONTINUOUS].median()
        filled = raw[CONTINUOUS].fillna(self.median)
        self.mean, self.sd = filled.mean(), filled.std(ddof=0).replace(0, 1)
        return self

    def transform(self, raw):
        X = raw.copy()
        for c in MISSING_FLAGS:
            X[f"{c}_missing"] = raw[c].isna().astype(float)
        X[CONTINUOUS] = (raw[CONTINUOUS].fillna(self.median) - self.mean) / self.sd
        return X


def any_missing_by_label(df, raw):
    # A blank special_focus_status means "not SFF", so it is not a missing input.
    cols = [c for c in RAW_INPUTS if c != "special_focus_status"]
    miss = raw[CONTINUOUS].isna().any(axis=1) | df[cols].isna().any(axis=1)
    return pd.crosstab(miss.rename("any_missing"), df[LABEL].rename(LABEL))


# ---------- models ----------

def fit_bayes(X, y, state_idx, n_states, smoke, seed):
    import pymc as pm
    chains, tune, draws = (1, 50, 50) if smoke else (4, 500, 500)
    with pm.Model() as model:
        beta = pm.Normal("beta", 0, 1, shape=X.shape[1])
        alpha = pm.Normal("alpha", np.log(0.014 / 0.986), 1)
        state_sd = pm.HalfNormal("state_sd", 0.5)
        state_z = pm.Normal("state_z", 0, 1, shape=n_states)
        state_eff = pm.Deterministic("state_eff", state_z * state_sd)
        logit_p = alpha + pm.math.dot(X, beta) + state_eff[state_idx]
        pm.Bernoulli("y", logit_p=logit_p, observed=y)

    try:
        import nutpie
        sampler = f"nutpie {nutpie.__version__}"
        compiled = nutpie.compile_pymc_model(model)
        idata = nutpie.sample(compiled, chains=chains, tune=tune, draws=draws,
                              seed=seed, progress_bar=False)
    except ImportError:
        sampler = "pymc default NUTS"
        with model:
            idata = pm.sample(draws=draws, tune=tune, chains=chains, cores=chains,
                              random_seed=seed, progressbar=False)
    return idata, sampler, (chains, tune, draws)


def stack(idata, var):
    """Posterior draws as (n_draws, ...) numpy array."""
    a = np.asarray(idata.posterior[var])
    return a.reshape(-1, *a.shape[2:])


def diagnostics(idata, chains):
    div = int(np.asarray(idata.sample_stats["diverging"]).sum())
    if chains < 2:
        return float("nan"), div
    import arviz as az
    rhat = az.rhat(idata, var_names=["alpha", "beta", "state_sd", "state_z"])
    rmax = max(float(np.nanmax(np.asarray(rhat[v]))) for v in rhat.data_vars)
    return rmax, div


def interval_table(draws, names):
    return pd.DataFrame({
        "term": names,
        "mean": draws.mean(axis=0),
        "q05": np.quantile(draws, 0.05, axis=0),
        "q95": np.quantile(draws, 0.95, axis=0),
    })


# ---------- scoring ----------

def score(name, y, s):
    order = np.argsort(-s, kind="stable")[:TOP_N]
    hits = int(y[order].sum())
    return {
        "model": name,
        f"hits_top{TOP_N}": hits,
        f"recall_top{TOP_N}": hits / max(int(y.sum()), 1),
        "pr_auc": average_precision_score(y, s),
        "test_positives": int(y.sum()),
        "test_rows": len(y),
        "chance_hits_at_test_base_rate": TOP_N * y.mean(),
        "chance_hits_at_1.3pct": TOP_N * STATED_BASE_RATE,
    }


def calibration(y, p, n_bins=10):
    """10 equal-width bins on [0, 1]; empty bins are dropped. Returns (table, n_empty)."""
    edges = np.linspace(0, 1, n_bins + 1)
    bins = np.clip(np.digitize(p, edges[1:-1]), 0, n_bins - 1)
    t = pd.DataFrame({"bin": bins, "p": p, "y": y}).groupby("bin")
    tab = pd.DataFrame({
        "mean_predicted": t["p"].mean(), "observed_rate": t["y"].mean(),
        "count": t["y"].size(), "closures": t["y"].sum(),
    })
    tab.insert(0, "p_range", [f"{edges[b]:.1f}-{edges[b + 1]:.1f}" for b in tab.index])
    return tab.reset_index(drop=True), n_bins - len(tab)


# ---------- main ----------

def load(path):
    df = pd.read_csv(path, dtype=str, keep_default_na=True)
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        sys.exit(f"{path.name}: missing columns {missing}; present: {list(df.columns)}")
    df[LABEL] = to_num(df[LABEL]).astype(int)
    return df


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", type=Path, default=HACK / "data")
    ap.add_argument("--out", type=Path, default=HACK / "fallback" / "out")
    ap.add_argument("--tag", help="write to OUT/<tag>/ instead of OUT/")
    ap.add_argument("--smoke", action="store_true", help="1 chain, 50 tune, 50 draws")
    ap.add_argument("--no-gbm", action="store_true", help="05b: skip gradient boosting")
    ap.add_argument("--seed", type=int, default=20261010)
    args = ap.parse_args()
    if args.tag:
        args.out = args.out / args.tag
    args.out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()

    train = load(args.data_dir / "train_2022.csv")
    test = load(args.data_dir / "test_2023.csv")
    raw_tr, raw_te = raw_features(train), raw_features(test)
    pre = Preprocessor().fit(raw_tr)
    X_tr, X_te = pre.transform(raw_tr), pre.transform(raw_te)
    features = list(X_tr.columns)
    y_tr, y_te = train[LABEL].to_numpy(), test[LABEL].to_numpy()

    states = sorted(train["state"].dropna().unique())
    s_idx = {s: i for i, s in enumerate(states)}
    st_tr = train["state"].map(s_idx).to_numpy()
    st_te = test["state"].map(s_idx)  # NaN for states unseen in train -> national baseline

    # Model 1: occupancy ascending (emptiest first). Unknown occupancy ranks at the median.
    occ_te = raw_te["occupancy"].fillna(pre.median["occupancy"]).to_numpy()
    results = [score("1 rule of thumb (occupancy ascending)", y_te, -occ_te)]

    # Model 2: Bayesian logistic regression.
    idata, sampler, (chains, tune, draws) = fit_bayes(
        X_tr.to_numpy(float), y_tr, st_tr, len(states), args.smoke, args.seed)
    rhat_max, divergences = diagnostics(idata, chains)
    a, b, z, sd = (stack(idata, v) for v in ("alpha", "beta", "state_z", "state_sd"))
    state_eff = z * sd[:, None]
    te_state = np.zeros((len(a), len(test)))
    seen = st_te.notna().to_numpy()
    te_state[:, seen] = state_eff[:, st_te[seen].astype(int).to_numpy()]
    logit = a[:, None] + b @ X_te.to_numpy(float).T + te_state
    p_draws = 1 / (1 + np.exp(-logit))
    p_mean = p_draws.mean(axis=0)
    results.append(score("2 Bayesian logistic (PyMC)", y_te, p_mean))

    preds = pd.DataFrame({
        "ccn": test["ccn"], "state": test["state"], LABEL: y_te,
        "p_mean": p_mean,
        "p_q05": np.quantile(p_draws, 0.05, axis=0),
        "p_q95": np.quantile(p_draws, 0.95, axis=0),
    })

    # Model 3: gradient boosting, default params, after 1 and 2.
    if not args.no_gbm:
        gbm = HistGradientBoostingClassifier(random_state=args.seed).fit(X_tr, y_tr)
        p_gbm = gbm.predict_proba(X_te)[:, 1]
        preds["p_gbm"] = p_gbm
        results.append(score("3 gradient boosting (HistGradientBoosting)", y_te, p_gbm))

    comparison = pd.DataFrame(results)
    calib, empty_bins = calibration(y_te, p_mean)
    print(f"calibration: {len(calib)} non-empty bins, {empty_bins} empty bins dropped")
    coefs = pd.concat([
        interval_table(a[:, None], ["intercept"]),
        interval_table(b, features),
        interval_table(sd[:, None], ["state_sd"]),
    ], ignore_index=True)
    state_tab = interval_table(state_eff, states).rename(columns={"term": "state"})
    state_tab = state_tab.sort_values("mean", ascending=False).reset_index(drop=True)
    missing_tab = any_missing_by_label(train, raw_tr)

    comparison.to_csv(args.out / "comparison.csv", index=False)
    calib.to_csv(args.out / "calibration.csv", index=False)
    coefs.to_csv(args.out / "coefficients.csv", index=False)
    state_tab.to_csv(args.out / "state_intercepts.csv", index=False)
    preds.to_csv(args.out / "test_predictions.csv", index=False)  # has CCNs: never publish

    md = [
        "# Fallback model fit summary",
        "",
        f"{'SMOKE TEST (1 chain, 50 tune, 50 draws): numbers are not usable.' if args.smoke else 'Full fit.'}",
        "",
        f"- Train rows {len(train):,} ({int(y_tr.sum()):,} positives); "
        f"test rows {len(test):,} ({int(y_te.sum()):,} positives, base rate {y_te.mean():.2%}).",
        f"- Sampler: {sampler}; {chains} chains, {tune} tune, {draws} draws.",
        f"- Max r-hat: {rhat_max:.3f}; divergences: {divergences}. Target: r-hat <= 1.01, 0 divergences.",
        f"- Chance hits in top {TOP_N}: {TOP_N * y_te.mean():.1f} at the test base rate "
        f"({TOP_N * STATED_BASE_RATE:.1f} at 1.3%).",
        f"- States in train: {len(states)}; test homes in states unseen in train: {int((~seen).sum())}.",
        f"- Runtime: {time.time() - t0:.0f}s.",
        "",
        "## Train rows with any missing input, by label",
        "", missing_tab.to_markdown(), "",
        "## Model comparison (2023 test)", "", comparison.to_markdown(index=False, floatfmt=("", "d", ".3f", ".3f", "d", "d", ".1f", ".1f")), "",
        f"## Calibration, model 2 (10 equal-width bins on [0, 1]; {empty_bins} empty bins dropped)", "",
        calib.astype({"count": str, "closures": str}).to_markdown(index=False, floatfmt=".4f"), "",
        "## Coefficients, model 2 (standardized scale, 90% intervals)", "",
        coefs.to_markdown(index=False, floatfmt=".3f"), "",
        "## State intercepts, model 2 (90% intervals, sorted)", "",
        state_tab.to_markdown(index=False, floatfmt=".3f"), "",
    ]
    (args.out / "summary.md").write_text("\n".join(md))
    print("\n".join(md[:12]))
    print(f"\nWrote {args.out}")


if __name__ == "__main__":
    main()
