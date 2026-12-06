"""Design system: theme tokens, global CSS, layout components, the DNA
helix illustration, count-up metrics and the render_sources() card."""

from __future__ import annotations

import html
import math
import time
from contextlib import contextmanager
from typing import Any, Iterable, Iterator

import streamlit as st

from src.provenance import SourceRecord, USER_PROVIDED, is_allowed_url, safe_link_html
from src.references import PROTPARAM_TOOL_URL, REFERENCES

# ------------------------------------------------------------------- tokens
PALETTES: dict[str, dict[str, str]] = {
    "dark": {
        "bg": "#0b1219",
        "sidebar": "#0d151d",
        "surface": "#0f1922",
        "surface2": "#15202b",
        "border": "#1c2834",
        "border_strong": "#26333f",
        "text": "#e8eef4",
        "muted": "#97a4b2",
        "subtle": "#6b7988",
        "primary": "#2cbcb3",
        "primary_hover": "#35cfc5",
        "primary_text": "#04211f",
        "accent": "#2cbcb3",
        "accent_soft": "rgba(44,188,179,0.13)",
        "nav_active_text": "#04211f",
        "warn": "#f0a33f",
        "danger": "#ef5a5a",
        "violet": "#a786e6",
        "shadow": "0 1px 0 rgba(255,255,255,0.02), 0 10px 30px rgba(0,0,0,0.25)",
        "glow": "0 8px 28px rgba(44,188,179,0.28)",
        "helix_a": "#2cbcb3",
        "helix_b": "#2a6f78",
    },
    "light": {
        "bg": "#f5f7fa",
        "sidebar": "#ffffff",
        "surface": "#ffffff",
        "surface2": "#f1f4f8",
        "border": "#e4e9ef",
        "border_strong": "#d5dce5",
        "text": "#0f1b2a",
        "muted": "#566475",
        "subtle": "#8592a2",
        "primary": "#0f2b46",
        "primary_hover": "#173b5f",
        "primary_text": "#ffffff",
        "accent": "#1a9c94",
        "accent_soft": "rgba(26,156,148,0.12)",
        "nav_active_text": "#ffffff",
        "warn": "#d98a1f",
        "danger": "#d64545",
        "violet": "#8a63d2",
        "shadow": "0 1px 2px rgba(15,27,42,0.04), 0 10px 30px rgba(15,27,42,0.06)",
        "glow": "0 8px 24px rgba(15,43,70,0.25)",
        "helix_a": "#1a9c94",
        "helix_b": "#3c4b5e",
    },
}

CLASS_COLOURS = {"Hydrophobic": "#f0a03c", "Polar": "#2cbcb3", "Charged": "#a786e6"}

# Lucide-style icon paths (24x24, stroke).
ICONS: dict[str, list[str]] = {
    "dna": [
        "M2 15c6.667-6 13.333 0 20-6", "M9 22c1.798-1.998 2.518-3.995 2.807-5.993",
        "M15 2c-1.798 1.998-2.518 3.995-2.807 5.993", "m17 6-2.5-2.5", "m14 8-1-1",
        "m7 18 2.5 2.5", "m3.5 14.5.5.5", "m20 9 .5.5", "m6.5 12.5 1 1", "m16.5 10.5 1 1", "m10 16 1.5 1.5",
    ],
    "flask": [
        "M14 2v6a2 2 0 0 0 .245.96l5.51 10.08A2 2 0 0 1 18 22H6a2 2 0 0 1-1.755-2.96l5.51-10.08A2 2 0 0 0 10 8V2",
        "M6.453 15h11.094", "M8.5 2h7",
    ],
    "activity": ["M22 12h-2.48a2 2 0 0 0-1.93 1.46l-2.35 8.36a.25.25 0 0 1-.48 0L9.24 2.18a.25.25 0 0 0-.48 0l-2.35 8.36A2 2 0 0 1 4.49 12H2"],
    "layers": [
        "M12.83 2.18a2 2 0 0 0-1.66 0L2.6 6.08a1 1 0 0 0 0 1.83l8.58 3.91a2 2 0 0 0 1.66 0l8.58-3.9a1 1 0 0 0 0-1.83Z",
        "M22 17.65l-9.17 4.16a2 2 0 0 1-1.66 0L2 17.65", "M22 12.65l-9.17 4.16a2 2 0 0 1-1.66 0L2 12.65",
    ],
    "align": ["M15 12H3", "M17 18H3", "M21 6H3"],
    "shuffle": [
        "m18 14 4 4-4 4", "m18 2 4 4-4 4", "M2 18h1.973a4 4 0 0 0 3.3-1.7l5.454-7.6a4 4 0 0 1 3.3-1.7H22",
        "M2 6h1.972a4 4 0 0 1 3.6 2.2", "M22 18h-6.041a4 4 0 0 1-3.3-1.8l-.359-.45",
    ],
    "box": [
        "M21 8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16Z",
        "m3.3 7 8.7 5 8.7-5", "M12 22V12",
    ],
    "shield": [
        "M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z",
        "M12 8v4", "M12 16h.01",
    ],
    "book": ["M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H20v20H6.5a2.5 2.5 0 0 1 0-5H20"],
    "info": ["M12 16v-4", "M12 8h.01", "M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0z"],
}


def _svg_img(svg: str, width: int, height: int, cls: str = "", alt: str = "") -> str:
    """Embed an SVG as a data-URI image (Streamlit sanitises inline SVG)."""
    import base64

    data = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return f'<img class="{cls}" src="data:image/svg+xml;base64,{data}" width="{width}" height="{height}" alt="{html.escape(alt)}"/>'


def icon(name: str, size: int = 20, cls: str = "", colour: str | None = None) -> str:
    """Lucide-style stroke icon rendered as an image in the given colour."""
    c = colour or pal()["accent"]
    paths = "".join(f'<path d="{d}"/>' for d in ICONS.get(name, []))
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
        f'stroke="{c}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{paths}</svg>'
    )
    return _svg_img(svg, size, size, f"ps-ico {cls}", "")


def theme() -> str:
    """Current theme name."""
    return st.session_state.get("theme", "dark")


def pal() -> dict[str, str]:
    """Current palette."""
    return PALETTES[theme()]


