"""Shared Plotly theme and chart builders driven by the UI palette."""

from __future__ import annotations

import math

import networkx as nx
import plotly.graph_objects as go

from src.sequence import KYTE_DOOLITTLE, RESIDUE_CLASS, STANDARD_AA
from src.ui import CLASS_COLOURS, pal, theme

CONFIG = {"displaylogo": False, "responsive": True, "modeBarButtonsToRemove": ["lasso2d", "select2d"]}


def base_layout(height: int = 420, **kw) -> dict:
    """Common layout: transparent background, Inter font, soft grid, smooth hover."""
    p = pal()
    grid = "rgba(255,255,255,0.07)" if theme() == "dark" else "rgba(15,27,42,0.08)"
    axis = dict(
        gridcolor=grid, griddash="dash", zeroline=False, linecolor=p["border_strong"],
        tickfont=dict(color=p["muted"], size=14), title_font=dict(color=p["muted"], size=14), showline=True,
    )
    layout = dict(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, system-ui, sans-serif", color=p["text"], size=14),
        margin=dict(l=56, r=24, t=20, b=50),
        hoverlabel=dict(bgcolor=p["surface"], bordercolor=p["border_strong"], font=dict(color=p["text"], family="Inter", size=15)),
        xaxis=dict(axis),
        yaxis=dict(axis),
        legend=dict(orientation="h", yanchor="top", y=-0.14, xanchor="center", x=0.5, font=dict(color=p["muted"], size=14)),
        transition=dict(duration=350, easing="cubic-in-out"),
        hovermode="closest",
    )
    layout.update(kw)
    return layout


def composition_bar(counts: dict[str, int]) -> go.Figure:
    """Amino acid composition bar chart."""
    p = pal()
    fig = go.Figure(
        go.Bar(
            x=list(STANDARD_AA), y=[counts[a] for a in STANDARD_AA], marker_color=p["accent"], marker_line_width=0,
            hovertemplate="%{x}: %{y} residues<extra></extra>",
        )
    )
    fig.update_layout(**base_layout(440, bargap=0.22))
    fig.update_xaxes(showgrid=False)
    return fig


def class_donut(class_counts: dict[str, int]) -> go.Figure:
    """Composition by side-chain class (hydrophobic, polar, charged)."""
    p = pal()
    labels = list(class_counts.keys())
    fig = go.Figure(
        go.Pie(
            labels=labels, values=[class_counts[k] for k in labels], hole=0.62, sort=False,
            marker=dict(colors=[CLASS_COLOURS[k] for k in labels], line=dict(color=p["surface"], width=6)),
            textinfo="none", hovertemplate="%{label}: %{value} residues (%{percent})<extra></extra>",
        )
    )
    fig.update_layout(**base_layout(440, margin=dict(l=10, r=10, t=10, b=40), showlegend=True))
    return fig


def titration_plot(phs: list[float], charges: list[float], pi: float, ph_sel: float) -> go.Figure:
    """Charge versus pH with the pI and selected pH marked."""
    p = pal()
    fig = go.Figure(
        go.Scatter(x=phs, y=charges, mode="lines", line=dict(color=p["accent"], width=3), hovertemplate="pH %{x:.1f}: %{y:.2f}<extra></extra>", name="Net charge")
    )
    fig.add_hline(y=0, line=dict(color=p["subtle"], width=1, dash="dot"))
    fig.add_vline(x=pi, line=dict(color=p["accent"], width=1.5, dash="dash"), annotation_text=f"pI {pi:.2f}", annotation_font_color=p["accent"], annotation_position="top")
    fig.add_vline(x=ph_sel, line=dict(color=p["warn"], width=1.5), annotation_text=f"pH {ph_sel:.1f}", annotation_font_color=p["warn"], annotation_position="bottom right")
    fig.update_layout(**base_layout(420, showlegend=False))
    fig.update_xaxes(title_text="pH", range=[0, 14])
    fig.update_yaxes(title_text="Net charge")
    return fig


