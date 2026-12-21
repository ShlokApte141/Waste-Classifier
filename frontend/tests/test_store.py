import io
import sqlite3

import pytest
from PIL import Image

import store


@pytest.fixture(autouse=True)
def tmp_db(tmp_path, monkeypatch):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))


def img() -> bytes:
    b = io.BytesIO()
    Image.new("RGB", (30, 30), "green").save(b, "PNG")
    return b.getvalue()


RES = {"label": "Organic", "confidence": 0.9, "probabilities": {"Organic": 0.9}, "inference_ms": 1}


def test_signup_and_login():
    user, _ = store.create_user("alice", "secret1")
    assert user and store.verify_user("alice", "secret1")["id"] == user["id"]
    assert store.verify_user("alice", "wrong") is None
    assert store.create_user("ALICE", "secret1")[0] is None  # duplicate, case-insensitive
    assert store.create_user("x", "secret1")[0] is None  # username too short
    assert store.create_user("bob", "123")[0] is None  # password too short


def test_passwords_are_salted():
    store.create_user("anna", "samepass")
    store.create_user("ben", "samepass")
    with sqlite3.connect(store.os.path.join(store.os.environ["DATA_DIR"], "history.db")) as con:
        rows = con.execute("SELECT salt, pw_hash FROM users").fetchall()
    assert rows[0][0] != rows[1][0] and rows[0][1] != rows[1][1]


def test_users_only_see_their_own_data():
    a, _ = store.create_user("alice", "secret1")
    b, _ = store.create_user("bob", "secret1")
    pid = store.add_prediction(a["id"], "a.png", RES, img())
    store.add_log(a["id"], "Organic", 0.9, "Kitchen", "peel", img())
    assert len(store.list_predictions(a["id"])) == 1 and store.list_predictions(b["id"]).empty
    assert store.list_log(b["id"]).empty
    store.delete_prediction(b["id"], pid)  # not bob's record: must not delete
    assert len(store.list_predictions(a["id"])) == 1


def test_export_import_roundtrip():
    a, _ = store.create_user("alice", "secret1")
    b, _ = store.create_user("bob", "secret1")
    store.add_prediction(a["id"], "a.png", RES, img())
    store.add_log(a["id"], "Organic", 0.9, "Kitchen", "peel", None)
    assert store.import_json(b["id"], store.export_json(a["id"])) == (1, 1)
    assert len(store.list_predictions(b["id"])) == 1 and len(store.list_log(b["id"])) == 1


def test_bad_import_rejected():
    a, _ = store.create_user("alice", "secret1")
    with pytest.raises(ValueError):
        store.import_json(a["id"], "not json")
    with pytest.raises(ValueError):
        store.import_json(a["id"], '{"app": "other"}')


def test_legacy_table_is_kept_aside():
    import os
    path = os.path.join(os.environ["DATA_DIR"], "history.db")
    with sqlite3.connect(path) as con:
        con.execute("CREATE TABLE predictions (id INTEGER PRIMARY KEY, label TEXT)")
    a, _ = store.create_user("alice", "secret1")
    store.add_prediction(a["id"], "a.png", RES, img())
    assert len(store.list_predictions(a["id"])) == 1
