"""SQLite storage: users (salted PBKDF2 hashes), per-user predictions and sorting logbook."""
import base64
import hashlib
import hmac
import io
import json
import os
import re
import secrets
import sqlite3
from datetime import datetime, timezone

import pandas as pd
from PIL import Image

ITERATIONS = 200_000
DEMO_USER, DEMO_PASSWORD = "demo", "demo1234"
LABELS = ("Organic", "Recyclable")


def _conn() -> sqlite3.Connection:
    data_dir = os.getenv("DATA_DIR", "data")
    os.makedirs(data_dir, exist_ok=True)
    con = sqlite3.connect(os.path.join(data_dir, "history.db"))
    cols = [r[1] for r in con.execute("PRAGMA table_info(predictions)")]
    if cols and "user_id" not in cols:  # table from the old single-user version
        con.execute("ALTER TABLE predictions RENAME TO predictions_legacy")
    con.executescript(
        """CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE COLLATE NOCASE, salt BLOB, pw_hash BLOB, created TEXT);
        CREATE TABLE IF NOT EXISTS predictions (id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER, ts TEXT, filename TEXT, label TEXT, confidence REAL,
            probs TEXT, inference_ms REAL, thumb BLOB);
        CREATE TABLE IF NOT EXISTS logbook (id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER, ts TEXT, label TEXT, confidence REAL, location TEXT,
            note TEXT, thumb BLOB);"""
    )
    return con


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _hash(password: str, salt: bytes) -> bytes:
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ITERATIONS)


def make_thumb(data: bytes, size: int = 120) -> bytes | None:
    try:
        img = Image.open(io.BytesIO(data)).convert("RGB")
        img.thumbnail((size, size))
        buf = io.BytesIO()
        img.save(buf, "JPEG", quality=72)
        return buf.getvalue()
    except Exception:
        return None


# ---- accounts -------------------------------------------------------------
def create_user(username: str, password: str) -> tuple[dict | None, str]:
    username = username.strip()
    if not re.fullmatch(r"[A-Za-z0-9_.-]{3,24}", username):
        return None, "Username must be 3 to 24 letters, numbers, dots, dashes or underscores."
    if len(password) < 6:
        return None, "Password must be at least 6 characters."
    salt = secrets.token_bytes(16)
    try:
        with _conn() as con:
            cur = con.execute(
                "INSERT INTO users (username, salt, pw_hash, created) VALUES (?,?,?,?)",
                (username, salt, _hash(password, salt), _now()))
    except sqlite3.IntegrityError:
        return None, "That username is already taken."
    return {"id": cur.lastrowid, "username": username}, ""


def verify_user(username: str, password: str) -> dict | None:
    with _conn() as con:
        row = con.execute("SELECT id, username, salt, pw_hash FROM users WHERE username=?",
                          (username.strip(),)).fetchone()
    if row and hmac.compare_digest(_hash(password, row[2]), row[3]):
        return {"id": row[0], "username": row[1]}
    return None


def demo_login() -> dict:
    user = verify_user(DEMO_USER, DEMO_PASSWORD)
    if user:
        return user
    user, _ = create_user(DEMO_USER, DEMO_PASSWORD)
    return user or verify_user(DEMO_USER, DEMO_PASSWORD)


# ---- predictions ----------------------------------------------------------
def add_prediction(uid: int, filename: str, result: dict, image: bytes) -> int:
    with _conn() as con:
        cur = con.execute(
            "INSERT INTO predictions (user_id, ts, filename, label, confidence, probs,"
            " inference_ms, thumb) VALUES (?,?,?,?,?,?,?,?)",
            (uid, _now(), filename, result["label"], result["confidence"],
             json.dumps(result.get("probabilities", {})), result.get("inference_ms"),
             make_thumb(image)))
    return cur.lastrowid


def list_predictions(uid: int) -> pd.DataFrame:
    with _conn() as con:
        df = pd.read_sql_query("SELECT id, ts, filename, label, confidence, inference_ms, thumb"
                               " FROM predictions WHERE user_id=? ORDER BY id DESC", con,
                               params=(uid,))
    if not df.empty:
        df["ts"] = pd.to_datetime(df["ts"])
    return df


def delete_prediction(uid: int, pid: int) -> None:
    with _conn() as con:
        con.execute("DELETE FROM predictions WHERE id=? AND user_id=?", (pid, uid))


