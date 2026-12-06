"""Module 6: Mutation Analysis."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src import state, ui, viz
from src.mutation import analyse_mutations, mutation_flags, parse_mutations
from src.provenance import csv_with_sources
from src.references import PAGE_METHODS
from src.sequence import KYTE_DOOLITTLE, sliding_window

ui.page_header(
    "Module 6",
    "Mutation Analysis",
    "Single or multiple point substitutions evaluated against the loaded sequence, with biophysical flags and a hydropathy overlay.",
)
seq = state.active_sequence()
if not seq:
    ui.no_sequence_notice("mutation analysis")
    st.stop()

s = seq["seq"]
src = state.sequence_source()
methods = PAGE_METHODS["mutation"]
ui.sequence_banner(seq)

with ui.card("mutin", "Substitutions", "Use the one-letter code, the position and the replacement, separated by commas."):
    example = f"{s[4]}5V, {s[6]}7E" if len(s) >= 7 else "A1V"
    text = st.text_area("Substitutions", placeholder=example, height=110, key="mut_text", label_visibility="collapsed")
    parsed = parse_mutations(text, s)
    c1, c2 = st.columns([1, 3], vertical_alignment="center")
    with c1:
        go = st.button("Analyse substitutions", type="primary", icon=":material/play_arrow:", disabled=not parsed.mutations, key="mut_go")
    with c2:
        n = len(parsed.mutations)
        st.html(f'<div class="ps-note" style="font-size:17px">{n} substitution{"s" if n != 1 else ""} parsed</div>')
    for e in parsed.errors:
        st.html(f'<div class="ps-field-err" style="margin:6px 0">{ui.esc(e)}</div>')

if go and parsed.mutations:
    res = analyse_mutations(s, parsed.mutations)
    st.session_state["mut_result"] = {"res": res, "muts": [(m.wt, m.pos, m.mut) for m in parsed.mutations], "codes": ", ".join(m.code for m in parsed.mutations)}
    state.record("Mutation Analysis", f"{st.session_state['mut_result']['codes']}: delta pI {res['comparison'][1]['Change']:+.2f}, delta GRAVY {res['comparison'][2]['Change']:+.3f}", [src] if src else [], methods)

out = st.session_state.get("mut_result")
if out:
    res = out["res"]
    comp = {c["Property"]: c for c in res["comparison"]}
    st.html("<div style='height:24px'></div>")
    ui.metric_grid(
        [
            ui.metric_html("Delta molecular weight", comp["Molecular weight (Da)"]["Change"], 2, "Da", thousands=False),
            ui.metric_html("Delta pI", comp["Theoretical pI"]["Change"], 2, thousands=False),
            ui.metric_html("Delta GRAVY", comp["GRAVY"]["Change"], 3, thousands=False),
            ui.metric_html("BLOSUM62 total", sum(r["BLOSUM62"] for r in res["rows"]), 0, sub=f"{len(res['rows'])} substitution{'s' if len(res['rows']) != 1 else ''}"),
        ]
    )
    with ui.card("mutrows", "Substitution effects", "Per-mutation changes relative to the wild type."):
        from src.mutation import Mutation

        rows = []
        for r, (wt, pos, mt) in zip(res["rows"], out["muts"]):
            rows.append({
                "Mutation": r["Mutation"], "Delta MW (Da)": f"{r['Delta MW (Da)']:+.2f}", "Delta pI": f"{r['Delta pI']:+.2f}",
                "Delta GRAVY": f"{r['Delta GRAVY']:+.4f}", "BLOSUM62": r["BLOSUM62"], "Flags": ui.flags_html(mutation_flags(Mutation(wt, pos, mt))),
            })
        st.html(ui.html_table(rows, ["Mutation", "Delta MW (Da)", "Delta pI", "Delta GRAVY", "BLOSUM62", "Flags"], classes={"Mutation": "strong mono", "Delta MW (Da)": "mono", "Delta pI": "mono", "Delta GRAVY": "mono", "BLOSUM62": "mono"}, raw={"Flags"}))

    st.html("<div style='height:14px'></div>")
    c1, c2 = st.columns([1, 1.5], gap="large")
    with c1:
        with ui.card("mutcomp", "Wild type versus mutant", f"All substitutions applied together: {out['codes']}."):
            crow = [{"Property": c["Property"], "Wild type": f"{c['Wild type']:,.3f}", "Mutant": f"{c['Mutant']:,.3f}", "Change": f"{c['Change']:+,.3f}"} for c in res["comparison"]]
            st.html(ui.html_table(crow, ["Property", "Wild type", "Mutant", "Change"], classes={"Property": "strong", "Wild type": "mono", "Mutant": "mono", "Change": "mono"}))
            df = pd.DataFrame(res["rows"])
            comp_df = pd.DataFrame(res["comparison"])
            body = df.to_csv(index=False) + "\n# Combined wild type versus mutant\n" + comp_df.to_csv(index=False)
            st.html("<div style='height:14px'></div>")
            st.download_button("Download CSV", csv_with_sources(body, [src] if src else [], methods), file_name="proteinscope_mutations.csv", mime="text/csv", icon=":material/download:", key="mut_csv")
    with c2:
        with ui.card("mutplot", "Hydropathy overlay", "Kyte-Doolittle profile, window 9; dotted lines mark mutated positions."):
            w = 9 if len(s) >= 9 else (len(s) if len(s) % 2 else len(s) - 1)
            p1, v1 = sliding_window(s, KYTE_DOOLITTLE, w)
            p2, v2 = sliding_window(res["mutant_seq"], KYTE_DOOLITTLE, w)
            st.plotly_chart(viz.mutation_overlay(p1, v1, p2, v2, [p for _, p, _ in out["muts"]]), theme=None, config=viz.CONFIG, key="mut_plot")

st.html("<div style='height:14px'></div>")
ui.render_sources([src] if src else [], methods, note="Wild-type sequence source is listed above. Effects are theoretical estimates from sequence-based properties; they do not predict folding stability or function.")
