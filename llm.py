"""Talks to a local Ollama model. Swap this file to use a different free API."""
import requests


class LLMError(Exception):
    pass


def ask_llm(prompt, model="llama3.2:3b", host="http://localhost:11434", timeout=120):
    try:
        r = requests.post(
            f"{host}/api/generate",
            json={"model": model, "prompt": prompt, "stream": False, "options": {"temperature": 0}},
            timeout=timeout,
        )
        r.raise_for_status()
        text = r.json().get("response", "").strip()
    except requests.exceptions.ConnectionError:
        raise LLMError("Cannot reach Ollama. Is it running? Start it with: ollama serve")
    except requests.exceptions.Timeout:
        raise LLMError("The model took too long to respond.")
    except (requests.exceptions.RequestException, ValueError) as e:
        raise LLMError(f"Model call failed: {e}")
    if not text:
        raise LLMError("The model returned an empty answer.")
    return text
