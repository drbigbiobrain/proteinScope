"""Dashboard: loaded sequence, headline values, modules, recent analyses
and the Sources and References panel."""

from __future__ import annotations

import streamlit as st

from src import db, state, ui
from src.sequence import gravy, isoelectric_point, molecular_weight

user = state.current_user()
seq = state.active_sequence()
first = (user["full_name"] or user["username"]).split()[0]

right = ui.page_header(
    "Workspace",
    f"Welcome, {first}",
    "One workspace for sequence characterisation, secondary structure estimation, alignment, mutation effects and structural context.",
)
with right:
    if st.button("Sequence input", icon=":material/genetics:", type="primary", key="hdr_seq"):
        st.switch_page("views/sequence_input.py")

with st.container(key="card_hero"):
    a, b = st.columns([3.2, 1], vertical_alignment="center")
    with a:
        if seq:
            origin = seq.get("origin", "")
            acc = f'<span class="ps-banner"><span class="mono" style="margin-left:14px">{ui.esc(seq["accession"])}</span></span>' if seq.get("accession") else ""
            sub = seq["name"] + (f", {seq['organism']}" if seq.get("organism") else "")
            preview = seq["seq"][:320] + ("..." if len(seq["seq"]) > 320 else "")
            st.html(
                f'<div style="display:flex;align-items:center;gap:12px"><span class="ps-pill ok">Loaded</span>'
                f'<span class="ps-pill plain">{ui.esc(origin)}</span>{acc}</div>'
                f'<div class="ps-hero-title">{ui.esc(seq["name"])}</div><div class="ps-hero-text">{ui.esc(sub)}</div>'
                f'<div class="ps-seqbox">{ui.esc(preview)}</div>'
            )
            c1, c2, _ = st.columns([1.7, 1.1, 1.2])
            with c1:
                if st.button("Open physicochemical analysis", type="primary", key="hero_pc"):
                    st.switch_page("views/physicochemical.py")
            with c2:
                if st.button("Manage sequence", key="hero_manage"):
                    st.switch_page("views/sequence_input.py")
        else:
            st.html(
                '<span class="ps-pill">No sequence</span><div class="ps-hero-title">Load a sequence to begin</div>'
                '<div class="ps-hero-text">Paste residues, upload a FASTA file or retrieve a UniProt entry.<br>'
                "Every module works from the sequence loaded here.</div><div style='height:30px'></div>"
            )
            if st.button("Open sequence input", type="primary", key="hero_open"):
                st.switch_page("views/sequence_input.py")
    with b:
        st.html(f'<div class="ps-helix-wrap">{ui.helix_svg(130, 350)}</div>')

st.html("<div style='height:34px'></div>")
s = seq["seq"] if seq else ""
ui.metric_grid(
    [
        ui.metric_html("Length", len(s), 0, "residues"),
        ui.metric_html("Molecular weight", molecular_weight(s) if s else 0.0, 1, "Da"),
        ui.metric_html("Theoretical pI", isoelectric_point(s) if s else 0.0, 2, thousands=False),
        ui.metric_html("GRAVY", gravy(s) if s else 0.0, 3, sub="Kyte-Doolittle grand average", thousands=False),
    ]
)

st.html('<div class="ps-section-label">ANALYSIS MODULES</div>')
MODULES = [
    ("sequence_input", "dna", "Sequence Input", "Paste, upload or retrieve by UniProt accession, with multi-record FASTA handling and nucleic acid translation."),
    ("physicochemical", "flask", "Physicochemical Analysis", "Molecular weight, isoelectric point, GRAVY, instability and aliphatic indices, extinction coefficients and charge titration."),
    ("residue_profiles", "activity", "Residue Profiles", "Kyte-Doolittle hydropathy with transmembrane estimation, alternative scales and helical wheel projections."),
    ("secondary_structure", "layers", "Secondary Structure", "Chou-Fasman propensity assignment with per-residue maps and helix, sheet and coil proportions."),
    ("pairwise_alignment", "align", "Pairwise Alignment", "Needleman-Wunsch and Smith-Waterman alignment with BLOSUM62 and adjustable gap penalties."),
    ("mutation_analysis", "shuffle", "Mutation Analysis", "Point mutation effects on mass, isoelectric point, hydropathy and substitution scores, with biophysical flags."),
    ("structure_interactions", "box", "Structure and Interactions", "RCSB PDB and AlphaFold models, interactive three-dimensional viewer, Ramachandran statistics and STRING networks."),
]
for row in range(0, len(MODULES), 3):
    cols = st.columns(3, gap="medium")
    for col, (mod, ic, title, desc) in zip(cols, MODULES[row : row + 3]):
        with col:
            with st.container(key=f"mod_{mod}"):
                st.html(f'<div class="ps-mod-ico">{ui.icon(ic, 24)}</div><div class="ps-mod-t">{title}</div><div class="ps-mod-d">{desc}</div>')
                st.page_link(f"views/{mod}.py", label=title)
    st.html("<div style='height:10px'></div>")

st.html("<div style='height:26px'></div>")
hist = db.get_history(user["id"], limit=5)
with ui.card("recent", "Recent analyses", "The last five analyses recorded for this account."):
    if hist:
        rows = [
            {"Tool": h["tool"], "Sequence": h["sequence_name"], "Result": h["summary"], "Sources": ui.links_html(h["source_urls"][:2]), "Time": h["created_at"].replace("T", " ")[:16]}
            for h in hist
        ]
        st.html(ui.html_table(rows, ["Tool", "Sequence", "Result", "Sources", "Time"], classes={"Tool": "strong", "Sequence": "muted trunc", "Result": "muted trunc", "Time": "mono"}, raw={"Sources"}))
    else:
        st.html('<div class="ps-empty">No analyses recorded yet. Each module adds an entry when it runs.</div>')

st.html("<div style='height:26px'></div>")
with st.expander("Sources and References", expanded=False, icon=":material/menu_book:"):
    st.html(ui.all_references_html())
