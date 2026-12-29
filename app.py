"""Web page for the AutoFix assistant. Run locally with: streamlit run app.py"""
import os
from pathlib import Path
from types import SimpleNamespace

import streamlit as st

from assistant import MAX_QUESTION_CHARS, answer
from llm import LLMError
from retriever import NoteRetriever, load_notes

HERE = Path(__file__).resolve().parent  # works no matter where the app is started from


@st.cache_resource
def get_retriever():
    return NoteRetriever(load_notes(str(HERE / "data" / "service_notes.json")))


def load_key():
    """Take the Groq key from the host's secrets; fall back to the environment variable."""
    try:
        os.environ["GROQ_API_KEY"] = st.secrets["GROQ_API_KEY"]
    except (FileNotFoundError, KeyError):
        pass


load_key()
st.title("AutoFix Workshop Assistant")
st.caption("Answers from sample (fictional) service notes only. Confirm prices and warranty with staff.")
st.warning("Not for safety decisions or repair instructions. If brakes, steering, smoke, fire or a fuel "
           "leak are involved, do not drive: contact the workshop or a breakdown service.")

with st.form("ask"):
    question = st.text_input("Your question", max_chars=MAX_QUESTION_CHARS,
                             placeholder="How much is cabin filter replacement on a 2022 Toyota Corolla?")
    asked = st.form_submit_button("Ask")

if asked:
    args = SimpleNamespace(top_k=3, min_score=0.12, prompt=str(HERE / "prompt.txt"), model=None,
                           host="http://localhost:11434",
                           provider=os.getenv("MODEL_PROVIDER", "groq"))
    try:
        with st.spinner("Checking the service notes..."):
            reply, hits = answer(question, get_retriever(), args)
    except LLMError as e:
        print(f"Model error: {e}")  # details go to the host's log, not to visitors
        st.error("Sorry, the assistant is unavailable right now. Please try again in a minute.")
    else:
        st.subheader("Answer")
        st.text(reply)
        if hits:
            st.subheader("Notes used")
            for i, (note, score) in enumerate(hits, 1):
                with st.expander(f"Note {i} (match score {score:.2f})"):
                    st.text(note.replace(" | ", "\n"))
