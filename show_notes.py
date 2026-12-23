"""Looks up service notes so you can check expected answers.

Usage:
    python show_notes.py              (list every note)
    python show_notes.py i30          (notes whose vehicle or job contains "i30")
    python show_notes.py corolla brake   (must contain BOTH words)

If nothing prints, the notes do not cover that vehicle and job.
"""
import sys

from retriever import load_notes

NOTES_FILE = "data/service_notes.json"

words = [w.lower() for w in sys.argv[1:]]
shown = 0
for n in load_notes(NOTES_FILE):
    text = f"{n.get('vehicle', '')} {n.get('job_type', '')}".lower()
    if all(w in text for w in words):
        parts = [p.get("name", p) if isinstance(p, dict) else p for p in n.get("parts", [])]
        print(f"{n.get('job_id')} | {n.get('vehicle')} | {n.get('job_type')}")
        print(f"    total {n.get('total_price_gbp')} | parts {n.get('parts_cost_gbp')} | "
              f"labour {n.get('labour_cost_gbp')} ({n.get('labour_hours')} h)")
        print(f"    parts used: {', '.join(map(str, parts))}")
        print(f"    warranty: {n.get('warranty_note')}")
        shown += 1
print(f"\n{shown} note(s) shown.")
