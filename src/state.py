"""Session state helpers: signed-in user, inactivity timeout, active
sequence and analysis history recording."""

from __future__ import annotations

import time
from typing import Any

import streamlit as st

from src import auth, db
from src.provenance import SourceRecord, history_links


def init_state() -> None:
    """Initialise session keys once per browser session."""
    st.session_state.setdefault("user_id", None)
    st.session_state.setdefault("theme", "dark")
    st.session_state.setdefault("last_activity", time.time())
    st.session_state.setdefault("seq", None)
    st.session_state.setdefault("flash", None)


def enforce_timeout() -> None:
    """Sign out after 30 minutes without interaction."""
    now = time.time()
    if st.session_state.get("user_id") and now - st.session_state.get("last_activity", now) > auth.IDLE_SECONDS:
        logout("You were signed out after 30 minutes of inactivity.")
    st.session_state["last_activity"] = now


def sign_in(user_id: int) -> None:
    """Mark the session as signed in and restore the stored workspace."""
    st.session_state["user_id"] = user_id
    st.session_state["last_activity"] = time.time()
    st.session_state["seq"] = db.load_workspace(user_id)


def logout(message: str | None = None) -> None:
    """Clear the session."""
    theme = st.session_state.get("theme", "dark")
    for k in list(st.session_state.keys()):
        del st.session_state[k]
    init_state()
    st.session_state["theme"] = theme
    if message:
        st.session_state["flash"] = message


def current_user() -> dict[str, Any] | None:
    """The signed-in user's record as a dict."""
    uid = st.session_state.get("user_id")
    if not uid:
        return None
    row = db.get_user(uid)
    if row is None:
        logout("Your account is no longer available.")
        return None
    return dict(row)


# ------------------------------------------------------------------- sequence
def active_sequence() -> dict[str, Any] | None:
    """Active sequence payload: name, seq, accession, organism, source dict."""
    return st.session_state.get("seq")


def set_sequence(name: str, seq: str, source: SourceRecord, accession: str = "", organism: str = "", origin: str = "Pasted") -> None:
    """Load a sequence into the workspace and persist it for the user."""
    payload = {
        "name": name,
        "seq": seq,
        "accession": accession,
        "organism": organism,
        "origin": origin,
        "source": source.to_dict(),
    }
    st.session_state["seq"] = payload
    for k in ("align_result", "mut_result", "ss_result"):
        st.session_state.pop(k, None)
    uid = st.session_state.get("user_id")
    if uid:
        db.save_workspace(uid, payload)


def clear_sequence() -> None:
    """Remove the active sequence."""
    st.session_state["seq"] = None
    uid = st.session_state.get("user_id")
    if uid:
        db.save_workspace(uid, None)


def sequence_source() -> SourceRecord | None:
    """SourceRecord of the active sequence."""
    s = active_sequence()
    return SourceRecord.from_dict(s["source"]) if s and s.get("source") else None


def record(tool: str, summary: str, sources: list[SourceRecord], method_keys: list[str], sequence_name: str | None = None) -> None:
    """Save an analysis_history entry, de-duplicated within one session for
    identical consecutive runs."""
    uid = st.session_state.get("user_id")
    if not uid:
        return
    s = active_sequence()
    name = sequence_name or (s["name"] if s else "No sequence")
    sig = (tool, name, summary)
    if st.session_state.get("_last_record") == sig:
        return
    st.session_state["_last_record"] = sig
    db.add_history(uid, tool, name, summary, history_links(sources, method_keys))