def logo_ink() -> str:
    """Icon colour on the logo tile."""
    return "#ffffff" if theme() == "light" else "#08302d"


def esc(x: Any) -> str:
    """HTML-escape any value."""
    return html.escape(str(x))


# -------------------------------------------------------------------- CSS
def inject_css() -> None:
    """Inject the global stylesheet for the active theme."""
    p = pal()
    light = theme() == "light"
    css = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap');
:root {{
  --bg:{p['bg']}; --sidebar:{p['sidebar']}; --surface:{p['surface']}; --surface2:{p['surface2']};
  --border:{p['border']}; --border-strong:{p['border_strong']}; --text:{p['text']}; --muted:{p['muted']};
  --subtle:{p['subtle']}; --primary:{p['primary']}; --primary-hover:{p['primary_hover']};
  --primary-text:{p['primary_text']}; --accent:{p['accent']}; --accent-soft:{p['accent_soft']};
  --warn:{p['warn']}; --danger:{p['danger']}; --violet:{p['violet']}; --shadow:{p['shadow']}; --glow:{p['glow']};
  --r-sm:10px; --r-md:14px; --r-lg:18px; --s1:4px; --s2:8px; --s3:12px; --s4:16px; --s5:24px; --s6:32px;
  --mono:'JetBrains Mono',ui-monospace,SFMono-Regular,Menlo,monospace;
}}
html, body, [class*="css"], .stApp, button, input, textarea, select {{ font-family:'Inter',system-ui,-apple-system,Segoe UI,sans-serif !important; }}
.stApp {{ background:var(--bg) !important; color:var(--text); }}
#MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"], [data-testid="stStatusWidget"],
.stAppDeployButton, [data-testid="stAppDeployButton"], [data-testid="stMainMenu"] {{ display:none !important; visibility:hidden !important; }}
header[data-testid="stHeader"] {{ background:transparent !important; height:0 !important; }}
[data-testid="stMainBlockContainer"], .block-container {{ max-width:1480px; padding:3.2rem 3rem 5rem 3rem !important; }}
p, li, label, span, div {{ color:inherit; }}
h1,h2,h3,h4 {{ color:var(--text) !important; letter-spacing:-0.02em; }}
a {{ color:var(--accent); }}
::selection {{ background:var(--accent-soft); }}

/* ---------- animations ---------- */
@keyframes ps-fade-up {{ from {{ opacity:0; transform:translateY(14px); }} to {{ opacity:1; transform:none; }} }}
@keyframes ps-shimmer {{ 0% {{ background-position:-480px 0; }} 100% {{ background-position:480px 0; }} }}
@keyframes ps-float {{ 0%,100% {{ transform:translateY(0); }} 50% {{ transform:translateY(-6px); }} }}
@keyframes ps-draw {{ from {{ stroke-dashoffset:var(--len); }} to {{ stroke-dashoffset:0; }} }}
@keyframes ps-rung {{ 0%,100% {{ opacity:.25; }} 50% {{ opacity:.85; }} }}
@keyframes ps-progress {{ 0% {{ transform:translateX(-100%); }} 100% {{ transform:translateX(250%); }} }}
.ps-anim {{ animation:ps-fade-up .55s cubic-bezier(.2,.7,.2,1) both; }}

/* ---------- sidebar ---------- */
section[data-testid="stSidebar"] {{ background:var(--sidebar) !important; border-right:1px solid var(--border); min-width:384px !important; max-width:384px !important; }}
section[data-testid="stSidebar"] > div {{ background:var(--sidebar) !important; }}
[data-testid="stSidebarContent"] {{ padding:0 22px 10px 22px; }}
[data-testid="stSidebarHeader"] {{ height:0; min-height:0; padding:0; }}
[data-testid="stSidebarUserContent"] {{ padding-top:30px !important; }}
.ps-brand {{ display:flex; align-items:center; gap:18px; padding:2px 8px 26px 12px; }}
.ps-logo {{ width:60px; height:60px; border-radius:14px; background:var(--accent); color:{'#ffffff' if light else '#08302d'}; display:flex; align-items:center; justify-content:center; }}
.ps-logo img {{ width:30px; height:30px; }}
{'.ps-logo {background:#0f2b46; color:#fff;}' if light else ''}
.ps-brand-name {{ font-size:23px; font-weight:700; color:var(--text); letter-spacing:-0.02em; line-height:1.15; }}
.ps-brand-sub {{ font-size:13.5px; letter-spacing:.24em; color:var(--muted); font-weight:500; margin-top:3px; }}
.st-key-navlist [class*="st-key-nav"] {{ margin:0 !important; }}
.st-key-navlist [class*="st-key-nav"] a[data-testid="stPageLink-NavLink"] {{
  display:flex; align-items:center; gap:14px; padding:14px 18px !important; border-radius:14px; text-decoration:none;
  transition:background .18s ease, color .18s ease, transform .18s ease; width:100%; margin:3px 0; background:transparent;
}}
.st-key-navlist [class*="st-key-nav"] a[data-testid="stPageLink-NavLink"] p, .st-key-navlist [class*="st-key-nav"] a span {{ font-size:19px !important; font-weight:500; color:var(--muted) !important; }}
[class*="st-key-nav_"] a[data-testid="stPageLink-NavLink"]:hover {{ background:var(--surface2); }}
[class*="st-key-nav_"] a[data-testid="stPageLink-NavLink"]:hover p {{ color:var(--text) !important; }}
.st-key-navlist [class*="st-key-navactive_"] a[data-testid="stPageLink-NavLink"] {{ background:var(--primary) !important; box-shadow:var(--glow); }}
.st-key-navlist [class*="st-key-navactive_"] a[data-testid="stPageLink-NavLink"] p, .st-key-navlist [class*="st-key-navactive_"] a span {{ color:{p['nav_active_text']} !important; font-weight:600 !important; }}
.st-key-navlist {{ max-height:calc(100vh - 430px); min-height:200px; overflow-y:auto; overflow-x:hidden; padding-right:10px; gap:0 !important; }}
.st-key-navlist::-webkit-scrollbar {{ width:5px; }} .st-key-navlist::-webkit-scrollbar-thumb {{ background:var(--border-strong); border-radius:5px; }}
.ps-active-seq {{ border:1px solid var(--border); background:var(--surface); border-radius:16px; padding:18px 18px; margin-top:22px; }}
.ps-active-seq .lbl {{ font-size:13px; letter-spacing:.17em; color:var(--muted); font-weight:500; }}
.ps-active-seq .nm {{ font-size:16.5px; font-weight:600; color:var(--text); margin-top:8px; }}
.ps-active-seq .sub {{ font-size:15px; color:var(--muted); margin-top:4px; }}
.ps-active-seq .none {{ font-size:15.5px; color:var(--muted); margin-top:8px; }}
.st-key-userrow {{ border-top:1px solid var(--border); padding-top:20px; margin-top:18px; align-items:center; }}
.ps-user {{ display:flex; align-items:center; gap:14px; min-width:0; }}
.ps-avatar {{ width:54px; height:54px; border-radius:50%; background:var(--surface2); color:var(--text); display:flex; align-items:center; justify-content:center; font-weight:700; font-size:17px; flex-shrink:0; }}
.ps-user .nm {{ font-weight:600; font-size:17px; color:var(--text); white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }}
.ps-user .em {{ font-size:15px; color:var(--muted); white-space:nowrap; overflow:hidden; text-overflow:ellipsis; max-width:160px; }}
.st-key-usercard {{ position:relative; }}
.st-key-usercard [data-testid="stPageLink"] {{ position:absolute; inset:0; z-index:3; }}
.st-key-usercard [data-testid="stPageLink"] a {{ width:100%; height:100%; opacity:0; }}
.st-key-themebtn button, .st-key-logoutbtn button {{ background:transparent !important; border:none !important; box-shadow:none !important; color:var(--muted) !important; padding:6px !important; min-height:0 !important; }}
.st-key-themebtn button:hover, .st-key-logoutbtn button:hover {{ color:var(--text) !important; background:var(--surface2) !important; }}
.st-key-themebtn button span, .st-key-logoutbtn button span {{ font-size:26px !important; }}

