# Can public CMS data flag a nursing home closure a year ahead?

PyMC Labs / Daimon hackathon, Track 2. Soham Banerjee and Arjun Pillai.

## Story

Every year about 1% of US nursing homes close, somewhere between 130 and 150 facilities. Federal rules require only 60 days' notice to residents. For a frail resident, two months is very little time to find a new bed, often farther from family, and moving is itself a health risk. Regulators, state ombudsmen and families would all benefit from seeing a closure coming earlier.

CMS already publishes data on every certified nursing home: star ratings, staffing hours, staff turnover, occupancy, fines and ownership. Earlier work has described which homes close: an HHS ASPE brief (2024) found that smaller, emptier, urban homes with fewer Medicare residents were more likely to close, and a JAMA Health Forum study (2026) counted 1,440 closures from 2016 to early 2025. What that work does not do is the forward test. So we asked: using only data that was public in January, can we flag which homes will close in the following twelve months, well before the 60-day notice?

## Method

We used a forward test, so the model never sees the future it is asked to predict.

- **Training year.** Every home in the CMS Care Compare snapshot of January 27, 2022. A home is labeled 1 if CMS recorded its termination between April 1, 2022 and March 31, 2023, else 0. Homes terminated between the snapshot date and March 31 were dropped, because they were already closing and would let the model cheat. That leaves about 15,200 homes, about 206 of them labeled 1 (1.4%). [CONFIRM exact counts from Daimon's train-year join]
- **Test year.** Same rules one year later: the January 2, 2023 snapshot, labeled by terminations from April 1, 2023 through March 31, 2024. About 15,000 homes, about 190 labeled 1 (1.3%). [CONFIRM] Every model is fit on the 2022 homes and scored on the 2023 homes, so the scores show how it does on a year it has never seen.
- **Inputs, all from the January snapshot.** Occupancy (average residents per day divided by certified beds), certified beds, ownership type (for-profit, non-profit, government), overall star rating, total nurse staffing hours per resident per day, total nursing staff turnover, total fines in dollars, whether ownership changed in the prior 12 months, and Special Focus Facility status. The home's state enters the Bayesian model as its own baseline. Beds and fines are log-transformed; occupancy is clipped to [0, 1.2]; continuous inputs are standardized using the training-year mean and spread.
- **Blanks.** Some homes have missing values; in January 2022, 73 lack residents per day, 218 lack an overall rating, 496 lack nurse staffing hours and 2,514 lack staff turnover. We did not drop these homes. Each continuous input is filled with the training-year median, and for staffing hours and turnover we add a separate "was missing" flag, so a home that fails to report staffing can itself be a signal. [FILL: N homes with any missing input, split by label, from Daimon]
- **Three models.**
  1. **Rule of thumb, the bar to beat.** Rank homes by occupancy, emptiest first. No fitting at all.
  2. **Bayesian logistic regression in PyMC, the main model.** Coefficients on the standardized inputs get Normal(0, 1) priors; the intercept is centered on the 1.4% base rate; each state gets its own baseline, partially pooled toward the national one. Four chains, 500 tuning steps and 500 draws each. The output is a closure probability for every home with a 90% interval, not just a ranking.
  3. **Gradient boosting** (scikit-learn HistGradientBoosting, default settings, no tuning). The standard machine-learning comparison.
- **Evaluation.** Because closures are rare, accuracy is meaningless: predicting "nobody closes" is about 99% accurate. Instead we rank all 2023 homes by predicted risk and look at the riskiest 300, about 2% of homes. By chance alone about 4 of them would close. We report (a) how many of the 300 actually closed, (b) what share of all 2023 closures landed in that 300, (c) precision-recall AUC, and (d) for the Bayesian model, calibration: do homes given a 10% chance close about 10% of the time?
- **Convergence checks (Bayesian model).** Largest r-hat [FILL] and [FILL] divergences across 2,000 draws. [Target: r-hat at or below 1.01 and zero divergences.]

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

**Finding:** [ONE SENTENCE. Either: "The Bayesian model put N of the 190 closures in its top 300, against about 4 expected by chance and M for the occupancy rule." Or, if occupancy wins: "A simple occupancy ranking caught as many closures as the fitted models; what the Bayesian model adds is calibrated probabilities and a per-state risk map."]

### How the three models did on the 2023 homes

[TABLE: three-model comparison. Hits in the top 300, recall of 2023 terminations within the top 300, PR-AUC, against the 1.3% base rate.]

[FILL: two or three sentences reading the table. Did any model beat the rule of thumb? By how much?]

### Are the probabilities honest?

[TABLE: calibration, 10 bins of predicted probability: mean predicted vs observed closure rate, count per bin.]

[CHART: calibration plot, predicted vs observed with a 45-degree line.]

[FILL: one or two sentences. Where does the model over- or under-predict? Are the high-risk bins thin?]

### What predicts closure

[TABLE: Bayesian coefficients, posterior means with 90% intervals, standardized scale.]

[FILL: Daimon's plain-English paragraph on which inputs mattered most and in which direction. Expect occupancy, size and staffing to lead; say which intervals exclude zero and which do not.]

### Risk by state

[TABLE: state baselines with 90% intervals, sorted.]

[CHART: state baselines, sorted bar or map.]

[FILL: one or two sentences. Which states sit above and below the national baseline after accounting for the home-level inputs? Keep it descriptive; the intervals will be wide for small states.]

## Caveats

- **A termination is not always a closure.** CMS gives mergers and voluntary closures the same termination code (HHS, 2024), so our label, "terminated by CMS," overcounts true closures. HHS's fix, counting a termination only if no inspection follows within 18 months, didn't fit in a two-hour build.
- **Recent years look undercounted.** The file shows 207 terminations in 2023, 138 in 2024 and 87 in 2025, most likely because recent closures haven't all been recorded yet. Most of the drop falls after our test window, in April to December 2024 (104, against 157 a year earlier). But January to March 2024, the window's last three months, has 34, below the 50 a year earlier, so the test year may be missing a few closures.
- **What the model leans on is not what causes closure.** Size, occupancy and state move together, so the coefficients show which traits the model relies on, not independent causes.
- **One test year.** We have about 190 events to score on. Differences of a few hits between models are inside the noise, and the 90% intervals on the coefficients and state baselines are wide for that reason.
- **No facility names.** We publish what predicts closure, how well it held up on a year the model never saw, and risk by state. We do not publish a list of homes, because a public "likely to close" list can cause the closure it predicts: families move residents out, staff leave, lenders pull back.

-----

Built with Daimon by [PyMC Labs](https://www.pymc-labs.com/). All code and the intermediate tables (labels, inputs, train and test sets, model outputs) are in the attached zip, with a README listing the three CMS download links and the run order.
