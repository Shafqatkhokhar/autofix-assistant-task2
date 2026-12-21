"""Finds the service notes most relevant to a question (TF-IDF + cosine similarity)."""
import json
import sqlite3
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def load_notes(path):
    """Load notes from a .json file (list, or {"notes": [...]}) or a .db/.sqlite file."""
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Notes file not found: {p}")
    if p.suffix.lower() in {".db", ".sqlite", ".sqlite3"}:
        con = sqlite3.connect(p)
        con.row_factory = sqlite3.Row
        table = con.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' LIMIT 1"
        ).fetchone()
        if table is None:
            raise ValueError("SQLite file has no tables.")
        rows = con.execute(f'SELECT * FROM "{table[0]}"').fetchall()
        con.close()
        return [dict(r) for r in rows]
    data = json.loads(p.read_text(encoding="utf-8"))
    if isinstance(data, dict):
        data = data.get("notes", list(data.values()))
    return data


def note_to_text(note):
    if isinstance(note, str):
        return note
    return " | ".join(f"{k}: {v}" for k, v in note.items())


class NoteRetriever:
    def __init__(self, notes):
        if not notes:
            raise ValueError("No service notes to search.")
        self.notes = notes
        self.texts = [note_to_text(n) for n in notes]
        self.vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)
        self.matrix = self.vectorizer.fit_transform(self.texts)

    def search(self, question, k=3, min_score=0.12):
        """Return up to k (note_text, score) pairs scoring at least min_score. Empty list = no match."""
        if not question or not question.strip():
            return []
        scores = cosine_similarity(self.vectorizer.transform([question]), self.matrix).ravel()
        ranked = scores.argsort()[::-1][:k]
        return [(self.texts[i], float(scores[i])) for i in ranked if scores[i] >= min_score]
