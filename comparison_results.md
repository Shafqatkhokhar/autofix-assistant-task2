# Model comparison (2026-12-25, 40 cases)

| Measure | local | groq |
|---|---|---|
| Model | llama3.2:3b | openai/gpt-oss-20b |
| Accuracy | 39/40 (97.5%) | 40/40 (100.0%) |
| Refusal rate | 40.0% | 37.5% |
| Errors | 0 | 0 |
| Avg input tokens per reply | 371 | 404 |
| Avg output tokens per reply | 18 | 34 |
| Est. cost per reply (USD) | $0.000000 | $0.000040 |
| Avg seconds per model call | 20.12 | 1.27 |

Expected refusal rate: 37.5%

Price sources:
- local: Ollama on own PC: no API fee (electricity and hardware not counted)
- groq: https://console.groq.com/docs/models (paid list price)
