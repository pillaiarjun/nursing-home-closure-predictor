# Soham's half: hackathon runbook

PyMC Labs / Daimon hackathon, Sat Oct 10, 2026. Team **Closure Predictors** (Soham Banerjee, Arjun Pillai), Track 2: can public CMS data flag a nursing home closure a year ahead?

Arjun owns the data (raw CMS files to trusted tables). Soham owns the models (tables to findings). All analysis runs through Daimon in Discord. This folder makes Soham's messages paste-ready and lets Soham check Daimon's numbers independently.

**Pasting into Discord:** paste the file's text, then delete `@Daimon`, retype it and pick Daimon from the list, or Daimon ignores the message. Paste each Daimon reply into `hackathon/replies/<step>.txt` and run the check listed for that step. **If a number is off, stop before posting the next message.**

## Setup (once, on the laptop)

```sh
python3 -m venv .venv
.venv/bin/pip install --only-binary llvmlite,numba -r hackathon/requirements.txt
python3 hackathon/messages/check_lengths.py      # every message under 1,900 chars
```

On an Intel Mac, llvmlite has no wheel newer than 0.44, so the requirements pin numba 0.61.2 and llvmlite 0.44.0.

## Timeline

| Time | Soham does | Paste | Check after the reply |
|---|---|---|---|
| 11:20 | Register in #hackathon-team-registration (not to Daimon) | `messages/01-registration.txt` | none |
| 11:30 | Briefing: ask an organizer | `messages/02-briefing.txt` | none |
| 12:00 | Thread B (inputs) in #general | `messages/03-thread-b.txt` | `python3 hackathon/checks/compare_daimon_reply.py hackathon/replies/03-thread-b.txt --group thread-b`. `checks/check_thread_b.py` has already reproduced every expected number from the raw CMS files (see `checks/check_thread_b.out.txt`). Put the attached CSVs in `hackathon/data/`, then run `.venv/bin/python hackathon/checks/check_inputs_csv.py` to compare them cell by cell with the raw files. **Handoff 1:** tell Arjun Thread B is done. |
| ~12:20 | Write the post's Story and Method in the shared doc. Arjun posts the train and test joins in Thread A | none | Save Daimon's `train_2022.csv` and `test_2023.csv` in `hackathon/data/`, then run `.venv/bin/python hackathon/checks/check_joins.py`. **On PASS:** start the local fit, `hackathon/fallback/run_background.sh local-$(date +%H%M)` (add `--no-gbm` for the 1:30 variant). **On STOP:** tell Arjun which check failed before anything else. |
| ~12:35 | Have the model fit message ready. Check `/billing` shows the $25 credit | none | none |
| ~12:45 | **Handoff 2:** post the model fit in Thread A only after Arjun says the spot-check is done AND `/billing` shows the $25 | `messages/05-model-fit.txt` (1:30 deadline: `05b-model-fit-no-gbm.txt`) | Save the reply as `replies/05-model-fit.txt`, then run `python3 hackathon/checks/compare_daimon_reply.py hackathon/replies/05-model-fit.txt --mode fit`. It needs max r-hat ≤ 1.01, 0 divergences, no model implausibly good (recall > 60% or hits > 120: suspect leakage), and Bayesian hits ≥ 8. On STOP, post the matching stall message or stop. |
| 1:15 | Results package in Thread A, then write Results and the one-sentence finding | `messages/06-results-package.txt` (1:30 variant: `06b-results-package-two-models.txt`) | Save the reply as `replies/06-results-package.txt`, then run (1) `python3 hackathon/checks/compare_daimon_reply.py hackathon/replies/06-results-package.txt --mode results`, (2) `python3 hackathon/checks/compare_fits.py --daimon-reply hackathon/replies/06-results-package.txt --fallback hackathon/fallback/out/<tag>` (check `run.log` ends in DONE first), and (3) `.venv/bin/python hackathon/checks/scan_names.py hackathon/replies/06-results-package.txt hackathon/post/nursing-home-closures-post-draft.md`. Then save the four tables as CSVs and run `python3 hackathon/post/fill_results.py --comparison … --calibration … --coefficients … --states …`. That fills the post's tables and `post/demo-notes-filled.md`, and prints chance hits in the top 300. |
| 1:35 | **Handoff 3:** finish Results in the shared doc, so both halves are in by 1:35. Run `scan_names.py` on the plain-text post Arjun downloads | none | `.venv/bin/python hackathon/checks/scan_names.py <post.txt>` must PASS |
| 1:40 | Arjun posts the publish message. Soham checks the blog page: tables and charts in place, PyMC Labs link present, no facility names | (Arjun) `messages/07-publish.txt` | Save the blog page as HTML, then run `.venv/bin/python hackathon/checks/scan_names.py page.html` |
| 1:50 | **Handoff 4:** give Arjun the finding sentence and the Thread A link. Arjun posts the submission | (Arjun) `messages/08-submission.txt` (1:30 variant: `08b-submission-two-models.txt`) | none |
| Demo | Last 2.5 minutes: the results and what they mean | `post/demo-notes-filled.md` | none |

Thread A takes one request at a time, so wait for each reply before posting the next message.

## Fallbacks

- **Deadline is 1:30:** post `05b-model-fit-no-gbm.txt` instead of 05, lock results by 12:55, publish by 1:15, submit by 1:25.
- **Coupon hasn't landed:** Daimon had $9.83 this morning. Don't post the model fit until `/billing` shows the $25.
- **Daimon asks a clarifying question:** `messages/stall-clarifying-question.txt`
- **Sampling is too slow:** `messages/stall-slow-sampling.txt`
- **A download failed:** `messages/stall-download-failed.txt`
- **Daimon dies or the credit never lands:** the background fit started at ~12:20 is already your result. Wait for `DONE` at the end of `hackathon/fallback/out/<tag>/run.log`, then run:
  ```sh
  python3 hackathon/checks/compare_fits.py --fallback hackathon/fallback/out/<tag>     # works without Daimon
  python3 hackathon/post/fill_results.py --dir hackathon/fallback/out/<tag>
  ```
  `test_predictions.csv` in that folder contains CCNs. Never publish it.

## Files

- `messages/`: one paste-ready file per message, plus the 1:30 variants 05b, 06b and 08b. `split_messages.py` regenerates them from `daimon-messages.md`, and `check_lengths.py` fails if any is over 1,900 characters.
- `checks/check_thread_b.py`: downloads the two Care Compare zips and reproduces Thread B's counts and blanks from the raw CMS files.
- `checks/check_inputs_csv.py`: compares Daimon's inputs CSVs cell by cell with the raw files.
- `checks/check_joins.py`: rebuilds the labels from the POS Q2 2026 file and checks the train and test joins: counts, leakage, leftover columns, schema, cross-year. `--write-reference DIR` writes our own rebuilt joins.
- `checks/compare_daimon_reply.py`: in numbers mode (the default), finds the expected handoff numbers in a reply. `--mode fit` and `--mode results` check r-hat, divergences and per-model hits.
- `checks/compare_fits.py`: puts Daimon's results next to the fallback's. It flags any sign disagreement and any hit count that differs by more than 10.
- `checks/scan_names.py`: checks a reply, the post or the blog HTML for facility names and CCNs.
- `fallback/fit_models.py`: a local reproduction of the 05 model fit. `run_background.sh TAG` runs the full fit under nice/nohup. `make_synthetic.py` builds fake data for `--smoke` runs.
- `post/`: the post draft, `demo_notes.md`, and `fill_results.py`, which fills both from the four result CSVs.
