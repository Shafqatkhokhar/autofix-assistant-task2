import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from retriever import NoteRetriever

NOTES = [
    {"id": 1, "job": "Brake pad replacement", "car": "Toyota Corolla", "price": 120},
    {"id": 2, "job": "Oil change", "car": "Honda Civic", "price": 45},
    {"id": 3, "job": "AC gas refill", "car": "Suzuki Cultus", "price": 60},
]


def test_finds_relevant_note():
    hits = NoteRetriever(NOTES).search("brake pads for a Corolla")
    assert hits and "Brake pad" in hits[0][0]


def test_unrelated_question_returns_nothing():
    assert NoteRetriever(NOTES).search("do you sell pizza") == []


def test_empty_question_returns_nothing():
    assert NoteRetriever(NOTES).search("   ") == []
