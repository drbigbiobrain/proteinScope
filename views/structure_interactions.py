"""Module 7: Structure and Interactions."""

from __future__ import annotations

from collections import Counter

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from src import state, ui, viz
from src.provenance import SourceRecord, csv_with_sources, safe_link_html
from src.references import PAGE_METHODS
from src.structure_api import (
    FetchError,
    fetch_alphafold_with_source,
    fetch_pdb_file_with_source,
    fetch_pdb_metadata_with_source,
    fetch_string_with_source,
)
from src.structure_viz import COLOURS, STYLES, chain_summary, phi_psi, ramachandran_region, viewer_html

ui.page_header(
    "Module 7",
    "Structure and Interactions",
    "Experimental coordinates from the RCSB PDB and predicted models from AlphaFold, with torsion statistics and functional partners from STRING.",
)
seq = state.active_sequence()
if not seq:
    ui.no_sequence_notice("structure and interaction lookup")
    st.stop()

ui.sequence_banner(seq)
acc = seq.get("accession", "")
methods = PAGE_METHODS["structure"]

c1, c2 = st.columns(2, gap="large")
with c1:
    with ui.card("rcsb", "RCSB PDB", "Experimental structures in PDB format."):
        a, b = st.columns([1.4, 1], vertical_alignment="bottom")
        with a:
            pdb_id = st.text_input("PDB ID", placeholder="1A3N", key="pdb_id", label_visibility="collapsed")
        with b:
            go_pdb = st.button("Retrieve", type="primary", icon=":material/search:", key="pdb_go", width="stretch")
        st.html('<div class="ps-note" style="font-size:17px;margin-top:6px">Four-character identifiers only. Entries published solely as mmCIF are reported rather than guessed.</div>')
with c2:
    with ui.card("afdb", "AlphaFold DB", "Predicted models, coloured by pLDDT confidence."):
        a, b = st.columns([1.4, 1], vertical_alignment="bottom")
        with a:
            af_acc = st.text_input("UniProt accession", value=acc, placeholder="P00750", key="af_acc", label_visibility="collapsed")
        with b:
            go_af = st.button("Retrieve model", type="primary", icon=":material/search:", key="af_go", width="stretch")
        st.html('<div class="ps-note" style="font-size:17px;margin-top:6px">Models are retrieved for the canonical UniProt accession at the highest published version.</div>')

if go_pdb and not pdb_id.strip():
    st.error("Enter a four-character PDB ID, for example 1A3N.", icon=":material/error:")
elif go_pdb:
    ph = ui.progress_placeholder("Retrieving coordinates from the RCSB PDB")
    try:
        text, rec = fetch_pdb_file_with_source(pdb_id)
        try:
            meta, mrec = fetch_pdb_metadata_with_source(pdb_id)
        except FetchError as exc:
            meta, mrec = {"Note": str(exc)}, None
        st.session_state["structure"] = {"text": text, "meta": meta, "sources": [r.to_dict() for r in (rec, mrec) if r], "kind": "pdb", "id": rec.identifier}
        state.record("Structure and Interactions", f"RCSB PDB {rec.identifier}: {meta.get('Method', '')} {meta.get('Resolution', '')}".strip(), [r for r in (rec, mrec) if r], ["rcsb_pdb2023", "3dmol2015"])
    except FetchError as exc:
        st.error(str(exc), icon=":material/error:")
    ph.empty()
if go_af and not af_acc.strip():
    st.error("Enter a UniProt accession, for example P69905.", icon=":material/error:")
elif go_af:
    ph = ui.progress_placeholder("Retrieving the AlphaFold model")
    try:
        text, meta, rec = fetch_alphafold_with_source(af_acc)
        st.session_state["structure"] = {"text": text, "meta": meta, "sources": [rec.to_dict()], "kind": "alphafold", "id": rec.identifier}
        state.record("Structure and Interactions", f"AlphaFold model {meta.get('Model', rec.identifier)}", [rec], ["alphafold2021", "alphafold_db2022", "3dmol2015"])
    except FetchError as exc:
        st.error(str(exc), icon=":material/error:")
    ph.empty()

