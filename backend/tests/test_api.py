import io

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app import main
from app.model import decode


class Fake:
    ready = True
    loaded_from = "fake"
    size = (128, 128)

    def predict(self, data):
        decode(data)  # raises NotAnImage for bad files
        return {"label": "Recyclable", "confidence": 0.9,
                "probabilities": {"Organic": 0.1, "Recyclable": 0.9}, "inference_ms": 1.0}


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setattr(main, "classifier", Fake())
    return TestClient(main.app)


def png():
    b = io.BytesIO()
    Image.new("RGB", (20, 20), "red").save(b, "PNG")
    return b.getvalue()


def test_health(client):
    assert client.get("/health").status_code == 200


def test_predict_ok(client):
    r = client.post("/predict", files={"file": ("a.png", png(), "image/png")})
    assert r.status_code == 200 and r.json()["label"] == "Recyclable"


def test_empty_400(client):
    assert client.post("/predict", files={"file": ("a.png", b"", "image/png")}).status_code == 400


def test_not_image_422(client):
    r = client.post("/predict", files={"file": ("a.txt", b"hello", "text/plain")})
    assert r.status_code == 422


def test_batch(client):
    files = [("files", ("a.png", png(), "image/png")), ("files", ("b.txt", b"x", "text/plain"))]
    res = client.post("/predict/batch", files=files).json()["results"]
    assert res[0]["result"] and res[1]["status"] == 422