/* ---------- page header ---------- */
.ps-eyebrow {{ font-size:15px; letter-spacing:.2em; color:var(--muted); font-weight:500; text-transform:uppercase; margin-bottom:10px; }}
.ps-title {{ font-size:46px; line-height:1.1; font-weight:700; color:var(--text); letter-spacing:-0.03em; margin:0 0 14px 0; }}
.ps-desc {{ font-size:19.5px; line-height:1.75; color:var(--muted); max-width:1000px; }}
.st-key-pagehead {{ border-bottom:1px solid var(--border); padding-bottom:28px; margin-bottom:40px; }}

/* ---------- cards ---------- */
[class*="st-key-card_"], .ps-card {{
  background:var(--surface); border:1px solid var(--border); border-radius:var(--r-lg); box-shadow:var(--shadow);
  padding:28px 30px 28px 30px; transition:transform .22s ease, box-shadow .22s ease, border-color .22s ease;
  animation:ps-fade-up .55s cubic-bezier(.2,.7,.2,1) both;
}}
[class*="st-key-card_"]:hover, .ps-card.hover:hover {{ border-color:var(--border-strong); }}
.ps-card-head {{ margin:-28px -30px 26px -30px; padding:28px 30px 22px 30px; border-bottom:1px solid var(--border); }}
.ps-card-head .t {{ font-size:21px; font-weight:700; color:var(--text); letter-spacing:-0.015em; }}
.ps-card-head .s {{ font-size:17.5px; color:var(--muted); margin-top:8px; line-height:1.55; }}
.ps-card-head.flush {{ margin-bottom:0; border-bottom:none; }}

/* hero */
.st-key-card_hero {{ padding:44px 48px !important; }}
.ps-pill {{ display:inline-block; font-size:15px; letter-spacing:.14em; padding:6px 14px; border-radius:999px; background:var(--surface2); color:var(--muted); font-weight:500; text-transform:uppercase; }}
.ps-pill.ok {{ background:var(--accent-soft); color:var(--accent); font-weight:600; }}
.ps-pill.plain {{ text-transform:none; letter-spacing:0; }}
.ps-pill.est {{ background:var(--accent-soft); color:var(--accent); font-weight:600; font-size:14px; padding:6px 14px; }}
.ps-hero-title {{ font-size:31px; font-weight:700; color:var(--text); margin:20px 0 14px 0; letter-spacing:-0.02em; }}
.ps-hero-text {{ font-size:20px; color:var(--muted); line-height:1.7; }}
.ps-seqbox {{ font-family:var(--mono); font-size:15.5px; line-height:1.8; color:var(--muted); background:var(--surface2); border-radius:16px; padding:16px 22px; max-height:120px; overflow:hidden; word-break:break-all; margin:22px 0 26px 0; }}
.ps-helix-wrap {{ display:flex; align-items:center; justify-content:center; height:100%; min-height:300px; }}
.ps-helix {{ animation:ps-float 6s ease-in-out infinite; }}
.ps-helix .strand {{ stroke-dasharray:var(--len); animation:ps-draw 2.2s cubic-bezier(.4,.1,.2,1) both; }}
.ps-helix .rung {{ animation:ps-rung 3.2s ease-in-out infinite; }}

/* metric tiles */
.ps-metrics {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:26px; margin:0 0 30px 0; }}
.ps-metrics.c3 {{ grid-template-columns:repeat(3,minmax(0,1fr)); }}
.ps-metric {{ background:var(--surface); border:1px solid var(--border); border-radius:var(--r-lg); padding:30px 30px 28px 30px; box-shadow:var(--shadow);
  animation:ps-fade-up .6s cubic-bezier(.2,.7,.2,1) both; transition:transform .22s ease, border-color .22s ease, box-shadow .22s ease; min-height:150px; }}
