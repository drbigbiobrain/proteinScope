"""Module 1: Sequence Input."""

from __future__ import annotations

import streamlit as st

from src import state, ui
from src.provenance import SourceRecord, user_source
from src.sequence import (
    EXAMPLES,
    clean_sequence,
    describe_header,
    is_nucleotide,
    parse_multi_fasta,
    translate,
    validate_sequence,
)
from src.structure_api import FetchError, fetch_uniprot_with_source

ui.page_header(
    "Module 1",
    "Sequence Input",
    "Paste residues, upload a FASTA file or retrieve an entry by UniProt accession. Multi-record files are supported and nucleotide input can be translated.",
)

PLACEHOLDER = ">sp|P69905|HBA_HUMAN Haemoglobin subunit alpha\nVLSPADKTNVKAAWGKVGAHAGEYGAEALERMFLSFPTTKTYFPHFDLSH..."


def load_records(text: str, source: SourceRecord, origin: str) -> None:
    """Store parsed records for selection and translation."""
    recs = parse_multi_fasta(text)
    if not recs:
        st.session_state["pending"] = None
        st.session_state["input_error"] = "No sequence was found in the input."
        return
    st.session_state["pending"] = {"records": [(r.header, r.seq) for r in recs], "source": source.to_dict(), "origin": origin}
    st.session_state["input_error"] = None


def commit(header: str, seq: str, source: SourceRecord, origin: str) -> None:
    """Validate and load a protein sequence."""
    ok, msg = validate_sequence(seq)
    if not ok:
        st.session_state["input_error"] = msg
        return
    info = describe_header(header)
    acc = info["accession"] or (source.identifier if source.name == "UniProt" else "")
    state.set_sequence(info["name"], clean_sequence(seq), source, acc, info["organism"], origin)
    st.session_state["pending"] = None
    st.session_state["input_error"] = None
    method = ["uniprot2023"] if source.name == "UniProt" else []
    state.record("Sequence Input", f"{origin}: {len(seq)} residues loaded", [source], method, info["name"])
    st.session_state["flash_ok"] = f"{info['name']} loaded ({len(seq)} residues)."


left, right = st.columns([1.55, 1], gap="large")

with left:
    with ui.card("source", "Source", "Only the 20 standard amino acids are accepted once the sequence is loaded."):
        t_paste, t_upload, t_uni = st.tabs([":material/content_paste: Paste", ":material/upload_file: Upload", ":material/cloud_download: UniProt"])
        with t_paste:
            raw = st.text_area("Sequence or FASTA text", height=260, placeholder=PLACEHOLDER, key="paste_text")
            if st.button("Load sequence", type="primary", key="paste_go", icon=":material/check:"):
                if not raw.strip():
                    st.session_state["input_error"] = "Paste a sequence or FASTA text first."
                else:
                    load_records(raw, user_source("Pasted sequence"), "Pasted")
        with t_upload:
            up = st.file_uploader("FASTA file (.fasta, .fa, .txt)", type=["fasta", "fa", "faa", "txt"], key="upload")
            if up is not None and st.button("Read file", type="primary", key="upload_go", icon=":material/check:"):
                if up.size > 5_000_000:
                    st.session_state["input_error"] = "Files larger than 5 MB are not accepted."
                else:
                    try:
                        text = up.getvalue().decode("utf-8", errors="strict")
                    except UnicodeDecodeError:
                        text = ""
                        st.session_state["input_error"] = "The file is not readable text. Upload a plain-text FASTA file."
                    if text:
                        load_records(text, user_source(f"Uploaded file {up.name}"), "Uploaded")
        with t_uni:
            c1, c2 = st.columns([2, 1], vertical_alignment="bottom")
            with c1:
                acc = st.text_input("UniProt accession", placeholder="P00750", key="uni_acc")
            with c2:
                go = st.button("Retrieve", type="primary", key="uni_go", icon=":material/search:", width="stretch")
            st.caption("Retrieved from the UniProtKB REST service. The entry page and retrieval time are recorded with the sequence.")
            if go:
                ph = ui.progress_placeholder("Contacting UniProt")
                try:
                    text, src = fetch_uniprot_with_source(acc)
                    ph.empty()
                    load_records(text, src, "Uniprot")
                except FetchError as exc:
                    ph.empty()
                    st.session_state["input_error"] = str(exc)

    err = st.session_state.get("input_error")
    if err:
        st.error(err, icon=":material/error:")
    ok_msg = st.session_state.pop("flash_ok", None)
    if ok_msg:
        st.success(ok_msg, icon=":material/check_circle:")

    pending = st.session_state.get("pending")
    if pending:
        records = pending["records"]
        source = SourceRecord.from_dict(pending["source"])
        with ui.card("pending", "Select and confirm", f"{len(records)} record{'s' if len(records) != 1 else ''} found."):
            labels = [f"{i + 1}. {h[:80]} ({len(s)} characters)" for i, (h, s) in enumerate(records)]
            idx = st.selectbox("Record to analyse", range(len(records)), format_func=lambda i: labels[i], key="rec_idx") if len(records) > 1 else 0
            header, seq = records[idx]
            if is_nucleotide(seq):
                st.info("This record contains only nucleotide symbols (A, C, G, T or U). Translate it to protein to continue.", icon=":material/info:")
                frame = st.radio("Reading frame", [1, 2, 3], horizontal=True, key="frame")
                to_stop = st.checkbox("Stop at the first stop codon", value=True, key="to_stop")
                prot = translate(seq, frame - 1, to_stop)
                st.html(f'<div class="ps-seq-current">{ui.esc(prot or "(no complete codon)")}</div>')
                if st.button("Translate and load", type="primary", key="tr_go"):
                    src = SourceRecord.from_dict(source.to_dict())
                    src.note = (src.note + "; " if src.note else "") + f"translated from nucleotides, frame {frame}"
                    commit(header + " (translated)", prot.replace("*", ""), src, pending["origin"])
                    st.rerun()
            else:
                ok, msg = validate_sequence(seq)
                (st.success if ok else st.error)(msg)
                if ok and st.button("Load this record", type="primary", key="rec_go"):
                    commit(header, seq, source, pending["origin"])
                    st.rerun()
    elif not err:
        pass

    st.html("<div style='height:10px'></div>")
    with ui.card("examples", "Example sequences", "Load a reference protein to explore the modules."):
        cols = st.columns(3, gap="medium")
        for col, (acc_id, ex) in zip(cols, EXAMPLES.items()):
            with col:
                with st.container(key=f"ex_{acc_id}"):
                    st.html(f'<div class="ps-ex-t">{ex["name"]}</div><div class="ps-ex-a">{acc_id}</div><div class="ps-ex-d">{ex["description"]}</div>')
                    if st.button(f"Load {ex['name']}", key=f"exbtn_{acc_id}"):
                        src = SourceRecord(
                            name="Built-in example",
                            identifier=f"UniProt {acc_id}",
                            page_url=f"https://www.uniprot.org/uniprotkb/{acc_id}/entry",
                            note="Sequence bundled with the application" + ("; initiator methionine removed (mature chain)" if acc_id == "P69905" else ""),
                        )
                        state.set_sequence(ex["name"], ex["seq"], src, acc_id, ex["organism"], "Example")
                        state.record("Sequence Input", f"Example: {len(ex['seq'])} residues loaded", [src], ["uniprot2023"], ex["name"])
                        st.rerun()

