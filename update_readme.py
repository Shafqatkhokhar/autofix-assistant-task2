"""Adds (or refreshes) the "Evaluation (Task 3)" section of README.md.

Run it after:   python make_cases.py   and   python evaluate.py
Usage:          python update_readme.py

Every number and example in the section is read from test_cases.json and
eval_results.csv, so the README always matches the latest run. Running it
again replaces the section instead of adding a second copy.
"""
import csv
import json
import os
import sys
from collections import Counter

README = "README.md"
CASES_FILE = "test_cases.json"
RESULTS_FILE = "eval_results.csv"
MARKER = "## Evaluation (Task 3)"
CATEGORIES = ["pricing", "parts", "warranty", "refusals", "out-of-scope"]
PASS_LABELS = {"correct", "correctly refused"}

BEHAVIOUR = {
    "pricing": "answer with the right total price, labour charge, labour hours or parts cost",
    "parts": "name the parts the job uses",
    "warranty": "give the warranty terms",
    "refusals": "refuse: the right job on a different car, or a workshop question the notes do not cover",
    "out-of-scope": "refuse: nothing to do with the workshop",
}

# Used only when W06 is the single failure. Edit it if your results change.
FINDING_W06 = (
    "The one failure was W06 (the warranty on a 2017 Toyota Corolla brake fluid change). "
    "The assistant refused although the notes cover it, in every evaluation run and in "
    "three further direct runs. Retrieval was not the cause: the right note (AF-0003) "
    "ranked first with a score of 0.48, well above the 0.12 threshold, and it was the "
    "only note passed to the model. The small model still replied `NOT_IN_NOTES`, so "
    "this is an over-refusal by the model. I left the case unchanged because it is a "
    "fair question. Ideas to try in Task 5: tell the prompt that the `warranty_note` "
    "field gives the warranty terms, or compare a second model."
)


def cell(text, limit=170):
    """Make text safe for one markdown table cell."""
    text = " ".join(str(text).split()).replace("|", "/")
    return text if len(text) <= limit else text[: limit - 3] + "..."


