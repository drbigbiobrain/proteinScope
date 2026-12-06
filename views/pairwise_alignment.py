"""Module 5: Pairwise Alignment."""

from __future__ import annotations

import streamlit as st

from src import state, ui
from src.alignment import align, alignment_report
from src.provenance import SourceRecord, sources_header_lines, user_source
from src.references import PAGE_METHODS
from src.sequence import clean_sequence, describe_header, parse_fasta, validate_sequence
from src.structure_api import FetchError, fetch_uniprot_with_source

ui.page_header(
    "Module 5",
    "Pairwise Alignment",
    "Global and local alignment of the loaded sequence against a second protein, scored with BLOSUM62 and affine gap penalties.",
)
seq = state.active_sequence()
if not seq:
    ui.no_sequence_notice("pairwise alignment")
    st.stop()

src_a = state.sequence_source()
ui.sequence_banner(seq)

with ui.card("alignin", "Second sequence", "Paste a sequence or FASTA record, or retrieve one by UniProt accession."):
    t1, t2 = st.tabs([":material/content_paste: Paste", ":material/cloud_download: UniProt"])
    with t1:
        raw_b = st.text_area("Sequence B", height=150, placeholder=">sp|P68871|HBB_HUMAN Haemoglobin subunit beta\nMVHLTPEEKSAVTALWGKVNVDEVGGEALGRLLVVYPWTQRF...", key="al_raw")
        if st.button("Use pasted sequence", key="al_use_paste", icon=":material/check:"):
            h, sq = parse_fasta(raw_b)
            ok, msg = validate_sequence(sq)
            if ok:
                st.session_state["seq_b"] = {"name": describe_header(h)["name"] if h else "Pasted sequence", "seq": clean_sequence(sq), "source": user_source("Second sequence, pasted").to_dict()}
                st.session_state.pop("align_result", None)
            else:
                st.error(msg)
    with t2:
        c1, c2 = st.columns([2, 1], vertical_alignment="bottom")
        with c1:
            acc_b = st.text_input("UniProt accession", placeholder="P68871", key="al_acc")
        with c2:
            if st.button("Retrieve", key="al_fetch", icon=":material/search:", width="stretch"):
                try:
                    text, rec = fetch_uniprot_with_source(acc_b)
                    h, sq = parse_fasta(text)
                    ok, msg = validate_sequence(sq)
                    if not ok:
                        st.error(f"The UniProt record cannot be aligned: {msg}")
                    else:
                        st.session_state["seq_b"] = {"name": describe_header(h)["name"], "seq": sq, "source": rec.to_dict()}
                        st.session_state.pop("align_result", None)
                except FetchError as exc:
                    st.error(str(exc))
    b = st.session_state.get("seq_b")
    if b:
        st.html(f'<div class="ps-tags"><span class="ps-tag">Sequence B: {ui.esc(b["name"])}</span><span class="ps-tag">{len(b["seq"])} residues</span></div>')

    st.html("<div style='border-bottom:1px solid var(--border);margin:14px -30px 18px -30px'></div>")
    m1, m2, m3, m4 = st.columns([1.4, 1, 1, 1.2], vertical_alignment="bottom")
    with m1:
        mode_label = st.radio("Algorithm", ["Needleman-Wunsch (global)", "Smith-Waterman (local)"], key="al_mode")
    with m2:
        g_open = st.number_input("Gap open", 0.0, 50.0, 10.0, 0.5, key="al_open")
    with m3:
        g_ext = st.number_input("Gap extend", 0.0, 20.0, 0.5, 0.1, key="al_ext")
    with m4:
        run = st.button("Align", type="primary", icon=":material/play_arrow:", width="stretch", key="al_go", disabled=not b)

if run and b:
    mode = "global" if mode_label.startswith("Needleman") else "local"
    ph = ui.progress_placeholder("Filling the dynamic programming matrices")
    try:
        res = align(seq["seq"], b["seq"], mode, g_open, g_ext)
        st.session_state["align_result"] = {"res": res, "mode_label": mode_label, "open": g_open, "ext": g_ext, "b": b}
        src_b = SourceRecord.from_dict(b["source"])
        state.record("Pairwise Alignment", f"{mode_label}: score {res.score:g}, identity {res.identity_pct:.1f}% vs {b['name']}", [s for s in (src_a, src_b) if s], PAGE_METHODS["alignment"])
    except ValueError as exc:
        st.error(str(exc))
    ph.empty()

out = st.session_state.get("align_result")
if out:
    res, b = out["res"], out["b"]
    st.html("<div style='height:24px'></div>")
    ui.metric_grid(
        [
            ui.metric_html("Score", res.score, 1, sub=out["mode_label"]),
            ui.metric_html("Identity", res.identity_pct, 1, "%", sub=f"{res.identities}/{res.length} positions", thousands=False),
            ui.metric_html("Similarity", res.similarity_pct, 1, "%", sub=f"{res.similarities}/{res.length} positions", thousands=False),
            ui.metric_html("Gaps", res.gaps, 0, sub=f"{res.gap_pct:.1f}% of {res.length} columns"),
        ]
    )
    src_b = SourceRecord.from_dict(b["source"])
    sources = [s for s in (src_a, src_b) if s]
    report = alignment_report(res, seq["name"], b["name"], out["open"], out["ext"])
    header = "\n".join(sources_header_lines(sources, PAGE_METHODS["alignment"]))
    with ui.card("alignout", "Alignment", f"Residues {res.start_a}-{res.end_a} of A against {res.start_b}-{res.end_b} of B. '|' identical, ':' similar, '.' neutral."):
        if res.length == 0:
            st.html('<div class="ps-empty">No positive-scoring local alignment was found.</div>')
        else:
            from src.alignment import format_alignment

            st.html(f'<div class="ps-mono-block">{ui.esc(format_alignment(res, "A", "B"))}</div>')
        st.html("<div style='height:16px'></div>")
        st.download_button("Download alignment", header + "\n\n" + report, file_name="proteinscope_alignment.txt", mime="text/plain", icon=":material/download:", key="al_dl")
    st.html("<div style='height:14px'></div>")
    ui.render_sources(sources, PAGE_METHODS["alignment"], note="Sequence A is the active sequence; sequence B is listed with its source. Gap cost = open + (length - 1) x extend.")
else:
    st.html("<div style='height:14px'></div>")
    ui.render_sources([s for s in [src_a] if s], PAGE_METHODS["alignment"])
