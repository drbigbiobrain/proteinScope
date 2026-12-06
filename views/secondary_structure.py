"""Module 4: Secondary Structure (Chou-Fasman estimate)."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src import state, ui, viz
from src.prediction import predict_secondary_structure
from src.provenance import csv_with_sources
from src.references import PAGE_METHODS

right = ui.page_header(
    "Module 4",
    "Secondary Structure",
    "Chou and Fasman propensity assignment from single-residue conformational parameters. Reported as an estimate; confirm with experimental or structure-based data.",
)
seq = state.active_sequence()
if not seq:
    ui.no_sequence_notice("secondary structure estimation")
    st.stop()

s = seq["seq"]
src = state.sequence_source()
methods = PAGE_METHODS["secondary"]


@st.cache_data(show_spinner=False, max_entries=32)
def run(sequence: str) -> dict:
    """Cached Chou-Fasman run (chou_fasman1978)."""
    return predict_secondary_structure(sequence)


ph = ui.progress_placeholder("Assigning propensities")
res = run(s)
ph.empty()

segs_df = pd.DataFrame([{"assignment": g["type"], "start": g["start"], "end": g["end"], "length": g["length"]} for g in res["segments"]])
per_res = pd.DataFrame({"position": range(1, len(s) + 1), "residue": list(s), "assignment": list(res["predicted_sequence"]),
                        "Pa": res["propensities"]["helix"], "Pb": res["propensities"]["sheet"], "Pt": res["propensities"]["turn"]})
with right:
    st.download_button("Download CSV", csv_with_sources(per_res.to_csv(index=False), [src] if src else [], methods), file_name="proteinscope_secondary_structure.csv", mime="text/csv", icon=":material/download:", key="ss_csv")

ui.sequence_banner(seq, estimate=True)
ui.metric_grid(
    [ui.metric_html("Helix", res["helix_pct"], 1, "%", thousands=False), ui.metric_html("Sheet", res["sheet_pct"], 1, "%", thousands=False), ui.metric_html("Coil", res["coil_pct"], 1, "%", thousands=False)],
    cols=3,
)
state.record("Secondary Structure", f"H {res['helix_pct']:.1f}% · E {res['sheet_pct']:.1f}% · C {res['coil_pct']:.1f}%", [src] if src else [], methods)

with ui.card("ssmap", "Per-residue assignment", f"{len(s)} residues assigned across {len(res['segments'])} segments."):
    rows = []
    a = res["predicted_sequence"]
    for i in range(0, len(s), 60):
        cells = "".join(f'<span class="ps-ss {a[j]}" title="{s[j]}{j + 1}: {a[j]}">{a[j]}</span>' for j in range(i, min(i + 60, len(s))))
        rows.append(f'<div class="ps-ssrow"><span class="num">{i + 1}</span><span class="cells">{cells}</span></div>')
    st.html(
        f'<div class="ps-ssmap">{"".join(rows)}</div><div class="ps-legend"><span><i style="background:#2cbcb3"></i>H helix</span>'
        '<span><i style="background:#4fa3e0"></i>E sheet</span><span><i style="background:var(--surface2);border:1px solid var(--border-strong)"></i>C coil</span></div>'
    )

st.html("<div style='height:14px'></div>")
with ui.card("ssprop", "Conformational propensity", "Chou-Fasman parameters per residue, normalised to 1.0 as the assignment threshold."):
    st.plotly_chart(viz.propensity_plot(res["propensities"]), theme=None, config=viz.CONFIG, key="ss_prop")

st.html("<div style='height:14px'></div>")
with ui.card("sssegs", "Assigned segments", "Contiguous runs of the same assignment."):
    table_rows = [{"Assignment": g["type"], "Range": f"{g['start']}-{g['end']}", "Length": g["length"]} for g in res["segments"]]
    st.html(ui.html_table(table_rows, ["Assignment", "Range", "Length"], classes={"Range": "mono", "Length": "mono"}, max_height=420))
    st.html(
        f'<div class="ps-note" style="margin-top:18px">Turn candidates detected by the propensities number {res["turns"]} and are reported within the coil class. '
        "Method: Chou and Fasman (1978), nucleation windows of six and five residues.</div>"
    )

st.html("<div style='height:14px'></div>")
ui.render_sources([src] if src else [], methods, note="Estimate. Chou-Fasman accuracy is typically in the 50 to 60 percent range for three-state assignment.")
