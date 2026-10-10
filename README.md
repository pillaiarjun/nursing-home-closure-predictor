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

## Limitations

These are the known weaknesses, most serious first. Every one applies equally to Daimon's fit and to our independent refit, because both follow the same specification: the verification shows the analysis was carried out correctly, not that the design is right.

### What we predict (the label)

- **A CMS termination is not always a closure.** Code 01 (voluntary) covers most terminations and lumps together real closures, mergers, and ownership changes that issue a new CCN. Some "closures" are paperwork. We did not apply the HHS fix (count a termination as a closure only if no inspection follows within 18 months).
- **Some terminations are CMS's own decisions.** Involuntary terminations (codes 03 to 06) are imposed by CMS, and the strongest predictors, Special Focus status and fines, are CMS's own watch list and penalties. Part of the signal is the regulator telegraphing its next move. We did not separate voluntary from involuntary terminations.
- **Recent closures are undercounted.** The termination file shows 207 terminations in 2023, 138 in 2024 and 87 in 2025, which looks like a recording lag. January to March 2024, the end of the test window, has 34 against 50 a year earlier, so a few test-year closures are probably labeled 0.
- **The labels come from a 2026 file.** CMS revises records over time, so some CCNs, dates or statuses may differ from what was known in 2022 to 2024.

### The inputs

- **The training year is the pandemic.** The January 2022 snapshot reflects 2021 conditions: low occupancy, staffing crises, emergency waivers. One train/test pair can't show that the model carries over to a normal year.
- **Some occupancy values are impossible.** 41 homes in 2022 and 48 in 2023 report occupancy above 120% (the maximum is 7,730%). Clipping at 1.2 hides these data errors; a home with a wrong bed count looks full, and therefore safe.
- **Missing data is common and uneven.** About 17% of homes have at least one gap, and homes that later closed were nearly twice as likely to have one (32% vs 17%). Median imputation treats a home that stopped reporting as an average home, and the "was missing" flags' intervals cross zero, so we can't tell whether the gaps themselves carry signal.
- **One snapshot per home, no trends.** A home whose occupancy fell from 90% to 60% looks the same as one that has always been at 60%. The same goes for falling star ratings and growing fines.
- **Known drivers are missing:** the share of residents on Medicaid (which HHS found matters), finances, chain affiliation, local competition and rural/urban location. The high state baselines (Montana, South Dakota) may partly reflect rurality rather than anything about those states.

### The models and the evaluation

- **The result rests on about 190 closures.** With 31 hits in 300, chance variation alone could move the count by roughly ±10 in a similar year. 31 vs 17 is probably a real gap; 31 vs 20 (gradient boosting) is much less certain. We did not compute intervals or bootstrap the test set.
- **The gradient boosting comparison is weak.** It used default settings, with no tuning and no handling of the rare outcome, so beating it doesn't show that the Bayesian model beats machine learning in general.
- **The top 300 is an arbitrary cutoff** (about 2% of homes). Results could differ at the top 100 or 1,000; PR-AUC helps, but we didn't show the full precision-recall curve.
- **The calibration check is coarse.** It uses ten equal groups of 1,494 test homes, and most homes have predicted risk below 2%. The top group spans predictions from 3% to 66%, so the few homes given high probabilities, the ones that matter most, are not checked separately.
- **The coefficients are associations, not causes, and they are correlated.** Size, occupancy and state move together, so their individual weights are not stable. The model has no interactions (for example, small *and* empty) apart from the state baseline.
- **Part of the design was settled during the day.** The label window and the "terminated before snapshot" drop were finalized during the event. That happened before any model results were seen, but the specification was not fixed in advance. The intercept prior is centered on the training base rate (1.4%).

### Next steps that would address the most

1. Split the label into voluntary and involuntary terminations, and apply the HHS 18-month rule.
2. Bootstrap the test set to put intervals on hits, PR-AUC, and the gaps between models.
3. Add a second forward test (for example, train on 2019 and test on 2020 or 2021) to check the result holds in another year.
4. Add trend features (change since the previous snapshot), Medicaid share and rural/urban status.
