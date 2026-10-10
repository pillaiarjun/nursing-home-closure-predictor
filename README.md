# Can public CMS data flag a nursing home closure a year ahead?

Team **Closure Predictors** (Soham Banerjee, Arjun Pillai), PyMC Labs / Daimon hackathon, Track 2 (Data Journalism), October 10, 2026.

**Published post:** https://daimon-notebook.pymc-labs.com/n/1A-JFE8fk4k8-nursing-home-closures/

## Finding

Trained on 2022 nursing homes and tested on 2023, a Bayesian model in PyMC put **31 of the 190 homes that closed** in its 300 riskiest picks. That is about 8 times the **4** expected by chance and nearly double a simple occupancy ranking (**17**).

| Model (scored on 2023 homes) | Closures in top 300 | Share of all 190 closures | PR-AUC |
|---|---|---|---|
| Chance | about 4 | 2.0% | 0.013 |
| Rule of thumb: emptiest homes first | 17 | 8.9% | 0.037 |
| Bayesian logistic regression (PyMC) | **31** | **16.3%** | **0.063** |
| Gradient boosting (scikit-learn) | 20 | 10.5% | 0.046 |

The strongest predictors are Special Focus Facility status (+0.85 on the log-odds scale, higher risk), size (−0.78) and occupancy (−0.55): bigger, fuller homes close less. Fines add some risk (+0.26). The model's probabilities are well calibrated: in the riskiest tenth of homes it predicted 6.0% would close, and 5.7% did.

## How it works

It's a forward test: the model never sees the year it is scored on.

- **Training set:** every home in the CMS Care Compare snapshot of January 27, 2022, labeled 1 if CMS terminated it between April 1, 2022 and March 31, 2023. That gives 15,107 homes, 206 of which closed.
- **Test set:** the same rules one year later, using the January 2, 2023 snapshot and terminations from April 1, 2023 to March 31, 2024. That gives 14,940 homes, 190 of which closed.
- **Dropped homes:** homes with no match in the termination file, homes already closing between the snapshot and March 31, and homes CMS had terminated before the snapshot date.
- **Inputs:** occupancy, certified beds, ownership type, star rating, nurse staffing hours, staff turnover, fines, recent ownership change, Special Focus status, and state (as a partially pooled baseline in the Bayesian model).

The analysis ran through Daimon, an AI agent by [PyMC Labs](https://www.pymc-labs.com/), in Discord. The Bayesian model used 4 chains × 500 draws with nutpie, and reached max r-hat 1.0 with 0 divergences.

## Data sources (all public, from data.cms.gov)

- **Provider of Services file, Q2 2026:** termination status and dates. [POS_iQIES.DATA.Q2_2026.csv](https://data.cms.gov/sites/default/files/2026-08/9f345e2d-5199-4630-a08b-9b45581a9a2a/POS_iQIES.DATA.Q2_2026.csv)
- **Care Compare snapshot, January 27, 2022:** [nursing-homes_2022-01-27.zip](https://data.cms.gov/provider-data/sites/default/files/dataset-archives/theme/nursing-homes/nursing-homes_2022-01-27.zip)
- **Care Compare snapshot, January 2, 2023:** [nursing-homes_2023-01-02.zip](https://data.cms.gov/provider-data/sites/default/files/dataset-archives/theme/nursing-homes/nursing-homes_2023-01-02.zip)

## Independent verification

We didn't take the AI agent's numbers on trust. The scripts in `hackathon/checks/` rebuild everything from the raw CMS files:

- `check_thread_b.py` and `check_inputs_csv.py` reproduce the model inputs cell by cell.
- `check_joins.py` rebuilds the closure labels and checks the train and test tables for leakage, wrong counts and leftover label columns.
- Daimon's per-home predictions, regraded against our own labels, give exactly 31 hits and PR-AUC 0.0629.
- `fallback/fit_models.py` refits the same specification locally (PyMC + nutpie). It got 32 / 17 / 19 hits against 31 / 17 / 20, every coefficient had the same sign and was within 0.01, and the top five states matched. `compare_fits.py` lines the two fits up.
- `scan_names.py` checks every reply, the post and the published page for facility names and CCNs.

### Reproduce

```sh
python3 -m venv .venv
.venv/bin/pip install --only-binary llvmlite,numba -r hackathon/requirements.txt
.venv/bin/python hackathon/checks/check_thread_b.py                        # downloads the Care Compare zips
.venv/bin/python hackathon/checks/check_joins.py --write-reference out/     # downloads POS, writes rebuilt train/test tables
.venv/bin/python hackathon/fallback/fit_models.py --data-dir out/ --tag repro   # full fit, about 30 s
```

`check_joins.py --write-reference` keeps homes terminated before the snapshot, as the original game plan did. The published analysis drops them (61 in 2022, 87 in 2023). Remove them before fitting to match it exactly.

## Repository layout

- `hackathon/README.md`: the day's runbook, covering which message to paste when and which check to run after each reply.
- `hackathon/STATUS.md`: every check result and every judgment call, in order.
- `hackathon/messages/`: the exact prompts sent to Daimon.
- `hackathon/replies/`: Daimon's replies, saved as text.
- `hackathon/checks/`: the independent checks described above.
- `hackathon/fallback/`: the local refit.
- `hackathon/post/`: post drafts, demo notes and the two charts.
- `daimon-messages.md` and `nursing-home-closures-post-draft.md`: the source game plan and post draft.

## What we don't publish

No facility names and no per-home risk scores. A public "likely to close" list can cause the closure it predicts: families move residents out, staff leave, lenders pull back. Per-home predictions and the downloaded CMS files stay out of git (see `.gitignore`).

## Caveats

- **A CMS termination is not always a closure.** Mergers carry the same code, so the label overcounts true closures.
- **Recent years in the termination file look incomplete.** The test year may be missing a few closures.
- **There is only one test year, with about 190 closures.** Differences of a few hits between models are within the noise.
- **Coefficients are associations, not causes.** Size, occupancy and state move together.