def profile_plot(pos: list[int], vals: list[float], seq: str, name: str, overlay: tuple[list[int], list[float], str] | None = None, tm: list[dict] | None = None, threshold: float | None = None) -> go.Figure:
    """Window-averaged scale profile with optional second scale and TM shading."""
    p = pal()
    fig = go.Figure()
    for seg in tm or []:
        fig.add_vrect(x0=seg["start"], x1=seg["end"], fillcolor=p["warn"], opacity=0.14, line_width=0)
    fig.add_trace(
        go.Scatter(
            x=pos, y=vals, mode="lines", name=name, line=dict(color=p["accent"], width=2.4),
            customdata=[seq[i - 1] for i in pos], hovertemplate="<b>Position %{x}</b><br>%{customdata}%{x}: %{y:.3f}<extra></extra>",
        )
    )
    if overlay:
        opos, ovals, oname = overlay
        fig.add_trace(go.Scatter(x=opos, y=ovals, mode="lines", name=oname, yaxis="y2", line=dict(color=p["violet"], width=1.8, dash="dot"), hovertemplate=f"{oname} %{{x}}: %{{y:.3f}}<extra></extra>"))
    fig.add_hline(y=0, line=dict(color=p["subtle"], width=1, dash="dash"))
    if threshold is not None:
        fig.add_hline(y=threshold, line=dict(color=p["warn"], width=1, dash="dot"))
    lay = base_layout(470, hovermode="x unified" if overlay else "closest", showlegend=bool(overlay))
    if overlay:
        lay["yaxis2"] = dict(overlaying="y", side="right", showgrid=False, tickfont=dict(color=p["violet"], size=13), title=dict(text=overlay[2], font=dict(color=p["violet"], size=13)))
        lay["margin"] = dict(l=56, r=64, t=20, b=50)
    fig.update_layout(**lay)
    return fig


def mutation_overlay(pos: list[int], wt: list[float], mpos: list[int], mut: list[float], sites: list[int]) -> go.Figure:
    """Wild-type versus mutant hydropathy profiles with mutated sites marked."""
    p = pal()
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=pos, y=wt, mode="lines", name="Wild type", line=dict(color=p["accent"], width=2.2)))
    fig.add_trace(go.Scatter(x=mpos, y=mut, mode="lines", name="Mutant", line=dict(color=p["warn"], width=2, dash="dot")))
    for s in sites:
        fig.add_vline(x=s, line=dict(color=p["danger"], width=1, dash="dot"))
    fig.add_hline(y=0, line=dict(color=p["subtle"], width=1, dash="dash"))
    fig.update_layout(**base_layout(430, hovermode="x unified"))
    fig.update_xaxes(title_text="Residue position")
    fig.update_yaxes(title_text="Kyte-Doolittle hydropathy")
    return fig


def helical_wheel(segment: str, start: int, moment: tuple[float, float]) -> go.Figure:
    """Helical wheel (100 degrees per residue), coloured by residue class."""
    p = pal()
    n = len(segment)
    xs, ys = [], []
    for i in range(n):
        ang = math.radians(90 - i * 100)
        rr = 1.0 - 0.6 * i / max(n - 1, 17)
        xs.append(rr * math.cos(ang))
        ys.append(rr * math.sin(ang))
    fig = go.Figure()
    fig.add_shape(type="circle", x0=-1.08, y0=-1.08, x1=1.08, y1=1.08, line=dict(color=p["border_strong"], dash="dot", width=1))
    fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", line=dict(color=p["subtle"], width=1.2), hoverinfo="skip", showlegend=False))
    colours = [CLASS_COLOURS[RESIDUE_CLASS[a]] for a in segment]
    fig.add_trace(
        go.Scatter(
            x=xs, y=ys, mode="markers+text", text=list(segment), textfont=dict(color="#ffffff", size=15, family="Inter"),
            marker=dict(size=38, color=colours, line=dict(color=p["surface"], width=2)),
            customdata=[[start + i, KYTE_DOOLITTLE[a], RESIDUE_CLASS[a]] for i, a in enumerate(segment)],
            hovertemplate="%{text}%{customdata[0]}<br>%{customdata[2]}<br>Hydropathy %{customdata[1]:.1f}<extra></extra>", showlegend=False,
        )
    )
    fig.add_trace(go.Scatter(x=[x * 1.0 for x in xs], y=[y - 0.13 for y in ys], mode="text", text=[str(start + i) for i in range(n)], textfont=dict(color=p["muted"], size=11), hoverinfo="skip", showlegend=False))
    mu, ang = moment
    L = min(0.75, 0.15 + mu * 0.35)
    # moment angle is in residue-angle space starting at 90 degrees, clockwise
    a = math.radians(90 - ang)
    fig.add_annotation(x=L * math.cos(a), y=L * math.sin(a), ax=0, ay=0, xref="x", yref="y", axref="x", ayref="y", arrowhead=2, arrowwidth=2.5, arrowcolor=p["accent"], showarrow=True, text="")
    lay = base_layout(500, margin=dict(l=10, r=10, t=24, b=10), showlegend=False)
    lay["xaxis"] = dict(visible=False, range=[-1.35, 1.35], scaleanchor="y")
    lay["yaxis"] = dict(visible=False, range=[-1.35, 1.35])
    fig.update_layout(**lay)
    return fig


