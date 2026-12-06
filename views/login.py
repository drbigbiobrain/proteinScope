"""Sign in and sign up."""

from __future__ import annotations

import streamlit as st

from src import auth, state, ui

ui.flash()
left, right = st.columns([1.05, 1], gap="large", vertical_alignment="center")

with left:
    st.html(
        f'<div class="ps-anim" style="padding:20px 10px 0 10px">'
        f'<div class="ps-auth-brand"><div class="ps-logo">{ui.icon("dna", 30, colour=ui.logo_ink())}</div>'
        '<div><div class="ps-brand-name">ProteinScope</div><div class="ps-brand-sub">ANALYSIS PLATFORM</div></div></div>'
        '<div class="ps-auth-title">Protein sequence analysis,<br>traceable to its sources.</div>'
        '<div class="ps-auth-text">Physicochemical characterisation, residue profiles, secondary structure estimation, '
        "pairwise alignment, mutation effects and structural context, with every result linked to the databases and "
        "published methods behind it.</div>"
        f'<div class="ps-helix-wrap" style="justify-content:flex-start;padding-left:40px;min-height:380px">{ui.helix_svg(140, 360)}</div></div>'
    )

with right:
    with st.container(key="card_auth"):
        tab_in, tab_up = st.tabs(["Login", "Sign Up"])
        with tab_in:
            with st.form("login_form", border=False):
                login_name = st.text_input("Username or email", key="li_user")
                pw = st.text_input("Password", type="password", key="li_pw")
                submitted = st.form_submit_button("Sign in", type="primary", width="stretch")
            if submitted:
                if not login_name or not pw:
                    st.error("Enter your username or email and your password.")
                else:
                    res = auth.login(login_name, pw)
                    if res.ok and res.user_id:
                        state.sign_in(res.user_id)
                        st.rerun()
                    else:
                        st.error(res.message)
            st.caption("Accounts lock for 5 minutes after 5 failed attempts. Sessions end after 30 minutes of inactivity.")

        with tab_up:
            full = st.text_input("Full name", key="su_name")
            if full and len(full.strip()) < 2:
                st.html('<div class="ps-field-err">Enter your full name.</div>')
            uname = st.text_input("Username", key="su_user")
            if uname and not auth.USERNAME_RE.match(uname.strip()):
                st.html('<div class="ps-field-err">Use 3-32 letters, digits, dots, hyphens or underscores.</div>')
            email = st.text_input("Email", key="su_email")
            if email and not auth.EMAIL_RE.match(email.strip()):
                st.html('<div class="ps-field-err">Enter a valid email address.</div>')
            pw1 = st.text_input("Password", type="password", key="su_pw")
            score, label, tips = auth.password_strength(pw1 or "")
            colours = ["#ef5a5a", "#ef5a5a", "#f0a33f", "#2cbcb3", "#2cbcb3"]
            width = 6 if not pw1 else (score + 1) * 20
            st.html(
                f'<div class="ps-strength"><div style="width:{width}%;background:{colours[score]}"></div></div>'
                f'<div class="ps-note" style="margin-bottom:10px">Strength: {label if pw1 else "not set"}'
                f'{" · add " + ", ".join(tips) if pw1 and tips else ""}</div>'
            )
            pw2 = st.text_input("Confirm password", type="password", key="su_pw2")
            if pw2:
                if pw1 != pw2:
                    st.html('<div class="ps-field-err">Passwords do not match.</div>')
                else:
                    st.html('<div class="ps-field-ok">Passwords match.</div>')
            if st.button("Create account", type="primary", width="stretch", key="su_go"):
                res = auth.register(full or "", uname or "", email or "", pw1 or "", pw2 or "")
                if res.ok:
                    st.success(res.message)
                else:
                    st.error(res.message)
