"""Structure parsing, Ramachandran angles and the 3Dmol.js viewer
(REFERENCES keys "3dmol2015", "ramachandran1963")."""

from __future__ import annotations

import html
import json
import math

import numpy as np

THREEDMOL_JS = "https://cdn.jsdelivr.net/npm/3dmol@2.4.2/build/3Dmol-min.js"

STYLES = {"Cartoon": "cartoon", "Stick": "stick", "Sphere": "sphere", "Surface": "surface"}
COLOURS = ["Spectrum", "Chain", "Secondary structure", "B-factor / pLDDT"]


def parse_backbone(pdb_text: str) -> dict[str, list[dict]]:
    """Group backbone N, CA and C atoms by chain and residue (first model, altloc A or blank)."""
    chains: dict[str, dict[tuple[int, str], dict]] = {}
    order: dict[str, list[tuple[int, str]]] = {}
    for line in pdb_text.splitlines():
        if line.startswith("ENDMDL"):
            break
        if not line.startswith("ATOM"):
            continue
        name = line[12:16].strip()
        if name not in ("N", "CA", "C"):
            continue
        alt = line[16]
        if alt not in (" ", "A"):
            continue
        try:
            chain = line[21]
            resseq = int(line[22:26])
            icode = line[26]
            x, y, z = float(line[30:38]), float(line[38:46]), float(line[46:54])
        except ValueError:
            continue
        key = (resseq, icode)
        ch = chains.setdefault(chain, {})
        if key not in ch:
            ch[key] = {"resseq": resseq, "resname": line[17:20].strip(), "chain": chain}
            order.setdefault(chain, []).append(key)
        ch[key][name] = np.array([x, y, z])
    return {c: [chains[c][k] for k in order[c]] for c in chains}


def dihedral(p0: np.ndarray, p1: np.ndarray, p2: np.ndarray, p3: np.ndarray) -> float:
    """Dihedral angle in degrees defined by four points."""
    b0, b1, b2 = p0 - p1, p2 - p1, p3 - p2
    b1n = b1 / np.linalg.norm(b1)
    v = b0 - np.dot(b0, b1n) * b1n
    w = b2 - np.dot(b2, b1n) * b1n
    x = np.dot(v, w)
    y = np.dot(np.cross(b1n, v), w)
    return math.degrees(math.atan2(y, x))


def phi_psi(pdb_text: str) -> list[dict]:
    """Backbone phi/psi angles computed from coordinates (ramachandran1963).

    Residues are treated as consecutive only when the C(i-1)-N(i) distance is
    below 2.0 Å, so chain breaks do not create spurious angles.
    """
    out: list[dict] = []
    for chain, res in parse_backbone(pdb_text).items():
        for i in range(1, len(res) - 1):
            prev, cur, nxt = res[i - 1], res[i], res[i + 1]
            if not all(k in r for r in (prev, cur, nxt) for k in ("N", "CA", "C")):
                continue
            if np.linalg.norm(prev["C"] - cur["N"]) > 2.0 or np.linalg.norm(cur["C"] - nxt["N"]) > 2.0:
                continue
            phi = dihedral(prev["C"], cur["N"], cur["CA"], cur["C"])
            psi = dihedral(cur["N"], cur["CA"], cur["C"], nxt["N"])
            out.append({"chain": chain, "resseq": cur["resseq"], "resname": cur["resname"], "phi": phi, "psi": psi})
    return out


def ramachandran_region(phi: float, psi: float, resname: str = "") -> str:
    """Broad region assignment (approximate rectangular boundaries)."""
    if resname == "GLY":
        return "Glycine"
    if -180 <= phi <= -45 and (psi >= 90 or psi <= -150):
        return "Beta"
    if -160 <= phi <= -20 and -120 <= psi <= 50:
        return "Right-handed helix"
    if 20 <= phi <= 100 and -20 <= psi <= 100:
        return "Left-handed helix"
    return "Other"


def bfactor_range(pdb_text: str) -> tuple[float, float]:
    """Minimum and maximum B-factor in ATOM records."""
    vals = []
    for line in pdb_text.splitlines():
        if line.startswith("ATOM"):
            try:
                vals.append(float(line[60:66]))
            except ValueError:
                pass
    return (min(vals), max(vals)) if vals else (0.0, 100.0)


def chain_summary(pdb_text: str) -> dict[str, int]:
    """Number of residues per chain (CA atoms)."""
    return {c: len(r) for c, r in parse_backbone(pdb_text).items()}


def viewer_html(pdb_text: str, style: str, colour: str, is_alphafold: bool, dark: bool, height: int = 480) -> str:
    """Self-contained HTML for an interactive 3Dmol.js viewer (3dmol2015)."""
    bmin, bmax = bfactor_range(pdb_text)
    rep = STYLES.get(style, "cartoon")
    if colour == "Spectrum":
        colour_js = "{color:'spectrum'}"
    elif colour == "Chain":
        colour_js = "{colorscheme:'chain'}"
    elif colour == "Secondary structure":
        colour_js = "{colorscheme:'ssJmol'}"
    elif is_alphafold:
        colour_js = (
            "{colorfunc:function(a){var b=a.b;return b>90?'#0053D6':b>70?'#65CBF3':b>50?'#FFDB13':'#FF7D45';}}"
        )
    else:
        colour_js = f"{{colorscheme:{{prop:'b',gradient:'rwb',min:{bmax:.2f},max:{bmin:.2f}}}}}"
    if rep == "surface":
        style_js = f"viewer.setStyle({{}},{{cartoon:Object.assign({{opacity:0.35}},{colour_js})}});" \
                   f"viewer.addSurface($3Dmol.SurfaceType.VDW,Object.assign({{opacity:0.88}},{colour_js}));"
    else:
        style_js = f"viewer.setStyle({{}},{{{rep}:{colour_js}}});"
    bg = "#0d151d" if dark else "#ffffff"
    legend = ""
    if colour == "B-factor / pLDDT" and is_alphafold:
        legend = (
            "<div class='lg'><span style='background:#0053D6'></span>Very high (&gt;90)"
            "<span style='background:#65CBF3'></span>Confident (70-90)"
            "<span style='background:#FFDB13'></span>Low (50-70)"
            "<span style='background:#FF7D45'></span>Very low (&lt;50)</div>"
        )
    fg = "#cbd5e1" if dark else "#334155"
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8">
<script src="{html.escape(THREEDMOL_JS)}"></script>
<style>html,body{{margin:0;background:{bg};font-family:Inter,system-ui,sans-serif;color:{fg}}}
#v{{width:100%;height:{height - 34}px;position:relative;border-radius:12px;overflow:hidden}}
.lg{{font-size:12px;padding:8px 4px;display:flex;gap:6px;align-items:center;flex-wrap:wrap}}
.lg span{{display:inline-block;width:12px;height:12px;border-radius:3px;margin-left:10px}}
#err{{padding:24px;font-size:14px}}</style></head><body>
<div id="v"></div>{legend}
<script>
(function(){{
  if(typeof $3Dmol==='undefined'){{document.getElementById('v').innerHTML='<div id=err>The 3Dmol.js library could not be loaded. Check the network connection.</div>';return;}}
  var viewer=$3Dmol.createViewer(document.getElementById('v'),{{backgroundColor:'{bg}'}});
  viewer.addModel({json.dumps(pdb_text)},'pdb');
  {style_js}
  viewer.zoomTo();viewer.render();viewer.zoom(1.1,600);
}})();
</script></body></html>"""