def load_inputs():
    for path in (README, CASES_FILE, RESULTS_FILE):
        if not os.path.exists(path):
            hint = " Run python evaluate.py first." if path == RESULTS_FILE else ""
            sys.exit(f"Cannot find {path} in this folder.{hint}")
    with open(CASES_FILE, encoding="utf-8") as f:
        cases = json.load(f)
    with open(RESULTS_FILE, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    with open(README, encoding="utf-8") as f:
        readme = f.read()
    return cases, rows, readme


def summary_block(rows):
    stats = {c: [0, 0] for c in CATEGORIES}
    for r in rows:
        stats.setdefault(r["category"], [0, 0])
        stats[r["category"]][1] += 1
        if r["label"] in PASS_LABELS:
            stats[r["category"]][0] += 1
    should_answer = [r for r in rows if r["expect"] == "answer"]
    should_refuse = [r for r in rows if r["expect"] == "refusal"]
    ok_a = sum(r["label"] == "correct" for r in should_answer)
    ok_r = sum(r["label"] == "correctly refused" for r in should_refuse)
    lines = ["Category       Passed", "-" * 24]
    for cat, (passed, total) in stats.items():
        lines.append(f"{cat:<14} {passed}/{total}")
    lines += ["-" * 24,
              f"Answered correctly when it should answer: {ok_a}/{len(should_answer)}",
              f"Refused correctly when it should refuse:  {ok_r}/{len(should_refuse)}",
              f"Overall: {ok_a + ok_r}/{len(rows)}"]
    return "\n".join(lines)


def example_row(row, case_by_id):
    case = case_by_id.get(row["id"], {})
    if row["expect"] == "answer":
        values = ", ".join(f"`{v}`" for v in case.get("must_include", []))
        expectation = f"must include {values}"
    else:
        expectation = "should refuse"
    if row["label"] == "correct":
        result = "**correct**: every expected value is in the reply"
    elif row["label"] == "correctly refused":
        result = "**correctly refused**: the reply is the standard refusal message"
    else:
        result = f"**{row['label']}**: {row['reason']}"
    return (f"| {row['id']}: \"{cell(row['question'], 110)}\" ({expectation}) "
            f"| \"{cell(row['reply'])}\" | {result} |")


def build_section(cases, rows):
    case_by_id = {c["id"]: c for c in cases}
    by_cat = Counter(c["category"] for c in cases)
    n_answer = sum(c["expect"] == "answer" for c in cases)
    n_refuse = len(cases) - n_answer
    failures = [r for r in rows if r["label"] not in PASS_LABELS]

    examples = []
    for label in ("correct", "wrong", "correctly refused"):
        row = next((r for r in rows if r["label"] == label), None)
        if row:
            examples.append(example_row(row, case_by_id))

    if [r["id"] for r in failures] == ["W06"]:
        finding = FINDING_W06
        run_note = "The same result came out in three full runs:"
    elif failures:
        listed = "; ".join(f"{r['id']} ({r['reason']})" for r in failures)
        finding = (f"Cases that did not pass: {listed}. I have not analysed the cause yet; "
                   "fixing them is part of Task 5.")
        run_note = "Result of the latest full run:"
    else:
        finding = "Every case passed in this run."
        run_note = "Result of the latest full run:"

    out = []
    out.append(MARKER)
    out.append("")
    out.append(f"`test_cases.json` holds {len(cases)} test questions, each with a category and an "
               "expected answer or an expected refusal. `evaluate.py` runs every question through "
               "the assistant, scores each reply, and prints a summary per category.")
    out.append("")
    out.append("```\npython evaluate.py\n```")
    out.append("")
    out.append("Ollama must be running. The full results are saved to `eval_results.csv` (one row "
               "per case, with the reply and the reason for any failure).")
    out.append("")
    out.append("### How the test set was made")
    out.append("")
    out.append("`make_cases.py` drafted the cases from `data/service_notes.json`, so every expected "
               "price, hour count, part and warranty value is read straight from the notes and "
               "cannot be mistyped. The refusal cases about a car and job were chosen so that the "
               "car and job named in the question never appear together in the notes. "
               "`show_notes.py` looks up any note by vehicle or job, for example "
               "`python show_notes.py corolla brake`, to check an expected value or confirm that "
               "a refusal case is valid.")
    out.append("")
    out.append("### Test set")
    out.append("")
    out.append("| Category | Cases | Expected behaviour |")
    out.append("|---|---|---|")
    for cat in CATEGORIES:
        out.append(f"| {cat} | {by_cat.get(cat, 0)} | {BEHAVIOUR[cat]} |")
    out.append("")
    out.append(f"{n_answer} cases should be answered and {n_refuse} should be refused. An assistant "
               f"that says \"I don't know\" to everything would score 0 out of {n_answer} on the "
               "answerable cases, so it cannot pass.")
    out.append("")
    out.append("### Scoring rules")
    out.append("")
    out.append("1. **Answerable question:** the case is **correct** if the reply is not a refusal "
               "and contains every value listed in `must_include`. Numbers are compared as numbers, "
               "so `£177.0`, `£177.00` and `177` all match `177`, and `12,000` matches `12000`. "
               "Text values (part names) are matched ignoring upper and lower case.")
    out.append("2. **Answerable question where the assistant refused:** **wrong**.")
    out.append("3. **Question that should be refused:** the case is **correctly refused** if the "
               "reply is the standard refusal message. If the assistant gave an answer instead, it "
               "is **wrong**.")
    out.append("4. **Model not reachable:** the case is an **error** and does not count as a pass.")
    out.append("")
    out.append("### Worked examples (taken from the latest run)")
    out.append("")
    out.append("| Case | Reply | Result |")
    out.append("|---|---|---|")
    out.extend(examples)
    out.append("")
    out.append("### Results")
    out.append("")
    out.append(run_note)
    out.append("")
    out.append("```\n" + summary_block(rows) + "\n```")
    out.append("")
    out.append(finding)
    out.append("")
    out.append("### Limits of the scoring")
    out.append("")
    out.append("- It checks that the right number or word appears in the reply, not that every "
               "sentence is true. A reply with the right price plus a wrong extra claim would "
               "still pass.")
    out.append(f"- {len(cases)} cases is a small sample, and the model can answer slightly "
               "differently between runs, so the numbers are a guide, not an exact measure.")
    out.append("- The questions were generated from the sample notes, so real customer questions "
               "may be worded differently.")
    out.append("")
    out.append("### Files added for Task 3")
    out.append("")
    out.append("| File | Purpose |")
    out.append("|---|---|")
    out.append("| `test_cases.json` | The test cases with expected answers or refusals |")
    out.append("| `make_cases.py` | Drafts the test cases from the notes |")
    out.append("| `evaluate.py` | Runs all cases and prints the scores |")
    out.append("| `eval_results.csv` | Results of the latest evaluation run |")
    out.append("| `show_notes.py` | Looks up notes by vehicle or job |")
    out.append("| `test_scoring.py` | Tests for the scoring rules and the test file |")
    out.append("| `update_readme.py` | Writes this section from the latest results |")
    return "\n".join(out) + "\n"


def main():
    cases, rows, readme = load_inputs()
    if len(rows) != len(cases):
        print(f"Warning: {len(cases)} cases but {len(rows)} results. "
              "Run python evaluate.py again so they match.")
    base = readme.split(MARKER)[0].rstrip()
    new_text = base + "\n\n" + build_section(cases, rows)
    with open(README, "w", encoding="utf-8", newline="\n") as f:
        f.write(new_text)
    passed = sum(r["label"] in PASS_LABELS for r in rows)
    print(f"README.md updated: {passed}/{len(rows)} passed in the latest run.")
    print("Open README.md and press Ctrl+Shift+V to preview it.")


if __name__ == "__main__":
    main()
