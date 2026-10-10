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
| ~12:20 | Write the post's Story and Method in the shared doc | none | none |
| ~12:35 | Have the model fit message ready. Check `/billing` shows the $25 credit | none | none |
| ~12:45 | **Handoff 2:** after Arjun says the spot-check is done, post the model fit in Thread A | `messages/05-model-fit.txt` (1:30 deadline: `05b-model-fit-no-gbm.txt`) | `python3 hackathon/checks/compare_daimon_reply.py hackathon/replies/05-model-fit.txt --group fit`. Read max r-hat (≤ 1.01) and divergences (0) by eye. The script skips decimals, so it can't check r-hat. |
| 1:15 | Results package in Thread A, then write Results and the one-sentence finding | `messages/06-results-package.txt` | Save the four tables as CSVs, then run `python3 hackathon/post/fill_results.py --comparison … --calibration … --coefficients … --states …`. It prints chance hits in the top 300. Make sure no facility names appear. |
| 1:35 | **Handoff 3:** finish Results in the shared doc, so both halves are in by 1:35 | none | none |
| 1:40 | Arjun posts the publish message. Soham checks the blog page: tables and charts in place, PyMC Labs link present, no facility names | (Arjun) `messages/07-publish.txt` | none |
| 1:50 | **Handoff 4:** give Arjun the finding sentence and the Thread A link. Arjun posts the submission | (Arjun) `messages/08-submission.txt` | none |
| Demo | Last 2.5 minutes: the results and what they mean | none | none |

Thread A takes one request at a time, so wait for each reply before posting the next message.

## Fallbacks

- **Deadline is 1:30:** post `05b-model-fit-no-gbm.txt` instead of 05, lock results by 12:55, publish by 1:15, submit by 1:25.
- **Coupon hasn't landed:** Daimon had $9.83 this morning. Don't post the model fit until `/billing` shows the $25.
- **Daimon asks a clarifying question:** `messages/stall-clarifying-question.txt`
- **Sampling is too slow:** `messages/stall-slow-sampling.txt`
- **A download failed:** `messages/stall-download-failed.txt`
- **Daimon dies or the credit never lands:** get `train_2022.csv` and `test_2023.csv` from Arjun into `hackathon/data/`, then run:
  ```sh
  .venv/bin/python hackathon/fallback/fit_models.py            # add --no-gbm for the 1:30 variant
  python3 hackathon/post/fill_results.py --dir hackathon/fallback/out
  ```
  `fallback/out/test_predictions.csv` contains CCNs. Never publish it.

## Files

- `messages/`: one paste-ready file per message. `split_messages.py` regenerates them from `daimon-messages.md`, and `check_lengths.py` fails if any is over 1,900 characters.
- `checks/check_thread_b.py`: downloads the two Care Compare zips and reproduces Thread B's counts and blanks from the raw CMS files.
- `checks/compare_daimon_reply.py`: finds which expected handoff numbers appear in a pasted reply, and flags near misses within 5%.
- `fallback/fit_models.py`: a local reproduction of the 05 model fit. `make_synthetic.py` builds fake data for `--smoke` runs.
- `post/`: the post draft and `fill_results.py`.
