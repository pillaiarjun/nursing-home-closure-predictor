# Can public CMS data flag a nursing home closure a year ahead?

PyMC Labs / Daimon hackathon, Track 2. Soham Banerjee and Arjun Pillai.

## Story

Every year about 1% of US nursing homes close, somewhere between 130 and 150 facilities. Federal rules require only 60 days' notice to residents. For a frail resident, two months is very little time to find a new bed, often farther from family, and moving is itself a health risk. Regulators, state ombudsmen and families would all benefit from seeing a closure coming earlier.

CMS already publishes data on every certified nursing home: star ratings, staffing hours, staff turnover, occupancy, fines and ownership. Earlier work has described which homes close: an HHS ASPE brief (2024) found that smaller, emptier, urban homes with fewer Medicare residents were more likely to close, and a JAMA Health Forum study (2026) counted 1,440 closures from 2016 to early 2025. What that work does not do is the forward test. So we asked: using only data that was public in January, can we flag which homes will close in the following twelve months, well before the 60-day notice?

## Method

We used a forward test, so the model never sees the future it is asked to predict.

- **Training year.** Every home in the CMS Care Compare snapshot of January 27, 2022. A home is labeled 1 if CMS recorded its termination between April 1, 2022 and March 31, 2023, else 0. Homes terminated between the snapshot date and March 31 were dropped, because they were already closing and would let the model cheat. We also dropped homes with no match in the termination file and homes CMS had terminated before the snapshot date. That leaves 15,107 homes, 206 of them labeled 1 (1.4%).
- **Test year.** Same rules one year later: the January 2, 2023 snapshot, labeled by terminations from April 1, 2023 through March 31, 2024. That leaves 14,940 homes, 190 of them labeled 1 (1.3%). Every model is fit on the 2022 homes and scored on the 2023 homes, so the scores show how it does on a year it has never seen.
- **Inputs, all from the January snapshot.** Occupancy (average residents per day divided by certified beds), certified beds, ownership type (for-profit, non-profit, government), overall star rating, total nurse staffing hours per resident per day, total nursing staff turnover, total fines in dollars, whether ownership changed in the prior 12 months, and Special Focus Facility status. The home's state enters the Bayesian model as its own baseline. Beds and fines are log-transformed; occupancy is clipped to [0, 1.2]; continuous inputs are standardized using the training-year mean and spread.
- **Blanks.** Some homes have missing values; in January 2022, 73 lack residents per day, 218 lack an overall rating, 496 lack nurse staffing hours and 2,514 lack staff turnover. We did not drop these homes. Each continuous input is filled with the training-year median, and for staffing hours and turnover we add a separate "was missing" flag, so a home that fails to report staffing can itself be a signal. About one home in six has at least one gap, and homes that went on to close were about twice as likely to have one.
- **Three models.**
  1. **Rule of thumb, the bar to beat.** Rank homes by occupancy, emptiest first. No fitting at all.
  2. **Bayesian logistic regression in PyMC, the main model.** Coefficients on the standardized inputs get Normal(0, 1) priors; the intercept is centered on the 1.4% base rate; each state gets its own baseline, partially pooled toward the national one. Four chains, 500 tuning steps and 500 draws each. The output is a closure probability for every home with a 90% interval, not just a ranking.
  3. **Gradient boosting** (scikit-learn HistGradientBoosting, default settings, no tuning). The standard machine-learning comparison.
- **Evaluation.** Because closures are rare, accuracy is meaningless: predicting "nobody closes" is about 99% accurate. Instead we rank all 2023 homes by predicted risk and look at the riskiest 300, about 2% of homes. By chance alone about 4 of them would close. We report (a) how many of the 300 actually closed, (b) what share of all 2023 closures landed in that 300, (c) precision-recall AUC, and (d) for the Bayesian model, calibration: do homes given a 10% chance close about 10% of the time?
- **Convergence checks (Bayesian model).** Largest r-hat 1.0 and 0 divergences across 2,000 draws (4 chains of 500, sampled with nutpie in about 15 seconds).

## Data

Everything comes from free CMS downloads, so anyone can rerun it.

- **Which homes closed, and when:** the CMS Provider of Services file (Q2 2026). It records whether each Medicare- or Medicaid-certified nursing home was terminated, and on what date.
- **What each home looked like beforehand:** Care Compare snapshots from January 27, 2022 and January 2, 2023. The columns we use are the same in both years.

The files join on the CMS Certification Number: 15,197 of the 15,238 homes in the January 2022 snapshot (99.7%) and 15,075 of the 15,107 in January 2023 (99.8%) match the termination file. We drop the unmatched homes, the homes already closing in the months right after each snapshot, and homes CMS had terminated before the snapshot date (61 in 2022, 87 in 2023). Those last ones still appear in the snapshot, but they were no longer at risk of closing. That leaves:

