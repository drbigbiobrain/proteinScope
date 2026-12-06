"""Module 3: Residue Profiles."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src import state, ui, viz
from src.provenance import csv_with_sources
from src.references import PAGE_METHODS
from src.sequence import KYTE_DOOLITTLE, SCALES, hydrophobic_moment, sliding_window, transmembrane_segments

right = ui.page_header(
    "Module 3",
    "Residue Profiles",
    "Window-averaged residue scales along the sequence, estimated hydrophobic segments and helical wheel projections.",
)
seq = state.active_sequence()
if not seq:
    ui.no_sequence_notice("residue profiles")
    st.stop()

s = seq["seq"]
src = state.sequence_source()
ui.sequence_banner(seq)

with st.container(key="card_hydro"):
    st.html('<div class="ps-card-head" style="padding-bottom:16px;margin-bottom:0;border:none"><div class="t">Kyte-Doolittle hydropathy</div>'
            '<div class="s">Kyte &amp; Doolittle, 1982. Values are averaged over the selected window and centred on the middle residue.</div></div>')
    a, b, _ = st.columns([1, 1.3, 1.6], vertical_alignment="center")
    with a:
        max_w = max(3, min(31, len(s) if len(s) % 2 else len(s) - 1))
        window = st.slider("Window", 3, max_w, min(9, max_w), 2, key="rp_window")
    with b:
        overlay_name = st.selectbox("Second scale on the same plot", ["None", "Hopp-Woods hydrophilicity", "Flexibility (Vihinen)"], key="rp_overlay")
    st.html("<div style='border-bottom:1px solid var(--border);margin:6px -30px 14px -30px'></div>")
    pos, vals = sliding_window(s, KYTE_DOOLITTLE, window)
    overlay = None
    if overlay_name != "None":
        opos, ovals = sliding_window(s, SCALES[overlay_name][0], window)
        overlay = (opos, ovals, overlay_name)
    tm = transmembrane_segments(s, window, 1.6)
    st.plotly_chart(viz.profile_plot(pos, vals, s, "Kyte-Doolittle", overlay, tm, 1.6), theme=None, config=viz.CONFIG, key="rp_plot")
    st.caption("Shaded bands mark windows whose average is at least 1.6 (dotted line), the Kyte-Doolittle transmembrane criterion; this is an estimate.")

methods = list(PAGE_METHODS["residue_profiles"])
state.record("Residue Profiles", f"hydropathy profile, window {window}, {len(tm)} estimated transmembrane segment{'s' if len(tm) != 1 else ''}", [src] if src else [], methods)

st.html("<div style='height:14px'></div>")
c1, c2 = st.columns([1, 1.3], gap="large")
with c1:
    with ui.card("tm", "Estimated transmembrane segments", "Derived from the Kyte-Doolittle profile at the current window."):
        if tm:
            rows = [{"Range": f"{t['start']}-{t['end']}", "Length": t["length"], "Peak": f"{t['peak']:.2f}", "Segment": t["segment"]} for t in tm]
            st.html(ui.html_table(rows, ["Range", "Length", "Peak", "Segment"], classes={"Range": "mono", "Segment": "mono trunc"}, max_height=360))
        else:
            st.html('<div class="ps-empty">No segment reaches the transmembrane threshold at this window size. Soluble proteins commonly show none.</div>')
        if window < 19:
            st.caption("Kyte and Doolittle recommend a window of 19 for transmembrane estimation.")
        st.html('<div class="ps-note" style="margin-top:18px">This is a hydropathy heuristic, not a topology prediction. Confirm candidates against experimental data or a dedicated transmembrane predictor.</div>')
        csv = pd.DataFrame({"position": pos, "residue": [s[p - 1] for p in pos], "kyte_doolittle": [round(v, 4) for v in vals]})
        if overlay:
            csv[overlay_name] = [round(v, 4) for v in overlay[1]]
        st.html("<div style='height:12px'></div>")
        st.download_button("Download profile CSV", csv_with_sources(csv.to_csv(index=False), [src] if src else [], methods), file_name="proteinscope_residue_profile.csv", mime="text/csv", icon=":material/download:", key="rp_csv")
with c2:
    with ui.card("wheel", "Helical wheel", "Residues projected on a 3.6-residue repeat, coloured by side-chain class."):
        f1, f2, _ = st.columns([1, 1, 2])
        with f1:
            start = st.number_input("From", 1, len(s), 1, key="hw_from")
        with f2:
            end = st.number_input("To", 1, len(s), min(len(s), 18), key="hw_to")
        if end < start:
            st.error("The end position must not precede the start position.")
        elif end - start + 1 > 36:
            st.error("Select at most 36 residues for a readable wheel.")
        else:
            segment = s[start - 1 : end]
            mom = hydrophobic_moment(segment)
            st.plotly_chart(viz.helical_wheel(segment, int(start), mom), theme=None, config=viz.CONFIG, key="hw_plot")
            st.html(
                f'<div style="text-align:center" class="ps-note">Hydrophobic moment {mom[0]:.2f} at {mom[1]:.1f}° (Kyte-Doolittle scale, 100° per residue)</div>'
                '<div class="ps-legend" style="justify-content:center"><span><i style="background:#f0a03c"></i>Hydrophobic</span>'
                '<span><i style="background:#2cbcb3"></i>Polar</span><span><i style="background:#a786e6"></i>Charged</span></div>'
            )

st.html("<div style='height:14px'></div>")
ui.render_sources([src] if src else [], methods, note="Profiles and transmembrane segments are estimates derived from residue scales.")
