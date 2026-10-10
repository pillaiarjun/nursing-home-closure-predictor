# Demo: results half (Soham, last 2.5 minutes)

Pick up from Arjun's "we trained on 2022 homes and scored on 2023 homes." No facility names.

## 1. The finding (0:00 to 0:30)

Using only public CMS data, our Bayesian model put **31** of the **190** homes that closed in its **300** riskiest picks. Chance alone would put about **4** there, so that's roughly **eight times** chance, and nearly double a simple occupancy ranking.

## 2. The model table (0:30 to 1:00)

- Rule of thumb, emptiest homes first: **17** hits.
- Gradient boosting: **20** hits.
- Bayesian model in PyMC: **31** hits, best on every measure.
- Honest limit: even the best model catches only **16%** of closures in its top 300. It's a screening signal, not a crystal ball.

## 3. Are the probabilities honest? (1:00 to 1:30)

- We sorted homes into ten equal groups by predicted risk.
- Riskiest group: predicted **6.0%**, actually closed **5.7%**.
- Every group tracks closely. So beyond a ranking, the model gives a probability you can trust and check.

## 4. What predicted closure (1:30 to 2:00)

- Special Focus Facility status, CMS's flag for persistently poor care, is the strongest signal: about **2.3 times** the odds of closing.
- Bigger homes and fuller homes are safer: size **−0.78**, occupancy **−0.55**.
- More fines, a bit more risk: **+0.26**.
- Staffing, turnover, star rating and ownership: no clear signal once those are in.
- These are associations, not causes.

## 5. Risk by state (2:00 to 2:30)

- After accounting for each home's traits, **Montana**, **South Dakota**, **Iowa**, **Massachusetts** and **Wisconsin** sit clearly above the national baseline.
- Small states have wide intervals, so we don't over-read the middle.
- We checked ourselves: an independent refit got **32** hits against **31**, with the same signs.
- Everything is public. We publish what predicts closure, never a list of homes.
