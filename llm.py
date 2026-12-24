"""Talks to one of two models: local Ollama or a model hosted on Groq."""
import os
import time

import requests

MODELS = {"local": "llama3.2:3b", "groq": "openai/gpt-oss-20b"}
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"

# Token counts and time for the most recent successful call
LAST_USAGE = {}


class LLMError(Exception):
    pass


def ask_llm(prompt, model=None, host="http://localhost:11434", timeout=120, provider="local"):
    model = model or MODELS[provider]
    LAST_USAGE.clear()
    messages_or_prompt = {"model": model}
    headers = {}
    if provider == "groq":
        key = os.getenv("GROQ_API_KEY")
        if not key:
            raise LLMError("Set the GROQ_API_KEY environment variable first.")
        url = GROQ_URL
        headers = {"Authorization": f"Bearer {key}"}
        messages_or_prompt.update(messages=[{"role": "user", "content": prompt}], temperature=0)
        if "gpt-oss" in model:
            messages_or_prompt.update(reasoning_effort="low", include_reasoning=False)
    else:
        url = f"{host}/api/generate"
        messages_or_prompt.update(prompt=prompt, stream=False, options={"temperature": 0})

    try:
        for attempt in range(3):
            start = time.perf_counter()
            r = requests.post(url, json=messages_or_prompt, headers=headers, timeout=timeout)
            if r.status_code != 429 or attempt == 2:
                break
            wait = float(r.headers.get("retry-after", 30))
            if wait > 120:  # daily limit: waiting here will not help
                break
            time.sleep(wait)
        seconds = time.perf_counter() - start
        r.raise_for_status()
        data = r.json()
        if provider == "groq":
            text = (data["choices"][0]["message"].get("content") or "").strip()
            tokens_in = data["usage"]["prompt_tokens"]
            tokens_out = data["usage"]["completion_tokens"]  # includes reasoning tokens
        else:
            text = data.get("response", "").strip()
            tokens_in = data.get("prompt_eval_count", 0)
            tokens_out = data.get("eval_count", 0)
    except requests.exceptions.ConnectionError:
        raise LLMError(f"Cannot reach the {provider} model. Is Ollama running / are you online?")
    except requests.exceptions.Timeout:
        raise LLMError("The model took too long to respond.")
    except (requests.exceptions.RequestException, ValueError, KeyError, IndexError) as e:
        raise LLMError(f"Model call failed: {e}")
    if not text:
        raise LLMError("The model returned an empty answer.")
    LAST_USAGE.update(tokens_in=tokens_in, tokens_out=tokens_out, seconds=seconds)
    return text
