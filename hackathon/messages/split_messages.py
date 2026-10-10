"""Split daimon-messages.md into one paste-ready file per message.

Usage: python3 hackathon/messages/split_messages.py
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "daimon-messages.md"
OUT = Path(__file__).resolve().parent

NAMES = {
    "01": "01-registration.txt",
    "02": "02-briefing.txt",
    "03": "03-thread-b.txt",
    "05": "05-model-fit.txt",
    "06": "06-results-package.txt",
    "07": "07-publish.txt",
    "08": "08-submission.txt",
}
STALLS = {
    "Clarifying question": "stall-clarifying-question.txt",
    "Slow sampling": "stall-slow-sampling.txt",
    "Download failed": "stall-download-failed.txt",
}


def sections(text):
    parts = re.split(r"^## (.+)$", text, flags=re.M)
    return {parts[i].strip(): parts[i + 1].strip("\n") for i in range(1, len(parts), 2)}


def main():
    secs = sections(SRC.read_text())
    for heading, body in secs.items():
        num = heading.split()[0]
        if num in NAMES:
            (OUT / NAMES[num]).write_text(body.strip() + "\n")

    fit = (OUT / NAMES["05"]).read_text()
    lines = [l for l in fit.splitlines() if not l.startswith("Model 3, gradient boosting")]
    assert len(lines) == len(fit.splitlines()) - 1, "gradient boosting line not found exactly once"
    no_gbm = "\n".join(lines) + "\n"
    for old, new in [
        ("fit three models", "fit two models"),
        ("score all three", "score both"),
        ("Scoring, all three", "Scoring, both"),
    ]:
        assert old in no_gbm, f"expected wording not found: {old!r}"
        no_gbm = no_gbm.replace(old, new)
    assert "three" not in no_gbm, "leftover 'three' in 05b"
    (OUT / "05b-model-fit-no-gbm.txt").write_text(no_gbm)

    # 1:30-deadline variants of 06 and 08 to match 05b. "three CMS download
    # links" in 08 is about data sources, not models, and stays.
    for src, dst, swaps in [
        ("06", "06b-results-package-two-models.txt",
         [("The three-model comparison table", "The two-model comparison table")]),
        ("08", "08b-submission-two-models.txt",
         [("Three models (a rule of thumb, a Bayesian logistic regression in PyMC, gradient boosting)",
           "Two models (a rule of thumb and a Bayesian logistic regression in PyMC)")]),
    ]:
        text = (OUT / NAMES[src]).read_text()
        for old, new in swaps:
            assert old in text, f"expected wording not found in {src}: {old!r}"
            text = text.replace(old, new)
        assert not re.search(r"three.model|boosting", text, re.I), f"leftover model wording in {dst}"
        (OUT / dst).write_text(text)

    stall = secs["Stall messages"]
    for label, fname in STALLS.items():
        m = re.search(rf"^{label}:\n(.+)$", stall, flags=re.M)
        assert m, f"stall message not found: {label}"
        (OUT / fname).write_text(m.group(1).strip() + "\n")


if __name__ == "__main__":
    main()