def clear_predictions(uid: int) -> None:
    with _conn() as con:
        con.execute("DELETE FROM predictions WHERE user_id=?", (uid,))


# ---- logbook --------------------------------------------------------------
def add_log(uid: int, label: str, confidence: float | None, location: str, note: str,
            image: bytes | None) -> int:
    with _conn() as con:
        cur = con.execute(
            "INSERT INTO logbook (user_id, ts, label, confidence, location, note, thumb)"
            " VALUES (?,?,?,?,?,?,?)",
            (uid, _now(), label, confidence, location.strip(), note.strip(),
             make_thumb(image) if image else None))
    return cur.lastrowid


def list_log(uid: int) -> pd.DataFrame:
    with _conn() as con:
        df = pd.read_sql_query("SELECT id, ts, label, confidence, location, note, thumb"
                               " FROM logbook WHERE user_id=? ORDER BY id DESC", con, params=(uid,))
    if not df.empty:
        df["ts"] = pd.to_datetime(df["ts"])
    return df


def delete_log(uid: int, lid: int) -> None:
    with _conn() as con:
        con.execute("DELETE FROM logbook WHERE id=? AND user_id=?", (lid, uid))


# ---- backup ---------------------------------------------------------------
def _b64(b: bytes | None) -> str | None:
    return base64.b64encode(b).decode() if b else None


def export_json(uid: int) -> str:
    with _conn() as con:
        con.row_factory = sqlite3.Row
        preds = [dict(r) for r in con.execute(
            "SELECT ts, filename, label, confidence, probs, inference_ms, thumb"
            " FROM predictions WHERE user_id=? ORDER BY id", (uid,))]
        logs = [dict(r) for r in con.execute(
            "SELECT ts, label, confidence, location, note, thumb FROM logbook"
            " WHERE user_id=? ORDER BY id", (uid,))]
    for r in preds + logs:
        r["thumb"] = _b64(r["thumb"])
    return json.dumps({"app": "waste-classifier", "version": 1, "predictions": preds,
                       "logbook": logs}, indent=2)


def import_json(uid: int, text: str) -> tuple[int, int]:
    try:
        data = json.loads(text)
        preds, logs = list(data.get("predictions", [])), list(data.get("logbook", []))
        if data.get("app") != "waste-classifier":
            raise ValueError
        for r in preds + logs:
            if r["label"] not in LABELS:
                raise ValueError
    except (ValueError, KeyError, TypeError, AttributeError):
        raise ValueError("This is not a valid backup file.") from None

    def raw(r):
        return base64.b64decode(r["thumb"]) if r.get("thumb") else None

    with _conn() as con:
        for r in preds:
            con.execute("INSERT INTO predictions (user_id, ts, filename, label, confidence,"
                        " probs, inference_ms, thumb) VALUES (?,?,?,?,?,?,?,?)",
                        (uid, r.get("ts") or _now(), str(r.get("filename", "")), r["label"],
                         float(r.get("confidence") or 0), r.get("probs") or "{}",
                         r.get("inference_ms"), raw(r)))
        for r in logs:
            con.execute("INSERT INTO logbook (user_id, ts, label, confidence, location, note,"
                        " thumb) VALUES (?,?,?,?,?,?,?)",
                        (uid, r.get("ts") or _now(), r["label"], r.get("confidence"),
                         str(r.get("location", "")), str(r.get("note", "")), raw(r)))
    return len(preds), len(logs)


def summary_text(uid: int | None, limit: int = 30) -> str:
    if uid is None:
        return "Guest session: nothing is saved."
    df, lg = list_predictions(uid), list_log(uid)
    if df.empty:
        return f"No saved predictions yet. Logbook entries: {len(lg)}."
    lines = [f"Total predictions: {len(df)}", f"By label: {df['label'].value_counts().to_dict()}",
             f"Average confidence: {df['confidence'].mean():.1%}",
             f"Predictions under 75% confidence: {int((df['confidence'] < 0.75).sum())}",
             f"Logbook entries: {len(lg)}", f"Most recent {min(limit, len(df))}:"]
    lines += [f"- {r.ts:%Y-%m-%d %H:%M} | {r.filename} | {r.label} | {r.confidence:.1%}"
              for r in df.head(limit).itertuples()]
    return "\n".join(lines)
