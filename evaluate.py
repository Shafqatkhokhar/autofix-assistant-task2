"""Runs every case in test_cases.json through the assistant and scores it.

Usage: python evaluate.py
"""
import csv
import json
import re
import sys
from collections import defaultdict
from types import SimpleNamespace

from assistant import REFUSAL, answer
from llm import LLMError
from retriever import NoteRetriever, load_notes

CASES_FILE = "test_cases.json"
NOTES_FILE = "data/service_notes.json"
RESULTS_FILE = "eval_results.csv"
CATEGORIES = ["pricing", "parts", "warranty", "refusals", "out-of-scope"]
PASS_LABELS = {"correct", "correctly refused"}

# The same settings the assistant uses by default
ARGS = SimpleNamespace(top_k=3, min_score=0.12, prompt="prompt.txt",
                       model="llama3.2:3b", host="http://localhost:11434")


def numbers_in(text):
    """All numbers in a text as floats, so '£177.0', '177.00' and '177' all match."""
    return {float(n.replace(",", "")) for n in re.findall(r"\d[\d,]*\.?\d*", text)}


def found(value, reply):
    """True if an expected value is in the reply. Numbers are compared as numbers."""
    try:
        return float(value) in numbers_in(reply)
    except ValueError:
        return value.lower() in reply.lower()


def score_case(case, reply):
    """Return (label, reason) for one reply."""
    refused = reply.strip() == REFUSAL
    if case["expect"] == "refusal":
        if refused:
            return "correctly refused", ""
        return "wrong", "answered when it should have refused"
    if refused:
        return "wrong", "refused, but the notes do have the answer"
    missing = [v for v in case["must_include"] if not found(v, reply)]
    if missing:
        return "wrong", "missing expected value(s): " + ", ".join(missing)
    return "correct", ""


def check_cases(cases):
    """Return a list of problems found in the test file (empty list = fine)."""
    problems, seen = [], set()
    for c in cases:
        cid = c.get("id", "?")
        if cid in seen:
            problems.append(f"{cid}: duplicate id")
        seen.add(cid)
        if c.get("category") not in CATEGORIES:
            problems.append(f"{cid}: category must be one of {CATEGORIES}")
        if c.get("expect") not in ("answer", "refusal"):
            problems.append(f"{cid}: expect must be 'answer' or 'refusal'")
        if not c.get("question"):
            problems.append(f"{cid}: missing question")
        if c.get("expect") == "answer" and not c.get("must_include"):
            problems.append(f"{cid}: answer cases need must_include")
    return problems


def print_summary(rows):
    stats = defaultdict(lambda: [0, 0])
    for r in rows:
        stats[r["category"]][1] += 1
        if r["label"] in PASS_LABELS:
            stats[r["category"]][0] += 1
    print("\nCategory       Passed")
    print("-" * 24)
    for cat in CATEGORIES:
        passed, total = stats[cat]
        print(f"{cat:<14} {passed}/{total}")
    should_answer = [r for r in rows if r["expect"] == "answer"]
    should_refuse = [r for r in rows if r["expect"] == "refusal"]
    ok_answer = sum(r["label"] == "correct" for r in should_answer)
    ok_refuse = sum(r["label"] == "correctly refused" for r in should_refuse)
    print("-" * 24)
    print(f"Answered correctly when it should answer: {ok_answer}/{len(should_answer)}")
    print(f"Refused correctly when it should refuse:  {ok_refuse}/{len(should_refuse)}")
    print(f"Overall: {ok_answer + ok_refuse}/{len(rows)}")
    failures = [r for r in rows if r["label"] not in PASS_LABELS]
    if failures:
        print("\nCases that did not pass:")
        for r in failures:
            print(f"  {r['id']} [{r['label']}] {r['reason']}")
            print(f"      reply: {r['reply'][:100]}")


def main():
    with open(CASES_FILE, encoding="utf-8") as f:
        cases = json.load(f)
    problems = check_cases(cases)
    if problems:
        sys.exit("Fix test_cases.json first:\n- " + "\n- ".join(problems))
    if len(cases) != 40:
        print(f"Note: {len(cases)} cases found (the task needs 40).\n")

    retriever = NoteRetriever(load_notes(NOTES_FILE))
    rows = []
    for case in cases:
        try:
            reply, _ = answer(case["question"], retriever, ARGS)
            label, reason = score_case(case, reply)
        except LLMError as e:
            reply, label, reason = "", "error", str(e)
        rows.append({"id": case["id"], "category": case["category"],
                     "expect": case["expect"], "question": case["question"],
                     "label": label, "reason": reason, "reply": reply})
        print(f"{case['id']:<5} {label:<18} {case['question'][:55]}")

    print_summary(rows)
    with open(RESULTS_FILE, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"\nFull results saved to {RESULTS_FILE}")


if __name__ == "__main__":
    main()
