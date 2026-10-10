# Can public CMS data flag a nursing home closure a year ahead?

PyMC Labs / Daimon hackathon, Track 2. Soham Banerjee and Arjun Pillai.

## Story

Every year about 1% of US nursing homes close, somewhere between 130 and 150 facilities. Federal rules require only 60 days' notice to residents. For a frail resident, two months is very little time to find a new bed, often farther from family, and moving is itself a health risk. Regulators, state ombudsmen and families would all benefit from seeing a closure coming earlier.

CMS already publishes data on every certified nursing home: star ratings, staffing hours, staff turnover, occupancy, fines and ownership. Earlier work has described which homes close: an HHS ASPE brief (2024) found that smaller, emptier, urban homes with fewer Medicare residents were more likely to close, and a JAMA Health Forum study (2026) counted 1,440 closures from 2016 to early 2025. What that work does not do is the forward test. So we asked: using only data that was public in January, can we flag which homes will close in the following twelve months, well before the 60-day notice?

## Method

We used a forward test, so the model never sees the future it is asked to predict.

- **Training year.** Every home in the CMS Care Compare snapshot of January 27, 2022 (15,238 homes). A home is labeled 1 if CMS recorded its termination between April 1, 2022 and March 31, 2023, else 0. We dropped three groups: 41 homes with no match in the termination file, 61 homes CMS had already terminated before the snapshot date (closed homes still listed), and 29 homes terminated between the snapshot date and March 31, because they were already closing and would let the model cheat. That leaves 15,107 homes, 206 of them labeled 1 (1.36%).
- **Test year.** Same rules one year later: the January 2, 2023 snapshot (15,107 homes), labeled by terminations from April 1, 2023 through March 31, 2024. Dropping 32 unmatched homes, 87 already terminated before the snapshot and 48 terminated between the snapshot and March 31 leaves 14,940 homes, 190 of them labeled 1 (1.27%). Every model is fit on the 2022 homes and scored on the 2023 homes, so the scores show how it does on a year it has never seen.
- **Inputs, all from the January snapshot.** Occupancy (average residents per day divided by certified beds), certified beds, ownership type (for-profit, non-profit, government), overall star rating, total nurse staffing hours per resident per day, total nursing staff turnover, total fines in dollars, whether ownership changed in the prior 12 months, and Special Focus Facility status. The home's state enters the Bayesian model as its own baseline. Beds and fines are log-transformed; occupancy is clipped to [0, 1.2]; continuous inputs are standardized using the training-year mean and spread.
- **Blanks.** Some homes have missing values; in January 2022, 73 lack residents per day, 218 lack an overall rating, 496 lack nurse staffing hours and 2,514 lack staff turnover. We did not drop these homes. Each continuous input is filled with the training-year median, and for staffing hours and turnover we add a separate "was missing" flag, so a home that fails to report staffing can itself be a signal. In the training year, 2,598 of the 15,107 homes (17%) had at least one missing input: 65 of the 206 homes that closed (32%) against 2,533 of the 14,901 that did not (17%). Homes that later closed were nearly twice as likely to have a gap in their data.
- **Three models.**
  1. **Rule of thumb, the bar to beat.** Rank homes by occupancy, emptiest first. No fitting at all.
  2. **Bayesian logistic regression in PyMC, the main model.** Coefficients on the standardized inputs get Normal(0, 1) priors; the intercept is centered on the 1.4% base rate; each state gets its own baseline, partially pooled toward the national one. Four chains, 500 tuning steps and 500 draws each. The output is a closure probability for every home with a 90% interval, not just a ranking.
  3. **Gradient boosting** (scikit-learn HistGradientBoosting, default settings, no tuning). The standard machine-learning comparison.
