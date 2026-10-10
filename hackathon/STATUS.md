# Prep status (Sat Oct 10, 2026)

## Step 1: message files

All 11 files are written. The longest is 03-thread-b.txt at 1,724 characters, and every file is under the 1,900 limit (`check_lengths.py` exits 0). 05b is 05 with the "Model 3, gradient boosting" line removed, and "three models", "all three" and "Scoring, all three" changed to "two models", "both" and "Scoring, both".

## Step 2: Thread B check against the raw CMS files

The zips come from the two URLs in 03-thread-b.txt (HTTP 200, 40.9 MB and 38.6 MB). Full output is in `checks/check_thread_b.out.txt`.

| Assertion | Actual | Expected | Result |
|---|---|---|---|
| Jan 2022 rows | 15,238 | 15,238 | PASS |
| Jan 2023 rows | 15,107 | 15,107 | PASS |
| 2022 blanks residents_per_day | 73 | 73 | PASS |
| 2022 blanks overall_rating | 218 | 218 | PASS |
| 2022 blanks nurse_staffing_hours | 496 | 496 | PASS |
| 2022 blanks staff_turnover | 2,514 | 2,514 | PASS |

Other facts from the raw files (not assertions):
- All 11 columns exist under the same names in both years.
- CCNs are unique and 6 characters long.
- No non-numeric values appear in the numeric columns.
- Jan 2023 blanks: residents_per_day 78, overall_rating 182, nurse_staffing_hours 500, staff_turnover 2,502.
- special_focus_status is blank for 14,711 homes in 2022 and 14,581 in 2023. Blank means "not SFF".

## Step 4: fallback smoke test

**PASS.** `fit_models.py --smoke` ran on a synthetic table (500 train rows with 13 positives, 500 test rows with 17 positives) with nutpie 0.16.11: 1 chain, 50 tune, 50 draws, 0 divergences, about 5 to 15 s. It wrote all six outputs, and the `--no-gbm` variant also ran. The r-hat code runs too: a separate 2-chain mini run gave max r-hat 1.054 and 0 divergences. A 1-chain smoke run reports r-hat as nan by design. **The full fit was not run.**

Fixed during the smoke test:
- Blank `special_focus_status` was counted as a missing input, which inflated "rows with any missing input".
- Integer columns showed as floats in the comparison table.

Still cosmetic: summary.md shows the calibration counts as `50.0`. The CSVs are correct.

Environment: Intel Mac, Python 3.13. The newest llvmlite won't build from source, so numba 0.61.2 and llvmlite 0.44.0 are pinned to wheels (see `requirements.txt`).

## Things I had to guess

1. **The columns in train_2022.csv and test_2023.csv.** I assumed Thread B's 11 renamed columns plus `terminated_next_year` (0/1). If Arjun's tables differ, `fit_models.py` stops and lists the columns it found.
2. **Calibration bins.** "10 bins of predicted probability" could mean equal-width or equal-count bins. I used deciles (equal-count), because with a 1.3% base rate nearly every home would land in the first equal-width bin. Daimon may choose differently.
3. **Ownership.** Mapped by prefix: "Non…" is non-profit, "Gov…" is government, and everything else, including blanks, is for-profit (the reference level).
4. **overall_rating** is treated as continuous: median-imputed and z-scored, with no _missing flag. The message only asks for flags on staffing and turnover.
5. **Zero beds:** a home with 0 certified beds gets a missing occupancy, which is then imputed.
6. **States not seen in training** get the national baseline (state effect 0) in the test predictions.
7. **Rule of thumb:** homes with unknown occupancy are ranked at the training median occupancy.
8. **Sampler seed** is fixed at 20261010. Gradient boosting uses default params apart from `random_state`.

## Open items for Soham

- 06-results-package.txt and 08-submission.txt still say "three-model" and "Three models". If you use the 05b (1:30) variant, edit those by hand. They are word for word from the game plan, so the scripts don't change them.
- Earlier today I put a draft of the Story and Method sections in a Google Doc in the Google Drive account connected to Claude, which is not your usual one. The repo's `nursing-home-closures-post-draft.md` replaces it, so that doc can be deleted.
- `fallback/out/test_predictions.csv` contains CCNs. It's gitignored, and it must never go into the post.