with right:
    seq = state.active_sequence()
    with st.container(key="card_current"):
        h1, h2 = st.columns([2, 1], vertical_alignment="center")
        with h1:
            st.html('<div class="ps-card-head flush" style="margin-bottom:0;padding-bottom:0"><div class="t">Current sequence</div></div>')
        with h2:
            if seq and st.button("Clear", icon=":material/delete:", key="clear_seq"):
                state.clear_sequence()
                st.rerun()
        st.html("<div style='border-bottom:1px solid var(--border);margin:14px -30px 22px -30px'></div>")
        if seq:
            tags = f'<span class="ps-tag">{ui.esc(seq.get("origin", ""))}</span><span class="ps-tag">{len(seq["seq"])} residues</span>'
            if seq.get("accession"):
                tags += f'<span class="ps-tag mono">{ui.esc(seq["accession"])}</span>'
            org = f'<div class="ps-note" style="font-size:17px;margin-bottom:14px">{ui.esc(seq["organism"])}</div>' if seq.get("organism") else ""
            blocks = " ".join(seq["seq"][i : i + 10] for i in range(0, len(seq["seq"]), 10))
            st.html(f'<div class="ps-ex-t" style="font-size:21px">{ui.esc(seq["name"])}</div><div class="ps-tags">{tags}</div>{org}<div class="ps-seq-current">{ui.esc(blocks)}</div><div style="height:16px"></div>')
            if st.button("Run physicochemical analysis", type="primary", width="stretch", key="run_pc"):
                st.switch_page("views/physicochemical.py")
            src = state.sequence_source()
            if src:
                ui.render_sources([src], ["uniprot2023"] if src.name == "UniProt" else [])
        else:
            st.html('<div class="ps-empty">No sequence loaded.</div>')

    st.html("<div style='height:10px'></div>")
    with ui.card("guidance", "Input guidance"):
        st.html(
            '<div class="ps-mod-d" style="display:flex;flex-direction:column;gap:22px">'
            "<div>Headers beginning with a greater-than sign are treated as FASTA records.</div>"
            "<div>Whitespace, digits and carriage returns are removed before validation.</div>"
            "<div>Nucleotide input containing only A, C, G, T or U is detected automatically.</div>"
            "<div>Sequences shorter than two residues are rejected for analysis.</div></div>"
        )