| | Homes | Closed in the next year | Rate |
|---|---|---|---|
| Train: January 2022 traits, closures April 2022 to March 2023 | 15,107 | 206 | 1.4% |
| Test: January 2023 traits, closures April 2023 to March 2024 | 14,940 | 190 | 1.3% |

We checked five homes by hand against the raw CMS files, and every label matched. Those five also show why one number isn't enough: the three that closed were 36%, 57% and 74% full, and one that stayed open was 49% full.

All three files are public downloads from data.cms.gov; the links and run order are in the README of the attached code and data.

## Results

**Finding:** The Bayesian model put 31 of the 190 closures in its top 300, against about 4 expected by chance and 17 for the occupancy rule.

### How the three models did on the 2023 homes

| Model | Closures in its top 300 | Share of all 190 closures | PR-AUC |
|---|---|---|---|
| Chance | about 4 | 2.0% | 0.013 |
| 1. Rule of thumb (emptiest first) | 17 | 8.9% | 0.037 |
| **2. Bayesian logistic regression (PyMC)** | **31** | **16.3%** | **0.063** |
| 3. Gradient boosting | 20 | 10.5% | 0.046 |

[CHART: chart1_top300_hits.png]

Every model beats chance, and the Bayesian model beats both others on every measure: about 8 times chance, nearly twice the occupancy rule, and half again as many closures as gradient boosting. That is still a hard problem. No model catches even a fifth of the year's closures in its top 300, so a list like this would point inspectors at the riskiest homes, not predict every closure.

### Are the probabilities honest?

Yes, closely. We split the 2023 homes into ten equal groups by predicted risk. In the riskiest tenth, the model predicted a 6.0% closure rate on average and 5.7% closed (85 of 1,494 homes). In the eighth tenth it predicted 2.2% and 2.4% closed (36 of 1,494). In the safest tenth it predicted 0.13% and one home closed. The full ten-group table is in the attached code and data.

### What predicts closure

| Trait (from the January snapshot) | Bayesian weight, 90% interval | What it means |
|---|---|---|
| Special Focus Facility or candidate | +0.85 (0.37 to 1.30) | About 2.3 times the odds of closing |
| Certified beds (log, standardized) | −0.78 (−0.91 to −0.66) | Bigger homes close less |
| Occupancy (standardized) | −0.55 (−0.67 to −0.43) | Fuller homes close less |
| Total fines (log, standardized) | +0.26 (0.12 to 0.42) | More fines, somewhat more risk |
| Ownership changed in the last 12 months | interval −1.29 to 0.57 | Too few changes to read |

[CHART: chart2_forest_coefficients.png]

The strongest signal is CMS's own Special Focus list of persistently poor performers. Size and occupancy come next and point the same way as the HHS finding: smaller, emptier homes are more likely to close. Fines add a smaller but real signal. Ownership type, nurse staffing, staff turnover and star rating all have intervals that cross zero, so none of them is a reliable signal on its own once the others are in the model.

### Risk by state

After accounting for each home's own traits, Montana (+1.38, 90% interval 0.70 to 2.05) and South Dakota (+1.13, 0.39 to 1.84) have the highest baselines, and Louisiana (−0.81, −1.75 to 0.02) and Indiana (−0.75, −1.45 to −0.11) the lowest. These are shifts in log-odds from the national baseline, and the intervals are wide for states with few homes. The full table for all 53 states and territories is in the attached code and data.

## Caveats

- **A termination is not always a closure.** CMS gives mergers and voluntary closures the same termination code (HHS, 2024), so our label, "terminated by CMS," overcounts true closures. HHS's fix, counting a termination only if no inspection follows within 18 months, didn't fit in a two-hour build.
- **Recent years look undercounted.** The file shows 207 terminations in 2023, 138 in 2024 and 87 in 2025, most likely because recent closures haven't all been recorded yet. Most of the drop falls after our test window, in April to December 2024 (104, against 157 a year earlier). But January to March 2024, the window's last three months, has 34, below the 50 a year earlier, so the test year may be missing a few closures.
- **What the model leans on is not what causes closure.** Size, occupancy and state move together, so the coefficients show which traits the model relies on, not independent causes.
- **One test year.** We have about 190 events to score on. Differences of a few hits between models are inside the noise, and the 90% intervals on the coefficients and state baselines are wide for that reason.
- **No facility names.** We publish what predicts closure, how well it held up on a year the model never saw, and risk by state. We do not publish a list of homes, because a public "likely to close" list can cause the closure it predicts: families move residents out, staff leave, lenders pull back.

-----

Built with Daimon by [PyMC Labs](https://www.pymc-labs.com/). All code and the intermediate tables (labels, inputs, train and test sets, model outputs) are in the attached zip, with a README listing the three CMS download links and the run order.
