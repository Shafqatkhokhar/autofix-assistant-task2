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