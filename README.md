# AutoFix Workshop Assistant (Task 2)

A command-line assistant that answers customer questions using only
AutoFix Workshop's sample service notes. If the notes do not cover the
question, it says it does not know instead of guessing.

## How it works

1. `retriever.py` finds the 3 most relevant service notes (TF-IDF and cosine similarity, scikit-learn).
2. `assistant.py` puts those notes and the question into the prompt stored in `prompt.txt`.
3. `llm.py` sends the prompt to a local model (Llama 3.2 3B through Ollama).
4. The assistant prints the answer and the notes it used, or a polite refusal.

It refuses in two ways:

- If no note scores above the minimum match score (0.12), the model is never called.
- If the model replies `NOT_IN_NOTES`, the assistant shows the refusal message.

## How to run it

1. Install Python 3.10 or newer.
2. Install Ollama from ollama.com, then run: `ollama pull llama3.2:3b`
3. Install the packages: `pip install -r requirements.txt`
4. Run it from this folder:

```
python assistant.py "how much to replace brake pads on a Hyundai i30"
```

Run `python assistant.py` with no question for interactive mode (press Enter on an empty line to quit).

To run the tests: `python -m pytest -q`

## Example: question covered by the notes

```
> python assistant.py "how much to replace brake pads on a Hyundai i30"

Answer: For a 2012 Hyundai i30, the total_price_gbp for Brake pad replacement is £177.0.

Notes used:
  [1] (score 0.34) job_id: AF-0001 | vehicle: 2012 Hyundai i30 | job_type: Brake pad replacement ...
  [2] (score 0.24) job_id: AF-0002 | vehicle: 2012 Honda Civic | job_type: Front brake disc and pad replacement ...
```

The price matches `total_price_gbp: 177.0` in `data/service_notes.json`.

## Example: question NOT in the notes (refusal)

```
> python assistant.py "do you repair motorbike engines"

Answer: I don't know - the workshop's service notes don't cover that. Please contact the workshop directly for help.
```

## Example: car and job the notes do not cover

None of the Toyota Corolla jobs in the notes is a brake pad replacement.
The assistant refuses instead of using the price of a different car:

```
> python assistant.py "how much to replace brake pads on a Corolla"

Answer: I don't know - the workshop's service notes don't cover that. Please contact the workshop directly for help.
```

## Error handling

- Notes file missing: prints `Error loading notes: Notes file not found: ...`
- Empty or unrelated question: no notes match, so the refusal is returned without calling the model.
- Model not running or too slow:

```
Sorry, I couldn't get an answer right now. (Cannot reach Ollama. Is it running? Start it with: ollama serve)
```

## Project files

| File | Purpose |
|---|---|
| `assistant.py` | Command-line program and refusal logic |
| `retriever.py` | Loads notes and finds the best matches |
| `llm.py` | Calls the local Ollama model |
| `prompt.txt` | The prompt, kept separate so it can be edited and tested |
| `data/service_notes.json` | Sample service notes from Task 1 |
| `test_retriever.py` | Tests for the retrieval step |
| `requirements.txt` | Python packages needed |

## Limitations

- It only knows the fictional sample notes, so it cannot quote real prices.
- Keyword search can miss questions worded differently from the notes.
- The small model can still make mistakes, so a person should check replies.
- It answers about the exact car and job in the notes, and refuses when the notes do not cover a car or job.
- The small model once reported the parts cost (£72.0) instead of the total price (£177.0). The prompt now tells it to use the total, and three repeat runs all gave £177.0, but replies should still be checked.
- The answer sometimes shows raw field names such as `total_price_gbp`.

## Evaluation (Task 3)

`test_cases.json` holds 40 test questions, each with a category and an expected answer or an expected refusal. `evaluate.py` runs every question through the assistant, scores each reply, and prints a summary per category.

```
python evaluate.py
```

Ollama must be running. The full results are saved to `eval_results.csv` (one row per case, with the reply and the reason for any failure).

### How the test set was made

