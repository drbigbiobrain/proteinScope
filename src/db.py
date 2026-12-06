"""SQLite storage for users, the active workspace sequence and analysis
history. Parameterised queries only."""

from __future__ import annotations

import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

DB_PATH = Path(os.environ.get("PROTEINSCOPE_DB", Path(__file__).resolve().parent.parent / "data" / "proteinscope.db"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    username TEXT NOT NULL UNIQUE COLLATE NOCASE,
    email TEXT NOT NULL UNIQUE COLLATE NOCASE,
    pw_salt BLOB NOT NULL,
    pw_hash BLOB NOT NULL,
    pw_algo TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'Member',
    created_at TEXT NOT NULL,
    failed_attempts INTEGER NOT NULL DEFAULT 0,
    locked_until REAL NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS workspace (
    user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    payload TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS analysis_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    tool TEXT NOT NULL,
    sequence_name TEXT NOT NULL,
    summary TEXT NOT NULL DEFAULT '',
    source_urls TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_history_user ON analysis_history(user_id, created_at);
"""


def now_iso() -> str:
    """UTC timestamp string."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


@contextmanager
def connect(path: Path | None = None) -> Iterator[sqlite3.Connection]:
    """Open a connection with foreign keys enabled; commit on success."""
    p = Path(path or DB_PATH)
    p.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(p, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db(path: Path | None = None) -> None:
    """Create tables and migrate older schemas (adds source_urls if missing)."""
    with connect(path) as c:
        c.executescript(SCHEMA)
        cols = {r["name"] for r in c.execute("PRAGMA table_info(analysis_history)")}
        if "source_urls" not in cols:
            c.execute("ALTER TABLE analysis_history ADD COLUMN source_urls TEXT NOT NULL DEFAULT '[]'")


# -------------------------------------------------------------------- users
def count_users(path: Path | None = None) -> int:
    """Number of registered users."""
    with connect(path) as c:
        return int(c.execute("SELECT COUNT(*) FROM users").fetchone()[0])


def create_user(full_name: str, username: str, email: str, salt: bytes, pw_hash: bytes, algo: str, role: str, path: Path | None = None) -> int:
    """Insert a user and return the new id."""
    with connect(path) as c:
        cur = c.execute(
            "INSERT INTO users (full_name, username, email, pw_salt, pw_hash, pw_algo, role, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (full_name, username, email, salt, pw_hash, algo, role, now_iso()),
        )
        return int(cur.lastrowid)


def get_user_by_login(login: str, path: Path | None = None) -> sqlite3.Row | None:
    """Look up a user by username or email."""
    with connect(path) as c:
        return c.execute("SELECT * FROM users WHERE username = ? OR email = ?", (login, login)).fetchone()


def get_user(user_id: int, path: Path | None = None) -> sqlite3.Row | None:
    """Look up a user by id."""
    with connect(path) as c:
        return c.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()


def username_or_email_taken(username: str, email: str, path: Path | None = None) -> tuple[bool, bool]:
    """Whether the username and/or email are already registered."""
    with connect(path) as c:
        u = c.execute("SELECT 1 FROM users WHERE username = ?", (username,)).fetchone() is not None
        e = c.execute("SELECT 1 FROM users WHERE email = ?", (email,)).fetchone() is not None
        return u, e


def set_login_state(user_id: int, failed_attempts: int, locked_until: float, path: Path | None = None) -> None:
    """Update failed attempt counter and lock time."""
    with connect(path) as c:
        c.execute("UPDATE users SET failed_attempts = ?, locked_until = ? WHERE id = ?", (failed_attempts, locked_until, user_id))


def update_password(user_id: int, salt: bytes, pw_hash: bytes, algo: str, path: Path | None = None) -> None:
    """Replace a user's password hash."""
    with connect(path) as c:
        c.execute("UPDATE users SET pw_salt = ?, pw_hash = ?, pw_algo = ? WHERE id = ?", (salt, pw_hash, algo, user_id))


def update_display_name(user_id: int, full_name: str, path: Path | None = None) -> None:
    """Change a user's display name."""
    with connect(path) as c:
        c.execute("UPDATE users SET full_name = ? WHERE id = ?", (full_name, user_id))


def delete_user(user_id: int, path: Path | None = None) -> None:
    """Delete a user and, by cascade, their workspace and history."""
    with connect(path) as c:
        c.execute("DELETE FROM analysis_history WHERE user_id = ?", (user_id,))
        c.execute("DELETE FROM workspace WHERE user_id = ?", (user_id,))
        c.execute("DELETE FROM users WHERE id = ?", (user_id,))


# ---------------------------------------------------------------- workspace
def save_workspace(user_id: int, payload: dict[str, Any] | None, path: Path | None = None) -> None:
    """Store (or clear) the user's active sequence."""
    with connect(path) as c:
        if payload is None:
            c.execute("DELETE FROM workspace WHERE user_id = ?", (user_id,))
        else:
            c.execute(
                "INSERT INTO workspace (user_id, payload, updated_at) VALUES (?, ?, ?) "
                "ON CONFLICT(user_id) DO UPDATE SET payload = excluded.payload, updated_at = excluded.updated_at",
                (user_id, json.dumps(payload), now_iso()),
            )


def load_workspace(user_id: int, path: Path | None = None) -> dict[str, Any] | None:
    """Load the user's active sequence, if any."""
    with connect(path) as c:
        row = c.execute("SELECT payload FROM workspace WHERE user_id = ?", (user_id,)).fetchone()
    return json.loads(row["payload"]) if row else None


# ------------------------------------------------------------------ history
def add_history(user_id: int, tool: str, sequence_name: str, summary: str, source_urls: str = "[]", path: Path | None = None) -> None:
    """Record one analysis run."""
    with connect(path) as c:
        c.execute(
            "INSERT INTO analysis_history (user_id, tool, sequence_name, summary, source_urls, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (user_id, tool, sequence_name[:200], summary[:500], source_urls, now_iso()),
        )


def get_history(user_id: int, limit: int | None = None, path: Path | None = None) -> list[dict[str, Any]]:
    """Most recent history entries first."""
    q = "SELECT * FROM analysis_history WHERE user_id = ? ORDER BY id DESC"
    args: tuple = (user_id,)
    if limit:
        q += " LIMIT ?"
        args = (user_id, int(limit))
    with connect(path) as c:
        rows = c.execute(q, args).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        try:
            d["source_urls"] = json.loads(d.get("source_urls") or "[]")
        except json.JSONDecodeError:
            d["source_urls"] = []
        out.append(d)
    return out


def clear_history(user_id: int, path: Path | None = None) -> None:
    """Remove all history entries of a user."""
    with connect(path) as c:
        c.execute("DELETE FROM analysis_history WHERE user_id = ?", (user_id,))
