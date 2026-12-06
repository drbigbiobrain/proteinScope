"""Module 2: Physicochemical Analysis."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src import state, ui, viz
from src.provenance import csv_with_sources
from src.references import PAGE_METHODS
from src.sequence import STANDARD_AA, calculate_sequence_properties, titration_curve

right = ui.page_header(
    "Module 2",
    "Physicochemical Analysis",
    "Molecular weight, isoelectric point, hydropathy and stability indices computed from the primary sequence, with composition and charge titration.",
)
seq = state.active_sequence()
if not seq:
    ui.no_sequence_notice("physicochemical analysis")
    st.stop()

s = seq["seq"]
ph = st.session_state.get("pc_ph", 7.0)
props = calculate_sequence_properties(s, ph)
src = state.sequence_source()
methods = PAGE_METHODS["physchem"]


def build_csv() -> str:
    """All values plus composition as CSV with a sources header."""
    rows = [
        ("Sequence name", seq["name"]), ("Length (residues)", props["length"]),
        ("Molecular weight (Da)", round(props["molecular_weight"], 2)), ("Theoretical pI", round(props["isoelectric_point"], 2)),
        ("GRAVY", round(props["gravy"], 3)), ("Aromaticity", round(props["aromaticity"], 4)),
        ("Instability index", round(props["instability_index"], 2)),
        ("Stability classification", "unstable" if props["instability_index"] > 40 else "stable"),
        ("Aliphatic index", round(props["aliphatic_index"], 2)),
        ("Extinction coefficient, all Cys reduced (M-1 cm-1)", props["extinction_reduced"]),
        ("Extinction coefficient, all Cys pairs form cystines (M-1 cm-1)", props["extinction_cystines"]),
        ("Abs 0.1% (1 g/L), reduced", round(props["abs01_reduced"], 3)),
        ("Abs 0.1% (1 g/L), cystines", round(props["abs01_cystines"], 3)),
        (f"Net charge at pH {ph:.1f}", round(props["net_charge"], 2)),
        ("Negatively charged residues (D + E)", props["negative_residues"]),
        ("Positively charged residues (K + R)", props["positive_residues"]),
    ]
    rows += [(f"Count {a}", props["amino_acid_counts"][a]) for a in STANDARD_AA]
    rows += [(f"Percent {a}", round(props["amino_acid_percent"][a], 2)) for a in STANDARD_AA]
    body = pd.DataFrame(rows, columns=["Property", "Value"]).to_csv(index=False)
    return csv_with_sources(body, [src] if src else [], methods)


with right:
    st.download_button("Download CSV", build_csv(), file_name=f"proteinscope_physicochemical_{seq.get('accession') or 'sequence'}.csv", mime="text/csv", icon=":material/download:", key="pc_csv")

ui.sequence_banner(seq)

stable = props["instability_index"] <= 40
charge = props["net_charge"]
ui.metric_grid(
    [
        ui.metric_html("Molecular weight", props["molecular_weight"], 1, "Da"),
        ui.metric_html("Theoretical pI", props["isoelectric_point"], 2, thousands=False),
        ui.metric_html("GRAVY", props["gravy"], 3, sub="Kyte-Doolittle grand average", thousands=False),
        ui.metric_html(f"Net charge at pH {ph:g}", charge, 2, sub="Net positive" if charge > 0.05 else ("Net negative" if charge < -0.05 else "Near neutral"), highlight=True, thousands=False),
        ui.metric_html("Instability index", props["instability_index"], 2, sub="Stable" if stable else "Potentially unstable", thousands=False),
        ui.metric_html("Aliphatic index", props["aliphatic_index"], 2, thousands=False),
        ui.metric_html("Aromaticity", props["aromaticity"] * 100, 1, "%", thousands=False),
        ui.metric_html("Extinction coefficient", props["extinction_cystines"], 0, "M<sup>-1</sup>cm<sup>-1</sup>", sub=f"All Cys reduced {props['extinction_reduced']:,}"),
    ]
)
state.record(
    "Physicochemical Analysis",
    f"MW {props['molecular_weight']:,.1f} Da, pI {props['isoelectric_point']:.2f}, GRAVY {props['gravy']:.3f}",
    [src] if src else [],
    methods,
)

c1, c2 = st.columns([1.6, 1], gap="large")
with c1:
    with ui.card("aacomp", "Amino acid composition", "Residue counts across the 20 standard amino acids."):
        st.plotly_chart(viz.composition_bar(props["amino_acid_counts"]), theme=None, config=viz.CONFIG, key="pc_bar")
with c2:
    with ui.card("classcomp", "Composition by class", "Grouped by side-chain character."):
        st.plotly_chart(viz.class_donut(props["class_counts"]), theme=None, config=viz.CONFIG, key="pc_pie")

st.html("<div style='height:14px'></div>")
with ui.card("titration"):
    h1, h2 = st.columns([2.4, 1], vertical_alignment="center")
    with h1:
        st.html('<div class="ps-card-head flush" style="margin-bottom:0;padding-bottom:0;border:none"><div class="t">Charge titration</div><div class="s">Net charge from pH 0 to 14. The isoelectric point is the zero crossing.</div></div>')
    with h2:
        st.slider("pH", 0.0, 14.0, 7.0, 0.1, key="pc_ph")
    st.html("<div style='border-bottom:1px solid var(--border);margin:18px -30px 18px -30px'></div>")
    phs, charges = titration_curve(s)
    st.plotly_chart(viz.titration_plot(phs, charges, props["isoelectric_point"], ph), theme=None, config=viz.CONFIG, key="pc_tit")

st.html("<div style='height:14px'></div>")
with ui.card("pctable", "All values", "Theoretical values computed from the primary sequence."):
    rows = [
        {"Property": "Length", "Value": f"{props['length']} residues"},
        {"Property": "Molecular weight", "Value": f"{props['molecular_weight']:,.2f} Da"},
        {"Property": "Theoretical pI", "Value": f"{props['isoelectric_point']:.2f}"},
        {"Property": "Negatively charged residues (D + E)", "Value": props["negative_residues"]},
        {"Property": "Positively charged residues (K + R)", "Value": props["positive_residues"]},
        {"Property": "Extinction coefficient, all Cys pairs form cystines", "Value": f"{props['extinction_cystines']:,} M-1 cm-1 (Abs 0.1% = {props['abs01_cystines']:.3f})"},
        {"Property": "Extinction coefficient, all Cys reduced", "Value": f"{props['extinction_reduced']:,} M-1 cm-1 (Abs 0.1% = {props['abs01_reduced']:.3f})"},
        {"Property": "Instability index", "Value": f"{props['instability_index']:.2f} ({'stable' if stable else 'classified as unstable, above 40'})"},
        {"Property": "Aliphatic index", "Value": f"{props['aliphatic_index']:.2f}"},
        {"Property": "Grand average of hydropathicity (GRAVY)", "Value": f"{props['gravy']:.3f}"},
        {"Property": "Aromaticity (F + W + Y)", "Value": f"{props['aromaticity']:.4f}"},
    ]
    st.html(ui.html_table(rows, ["Property", "Value"], classes={"Property": "strong", "Value": "mono"}, max_height=1000))
    if props["extinction_reduced"] == 0:
        st.caption("The sequence contains no Trp or Tyr; absorbance at 280 nm cannot be used to quantify it.")

st.html("<div style='height:14px'></div>")
ui.render_sources(
    [src] if src else [],
    methods,
    note="All values are theoretical, calculated with the ProtParam definitions (average residue masses, Bjellqvist pK values). "
    "They can be cross-checked with the ExPASy ProtParam tool.",
)
