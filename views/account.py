"""Account: profile, password change, analysis history and data deletion."""

from __future__ import annotations

from datetime import datetime

import streamlit as st

from src import auth, db, state, ui

user = state.current_user()
ui.page_header("Account", "Account", "Profile details, password, analysis history with source links, and account deletion.")

c1, c2 = st.columns(2, gap="large")
with c1:
    with st.container(key="card_profile"):
        initial = (user["full_name"] or user["username"])[:1].upper()
        st.html(
            f'<div class="ps-profile"><div class="av">{ui.esc(initial)}</div><div><div class="nm">{ui.esc(user["full_name"])}</div>'
            f'<div class="em">{ui.esc(user["email"])} · @{ui.esc(user["username"])}</div></div></div>'
        )
        a, b = st.columns([3, 1], vertical_alignment="bottom")
        with a:
            new_name = st.text_input("Display name", value=user["full_name"], key="acc_name")
        with b:
            if st.button("Save", key="acc_save", width="stretch"):
                if len(new_name.strip()) < 2:
                    st.error("Enter at least two characters.")
                else:
                    db.update_display_name(user["id"], new_name.strip()[:80])
                    st.rerun()
        since = datetime.fromisoformat(user["created_at"]).strftime("%d %b %Y, %H:%M")
        st.html(
            f'<div style="display:grid;grid-template-columns:1fr 1fr;gap:18px;margin-top:10px">'
            f'<div class="ps-kv"><div class="k">Role</div><div class="v">{ui.esc(user["role"])}</div></div>'
            f'<div class="ps-kv"><div class="k">Member since</div><div class="v">{since} UTC</div></div></div>'
        )
with c2:
    with ui.card("password", "Change password"):
        with st.form("pw_form", border=False, clear_on_submit=True):
            cur = st.text_input("Current password", type="password")
            n1, n2 = st.columns(2)
            with n1:
                new = st.text_input("New password", type="password")
            with n2:
                conf = st.text_input("Confirm password", type="password")
            ok = st.form_submit_button("Update password", type="primary", icon=":material/key:")
        if ok:
            res = auth.change_password(user["id"], cur, new, conf)
            (st.success if res.ok else st.error)(res.message)

st.html("<div style='height:14px'></div>")
hist = db.get_history(user["id"])
with ui.card("history", "Analysis history", f"{len(hist)} recorded entr{'y' if len(hist) == 1 else 'ies'}."):
    if hist:
        rows = [
            {"Tool": h["tool"], "Sequence": h["sequence_name"], "Result": h["summary"], "Sources": ui.links_html(h["source_urls"]), "Time": datetime.fromisoformat(h["created_at"]).strftime("%d %b %Y, %H:%M")}
            for h in hist
        ]
        st.html(ui.html_table(rows, ["Tool", "Sequence", "Result", "Sources", "Time"], classes={"Tool": "strong", "Sequence": "muted trunc", "Result": "muted trunc", "Time": "mono"}, raw={"Sources"}, max_height=640))
    else:
        st.html('<div class="ps-empty">No analyses recorded yet. Each module adds an entry when it runs.</div>')

st.html("<div style='height:14px'></div>")
with ui.card("danger", "Data and access", "Deleting the account removes the login, every stored sequence and every history entry."):
    a, b = st.columns([3, 1], vertical_alignment="center")
    with a:
        st.html(f'<div class="ps-danger">{ui.icon("shield", 22, colour=ui.pal()["danger"])}<div>Deletion is immediate and cannot be undone. Enter your password and confirm to proceed.</div></div>')
    with b:
        if st.button("Clear history only", key="clr_hist", icon=":material/history:", width="stretch"):
            db.clear_history(user["id"])
            st.rerun()
    st.html("<div style='height:12px'></div>")
    with st.form("delete_form", border=False):
        d1, d2, d3 = st.columns([1.4, 1.4, 1], vertical_alignment="bottom")
        with d1:
            pw = st.text_input("Password", type="password", key="del_pw")
        with d2:
            confirm = st.checkbox("I understand that this cannot be undone", key="del_ok")
        with d3:
            go = st.form_submit_button("Delete account", icon=":material/person_remove:")
    if go:
        row = db.get_user(user["id"])
        if not confirm:
            st.error("Tick the confirmation box to delete the account.")
        elif not auth.verify_password(pw or "", row["pw_salt"], row["pw_hash"], row["pw_algo"]):
            st.error("The password is incorrect.")
        else:
            db.delete_user(user["id"])
            state.logout("Your account and all associated data were deleted.")
            st.rerun()