.ps-metric:hover {{ transform:translateY(-3px); border-color:var(--border-strong); }}
.ps-metric.hl {{ border-color:{'rgba(44,188,179,0.55)' if not light else 'rgba(26,156,148,0.5)'}; }}
.ps-metric .lbl {{ font-size:16px; letter-spacing:.16em; color:var(--muted); font-weight:500; text-transform:uppercase; }}
.ps-metric .val {{ font-size:40px; font-weight:700; color:var(--text); margin-top:18px; letter-spacing:-0.02em; line-height:1.1; }}
.ps-metric .unit {{ font-size:18px; color:var(--muted); font-weight:500; margin-left:6px; letter-spacing:0; }}
.ps-metric .sub {{ font-size:17.5px; color:var(--muted); margin-top:14px; }}
.ps-metrics > .ps-metric:nth-child(1) {{ animation-delay:.04s; }} .ps-metrics > .ps-metric:nth-child(2) {{ animation-delay:.10s; }}
.ps-metrics > .ps-metric:nth-child(3) {{ animation-delay:.16s; }} .ps-metrics > .ps-metric:nth-child(4) {{ animation-delay:.22s; }}
.ps-metrics > .ps-metric:nth-child(5) {{ animation-delay:.28s; }} .ps-metrics > .ps-metric:nth-child(6) {{ animation-delay:.34s; }}
.ps-metrics > .ps-metric:nth-child(7) {{ animation-delay:.40s; }} .ps-metrics > .ps-metric:nth-child(8) {{ animation-delay:.46s; }}

/* module cards */
.ps-section-label {{ font-size:21px; letter-spacing:.2em; color:var(--muted); font-weight:500; margin:44px 0 22px 0; }}
[class*="st-key-mod_"] {{ position:relative; background:var(--surface); border:1px solid var(--border); border-radius:var(--r-lg); padding:30px 30px; min-height:300px;
  box-shadow:var(--shadow); transition:transform .22s ease, border-color .22s ease, box-shadow .22s ease; animation:ps-fade-up .6s cubic-bezier(.2,.7,.2,1) both; }}
[class*="st-key-mod_"]:hover {{ transform:translateY(-4px); border-color:var(--accent); }}
[class*="st-key-mod_"] [data-testid="stPageLink"] {{ position:absolute; inset:0; z-index:3; margin:0; }}
[class*="st-key-mod_"] [data-testid="stPageLink"] a {{ width:100%; height:100%; opacity:0; }}
.ps-mod-ico {{ width:54px; height:54px; border-radius:12px; background:var(--surface2); color:var(--accent); display:flex; align-items:center; justify-content:center; }}
.ps-mod-t {{ font-size:22px; font-weight:700; color:var(--text); margin:30px 0 12px 0; letter-spacing:-0.015em; }}
.ps-mod-d {{ font-size:18px; line-height:1.65; color:var(--muted); }}

/* sequence banner */
.st-key-seqbanner {{ background:var(--surface); border:1px solid var(--border); border-radius:var(--r-lg); padding:12px 24px; margin-bottom:36px; animation:ps-fade-up .5s both; }}
.ps-banner {{ display:flex; align-items:center; gap:24px; flex-wrap:wrap; min-height:42px; }}
.ps-banner .nm {{ font-size:21px; font-weight:600; color:var(--text); }}
.ps-banner .mono {{ font-family:var(--mono); font-size:16px; color:var(--muted); }}
.ps-banner .ico {{ color:var(--accent); display:flex; }}
.st-key-seqbanner [data-testid="stPageLink"] a {{ justify-content:flex-end; }}
.st-key-seqbanner [data-testid="stPageLink"] a p {{ color:var(--accent) !important; font-size:18px !important; font-weight:500; }}

/* tables */
.ps-table-wrap {{ max-height:520px; overflow:auto; border-radius:12px; }}
.ps-table {{ width:100%; border-collapse:collapse; font-size:17px; }}
.ps-table th {{ text-align:left; font-size:15px; letter-spacing:.16em; color:var(--muted); font-weight:500; text-transform:uppercase; padding:16px 12px; border-bottom:1px solid var(--border); position:sticky; top:0; background:var(--surface); z-index:1; }}
.ps-table td {{ padding:16px 12px; border-bottom:1px solid var(--border); color:var(--text); vertical-align:top; }}
.ps-table td.mono {{ font-family:var(--mono); color:var(--muted); font-size:15.5px; white-space:nowrap; }}
.ps-table td.strong {{ font-weight:600; }}
.ps-table td.muted {{ color:var(--muted); }}
.ps-table tr:last-child td {{ border-bottom:none; }}
.ps-table tr:hover td {{ background:{'rgba(255,255,255,0.015)' if not light else 'rgba(15,27,42,0.02)'}; }}
.ps-table a {{ color:var(--accent); text-decoration:none; margin-right:10px; }} .ps-table a:hover {{ text-decoration:underline; }}
.ps-table .trunc {{ max-width:380px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }}
.ps-empty {{ font-size:19px; color:var(--muted); padding:10px 0 4px 0; line-height:1.7; }}
.ps-note {{ font-size:15.5px; color:var(--muted); line-height:1.7; }}
.ps-flag {{ display:inline-block; padding:3px 10px; border-radius:999px; background:var(--accent-soft); color:var(--accent); font-size:13.5px; margin:2px 4px 2px 0; }}
.ps-flag.warn {{ background:rgba(240,163,63,0.14); color:var(--warn); }}
.ps-flag.danger {{ background:rgba(239,90,90,0.14); color:var(--danger); }}

/* secondary structure map */
.ps-ssmap {{ font-family:var(--mono); font-size:14.5px; line-height:1; overflow-x:auto; }}
.ps-ssrow {{ display:flex; align-items:center; margin-bottom:8px; }}
.ps-ssrow .num {{ width:64px; text-align:right; padding-right:16px; color:var(--muted); font-size:15px; flex-shrink:0; }}
.ps-ssrow .cells {{ display:flex; }}
.ps-ss {{ width:19.6px; height:28px; display:flex; align-items:center; justify-content:center; color:{'#082a28' if not light else '#ffffff'}; }}
.ps-ss.H {{ background:{'#2cbcb3' if not light else '#1a9c94'}; }}
.ps-ss.E {{ background:{'#4fa3e0' if not light else '#3a7fc0'}; }}
.ps-ss.C {{ background:var(--surface2); color:var(--muted); }}
.ps-legend {{ display:flex; gap:22px; margin-top:16px; font-size:15.5px; color:var(--muted); }}
.ps-legend i {{ display:inline-block; width:12px; height:12px; border-radius:3px; margin-right:8px; vertical-align:-1px; }}
.ps-mono-block {{ font-family:var(--mono); font-size:14.5px; line-height:1.55; white-space:pre; overflow-x:auto; background:var(--surface2); border-radius:12px; padding:18px 20px; color:var(--text); }}
.ps-seq-current {{ font-family:var(--mono); font-size:15px; line-height:1.85; color:var(--muted); background:var(--surface2); border-radius:14px; padding:14px 18px; max-height:200px; overflow-y:auto; word-break:break-all; }}
.ps-tags {{ display:flex; gap:10px; flex-wrap:wrap; margin:14px 0 12px 0; }}
.ps-tag {{ background:var(--surface2); color:var(--muted); padding:5px 12px; border-radius:999px; font-size:15.5px; }}
.ps-tag.mono {{ font-family:var(--mono); }}

