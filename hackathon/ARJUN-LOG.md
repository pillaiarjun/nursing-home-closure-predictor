# Arjun's side: what was done (Oct 10, 2026)

Times are ET. Every Daimon message was sent from Arjun's Discord account after his "go".

## Links

- Blog (published 1:19, permanent): https://daimon-notebook.pymc-labs.com/n/1A-JFE8fk4k8-nursing-home-closures/?access_token=FiO4nK060BvaHQhYfAhqnADswOufS4WINrEvKRjRcIo
- Model, results, publish and 2021 threads: "Predict facility closures with three models" (https://discord.com/channels/1479548725645807638/1558522960279642173). The code-and-data zip, `nursing-home-closures-bundle.zip`, is attached there.
- Label and join checks: Thread A, "Build nursing home closure labels from CMS data" (https://discord.com/channels/1479548725645807638/1558516103985111061).

## Timeline

| Time | Step | Result |
|---|---|---|
| 12:26 | Thread A: closure labels from the POS file | 220 / 194 / 207 terminations in 2019 / 2022 / 2023, all match |
| 12:42 | Train-year join | 41 unmatched, 29 already closing, 15,168 rows, 206 closures, all match |
| 12:44 | Test-year join | 32 unmatched, 48 already closing, 15,027 rows, 190 closures, all match |
| 12:46 | Spot-check, 5 CCNs against the raw files with `checks/lookup_ccn.py` | 5 of 5 labels correct |
| 12:53 | Model fit posted in the main channel, so Daimon opened a new thread and rebuilt the data | Daimon guessed a different label window (snapshot + 365 days, no skip, unmatched kept as 0) |
| 1:00 | Correction sent: our label rules, plus drop homes terminated before the snapshot | 15,107 / 206 train and 14,940 / 190 test, exact match; then fit and scored |
| 1:07 | Results package: coefficient table, paragraph, two charts | Bayesian 31 top-300 hits vs 17 (occupancy) and 20 (gradient boosting) |
| 1:19 | Publish, from `hackathon/post/nursing-home-closures-post-draft.md` | Blog live, zip attached |
| 1:26 | 2021 extension (not in the blog) | See below |
| 1:39 | 5-slide deck request (the rules require a PPT generated with Daimon) | `hackathon/deck/` |

## The 2021 extension (not in the published blog)

The Jan 27, 2021 snapshot was added as a second training year, with the same rules and the same 2023 test table. `checks/count_labels.py` gives the 2021 counts: 15,340 homes, 49 unmatched, 41 terminated before the snapshot, 29 already closing, 15,221 kept, 189 labeled 1. The 2021 file has no staff turnover column, so turnover is missing for every 2021 home.

| Bayesian model, scored on 2023 | 2022 only | 2021 + 2022 |
|---|---|---|
| Closures in its top 300 | 31 | 37 |
| Share of the 190 closures | 16.3% | 19.5% |
| PR-AUC | 0.063 | 0.075 |
| Max r-hat / divergences | 1.00 / 0 | 1.01 / 0 |

The weights barely move (Special Focus +0.90, beds −0.78, occupancy −0.56), with one exception: a recent ownership change goes from unreadable (−0.33, interval −1.29 to 0.57) to a clear risk signal (+0.79, interval 0.31 to 1.25). Fines drop to +0.12, but 2021 fines look COVID-depressed (71% of 2021 homes report $0, against 38% in 2022). Earlier years (2016–2020) aren't on the same CMS archive, so they weren't tried.

## Files added on this branch

- `hackathon/ARJUN-LOG.md`: this file.
- `hackathon/checks/lookup_ccn.py`: prints the raw POS and Jan 2022 rows for given CCNs.
- `hackathon/checks/count_labels.py`: expected label counts for any January snapshot. It reproduces Daimon's 2022 counts exactly.
- `hackathon/deck/`: the Daimon-generated presentation and the 70-second demo video.

Both scripts read the raw downloads from `hackathon/data/raw/`, which is git-ignored. Raw CMS files, per-home CSVs and planning PDFs are not in the repo. Claude Code wrote the two scripts and this log.