- **Evaluation.** Because closures are rare, accuracy is meaningless: predicting "nobody closes" is about 99% accurate. Instead we rank all 2023 homes by predicted risk and look at the riskiest 300, about 2% of homes. By chance alone about 4 of them would close. We report (a) how many of the 300 actually closed, (b) what share of all 2023 closures landed in that 300, (c) precision-recall AUC, and (d) for the Bayesian model, calibration: we sort the 2023 homes by predicted probability into 10 equal-sized groups of 1,494 homes and compare each group's average prediction with its actual closure rate.
- **Convergence checks (Bayesian model).** Largest r-hat 1.0 and 0 divergences across 2,000 draws (target: r-hat at or below 1.01 and zero divergences).

## Data

[Arjun to write. Starter from the game plan:]

Two public CMS downloads cover everything, and they join cleanly on the CMS Certification Number.

- **Provider of Services file, Q2 2026.** Which homes were terminated and when. Nursing homes are provider type 20; termination code 00 means active, anything else means terminated; the termination date gives the timing.
- **Care Compare snapshots, January 27, 2022 and January 2, 2023.** Each home's traits at the start of each year. The columns we use are identical in both years.

15,197 of the 15,238 homes in the January 2022 snapshot (99.7%) and 15,075 of the 15,107 in the January 2023 snapshot (99.8%) matched the termination file; the 41 and 32 unmatched homes were dropped.

All three files are public downloads from data.cms.gov; the links and run order are in the README of the attached code and data.

## Results

**Finding:** Trained on 2022 nursing homes and tested on 2023, a Bayesian model using only public CMS data put 31 of the 190 homes that closed in its 300 riskiest picks: about eight times the 4 expected by chance, and nearly double a simple occupancy ranking (17).

### How the three models did on the 2023 homes

| model | hits_top300 | recall_top300 | pr_auc | test_positives | test_rows |
|---|---|---|---|---|---|
| 1 rule of thumb (occupancy ascending) | 17 | 0.089 | 0.037 | 190 | 14,940 |
| 2 Bayesian logistic (PyMC) | 31 | 0.163 | 0.063 | 190 | 14,940 |
| 3 HistGradientBoosting | 20 | 0.105 | 0.046 | 190 | 14,940 |

[CHART: top-300 hits by model, with the chance line marked.]
chart1_top300_hits.png

Of the 190 homes that closed in the test year, chance alone would put about 3.8 in a random set of 300. The occupancy rule put 17 there and gradient boosting 20; the Bayesian model put 31, nearly twice the rule of thumb, and led on every measure, including precision-recall AUC (0.063 against 0.037 and 0.046). Even the best model catches only 16% of closures in its top 300, so this is a screening signal, not a forecast of which homes will close.

### Are the probabilities honest?

| bin | mean_pred | obs_rate | n | n_pos |
|---|---|---|---|---|
| (-0.0008860000000000001, 0.002] | 0.001 | 6.69e-04 | 1,494 | 1 |
| (0.002, 0.003] | 0.003 | 0.002 | 1,494 | 3 |
| (0.003, 0.00408] | 0.004 | 0.003 | 1,494 | 4 |
| (0.00408, 0.00537] | 0.005 | 0.003 | 1,494 | 5 |
| (0.00537, 0.00684] | 0.006 | 0.005 | 1,494 | 7 |
| (0.00684, 0.00896] | 0.008 | 0.009 | 1,494 | 13 |
| (0.00896, 0.0121] | 0.010 | 0.010 | 1,494 | 15 |
| (0.0121, 0.0173] | 0.014 | 0.014 | 1,494 | 21 |
| (0.0173, 0.0294] | 0.022 | 0.024 | 1,494 | 36 |
| (0.0294, 0.656] | 0.060 | 0.057 | 1,494 | 85 |

