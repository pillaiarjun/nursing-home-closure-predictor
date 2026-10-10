# Demo: results half (Soham, last 2.5 minutes)

Arjun covers the question, the data and the forward test. Pick up from "we trained on 2022 homes and scored on 2023 homes." `[FILL: auto.*]` markers are filled by `fill_results.py`; the others are yours to say in your own words. No facility names.

## 1. The finding (0:00 to 0:30)

- One sentence: [FILL: the finding sentence from the post]
- Of the [FILL: auto.test_positives] homes that closed in the 2023 test year, our Bayesian model put [FILL: auto.bayes_hits] in its 300 riskiest homes. Chance alone would put about [FILL: auto.chance_hits] there.

## 2. The model table (0:30 to 1:00)

- Rule of thumb, emptiest homes first: [FILL: auto.rule_hits] hits in the top 300 ([FILL: auto.rule_recall] of all closures).
- Bayesian logistic regression: [FILL: auto.bayes_hits] hits ([FILL: auto.bayes_recall]), PR-AUC [FILL: auto.bayes_prauc].
- Gradient boosting: [FILL: auto.gbm_hits] hits ([FILL: auto.gbm_recall]).
- Say whether the fitted models beat the occupancy rule, and by how much. With about 190 closures, a few hits either way is noise.

## 3. Are the probabilities honest? Calibration (1:00 to 1:30)

- Most homes sit in the lowest band: [FILL: auto.calib_low].
- Riskiest band: [FILL: auto.calib_high].
- The point: we give a probability with an interval, not just a ranking, and you can check it.

## 4. What predicted closure (1:30 to 2:00)

- Strongest inputs, on the standardized scale: [FILL: auto.top_coefs]
- Intervals that cross zero: [FILL: auto.weak_coefs]
- Say it plainly: emptier homes, … (read the signs off the line above).

## 5. Risk by state (2:00 to 2:30)

- Above the national baseline after accounting for the home-level inputs: [FILL: auto.states_high]
- Below it: [FILL: auto.states_low]
- Close: the post, code and data are public, and the README lists the three CMS downloads. We publish what predicts closure, never a list of homes.
