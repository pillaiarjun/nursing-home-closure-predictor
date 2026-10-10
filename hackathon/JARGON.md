# Jargon in our blog post, in plain English

Every term in the post, explained with our own project as the example. If a judge says a word you don't recognise, it's probably here.

## The data

| Term | What it means | In our project |
|---|---|---|
| **CMS** | Centers for Medicare & Medicaid Services, the federal agency that certifies and pays nursing homes. | Both of our datasets come from CMS. |
| **Care Compare** | CMS's public website rating every nursing home. It publishes a monthly data download, and old copies are archived. | Our "snapshots" are the January 2022 and January 2023 downloads. |
| **Snapshot** | A frozen copy of the data as it looked on one date. | We predict only from what was public in January, so the model can't peek at later information. |
| **Provider of Services (POS) file** | A CMS file listing every certified provider, with whether and when it was terminated. | This is where our closure labels come from. |
| **CCN** | CMS Certification Number, a 6-character ID for each home. Treat it like a home's Social Security number. | We join the two files on CCN, and 99.7% match. Keep the leading zeros: "015009" is not 15009. |
| **Termination** | CMS ends a home's Medicare/Medicaid participation. Code `00` means still active. | Our label is "terminated", which usually means closed. Mergers get the same code, though, so we slightly overcount closures. |
| **Special Focus Facility (SFF)** | CMS's watch list of homes with persistently poor inspection results. An "SFF candidate" is on the shortlist for it. | This is our strongest predictor: about 2.3 times the odds of closing. |
| **Occupancy** | Average residents per day divided by certified beds. | A 100-bed home with 60 residents is 60% full. Emptier homes close more. |
| **Certified beds** | How many beds CMS has approved the home for, so a measure of size. | Bigger homes close less. |
| **Nurse staffing hours per resident per day** | Total nurse hours divided by residents. | It shows no clear signal once size, occupancy and SFF status are in the model. |
| **Staff turnover** | The share of nursing staff who left during the year. CMS only started publishing it in 2022. | It's missing for about one home in six. |
| **Change of ownership** | The home was sold or changed operators in the last 12 months. | Too rare to read in one year of data. |
| **Recording lag** | Recent closures haven't all been entered into the file yet. | Terminations "drop" from 207 to 138 to 87 in recent years. That's mostly lag, not fewer closures. |

## How we set up the test

| Term | What it means | In our project |
|---|---|---|
| **Label** | The answer the model is trying to predict, here 1 for closed and 0 for not. | 1 if CMS terminated the home between April 1 and March 31 of the next year. |
| **Train / test** | Train is the data the model learns from. Test is new data it is graded on. | Train on 2022 homes and test on 2023 homes. |
| **Forward test** (out-of-time test) | Test on a *later* time period than you trained on. That's the honest way to check a prediction. | It answers "would this have worked in real life last year?" |
| **Leakage** ("letting the model cheat") | Information about the answer sneaking into the inputs. | Why we skip January to March: a home closing in February was already falling apart in January. |
| **Base rate** | How often the outcome happens anyway. | 1.3% of homes closed in the test year, so 190 of 14,940. |
| **Rare event** | An outcome that almost never happens, so "accuracy" is useless. | Saying "no home closes" is 98.7% accurate and completely worthless. |

## The models

