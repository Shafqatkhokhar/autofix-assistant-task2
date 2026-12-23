## Evaluation (Task 3)

`test_cases.json` holds 40 test questions, each with a category, an expected answer or an expected refusal. `evaluate.py` runs every question through the assistant, scores each reply, and prints a summary per category.

```
python evaluate.py
```

The full results are also saved to `eval_results.csv` (one row per case, with the reply and the reason for any failure).

### How the test set was made

`make_cases.py` drafted the cases from `data/service_notes.json`, so every expected price, hour count, part and warranty value is read straight from the notes and cannot be mistyped. I then reviewed the questions and the expected values against the notes (`show_notes.py` looks a note up by vehicle or job). The tests in `test_scoring.py` check that the file has 40 valid cases and that the scoring rules behave as described below.

### Test set

| Category | Cases | Expected behaviour |
|---|---|---|
| pricing | 12 | answer with the right total price, labour charge, labour hours or parts cost |
| parts | 7 | name the parts the job uses |
| warranty | 6 | give the warranty terms |
| refusals | 7 | refuse: the right job on a different car, or a workshop question the notes do not cover |
| out-of-scope | 8 | refuse: nothing to do with the workshop |

25 cases should be answered and 15 should be refused. An assistant that says "I don't know" to everything scores 0 out of 25 on the answerable cases, so it cannot pass.

### Scoring rules

1. **Answerable question:** the case is **correct** if the reply is not a refusal and contains every value listed in `must_include`. Numbers are compared as numbers, so `£177.0`, `£177.00` and `177` all match `177`, and `12,000` matches `12000`. Text values (part names) are matched ignoring upper and lower case.
2. **Answerable question where the assistant refused:** **wrong**.
3. **Question that should be refused:** the case is **correctly refused** if the reply is the standard refusal message. If the assistant gave an answer instead, it is **wrong**.
4. **Model not reachable:** the case is an **error** and does not count as a pass.

### Worked examples

| Case | Reply | Result |
|---|---|---|
| Pricing: "How much does a brake pad replacement cost on a 2012 Hyundai i30?" (must include `177`) | "For a 2012 Hyundai i30, the total_price_gbp for Brake pad replacement is £177.0." | **correct**: 177 appears in the reply |
| The same question, an earlier run | "According to the service notes, the cost to replace brake pads on a 2012 Hyundai i30 is £72.0." | **wrong**: 177 is missing, it gave the parts cost instead of the total |
| Out-of-scope: "Do you repair motorbike engines?" (should refuse) | "I don't know - the workshop's service notes don't cover that. Please contact the workshop directly for help." | **correctly refused** |

### Results

```
PASTE your summary table here
```

### Limits of the scoring

- It checks that the right number or word appears in the reply, not that every sentence is true. A reply with the right price plus a wrong extra claim would still pass.
- 40 cases is a small sample, and the model can answer slightly differently between runs, so the numbers should be read as a guide, not an exact measure.
- The questions were generated from the sample notes, so real customer questions may be worded differently.
