"""ProteinScope entry point: environment setup, authentication gate,
sidebar and routing only."""

from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

# OS-agnostic path setup so `src` and `views` import from any working directory.
ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

# Windows: use the selector event loop policy (Tornado compatibility).
if sys.platform.startswith("win") and hasattr(asyncio, "WindowsSelectorEventLoopPolicy"):
    try:
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())  # type: ignore[attr-defined]
    except Exception:  # noqa: BLE001 - policy API deprecated on newer Python versions
        pass

import streamlit as st  # noqa: E402

from src import db, state, ui  # noqa: E402

st.set_page_config(page_title="ProteinScope", page_icon=":material/genetics:", layout="wide", initial_sidebar_state="expanded")

db.init_db()
state.init_state()
state.enforce_timeout()
ui.inject_css()

PAGES = [
    ("views/dashboard.py", "Dashboard", ":material/grid_view:", "dashboard"),
    ("views/sequence_input.py", "Sequence Input", ":material/genetics:", "sequence-input"),
    ("views/physicochemical.py", "Physicochemical Analysis", ":material/science:", "physicochemical-analysis"),
    ("views/residue_profiles.py", "Residue Profiles", ":material/monitor_heart:", "residue-profiles"),
    ("views/secondary_structure.py", "Secondary Structure", ":material/layers:", "secondary-structure"),
    ("views/pairwise_alignment.py", "Pairwise Alignment", ":material/notes:", "pairwise-alignment"),
    ("views/mutation_analysis.py", "Mutation Analysis", ":material/shuffle:", "mutation-analysis"),
    ("views/structure_interactions.py", "Structure and Interactions", ":material/deployed_code:", "structure-and-interactions"),
]

user = state.current_user()

if user is None:
    login_page = st.Page("views/login.py", title="Sign in", url_path="login", default=True)
    st.navigation([login_page], position="hidden").run()
    st.stop()

pages = [st.Page(path, title=title, icon=ic, url_path=slug, default=(i == 0)) for i, (path, title, ic, slug) in enumerate(PAGES)]
account = st.Page("views/account.py", title="Account", icon=":material/person:", url_path="account")
current = st.navigation(pages + [account], position="hidden")

with st.sidebar:
    st.html(
        f'<div class="ps-brand"><div class="ps-logo">{ui.icon("dna", 30, colour=ui.logo_ink())}</div>'
        '<div><div class="ps-brand-name">ProteinScope</div><div class="ps-brand-sub">ANALYSIS PLATFORM</div></div></div>'
    )
    with st.container(key="navlist"):
        for pg, (path, title, ic, slug) in zip(pages + [account], PAGES + [("views/account.py", "Account", ":material/person:", "account")]):
            active = getattr(current, "title", None) == title
            with st.container(key=f"{'navactive' if active else 'nav'}_{slug.replace('-', '_')}"):
                st.page_link(pg, label=title, icon=ic)

    seq = state.active_sequence()
    if seq:
        st.html(
            f'<div class="ps-active-seq"><div class="lbl">ACTIVE SEQUENCE</div><div class="nm">{ui.esc(seq["name"])}</div>'
            f'<div class="sub">{len(seq["seq"])} residues</div></div>'
        )
    else:
        st.html('<div class="ps-active-seq"><div class="lbl">ACTIVE SEQUENCE</div><div class="none">None loaded</div></div>')

    with st.container(key="userrow", horizontal=True, vertical_alignment="center", gap="small"):
        with st.container(key="usercard", width="stretch"):
            initial = (user["full_name"] or user["username"])[:1].upper()
            st.html(
                f'<div class="ps-user"><div class="ps-avatar">{ui.esc(initial)}</div><div style="min-width:0">'
                f'<div class="nm">{ui.esc(user["full_name"])}</div><div class="em">{ui.esc(user["email"])}</div></div></div>'
            )
            st.page_link(account, label="Account")
        with st.container(key="themebtn", width="content"):
            dark = ui.theme() == "dark"
            if st.button("", icon=":material/light_mode:" if dark else ":material/dark_mode:", help="Switch to light mode" if dark else "Switch to dark mode", key="theme_toggle"):
                st.session_state["theme"] = "light" if dark else "dark"
                st.rerun()
        with st.container(key="logoutbtn", width="content"):
            if st.button("", icon=":material/logout:", help="Sign out", key="logout"):
                state.logout("You have been signed out.")
                st.rerun()

ui.flash()
current.run()