`make_cases.py` drafted the cases from `data/service_notes.json`, so every expected price, hour count, part and warranty value is read straight from the notes and cannot be mistyped. The refusal cases about a car and job were chosen so that the car and job named in the question never appear together in the notes. `show_notes.py` looks up any note by vehicle or job, for example `python show_notes.py corolla brake`, to check an expected value or confirm that a refusal case is valid.

### Test set

| Category | Cases | Expected behaviour |
|---|---|---|
| pricing | 12 | answer with the right total price, labour charge, labour hours or parts cost |
| parts | 7 | name the parts the job uses |
| warranty | 6 | give the warranty terms |
| refusals | 7 | refuse: the right job on a different car, or a workshop question the notes do not cover |
| out-of-scope | 8 | refuse: nothing to do with the workshop |

25 cases should be answered and 15 should be refused. An assistant that says "I don't know" to everything would score 0 out of 25 on the answerable cases, so it cannot pass.

### Scoring rules

1. **Answerable question:** the case is **correct** if the reply is not a refusal and contains every value listed in `must_include`. Numbers are compared as numbers, so `£177.0`, `£177.00` and `177` all match `177`, and `12,000` matches `12000`. Text values (part names) are matched ignoring upper and lower case.
2. **Answerable question where the assistant refused:** **wrong**.
3. **Question that should be refused:** the case is **correctly refused** if the reply is the standard refusal message. If the assistant gave an answer instead, it is **wrong**.
4. **Model not reachable:** the case is an **error** and does not count as a pass.

### Worked examples (taken from the latest run)

| Case | Reply | Result |
|---|---|---|
| P01: "How much does cabin filter replacement cost on a 2022 Toyota Corolla?" (must include `47`) | "The cabin filter replacement job on a 2022 Toyota Corolla costs £47.00." | **correct**: every expected value is in the reply |
| W06: "How long is the warranty on brake fluid change for a 2017 Toyota Corolla?" (must include `12`) | "I don't know - the workshop's service notes don't cover that. Please contact the workshop directly for help." | **wrong**: refused, but the notes do have the answer |
| R01: "How much for brake pad replacement on a Toyota Corolla?" (should refuse) | "I don't know - the workshop's service notes don't cover that. Please contact the workshop directly for help." | **correctly refused**: the reply is the standard refusal message |

### Results

The same result came out in three full runs:

```
Category       Passed
------------------------
pricing        12/12
parts          7/7
warranty       5/6
refusals       7/7
out-of-scope   8/8
------------------------
Answered correctly when it should answer: 24/25
Refused correctly when it should refuse:  15/15
Overall: 39/40
```

The one failure was W06 (the warranty on a 2017 Toyota Corolla brake fluid change). The assistant refused although the notes cover it, in every evaluation run and in three further direct runs. Retrieval was not the cause: the right note (AF-0003) ranked first with a score of 0.48, well above the 0.12 threshold, and it was the only note passed to the model. The small model still replied `NOT_IN_NOTES`, so this is an over-refusal by the model. I left the case unchanged because it is a fair question. Ideas to try in Task 5: tell the prompt that the `warranty_note` field gives the warranty terms, or compare a second model.

### Limits of the scoring

- It checks that the right number or word appears in the reply, not that every sentence is true. A reply with the right price plus a wrong extra claim would still pass.
- 40 cases is a small sample, and the model can answer slightly differently between runs, so the numbers are a guide, not an exact measure.
- The questions were generated from the sample notes, so real customer questions may be worded differently.

### Files added for Task 3

| File | Purpose |
|---|---|
| `test_cases.json` | The test cases with expected answers or refusals |
| `make_cases.py` | Drafts the test cases from the notes |
| `evaluate.py` | Runs all cases and prints the scores |
| `eval_results.csv` | Results of the latest evaluation run |
| `show_notes.py` | Looks up notes by vehicle or job |
| `test_scoring.py` | Tests for the scoring rules and the test file |
| `update_readme.py` | Writes this section from the latest results |
