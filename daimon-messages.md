# Daimon messages, word for word (Soham's half + shared)

Source: "Hackathon Game Plan: Nursing Home Closures" (Arjun, Oct 9, 2026), section "Daimon messages, word for word." Paste each message exactly. Retype @Daimon after pasting and pick it from the list.

## 01 Registration (11:20, #hackathon-team-registration, not to Daimon)

Team: Closure Predictors
Members: Soham Banerjee, Arjun Pillai
Track: 2, Data Journalism. Can public CMS data flag a nursing home closure a year ahead?

## 02 Briefing questions (11:30, ask an organizer)

- Does a Daimon permanent blog link count as "published" for Track 2, or do they want Medium, LinkedIn, or a personal site?
- Are new PyMC modeling skills available in Daimon today, and should we attach one for the Bayesian model?

## 03 Thread B, inputs (12:00)

@Daimon We are testing whether public CMS data can flag a nursing home closure a year ahead. In this thread, build the model inputs only.
Download two CMS Care Compare snapshots. Jan 27, 2022: https://data.cms.gov/provider-data/sites/default/files/dataset-archives/theme/nursing-homes/nursing-homes_2022-01-27.zip
Jan 2, 2023: https://data.cms.gov/provider-data/sites/default/files/dataset-archives/theme/nursing-homes/nursing-homes_2023-01-02.zip
From each zip use only NH_ProviderInfo_Jan2022.csv and NH_ProviderInfo_Jan2023.csv. Read every column as text, then keep and rename these columns (the names are the same in both years):
• Federal Provider Number -> ccn (text, keep leading zeros)
• Provider State -> state
• Number of Certified Beds -> certified_beds
• Average Number of Residents per Day -> residents_per_day
• Ownership Type -> ownership_type
• Overall Rating -> overall_rating
• Reported Total Nurse Staffing Hours per Resident per Day -> nurse_staffing_hours
• Total nursing staff turnover -> staff_turnover
• Total Amount of Fines in Dollars -> total_fines_dollars
• Provider Changed Ownership in Last 12 Months -> ownership_change_12mo (Y or N)
• Special Focus Status -> special_focus_status (blank, SFF Candidate, or SFF)
Convert the numeric columns to numbers and leave blanks missing; do not fill them. Add occupancy = residents_per_day / certified_beds. Save inputs_2022.csv and inputs_2023.csv to /mnt/session/outputs so they attach to your reply.
Report row counts and blanks per column. Our check: 15,238 homes in Jan 2022 and 15,107 in Jan 2023. Blanks in Jan 2022: residents_per_day 73, overall_rating 218, nurse_staffing_hours 496, staff_turnover 2,514.
Show me the counts before going further.

## 05 Model fit and scoring (12:45, Thread A, after Arjun confirms the spot-check)

@Daimon Using the joined 2022 table (train) and 2023 table (test): fit three models to predict terminated_next_year and score all three on the 2023 table.
Preprocessing (same transform fit on train, applied to test): occupancy = residents_per_day / certified_beds, clip to [0, 1.2]; log1p(certified_beds), log1p(total_fines_dollars); ownership_type collapsed to 3 levels: for-profit / non-profit / government (for-profit is the reference); special_focus = 1 if SFF or SFF candidate else 0; ownership_change_12mo = 1 if Y else 0; standardize all continuous inputs (z-score on train).
Missing values: do NOT drop rows. Median-impute each continuous input and add a _missing indicator for staffing hours and turnover. Report how many rows had any missing input, split by label.
Model 1, rule of thumb: rank by occupancy ascending. No fitting.
Model 2, Bayesian logistic (PyMC): coefficients Normal(0, 1) on standardized inputs; global intercept Normal(logit(0.014), 1); state intercepts non-centered, state_sd ~ HalfNormal(0.5). 4 chains, 500 tune, 500 draws, nutpie or numpyro if installable. Report r-hat max and divergences. Output per-home posterior mean and 90% interval of closure probability for the 2023 table.
Model 3, gradient boosting (sklearn HistGradientBoosting), only after 1 and 2 finish: default params, no tuning.
Scoring, all three on 2023: (a) hits in the top 300 vs the 1.3% base rate, (b) recall of all 2023 terminations within that top 300, (c) PR-AUC, (d) for model 2 a calibration table in 10 bins of predicted probability: mean predicted vs observed rate and count per bin. Also a table of state intercepts with 90% intervals, sorted.
Show me the counts before going further.

## 05b Model fit, 1:30 deadline variant

Same as 05 with the "Model 3, gradient boosting" line removed, "three models" -> "two models", "all three" -> "both".

## 06 Results package (1:15, Thread A)

@Daimon Results package for our Writer, from the fitted models above, all on the 2023 test table:
1. The three-model comparison table: hits in the top 300, recall of 2023 terminations within the top 300, PR-AUC, against the 1.3% base rate.
2. The calibration table for model 2.
3. The model 2 coefficient table: posterior means with 90% intervals, on the standardized scale.
4. The state-intercept table with 90% intervals, sorted.
5. One plain-English paragraph on which inputs mattered most and in which direction.
No facility names anywhere in the output.
Show me the counts before going further.

## 07 Publish (1:40, Thread A, Arjun posts it with the post attached as a file)

@Daimon Publish our post as a permanent blog. The attached file is the post text; put the tables and charts from the results package where it says [TABLE] or [CHART]. Add a link to PyMC Labs: https://www.pymc-labs.com/. No facility names anywhere. Precompute everything, so the page never refits a model when someone opens it.
Then zip all code, the intermediate tables (labels.csv, inputs_2022.csv, inputs_2023.csv, train_2022.csv, test_2023.csv and the model outputs), and a README with the three source download links and the run order. Attach the zip here.
Show me the counts before going further.

## 08 Submission post (1:50, #hackathon-team-submissions, Arjun posts, not to Daimon)

Team: Closure Predictors
Track: Track 02, Data Journalism
Finding: [ONE SENTENCE]
What we built: a forward test of whether public CMS data can flag a nursing home closure a year ahead. Three models (a rule of thumb, a Bayesian logistic regression in PyMC, gradient boosting), trained on 2022 homes and scored on 2023 homes.
Post: [BLOG LINK]
Code and data: [ZIP LINK] (the README lists the three CMS download links and the run order)
Daimon thread: [THREAD LINK]

## Stall messages

Clarifying question:
@Daimon Proceed with the assumptions stated above; if a column is missing, name it and stop.

Slow sampling:
@Daimon Sampling is too slow. Cut to 2 chains, 300 tune, 300 draws, and say so in the output.

Download failed:
@Daimon Retry the download once. If it fails again, report the exact URL and HTTP status.

## Handoff checks (stop if a number is off)

- Thread B: 15,238 homes Jan 2022; 15,107 Jan 2023. Jan 2022 blanks: residents_per_day 73, overall_rating 218, nurse_staffing_hours 496, staff_turnover 2,514.
- Train join (Arjun): 15,238 in snapshot, 41 unmatched, 29 already closing, ~15,200 rows, ~206 positives.
- Test join (Arjun): 15,107 in snapshot, 32 unmatched, 48 already closing, ~15,000 rows, ~190 positives.
- Model fit: max r-hat <= 1.01, 0 divergences. Chance hits in top 300 = 300 x 0.013 = about 4.
- Credit: do not post the model fit until /billing shows the $25 (Daimon had $9.83 this morning).