/* example cards */
[class*="st-key-ex_"] {{ position:relative; background:var(--surface); border:1px solid var(--border); border-radius:16px; padding:22px 22px; min-height:210px; transition:transform .2s ease, border-color .2s ease; }}
[class*="st-key-ex_"]:hover {{ transform:translateY(-3px); border-color:var(--accent); }}
[class*="st-key-ex_"] .stButton {{ position:absolute; inset:0; z-index:3; }}
[class*="st-key-ex_"] .stButton button {{ width:100%; height:100%; opacity:0; }}
.ps-ex-t {{ font-size:18px; font-weight:700; color:var(--text); }}
.ps-ex-a {{ font-family:var(--mono); color:var(--accent); font-size:15px; margin:10px 0 14px 0; }}
.ps-ex-d {{ font-size:16px; color:var(--muted); line-height:1.6; }}

/* account */
.ps-profile {{ display:flex; align-items:center; gap:20px; margin-bottom:26px; }}
.ps-profile .av {{ width:84px; height:56px; border-radius:16px; background:var(--accent); color:{'#04211f' if not light else '#fff'}; display:flex; align-items:center; justify-content:center; font-size:24px; font-weight:700; }}
.ps-profile .nm {{ font-size:22px; font-weight:700; color:var(--text); }}
.ps-profile .em {{ font-size:17px; color:var(--muted); }}
.ps-kv {{ background:var(--surface2); border-radius:14px; padding:18px 20px; }}
.ps-kv .k {{ font-size:13.5px; letter-spacing:.17em; color:var(--muted); text-transform:uppercase; }}
.ps-kv .v {{ font-size:17px; font-weight:600; color:var(--text); margin-top:10px; }}
.ps-danger {{ display:flex; gap:14px; align-items:flex-start; color:var(--muted); font-size:17px; line-height:1.7; }}
.ps-danger img {{ flex-shrink:0; margin-top:4px; }}

/* sources */
.ps-src h5 {{ font-size:14px !important; letter-spacing:.16em; text-transform:uppercase; color:var(--muted) !important; margin:6px 0 10px 0; font-weight:600; }}
.ps-src ul {{ margin:0 0 14px 0; padding-left:18px; }}
.ps-src li {{ margin-bottom:10px; font-size:15.5px; line-height:1.6; color:var(--text); }}
.ps-src .meta {{ color:var(--muted); font-size:14.5px; }}
.ps-src a {{ color:var(--accent); text-decoration:none; }} .ps-src a:hover {{ text-decoration:underline; }}
.ps-src .cached {{ display:inline-block; font-size:12px; letter-spacing:.1em; padding:1px 8px; border-radius:999px; background:rgba(240,163,63,0.15); color:var(--warn); margin-left:6px; }}
[data-testid="stExpander"] details {{ background:var(--surface) !important; border:1px solid var(--border) !important; border-radius:var(--r-lg) !important; }}
[data-testid="stExpander"] summary {{ padding:18px 24px !important; }}
[data-testid="stExpander"] summary p {{ font-size:17px !important; font-weight:600; color:var(--text) !important; }}
[data-testid="stExpander"] summary svg {{ color:var(--muted); }}
[data-testid="stExpanderDetails"] {{ padding:4px 24px 18px 24px !important; }}

/* progress shimmer */
.ps-progress {{ height:4px; border-radius:4px; background:var(--surface2); overflow:hidden; margin:6px 0 18px 0; }}
.ps-progress > div {{ height:100%; width:40%; background:var(--accent); border-radius:4px; animation:ps-progress 1.1s ease-in-out infinite; }}
.ps-skel {{ height:16px; border-radius:8px; margin:12px 0; background:linear-gradient(90deg,var(--surface2) 0px,var(--border-strong) 120px,var(--surface2) 240px); background-size:960px 100%; animation:ps-shimmer 1.3s linear infinite; }}