| Term | What it means | In our project |
|---|---|---|
| **Rule of thumb** (heuristic, baseline) | A simple rule with no learning, the bar any model has to beat. | Rank homes by occupancy, emptiest first. |
| **Logistic regression** | A model that turns a weighted sum of traits into a probability between 0% and 100%. It's the standard tool for yes/no outcomes. | Closed or not closed. |
| **Bayesian** | Instead of one best-guess number per weight, you get a *range* of plausible values, starting from a sensible prior guess. | "Occupancy weight is between −0.67 and −0.43", not just "−0.55". |
| **PyMC** | The Python library for Bayesian models, made by PyMC Labs. | The tool, not the model. "We built a Bayesian logistic regression in PyMC." |
| **Prior** | What you assume before seeing data. | Each weight starts near zero ("probably no effect"), and the baseline starts at the 1.4% closure rate. |
| **Posterior** | What you believe after seeing the data, given as a range. | Every number with a 90% interval in the post is a posterior. |
| **90% interval** (credible interval) | The model is 90% sure the true value is in this range. | If the range crosses zero, we can't tell whether that trait raises or lowers risk. |
| **Hierarchical / state baseline** (partial pooling) | Each state gets its own starting risk, pulled toward the national average. Small states get pulled more. | Wyoming's few homes don't produce a crazy estimate. Texas's thousand-plus mostly keep their own number. |
| **Gradient boosting** | A popular machine-learning method that builds hundreds of small decision trees. It's strong at ranking but gives no uncertainty ranges. | Our comparison model. It caught 20, against the Bayesian model's 31. |
| **Coefficient / weight** | How much one trait pushes risk up (+) or down (−). | Special Focus +0.85, beds −0.78, occupancy −0.55, fines +0.26. |
| **Standardized** | Rescaled so "1 unit" means one typical spread (standard deviation). That makes traits comparable. | Beds −0.78 means a home one typical step bigger has about half the odds of closing. |
| **Log-transformed** | Taking the log so huge values (like $500,000 fines) don't dominate. | Applied to beds and fines. |
| **Odds** | Probability ÷ (1 − probability). At small risks, odds ≈ probability. | "2.3 times the odds" ≈ "about 2.3 times as likely" for rare events like closure. |
| **Median imputation + missing flag** | Fill a blank with the typical value, *and* add a yes/no column saying it was blank. | Homes that later closed were about twice as likely to have gaps, so the gap itself is a signal. |

## Checking the sampler (the Bayesian engine)

| Term | What it means | In our project |
|---|---|---|
| **MCMC / sampler** | How PyMC finds the posterior: it takes thousands of random steps through the possible weight values. | We used the nutpie sampler and took 2,000 draws. |
| **Chains** | Several independent runs of the sampler. If they agree, you can trust them. | 4 chains of 500 draws each. |
| **r-hat** | Checks whether the chains agree. 1.00 is perfect; above 1.01 means don't trust it. | 1.0. |
| **Divergences** | Warnings that the sampler got stuck somewhere tricky. You want 0. | 0. |

## How we scored the models

| Term | What it means | In our project |
|---|---|---|
| **Top 300 / hits** | Take the 300 homes the model calls riskiest (2% of homes) and count how many really closed. | Bayesian 31, gradient boosting 20, rule of thumb 17. |
| **Chance** | What random picking would get: 300 × 1.3% ≈ 4. | 31 is about 8 times chance. |
| **Recall** | The share of *all* closures caught in the top 300. | 31 of 190 = 16%. It's honest to say most closures are still missed. |
| **Precision** | The share of your 300 picks that closed. | 31 of 300 = about 10%, against 1.3% by chance. |
| **PR-AUC** | One number summarising precision and recall across every cutoff, not just 300. Chance equals the base rate. | 0.063 for the Bayesian model, against 0.013 by chance, 0.037 for the rule of thumb and 0.046 for gradient boosting. |
| **Calibration** | Whether the probabilities mean what they say: homes given 6% should close about 6% of the time. | The riskiest tenth was predicted at 6.0%, and 5.7% actually closed. |
| **Tenths (deciles)** | Sort homes by predicted risk and cut them into 10 equal groups. | 1,494 homes per group. |
| **Association vs causation** | "Goes together with" isn't the same as "causes". | Being on the SFF list goes with closing. It doesn't mean the list causes closures. |

## Questions a judge might ask, with short answers

1. **"Why Bayesian instead of just gradient boosting?"** It ranked better here (31 vs 20 hits). It also gives every home an honest probability with a range, plus fair risk estimates for small states. Gradient boosting gives neither.
2. **"Why skip January to March?"** Homes closing in those months were already closing when the snapshot was taken. Counting them would let the model "predict" closures it could basically see.
3. **"Is 16% recall good?"** It's 8 times chance and nearly double the simple rule. It's a screening list for inspectors and ombudsmen, not a crystal ball.
4. **"Why not name the riskiest homes?"** A public "likely to close" list could cause the closures it predicts: families move residents out, staff leave, lenders pull back.
5. **"How do you know it's not a fluke?"** It's tested on a later year it never saw. Soham independently rebuilt everything and got 32 hits against Daimon's 31. The sampler checks are clean. Every count matched our hand checks.