[CHART: calibration plot, predicted vs observed with a 45-degree line.]
(no file yet: Daimon's results package did not include this chart; Daimon to draw it from the calibration table at publish, or drop this marker)

The predicted and observed rates track each other closely in every group: the riskiest group of 1,494 homes was predicted to close at 6.0% and closed at 5.7% (85 closures), and the next was predicted at 2.2% against 2.4% observed. The lower groups slightly over-predict, but each has only 1 to 15 closures, so those gaps are within noise. The top group spans predictions from 3% to 66%, so the handful of homes given very high probabilities are not checked separately.

### What predicts closure

| feature | mean | p05 | p95 |
|---|---|---|---|
| Special focus facility (SFF/candidate) | 0.846 | 0.368 | 1.305 |
| Log(certified beds) (standardized) | -0.781 | -0.907 | -0.655 |
| Occupancy (standardized) | -0.549 | -0.668 | -0.430 |
| Ownership change in last 12mo | -0.329 | -1.289 | 0.574 |
| Staffing hours missing (indicator) | 0.263 | -0.242 | 0.749 |
| Log(total fines $) (standardized) | 0.261 | 0.116 | 0.420 |
| Ownership: non-profit (vs for-profit) | 0.227 | -0.063 | 0.521 |
| Ownership: government (vs for-profit) | 0.107 | -0.375 | 0.566 |
| Staff turnover (standardized) | 0.077 | -0.049 | 0.197 |
| Overall star rating (standardized) | -0.077 | -0.225 | 0.074 |
| Nurse staffing hours (standardized) | -0.064 | -0.178 | 0.047 |
| Turnover missing (indicator) | 0.062 | -0.268 | 0.386 |

[CHART: forest plot of the Bayesian model's coefficients with 90% intervals.]
chart2_forest_coefficients.png

Special Focus Facility status, CMS's flag for persistently poor care, is the strongest signal: +0.85, 90% interval 0.37 to 1.30, roughly 2.3 times the odds of closing with everything else held fixed. Size and occupancy come next and both protect: larger homes (-0.78, -0.91 to -0.66) and fuller homes (-0.55, -0.67 to -0.43) are less likely to close. Higher fines add some risk (+0.26, 0.12 to 0.42). Those four are the only inputs whose 90% intervals exclude zero; ownership type, staffing hours, staff turnover, star rating, a recent ownership change and the two missing-data flags all have intervals that straddle zero. These are associations within one model, not causes: size, occupancy and state are correlated with each other.

### Risk by state

| state | intercept_mean | p05 | p95 |
|---|---|---|---|
| MT | 1.382 | 0.705 | 2.051 |
| SD | 1.134 | 0.387 | 1.840 |
| IA | 0.865 | 0.418 | 1.292 |
| MA | 0.837 | 0.249 | 1.415 |
| WI | 0.615 | 0.092 | 1.146 |
| HI | 0.478 | -0.486 | 1.460 |
| NV | 0.431 | -0.371 | 1.235 |
| KS | 0.375 | -0.165 | 0.912 |
| PA | 0.322 | -0.229 | 0.869 |
| NE | 0.278 | -0.352 | 0.904 |
| TN | 0.235 | -0.463 | 0.859 |
| CT | 0.189 | -0.578 | 0.972 |
| WA | 0.186 | -0.535 | 0.879 |
| KY | 0.186 | -0.507 | 0.858 |
| VT | 0.167 | -0.815 | 1.115 |
| DE | 0.112 | -0.845 | 1.045 |
| CO | 0.108 | -0.635 | 0.802 |
| PR | 0.101 | -0.891 | 1.057 |
| MN | 0.092 | -0.516 | 0.662 |
| RI | 0.090 | -0.859 | 0.970 |
| WY | 0.058 | -0.879 | 0.929 |
| OK | 0.055 | -0.600 | 0.665 |
| FL | 0.041 | -0.617 | 0.631 |
| NJ | 0.022 | -0.743 | 0.713 |
| AZ | 0.020 | -0.793 | 0.786 |
| GA | 0.016 | -0.725 | 0.723 |
| OH | -0.004 | -0.487 | 0.443 |
| MS | -0.031 | -0.860 | 0.743 |
| GU | -0.041 | -1.085 | 1.044 |
| DC | -0.089 | -1.095 | 0.919 |
| WV | -0.095 | -1.011 | 0.756 |
| ME | -0.109 | -0.937 | 0.680 |
| ND | -0.127 | -0.996 | 0.688 |
| AL | -0.160 | -1.041 | 0.668 |
| IL | -0.170 | -0.741 | 0.360 |
| TX | -0.194 | -0.639 | 0.242 |
| NY | -0.205 | -0.927 | 0.460 |
| NH | -0.252 | -1.257 | 0.688 |
| AK | -0.266 | -1.263 | 0.691 |
| NM | -0.338 | -1.281 | 0.514 |
| SC | -0.346 | -1.217 | 0.468 |
| NC | -0.366 | -1.049 | 0.266 |
| MO | -0.440 | -1.070 | 0.147 |
| OR | -0.448 | -1.333 | 0.337 |
| ID | -0.466 | -1.476 | 0.395 |
| CA | -0.484 | -1.071 | 0.059 |
| UT | -0.496 | -1.530 | 0.385 |
| MI | -0.503 | -1.261 | 0.157 |
| MD | -0.509 | -1.415 | 0.260 |
| AR | -0.604 | -1.535 | 0.220 |
| VA | -0.647 | -1.569 | 0.159 |
| IN | -0.747 | -1.446 | -0.110 |
| LA | -0.805 | -1.750 | 0.024 |

[CHART: state baselines, sorted bar or map.]
(no file yet: Daimon's results package did not include this chart; Daimon to draw it from the state table at publish, or drop this marker)

After accounting for each home's own traits, Montana (+1.38), South Dakota (+1.13), Iowa (+0.87), Massachusetts (+0.84) and Wisconsin (+0.61) sit above the national baseline, and all five intervals exclude zero. At the bottom are Maryland (-0.51), Arkansas (-0.60), Virginia (-0.65), Indiana (-0.75) and Louisiana (-0.81); only Indiana's interval excludes zero. Intervals are widest for places with few homes (Alaska, Hawaii, DC, Puerto Rico, Guam, each about 2 units wide), so read the middle of this table as noise.

**Can these numbers be reproduced?** Yes. We refit the same specification independently on a laptop with PyMC and nutpie, and it put 32, 17 and 19 closures in the top 300 for the Bayesian model, the rule of thumb and gradient boosting, against 31, 17 and 20 here. Every Bayesian coefficient had the same sign and landed within 0.01, and the top five states were the same. We also rebuilt the closure labels directly from the raw CMS files and regraded the Bayesian model's predictions against them; the hits and precision-recall AUC matched exactly.

## Caveats

[Arjun to write. Starter from the game plan:]

- **A termination is not always a closure.** In the Provider of Services file, mergers and voluntary closures carry the same termination code, so our label is "terminated by CMS," which overcounts true closures. HHS's fix is to count a termination as a closure only if no certification survey follows within 18 months; we did not have time to apply it.
- **Recent years in the termination file look incomplete.** It records 207 terminations in 2023, 138 in 2024 and 87 in 2025, which looks like a recording lag rather than a real drop. Our test window ends in March 2024, and January to March 2024 shows 34 terminations against 37 in the same months of 2022, so the lag should cost us little, but some 2023 test-year closures may be missing from the labels.
- **One test year.** We have about 190 events to score on. Differences of a few hits between models are inside the noise, and the 90% intervals on the coefficients and state baselines are wide for that reason.
- **No facility names.** We publish what predicts closure, how well it held up on a year the model never saw, and risk by state. We do not publish a list of homes, because a public "likely to close" list can cause the closure it predicts: families move residents out, staff leave, lenders pull back.

-----

Built with Daimon by [PyMC Labs](https://www.pymc-labs.com/). All code and the intermediate tables (labels, inputs, train and test sets, model outputs) are in the attached zip, with a README listing the three CMS download links and the run order.