struct = st.session_state.get("structure")
if struct:
    srcs = [SourceRecord.from_dict(d) for d in struct["sources"]]
    is_af = struct["kind"] == "alphafold"
    st.html("<div style='height:24px'></div>")
    v1, v2 = st.columns([1.7, 1], gap="large")
    with v1:
        with ui.card("viewer", f"{'AlphaFold model' if is_af else 'Structure'} {struct['id']}", "Interactive viewer: drag to rotate, scroll to zoom."):
            o1, o2 = st.columns(2)
            with o1:
                style = st.selectbox("Representation", list(STYLES.keys()), key="v_style")
            with o2:
                default_colour = 3 if is_af else 0
                colour = st.selectbox("Colouring", COLOURS, index=default_colour, key="v_colour")
            components.html(viewer_html(struct["text"], style, colour, is_af, ui.theme() == "dark", 520), height=520)
            st.download_button("Download PDB file", struct["text"], file_name=f"{struct['id']}{'_alphafold' if is_af else ''}.pdb", mime="chemical/x-pdb", icon=":material/download:", key="pdb_dl")
    with v2:
        with ui.card("meta", "Metadata"):
            rows = [{"Field": k, "Value": v} for k, v in struct["meta"].items() if v and k != "Model URL"]
            chains = chain_summary(struct["text"])
            rows.append({"Field": "Chains", "Value": ", ".join(f"{c or '-'} ({n} residues)" for c, n in chains.items())})
            st.html(ui.html_table(rows, ["Field", "Value"], classes={"Field": "muted"}, max_height=600))
            page = srcs[0].page_url
            st.html(f'<div class="ps-note" style="margin-top:14px">{safe_link_html(page, ("AlphaFold DB entry " if is_af else "RCSB PDB entry ") + struct["id"])}</div>')

    angles = phi_psi(struct["text"])
    st.html("<div style='height:14px'></div>")
    r1, r2 = st.columns([1.5, 1], gap="large")
    with r1:
        with ui.card("rama", "Ramachandran plot", "Backbone phi and psi angles computed from the coordinates (first model)."):
            if angles:
                st.plotly_chart(viz.ramachandran_plot(angles), theme=None, config=viz.CONFIG, key="rama")
            else:
                st.html('<div class="ps-empty">No consecutive backbone atoms were found to compute torsion angles.</div>')
    with r2:
        with ui.card("ramastats", "Torsion statistics", "Approximate rectangular region boundaries."):
            if angles:
                counts = Counter(ramachandran_region(a["phi"], a["psi"], a["resname"]) for a in angles)
                total = len(angles)
                rows = [{"Region": k, "Residues": counts.get(k, 0), "Share": f"{100 * counts.get(k, 0) / total:.1f}%"} for k in ["Right-handed helix", "Beta", "Left-handed helix", "Glycine", "Other"]]
                st.html(ui.html_table(rows, ["Region", "Residues", "Share"], classes={"Residues": "mono", "Share": "mono"}))
                st.html(f'<div class="ps-note" style="margin-top:12px">{total} residues with defined phi and psi.</div>')
                rdf = pd.DataFrame(angles)
                st.html("<div style='height:12px'></div>")
                st.download_button("Download angles CSV", csv_with_sources(rdf.to_csv(index=False), srcs, ["ramachandran1963"]), file_name=f"{struct['id']}_phi_psi.csv", mime="text/csv", icon=":material/download:", key="rama_dl")
    st.html("<div style='height:14px'></div>")
    ui.render_sources(srcs, (["alphafold2021", "alphafold_db2022"] if is_af else ["rcsb_pdb2023"]) + ["3dmol2015", "ramachandran1963"], note="Structure file link and viewer citation listed below.")

st.html("<div style='height:24px'></div>")
SPECIES = {"Human (9606)": 9606, "Mouse (10090)": 10090, "Rat (10116)": 10116, "Yeast (4932)": 4932, "E. coli K-12 (511145)": 511145, "Fruit fly (7227)": 7227, "Nematode (6239)": 6239, "Zebrafish (7955)": 7955, "Arabidopsis (3702)": 3702}
with ui.card("string", "STRING interaction partners", "Functional associations retrieved from the STRING database for the selected organism."):
    a, b, c, d = st.columns([1.6, 1.1, 1.2, 0.7], vertical_alignment="bottom")
    with a:
        ident = st.text_input("Protein identifier", value=acc, placeholder="P00750 or PLAT", key="str_id")
    with b:
        org = st.selectbox("Organism", list(SPECIES.keys()), key="str_org")
    with c:
        thr = st.slider("Score threshold", 0.15, 0.99, 0.40, 0.01, key="str_thr")
    with d:
        go_str = st.button("Query", type="primary", icon=":material/hub:", key="str_go", width="stretch")

if go_str and not ident.strip():
    st.error("Enter a protein identifier such as a UniProt accession or gene name.", icon=":material/error:")
elif go_str:
    ph = ui.progress_placeholder("Querying STRING")
    try:
        edges, rec = fetch_string_with_source(ident, SPECIES[org], thr)
        st.session_state["string"] = {"edges": edges, "source": rec.to_dict(), "query": ident}
        state.record("Structure and Interactions", f"STRING {ident}: {len(edges)} associations at score {thr:.2f}", [rec], ["string2023"])
    except FetchError as exc:
        st.error(str(exc), icon=":material/error:")
    ph.empty()

sres = st.session_state.get("string")
if sres:
    rec = SourceRecord.from_dict(sres["source"])
    edges = sres["edges"]
    st.html("<div style='height:14px'></div>")
    if not edges:
        st.info("STRING returned no associations above the selected threshold.", icon=":material/info:")
    else:
        n1, n2 = st.columns([1.5, 1], gap="large")
        with n1:
            with ui.card("net", "Interaction network", f"{len(edges)} associations; edge width scales with the combined score."):
                st.plotly_chart(viz.network_plot(edges, sres["query"]), theme=None, config=viz.CONFIG, key="net")
        with n2:
            with ui.card("nettable", "Associations"):
                rows = sorted(
                    [{"Protein A": e.get("preferredName_A", ""), "Protein B": e.get("preferredName_B", ""), "Score": float(e.get("score", 0)), "Taxon": e.get("ncbiTaxonId", "")} for e in edges],
                    key=lambda r: -r["Score"],
                )
                st.html(ui.html_table(rows, ["Protein A", "Protein B", "Score"], fmt={"Score": ".3f"}, classes={"Protein A": "strong", "Score": "mono"}, max_height=430))
                df = pd.DataFrame(edges)
                st.html("<div style='height:12px'></div>")
                st.download_button("Download CSV", csv_with_sources(df.to_csv(index=False), [rec], ["string2023"]), file_name=f"string_{sres['query']}.csv", mime="text/csv", icon=":material/download:", key="str_dl")
    st.html("<div style='height:14px'></div>")
    ui.render_sources([rec], ["string2023"], note="The exact STRING API query, including the score threshold and species, is listed as the data link.")
