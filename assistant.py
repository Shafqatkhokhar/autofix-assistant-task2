"""AutoFix grounded assistant: answers only from service notes, refuses otherwise.

Usage: python assistant.py "how much to replace brake pads on a Corolla"
"""
import argparse
import os
import sys
from pathlib import Path

from llm import LLMError, ask_llm
from retriever import NoteRetriever, load_notes

REFUSAL = ("I don't know - the workshop's service notes don't cover that. "
           "Please contact the workshop directly for help.")
REFUSAL_TOKEN = "NOT_IN_NOTES"


def build_prompt(template_path, notes, question):
    template = Path(template_path).read_text(encoding="utf-8")
    numbered = "\n".join(f"[{i}] {n}" for i, (n, _) in enumerate(notes, 1))
    return template.replace("{notes}", numbered).replace("{question}", question)


def answer(question, retriever, args):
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