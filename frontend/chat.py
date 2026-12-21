import json
import os
from pathlib import Path

import requests

import store

MODEL = os.getenv("CHAT_MODEL", "gemini-3.8-flash")
BASE = "https://generativelanguage.googleapis.com/v1beta/models"
INFO = Path(__file__).with_name("dataset_info.md")


def status() -> str | None:
    """None when ready, otherwise a short message telling what to fix."""
    if os.getenv("GEMINI_API_KEY"):
        return None
    return ("The assistant is off. Add GEMINI_API_KEY=your_key to the .env file (free key: "
            "https://aistudio.google.com/apikey), then run "
            "`docker compose up -d --force-recreate frontend`.")


def system_prompt(uid: int | None, current: dict | None) -> str:
    info = INFO.read_text(encoding="utf-8") if INFO.exists() else "No dataset notes."
    now = "The user has not classified anything in this session."
    if current and "error" not in current["result"]:
        r = current["result"]
        now = (f"Current prediction: file {current['name']} -> {r['label']} "
               f"({r['confidence']:.1%} confidence). Probabilities: {r.get('probabilities')}."
               + (" This was a demo result, not from the real model."
                  if current.get("demo") else ""))
    return ("You are the assistant of WasteLens AI, an app that sorts photos of waste into "
            "Organic or Recyclable. Help with the current prediction, bin rules, the dataset, "
            "the model and the user's history. Use only the facts below for dataset and history "
            "claims; if something is not covered, say so instead of guessing. Be short and "
            f"friendly.\n\n=== CURRENT PREDICTION ===\n{now}\n\n=== DATASET AND MODEL NOTES ===\n"
            f"{info}\n\n=== USER HISTORY ===\n{store.summary_text(uid)}")


def stream_reply(messages: list[dict], uid: int | None, current: dict | None):
    """Calls Gemini's REST API directly (works with both AIza and AQ. keys)."""
    body = {
        "systemInstruction": {"parts": [{"text": system_prompt(uid, current)}]},
        "contents": [{"role": "model" if m["role"] == "assistant" else "user",
                      "parts": [{"text": m["content"]}]} for m in messages],
        "generationConfig": {"maxOutputTokens": 2048, "temperature": 0.3},
    }
    with requests.post(f"{BASE}/{MODEL}:streamGenerateContent?alt=sse", json=body, stream=True,
                       headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]},
                       timeout=(5, 120)) as r:
        if r.status_code != 200:
            try:
                msg = r.json()["error"]["message"]
            except (ValueError, KeyError, TypeError):
                msg = r.text
            raise RuntimeError(f"Gemini returned {r.status_code}: {msg[:200]}")
        for line in r.iter_lines(decode_unicode=True):
            if not line or not line.startswith("data:"):
                continue
            data = json.loads(line[5:].strip())
            for cand in data.get("candidates", []):
                for part in cand.get("content", {}).get("parts", []):
                    if part.get("text"):
                        yield part["text"]
