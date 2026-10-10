# Demo: results half (Soham, last 2.5 minutes)

Arjun covers the question, the data and the forward test. Pick up from "we trained on 2022 homes and scored on 2023 homes." `[FILL: auto.*]` markers are filled by `fill_results.py`; the others are yours to say in your own words. No facility names.

## 1. The finding (0:00 to 0:30)

- One sentence: [FILL: the finding sentence from the post]
- Of the 190 homes that closed in the 2023 test year, our Bayesian model put 31 in its 300 riskiest homes. Chance alone would put about 4 there.

## 2. The model table (0:30 to 1:00)

- Rule of thumb, emptiest homes first: 17 hits in the top 300 (8.9% of all closures).
- Bayesian logistic regression: 31 hits (16%), PR-AUC 0.063.
- Gradient boosting: 20 hits (10%).
- Say whether the fitted models beat the occupancy rule, and by how much. With about 190 closures, a few hits either way is noise.

## 3. Are the probabilities honest? Calibration (1:00 to 1:30)

- Most homes sit in the lowest band: predicted 0.1%, observed 0.1% across 1,494 homes.
- Riskiest band: predicted 6.0%, observed 5.7% across 1,494 homes.
- The point: we give a probability with an interval, not just a ranking, and you can check it.

## 4. What predicted closure (1:30 to 2:00)

- Strongest inputs, on the standardized scale: Special focus facility (SFF/candidate) +0.85; Log(certified beds) (standardized) -0.78; Occupancy (standardized) -0.55
- Intervals that cross zero: Ownership change in last 12mo, Staffing hours missing (indicator), Ownership: non-profit (vs for-profit), Ownership: government (vs for-profit), Staff turnover (standardized), Overall star rating (standardized), Nurse staffing hours (standardized), Turnover missing (indicator)
- Say it plainly: emptier homes, … (read the signs off the line above).

## 5. Risk by state (2:00 to 2:30)

- Above the national baseline after accounting for the home-level inputs: MT (+1.38), SD (+1.13), IA (+0.87)
- Below it: VA (-0.65), IN (-0.75), LA (-0.81)
- Close: the post, code and data are public, and the README lists the three CMS downloads. We publish what predicts closure, never a list of homes.
