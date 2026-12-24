"""Runs the 40 test cases on both model options and compares them.

Usage: python compare.py            (both)
       python compare.py local      (one)
"""
import csv
import json
import sys
import time
from datetime import date
from types import SimpleNamespace

import llm
from assistant import answer, REFUSAL
from evaluate import CASES_FILE, NOTES_FILE, PASS_LABELS, score_case
from retriever import NoteRetriever, load_notes

# USD per 1M tokens (input, output). Check the source and update the date before submitting.
PRICES = {
    "local": (0.0, 0.0, "Ollama on own PC: no API fee (electricity and hardware not counted)"),
    "groq": (0.075, 0.30, "https://console.groq.com/docs/models (paid list price)"),
}
PAUSE = {"local": 0, "groq": 7}  # seconds between calls, to stay under 10 requests/minute


def run(provider, cases, retriever):
    args = SimpleNamespace(top_k=3, min_score=0.12, prompt="prompt.txt", model=None,
                           host="http://localhost:11434", provider=provider)
    price_in, price_out, _ = PRICES[provider]
    rows = []
    for case in cases:
        llm.LAST_USAGE.clear()
        try:
            reply, _ = answer(case["question"], retriever, args)
            label, reason = score_case(case, reply)
        except llm.LLMError as e:
            reply, label, reason = "", "error", str(e)
        u = dict(llm.LAST_USAGE)
        tin, tout = u.get("tokens_in", 0), u.get("tokens_out", 0)
        rows.append({"provider": provider, "model": llm.MODELS[provider], "id": case["id"],
                     "label": label, "reason": reason, "refused": reply == REFUSAL,
                     "tokens_in": tin, "tokens_out": tout,
                     "cost_usd": (tin * price_in + tout * price_out) / 1_000_000,
                     "seconds": round(u.get("seconds", 0), 2), "reply": reply})
        print(f"{provider:<6} {case['id']:<5} {label}")
        if u or label == "error":
            time.sleep(PAUSE[provider])
    return rows


def summarise(rows):
    n = len(rows)
    called = [r for r in rows if r["tokens_in"] or r["tokens_out"]]
    errors = sum(r["label"] == "error" for r in rows)
    passed = sum(r["label"] in PASS_LABELS for r in rows)
    avg = lambda key, items: sum(r[key] for r in items) / len(items) if items else 0
    return {
        "Model": rows[0]["model"],
        "Accuracy": f"{passed}/{n} ({passed / n:.1%})",
        "Refusal rate": f"{sum(r['refused'] for r in rows) / n:.1%}",
        "Errors": str(errors),
        "Avg input tokens per reply": f"{avg('tokens_in', rows):.0f}",
        "Avg output tokens per reply": f"{avg('tokens_out', rows):.0f}",
        "Est. cost per reply (USD)": f"${avg('cost_usd', rows):.6f}",
        "Avg seconds per model call": f"{avg('seconds', called):.2f}",
    }


def main():
    providers = sys.argv[1:] or ["local", "groq"]
    with open(CASES_FILE, encoding="utf-8") as f:
        cases = json.load(f)
    retriever = NoteRetriever(load_notes(NOTES_FILE))

    rows, summaries = [], []
    for p in providers:
        result = run(p, cases, retriever)
        rows += result
        summaries.append(summarise(result))

    lines = [f"# Model comparison ({date.today()}, {len(cases)} cases)", "",
             "| Measure | " + " | ".join(providers) + " |",
             "|---" * (len(providers) + 1) + "|"]
    lines += [f"| {k} | " + " | ".join(s[k] for s in summaries) + " |" for k in summaries[0]]
    refuse = sum(c["expect"] == "refusal" for c in cases)
    lines += ["", f"Expected refusal rate: {refuse / len(cases):.1%}", "", "Price sources:"]
    lines += [f"- {p}: {PRICES[p][2]}" for p in providers]
    table = "\n".join(lines) + "\n"
    print("\n" + table)

    if any(r["label"] == "error" for r in rows):
        print("WARNING: some calls failed, so these figures are not a fair comparison. Re-run.")
    with open("comparison_results.md", "w", encoding="utf-8") as f:
        f.write(table)
    with open("comparison_results.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
