"""Torsion angles from coordinates (ramachandran1963) and viewer HTML."""

import pytest

from src.structure_viz import chain_summary, phi_psi, ramachandran_region, viewer_html
from tests.backbone import build_pdb


def test_phi_psi_recovered():
    pdb = build_pdb([(-57.0, -47.0)] * 8 + [(-119.0, 113.0)] * 8)
    rows = phi_psi(pdb)
    assert len(rows) == 14
    assert rows[2]["phi"] == pytest.approx(-57.0, abs=0.5) and rows[2]["psi"] == pytest.approx(-47.0, abs=0.5)
    assert rows[-2]["phi"] == pytest.approx(-119.0, abs=0.5) and rows[-2]["psi"] == pytest.approx(113.0, abs=0.5)


def test_regions():
    assert ramachandran_region(-60, -45) == "Right-handed helix"
    assert ramachandran_region(-120, 130) == "Beta"
    assert ramachandran_region(60, 40) == "Left-handed helix"
    assert ramachandran_region(60, 40, "GLY") == "Glycine"


def test_chain_break_skipped():
    pdb = build_pdb([(-60.0, -45.0)] * 6)
    lines = pdb.splitlines()
    shifted = []
    for line in lines:
        if line.startswith("ATOM") and int(line[22:26]) > 3:
            x = float(line[30:38]) + 30.0
            line = line[:30] + f"{x:8.3f}" + line[38:]
        shifted.append(line)
    assert len(phi_psi("\n".join(shifted))) < len(phi_psi(pdb))


def test_chain_summary_and_viewer():
    pdb = build_pdb([(-60.0, -45.0)] * 5)
    assert chain_summary(pdb) == {"A": 5}
    html = viewer_html(pdb, "Cartoon", "B-factor / pLDDT", True, True)
    assert "3Dmol" in html and "#0053D6" in html and "</script>" in html
