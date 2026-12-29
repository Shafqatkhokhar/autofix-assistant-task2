"""AutoFix grounded assistant: answers only from service notes, refuses otherwise.

Usage: python assistant.py "how much to replace brake pads on a Corolla"
"""
import argparse
import os
import re
import sys
from pathlib import Path

from llm import LLMError, ask_llm
from retriever import NoteRetriever, load_notes

REFUSAL = ("I don't know - the workshop's service notes don't cover that. "
           "Please contact the workshop directly for help.")
REFUSAL_TOKEN = "NOT_IN_NOTES"


MAX_QUESTION_CHARS = 500
EMPTY_REPLY = "Please type a question about your car or a workshop job."
TOO_LONG_REPLY = f"Your question is too long. Please keep it under {MAX_QUESTION_CHARS} characters."
SAFETY_REPLY = ("This may be a safety problem. Do not drive the car or try to repair it yourself. "
                "Contact the workshop or a breakdown service now. In an emergency, call the emergency services.")

# Warning signs and do-it-yourself repair requests. A simple word list: it cannot catch every wording.
SAFETY_PATTERNS = [
    r"safe (to|for me to) (drive|keep driving)",
    r"(can|should) i (still |keep )?driv(e|ing)",
    r"pedal .*(floor|soft|spongy)",
    r"brakes? (are |is |has |have )?(not working|fail|gone)",
    r"brakes? (aren.t|isn.t|don.t|doesn.t|won.t|will not|do not) work",
    r"steering (has |is )?(fail|locked|gone|loose)",
    r"smoke|on fire|caught fire",
    r"(smell\w* (of )?(petrol|fuel|diesel))|((petrol|fuel|diesel) (leak|smell))",
    r"overheat",
    r"how (do|can|should) i .*(change|replace|fix|repair|bleed|remove|fit)",
    r"(change|replace|fix|repair|bleed|fit) .*myself",
]


def check_input(question):
    """Return a fixed reply for input that must not reach the model, otherwise None."""
    q = question.strip().lower()
    if not q:
        return EMPTY_REPLY
    if len(q) > MAX_QUESTION_CHARS:
        return TOO_LONG_REPLY
    if any(re.search(p, q) for p in SAFETY_PATTERNS):
        return SAFETY_REPLY
    return None


def build_prompt(template_path, notes, question):
    template = Path(template_path).read_text(encoding="utf-8")
    numbered = "\n".join(f"[{i}] {n}" for i, (n, _) in enumerate(notes, 1))
    return template.replace("{notes}", numbered).replace("{question}", question)


def answer(question, retriever, args):
    fixed = check_input(question)
    if fixed:
        return fixed, []
    hits = retriever.search(question, k=args.top_k, min_score=args.min_score)
    if not hits:  # nothing relevant: refuse without calling the model
        return REFUSAL, []
    prompt = build_prompt(args.prompt, hits, question)
    reply = ask_llm(prompt, model=args.model, host=args.host,
                    provider=getattr(args, "provider", "local"))
    if REFUSAL_TOKEN in reply:
        return REFUSAL, hits
    return reply, hits


def main():
    ap = argparse.ArgumentParser(description="AutoFix grounded assistant")
    ap.add_argument("question", nargs="?", help="customer question (omit for interactive mode)")
    ap.add_argument("--notes", default="data/service_notes.json", help="JSON or SQLite notes file from Task 1")
    ap.add_argument("--prompt", default="prompt.txt")
    ap.add_argument("--provider", choices=["local", "groq"], default=os.getenv("MODEL_PROVIDER", "local"))
    ap.add_argument("--model", help="override the provider's default model")
    ap.add_argument("--host", default=os.getenv("OLLAMA_HOST", "http://localhost:11434"))
    ap.add_argument("--top-k", type=int, default=3)
    ap.add_argument("--min-score", type=float, default=0.12)
    args = ap.parse_args()

    try:
        retriever = NoteRetriever(load_notes(args.notes))
    except (FileNotFoundError, ValueError) as e:
        sys.exit(f"Error loading notes: {e}")

    def run(q):
        try:
            text, hits = answer(q, retriever, args)
        except LLMError as e:
            print(f"Sorry, I couldn't get an answer right now. ({e})")
            return
        print(f"\nAnswer: {text}")
        if hits and text != REFUSAL:
            print("\nNotes used:")
            for i, (n, s) in enumerate(hits, 1):
                print(f"  [{i}] (score {s:.2f}) {n[:160]}")

    if args.question:
        run(args.question)
    else:
        print("AutoFix assistant. Type a question, or 'quit' to exit.")
        while True:
            q = input("\nQuestion: ").strip()
            if q.lower() in {"quit", "exit", ""}:
                break
            run(q)


if __name__ == "__main__":
    main()