/* ---------- widgets ---------- */
.stButton > button, .stDownloadButton > button, .stFormSubmitButton > button {{
  border-radius:12px !important; font-weight:500 !important; font-size:18px !important; padding:10px 22px !important; min-height:50px;
  transition:transform .16s ease, background .16s ease, box-shadow .16s ease, border-color .16s ease !important;
  background:transparent; border:1px solid var(--border-strong) !important; color:var(--text) !important;
}}
.stButton > button:hover, .stDownloadButton > button:hover {{ transform:translateY(-1px); border-color:var(--accent) !important; color:var(--text) !important; }}
.stButton > button[kind="primary"], .stDownloadButton > button[kind="primary"], .stFormSubmitButton > button[kind="primary"], .stFormSubmitButton > button {{
  background:var(--primary) !important; color:var(--primary-text) !important; border:1px solid var(--primary) !important;
}}
.stButton > button[kind="primary"]:hover, .stFormSubmitButton > button:hover {{ background:var(--primary-hover) !important; box-shadow:var(--glow); }}
.stButton > button[kind="primary"] p, .stFormSubmitButton > button p {{ color:var(--primary-text) !important; }}
.stButton > button:disabled {{ opacity:.55; }}
.stButton > button p, .stDownloadButton > button p {{ font-size:18px !important; }}
.stTextInput input, .stNumberInput input, .stTextArea textarea, .stSelectbox [data-baseweb="select"] > div, .stPasswordInput input {{
  background:{'transparent' if not light else '#ffffff'} !important; color:var(--text) !important; font-size:18px !important; border-radius:12px !important;
}}
.stTextInput [data-baseweb="input"], .stNumberInput [data-baseweb="input"], .stTextArea [data-baseweb="textarea"], .stSelectbox [data-baseweb="select"] > div {{
  background:{'transparent' if not light else '#ffffff'} !important; border:1px solid var(--border-strong) !important; border-radius:12px !important;
}}
.stTextInput [data-baseweb="input"] > div, .stNumberInput [data-baseweb="input"] > div {{ background:transparent !important; }}
.stTextInput input, .stNumberInput input {{ min-height:48px; padding-left:16px !important; }}
.stTextArea textarea {{ font-family:var(--mono) !important; font-size:18px !important; line-height:1.65 !important; padding:16px 18px !important; }}
.stTextInput label p, .stTextArea label p, .stSelectbox label p, .stNumberInput label p, .stSlider label p, .stRadio label p, .stFileUploader label p, .stCheckbox label p, .stMultiSelect label p {{ font-size:17.5px !important; color:var(--muted) !important; font-weight:500; }}
.stSlider [data-testid="stTickBarMin"], .stSlider [data-testid="stTickBarMax"] {{ color:var(--subtle); }}
[data-testid="stFileUploaderDropzone"] {{ background:var(--surface2) !important; border:1px dashed var(--border-strong) !important; border-radius:14px !important; }}
[data-testid="stFileUploaderDropzone"] * {{ color:var(--muted) !important; }}
.stTabs [data-baseweb="tab-list"] {{ gap:6px; background:var(--surface2); padding:6px; border-radius:14px; width:fit-content; }}
.stTabs [data-baseweb="tab"] {{ height:46px; padding:0 22px; border-radius:10px; background:transparent; }}
.stTabs [data-baseweb="tab"] p {{ font-size:18px !important; color:var(--muted); font-weight:500; }}
.stTabs [aria-selected="true"] {{ background:var(--bg) !important; }}
.stTabs [aria-selected="true"] p {{ color:var(--text) !important; }}
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] {{ display:none; }}
[data-testid="stAlert"] {{ border-radius:12px; }}
[data-baseweb="popover"] ul, [data-baseweb="menu"] {{ background:var(--surface) !important; }}
[data-baseweb="popover"] li {{ color:var(--text) !important; }}
.stRadio [role="radiogroup"] label p {{ color:var(--text) !important; font-size:17px !important; }}
.stCaption, [data-testid="stCaptionContainer"] {{ color:var(--muted) !important; font-size:15px !important; }}
[data-testid="stMarkdownContainer"] p {{ font-size:17px; }}
[data-testid="stPlotlyChart"] {{ border-radius:12px; }}
hr {{ border-color:var(--border) !important; }}

/* auth */
.ps-auth-brand {{ display:flex; align-items:center; gap:16px; margin-bottom:18px; }}
.ps-auth-title {{ font-size:38px; font-weight:700; color:var(--text); letter-spacing:-0.03em; line-height:1.15; margin:24px 0 12px 0; }}
.ps-auth-text {{ font-size:18.5px; color:var(--muted); line-height:1.7; }}
.st-key-card_auth {{ padding:34px 36px !important; max-width:560px; }}
.ps-strength {{ height:7px; border-radius:6px; background:var(--surface2); overflow:hidden; margin:2px 0 6px 0; }}
.ps-strength > div {{ height:100%; border-radius:6px; transition:width .35s ease, background .35s ease; }}
.ps-field-err {{ color:var(--danger); font-size:14.5px; margin:-6px 0 8px 2px; }}
.ps-field-ok {{ color:var(--accent); font-size:14.5px; margin:-6px 0 8px 2px; }}

/* light-mode widget overrides */
{'''.stApp [data-testid="stMarkdownContainer"], .stApp label { color: var(--text); }
[data-testid="stSidebar"] * { color: var(--text); }
.stSlider [role="slider"] { background: var(--accent) !important; }
''' if light else ''}

@media (max-width: 1100px) {{
  .ps-metrics {{ grid-template-columns:repeat(2,minmax(0,1fr)); }}
  .ps-title {{ font-size:36px; }}
  [data-testid="stMainBlockContainer"], .block-container {{ padding:2rem 1.2rem 4rem 1.2rem !important; }}
}}
@media (max-width: 640px) {{
  .ps-metrics, .ps-metrics.c3 {{ grid-template-columns:1fr; }}
  .ps-title {{ font-size:30px; }}
  section[data-testid="stSidebar"] {{ min-width:300px !important; max-width:300px !important; }}
}}
@media (prefers-reduced-motion: reduce) {{
  *, *::before, *::after {{ animation-duration:0.001ms !important; animation-iteration-count:1 !important; transition-duration:0.001ms !important; scroll-behavior:auto !important; }}
  .ps-helix {{ animation:none !important; }}
}}
</style>
"""
    st.html(css)


# ---------------------------------------------------------------- helix SVG
def helix_svg(width: int = 130, height: int = 360, turns: float = 2.6, rungs: int = 32) -> str:
    """Animated DNA double helix (two phase-shifted strands with base-pair rungs)."""
    p = pal()
    cx, amp = width / 2, width / 2 - 8
    steps = 220
    pts_a, pts_b = [], []
    for i in range(steps + 1):
        y = 8 + (height - 16) * i / steps
        t = 2 * math.pi * turns * i / steps
        pts_a.append((cx + amp * math.sin(t), y))
        pts_b.append((cx - amp * math.sin(t), y))

    def path(pts: list[tuple[float, float]]) -> str:
        return "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)

    length = sum(math.dist(pts_a[i], pts_a[i + 1]) for i in range(steps))
    rung_svg = []
    for k in range(rungs):
        i = int((k + 0.5) * steps / rungs)
        (x1, y), (x2, _) = pts_a[i], pts_b[i]
        rung_svg.append(
            f'<line class="rung" x1="{x1:.1f}" y1="{y:.1f}" x2="{x2:.1f}" y2="{y:.1f}" '
            f'stroke="{p["helix_a"]}" stroke-width="1.4" style="animation-delay:{k * 0.1:.2f}s"/>'
        )
    style = (
        "<style>@keyframes d{from{stroke-dashoffset:var(--len)}to{stroke-dashoffset:0}}"
        "@keyframes r{0%,100%{opacity:.22}50%{opacity:.85}}"
        ".strand{stroke-dasharray:var(--len);animation:d 2.2s cubic-bezier(.4,.1,.2,1) both}"
        ".rung{animation:r 3.2s ease-in-out infinite}"
        "@media (prefers-reduced-motion: reduce){.strand,.rung{animation:none}}</style>"
    )
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">{style}
<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{p['helix_b']}"/><stop offset=".5" stop-color="{p['helix_a']}"/><stop offset="1" stop-color="{p['helix_b']}"/></linearGradient></defs>
{''.join(rung_svg)}
<path class="strand" d="{path(pts_b)}" fill="none" stroke="{p['helix_b']}" stroke-width="2.6" style="--len:{length:.0f}"/>
<path class="strand" d="{path(pts_a)}" fill="none" stroke="url(#g)" stroke-width="2.6" style="--len:{length:.0f};animation-delay:.25s"/>
</svg>"""
    return _svg_img(svg, width, height, "ps-helix", "Animated DNA double helix")