def propensity_plot(prop: dict[str, list[float]]) -> go.Figure:
    """Chou-Fasman per-residue propensities, threshold 1.0."""
    p = pal()
    x = list(range(1, len(prop["helix"]) + 1))
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=x, y=prop["helix"], name="Helix (Pa)", mode="lines", line=dict(color=p["accent"], width=1.6)))
    fig.add_trace(go.Scatter(x=x, y=prop["sheet"], name="Sheet (Pb)", mode="lines", line=dict(color="#4fa3e0", width=1.6)))
    fig.add_trace(go.Scatter(x=x, y=prop["turn"], name="Turn (Pt)", mode="lines", line=dict(color=p["violet"], width=1.4, dash="dot")))
    fig.add_hline(y=1.0, line=dict(color=p["subtle"], width=1, dash="dash"))
    fig.update_layout(**base_layout(460, hovermode="x unified"))
    fig.update_yaxes(range=[0, 2])
    return fig


def ramachandran_plot(rows: list[dict]) -> go.Figure:
    """Phi/psi scatter, glycine highlighted."""
    p = pal()
    gly = [r for r in rows if r["resname"] == "GLY"]
    other = [r for r in rows if r["resname"] != "GLY"]
    fig = go.Figure()
    for x0, x1, y0, y1 in [(-160, -20, -120, 50), (-180, -45, 90, 180), (20, 100, -20, 100)]:
        fig.add_shape(type="rect", x0=x0, x1=x1, y0=y0, y1=y1, fillcolor=p["accent"], opacity=0.07, line_width=0)
    for data, name, colour in [(other, "Non-glycine", p["accent"]), (gly, "Glycine", p["warn"])]:
        fig.add_trace(
            go.Scattergl(
                x=[r["phi"] for r in data], y=[r["psi"] for r in data], mode="markers", name=name,
                marker=dict(size=6, color=colour, opacity=0.75),
                customdata=[[r["chain"], r["resname"], r["resseq"]] for r in data],
                hovertemplate="%{customdata[1]} %{customdata[0]}%{customdata[2]}<br>phi %{x:.1f}, psi %{y:.1f}<extra></extra>",
            )
        )
    fig.update_layout(**base_layout(520))
    fig.update_xaxes(range=[-180, 180], dtick=60, title_text="phi (degrees)")
    fig.update_yaxes(range=[-180, 180], dtick=60, title_text="psi (degrees)")
    fig.update_xaxes(constrain="domain")
    return fig


def network_plot(edges: list[dict], query: str) -> go.Figure:
    """STRING network with networkx spring layout; edge width scales with score."""
    p = pal()
    g = nx.Graph()
    for e in edges:
        g.add_edge(e["preferredName_A"], e["preferredName_B"], weight=float(e["score"]))
    if g.number_of_nodes() == 0:
        return go.Figure()
    pos = nx.spring_layout(g, seed=7, k=1.2 / math.sqrt(g.number_of_nodes()), weight="weight")
    fig = go.Figure()
    for a, b, d in g.edges(data=True):
        fig.add_trace(go.Scatter(x=[pos[a][0], pos[b][0]], y=[pos[a][1], pos[b][1]], mode="lines", line=dict(color=p["border_strong"], width=0.6 + 3.2 * d["weight"]), hoverinfo="skip", showlegend=False))
    names = list(g.nodes())
    q = query.upper()
    is_q = [n.upper() == q or q in n.upper() for n in names]
    fig.add_trace(
        go.Scatter(
            x=[pos[n][0] for n in names], y=[pos[n][1] for n in names], mode="markers+text", text=names, textposition="top center",
            textfont=dict(color=p["text"], size=13),
            marker=dict(size=[30 if f else 20 for f in is_q], color=[p["warn"] if f else p["accent"] for f in is_q], line=dict(color=p["surface"], width=2)),
            customdata=[g.degree(n) for n in names], hovertemplate="%{text}<br>%{customdata} interactions<extra></extra>", showlegend=False,
        )
    )
    lay = base_layout(520, margin=dict(l=10, r=10, t=20, b=10))
    lay["xaxis"] = dict(visible=False)
    lay["yaxis"] = dict(visible=False)
    fig.update_layout(**lay)
    return fig
