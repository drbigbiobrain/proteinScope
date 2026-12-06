"""Build PDB text for a peptide backbone with prescribed phi/psi angles
(natural extension reference frame), used to test torsion calculations
without network access."""

from __future__ import annotations

import math

import numpy as np

BOND = {"N-CA": 1.458, "CA-C": 1.525, "C-N": 1.329}
ANGLE = {"N-CA-C": 111.2, "CA-C-N": 116.2, "C-N-CA": 121.7}
OMEGA = 180.0


def _place(a: np.ndarray, b: np.ndarray, c: np.ndarray, bond: float, angle: float, torsion: float) -> np.ndarray:
    """Place atom d given a, b, c, bond length c-d, angle b-c-d and torsion a-b-c-d."""
    ang, tor = math.radians(angle), math.radians(torsion)
    bc = c - b
    bc /= np.linalg.norm(bc)
    n = np.cross(b - a, bc)
    n /= np.linalg.norm(n)
    m = np.cross(n, bc)
    d2 = np.array([-bond * math.cos(ang), bond * math.sin(ang) * math.cos(tor), bond * math.sin(ang) * math.sin(tor)])
    return c + d2[0] * bc + d2[1] * m + d2[2] * n


def build_pdb(angles: list[tuple[float, float]], resname: str = "ALA", chain: str = "A") -> str:
    """Return PDB ATOM records for N, CA, C of each residue."""
    n = np.array([0.0, 0.0, 0.0])
    ca = np.array([BOND["N-CA"], 0.0, 0.0])
    t = math.radians(180 - ANGLE["N-CA-C"])
    c = ca + BOND["CA-C"] * np.array([math.cos(t), math.sin(t), 0.0])
    atoms = [(n, ca, c)]
    for i in range(1, len(angles)):
        psi_prev = angles[i - 1][1]
        phi = angles[i][0]
        pn, pca, pc = atoms[-1]
        nn = _place(pn, pca, pc, BOND["C-N"], ANGLE["CA-C-N"], psi_prev)
        nca = _place(pca, pc, nn, BOND["N-CA"], ANGLE["C-N-CA"], OMEGA)
        nc = _place(pc, nn, nca, BOND["CA-C"], ANGLE["N-CA-C"], phi)
        atoms.append((nn, nca, nc))
    lines = []
    serial = 1
    for i, trio in enumerate(atoms, start=1):
        for name, xyz in zip(("N", "CA", "C"), trio):
            lines.append(
                f"ATOM  {serial:5d}  {name:<3s} {resname} {chain}{i:4d}    "
                f"{xyz[0]:8.3f}{xyz[1]:8.3f}{xyz[2]:8.3f}  1.00{50 + i % 50:6.2f}           {name[0]}"
            )
            serial += 1
    lines.append("END")
    return "\n".join(lines) + "\n"
