import os

import requests

API_URL = os.getenv("API_URL", "http://localhost:8000")


def predict(name: str, data: bytes, mime: str = "image/jpeg") -> dict:
    """Prediction dict, or {'error': msg} (+ 'unreachable': True when the API is down)."""
    try:
        r = requests.post(f"{API_URL}/predict", files={"file": (name, data, mime)}, timeout=60)
    except requests.RequestException:
        return {"error": "Cannot reach the API.", "unreachable": True}
    if r.status_code == 200:
        return r.json()
    try:
        detail = r.json().get("detail", r.text)
    except ValueError:
        detail = r.text
    return {"error": f"{r.status_code}: {detail}"}


def health() -> dict | None:
    """The /health body (even when the model is not loaded), or None if unreachable."""
    try:
        return requests.get(f"{API_URL}/health", timeout=3).json()
    except (requests.RequestException, ValueError):
        return None