# ------------------------------------------------------------------ layout
def page_header(eyebrow: str, title: str, description: str) -> Any:
    """Eyebrow, title and description with a right-hand action slot.

    Returns the right-hand column for an optional action button.
    """
    with st.container(key="pagehead"):
        left, right = st.columns([5, 1.35], vertical_alignment="center")
        with left:
            st.html(
                f'<div class="ps-anim"><div class="ps-eyebrow">{esc(eyebrow)}</div>'
                f'<div class="ps-title">{esc(title)}</div><div class="ps-desc">{esc(description)}</div></div>'
            )
    return right


@contextmanager
def card(key: str, title: str | None = None, subtitle: str | None = None) -> Iterator[None]:
    """Bordered card container with an optional header."""
    with st.container(key=f"card_{key}"):
        if title:
            sub = f'<div class="s">{esc(subtitle)}</div>' if subtitle else ""
            st.html(f'<div class="ps-card-head"><div class="t">{esc(title)}</div>{sub}</div>')
        yield


def card_head_html(title: str, subtitle: str = "") -> str:
    """Card header HTML for cards built in raw HTML."""
    sub = f'<div class="s">{esc(subtitle)}</div>' if subtitle else ""
    return f'<div class="ps-card-head"><div class="t">{esc(title)}</div>{sub}</div>'


def metric_html(label: str, value: float | int | str, decimals: int = 0, unit: str = "", sub: str = "", highlight: bool = False, thousands: bool = True) -> str:
    """One metric tile; numeric values animate with a count-up."""
    if isinstance(value, (int, float)):
        shown = f"{value:,.{decimals}f}" if thousands else f"{value:.{decimals}f}"
        data = f' data-countup="{value}" data-dec="{decimals}" data-sep="{1 if thousands else 0}"'
    else:
        shown, data = esc(value), ""
    unit_html = f'<span class="unit">{unit}</span>' if unit else ""
    sub_html = f'<div class="sub">{esc(sub)}</div>' if sub else ""
    return (
        f'<div class="ps-metric{" hl" if highlight else ""}"><div class="lbl">{esc(label)}</div>'
        f'<div class="val"><span class="ps-count"{data}>{shown}</span>{unit_html}</div>{sub_html}</div>'
    )


def metric_grid(items: Iterable[str], cols: int = 4) -> None:
    """Render metric tiles in a responsive grid, then start the count-up."""
    st.html(f'<div class="ps-metrics{" c3" if cols == 3 else ""}">{"".join(items)}</div>')
    countup_script()


def countup_script() -> None:
    """Animate every not-yet-animated [data-countup] element (respects reduced motion)."""
    nonce = time.time_ns()
    st.html(
        f"""<script>/* {nonce} */
(function(){{
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var els = window.parent.document.querySelectorAll('[data-countup]:not([data-done])');
  els.forEach(function(el){{
    el.setAttribute('data-done','1');
    if(reduce) return;
    var target = parseFloat(el.getAttribute('data-countup')); var dec = parseInt(el.getAttribute('data-dec')||'0');
    var sep = el.getAttribute('data-sep')==='1';
    var fmt = function(v){{ return sep ? v.toLocaleString('en-US',{{minimumFractionDigits:dec,maximumFractionDigits:dec}}) : v.toFixed(dec); }};
    var t0 = null, dur = 900;
    function step(ts){{ if(!t0) t0 = ts; var k = Math.min(1,(ts-t0)/dur); var e = 1-Math.pow(1-k,3);
      el.textContent = fmt(target*e); if(k<1) requestAnimationFrame(step); else el.textContent = fmt(target); }}
    requestAnimationFrame(step);
  }});
}})();</script>""",
        unsafe_allow_javascript=True,
    )


def progress_placeholder(label: str = "Computing") -> Any:
    """Show an animated progress bar with skeleton rows; returns the placeholder."""
    ph = st.empty()
    ph.html(
        f'<div class="ps-note">{esc(label)}</div><div class="ps-progress"><div></div></div>'
        '<div class="ps-skel" style="width:92%"></div><div class="ps-skel" style="width:76%"></div><div class="ps-skel" style="width:84%"></div>'
    )
    return ph


def html_table(rows: list[dict[str, Any]], columns: list[str], fmt: dict[str, str] | None = None, classes: dict[str, str] | None = None, max_height: int = 520, raw: set[str] | None = None) -> str:
    """Render rows as a styled HTML table (escaped unless the column is in ``raw``)."""
    fmt = fmt or {}
    classes = classes or {}
    raw = raw or set()
    head = "".join(f"<th>{esc(c)}</th>" for c in columns)
    body = []
    for r in rows:
        tds = []
        for c in columns:
            v = r.get(c, "")
            if c in fmt and isinstance(v, (int, float)):
                v = format(v, fmt[c])
            cell = str(v) if c in raw else esc(v)
            tds.append(f'<td class="{classes.get(c, "")}">{cell}</td>')
        body.append("<tr>" + "".join(tds) + "</tr>")
    return f'<div class="ps-table-wrap" style="max-height:{max_height}px"><table class="ps-table"><thead><tr>{head}</tr></thead><tbody>{"".join(body)}</tbody></table></div>'


def flags_html(flags: list[str]) -> str:
    """Render mutation flags as pills."""
    out = []
    for f in flags:
        cls = "danger" if ("Charge" in f or "Unfavourable" in f) else ("warn" if ("Special" in f or "Hydrophobicity" in f) else "")
        out.append(f'<span class="ps-flag {cls}">{esc(f)}</span>')
    return "".join(out) or '<span class="ps-note">None</span>'


def sequence_banner(seq: dict, estimate: bool = False) -> None:
    """Active-sequence banner with a link back to Sequence Input."""
    with st.container(key="seqbanner"):
        left, right = st.columns([5, 1.2], vertical_alignment="center")
        with left:
            acc = f'<span class="mono">{esc(seq["accession"])}</span>' if seq.get("accession") else ""
            est = '<span class="ps-pill est">ESTIMATE</span>' if estimate else ""
            st.html(
                f'<div class="ps-banner"><span class="ico">{icon("dna", 26)}</span><span class="nm">{esc(seq["name"])}</span>'
                f'<span class="mono">{len(seq["seq"])} residues</span>{acc}{est}</div>'
            )
        with right:
            st.page_link("views/sequence_input.py", label="Change sequence")


def no_sequence_notice(module: str) -> None:
    """Friendly message shown when a module is opened without a sequence."""
    with card("nosequence"):
        st.html(
            f'<span class="ps-pill">No sequence</span><div class="ps-hero-title">Load a sequence to use {esc(module)}</div>'
            '<div class="ps-hero-text">Paste residues, upload a FASTA file or retrieve a UniProt entry on the Sequence Input page. '
            "Every module works from the sequence loaded there.</div><div style='height:22px'></div>"
        )
        st.page_link("views/sequence_input.py", label="Open sequence input", icon=":material/arrow_forward:")


# ---------------------------------------------------------------- sources
def _ref_links(key: str) -> str:
    ref = REFERENCES[key]
    links = []
    if ref["doi_url"]:
        links.append(safe_link_html(ref["doi_url"], "DOI"))
    if ref["pubmed_url"]:
        links.append(safe_link_html(ref["pubmed_url"], "PubMed"))
    return " · ".join(links)


def sources_html(sources: list[SourceRecord], method_keys: list[str], note: str = "") -> str:
    """HTML body of the Data sources and methods card."""
    data_items = []
    for s in sources:
        if s.note == USER_PROVIDED or s.name == "User input":
            data_items.append(f"<li>{esc(USER_PROVIDED)}<div class='meta'>Loaded {esc(s.retrieved_at)} UTC</div></li>")
            continue
        links = " · ".join(safe_link_html(l["url"], l["label"]) for l in s.links())
        cached = '<span class="cached">CACHED</span>' if s.cached else ""
        ver = f" · version {esc(s.release_or_version)}" if s.release_or_version else ""
        nt = f" · {esc(s.note)}" if s.note else ""
        data_items.append(
            f"<li><b>{esc(s.name)}</b>, {esc(s.identifier)}{cached}<div>{links}</div>"
            f"<div class='meta'>Retrieved {esc(s.retrieved_at)} UTC{ver}{nt}</div></li>"
        )
    if not data_items:
        data_items.append("<li>No external data used.</li>")
    method_items = []
    for k in method_keys:
        if k in REFERENCES:
            r = REFERENCES[k]
            flag = "" if r["verified"] else " <span class='meta'>(link not yet verified)</span>"
            method_items.append(f"<li>{esc(r['citation'])} <span>{_ref_links(k)}</span>{flag}</li>")
    note_html = f"<p class='ps-note'>{esc(note)}</p>" if note else ""
    return (
        f"<div class='ps-src'>{note_html}<h5>Data</h5><ul>{''.join(data_items)}</ul>"
        f"<h5>Methods</h5><ul>{''.join(method_items)}</ul></div>"
    )


def render_sources(sources: list[SourceRecord], method_keys: list[str], note: str = "", key: str = "") -> None:
    """Collapsed-by-default 'Data sources and methods' card under a result."""
    with st.expander("Data sources and methods", expanded=False, icon=":material/menu_book:"):
        st.html(sources_html(sources, method_keys, note))


def all_references_html() -> str:
    """Every database and method used across the platform."""
    dbs = [
        ("UniProt", "https://www.uniprot.org/", "uniprot2023"),
        ("RCSB PDB", "https://www.rcsb.org/", "rcsb_pdb2023"),
        ("AlphaFold DB", "https://alphafold.ebi.ac.uk/", "alphafold_db2022"),
        ("STRING", "https://string-db.org/", "string2023"),
    ]
    db_items = "".join(
        f"<li>{safe_link_html(url, name + ' home page')}: {esc(REFERENCES[k]['citation'])} {_ref_links(k)}</li>"
        for name, url, k in dbs
    )
    m_items = "".join(
        f"<li>{esc(r['citation'])} {_ref_links(r['key'])}</li>"
        for r in REFERENCES.values()
        if r["category"] == "method"
    )
    tool = safe_link_html(PROTPARAM_TOOL_URL, "ExPASy ProtParam")
    return (
        f"<div class='ps-src'><p class='ps-note'>Physicochemical values can be cross-checked with {tool}. "
        "DOI links are listed as published; entries marked unverified had not been checked against doi.org at build time.</p>"
        f"<h5>Databases</h5><ul>{db_items}</ul><h5>Methods</h5><ul>{m_items}</ul></div>"
    )


def links_html(links: list[dict[str, str]]) -> str:
    """Render stored history links, dropping anything not on the allowlist."""
    out = [safe_link_html(l.get("url", ""), l.get("label", "link")) for l in links if is_allowed_url(l.get("url", ""))]
    return " ".join(out) if out else '<span class="ps-note">None</span>'


def flash() -> None:
    """Show and clear a one-time message."""
    msg = st.session_state.pop("flash", None)
    if msg:
        st.info(msg, icon=":material/info:")
