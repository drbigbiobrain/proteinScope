"""Chou-Fasman secondary structure estimation in pure Python
(REFERENCES key "chou_fasman1978").

The result is an estimate based on single-residue conformational
parameters; it should be confirmed with experimental or structure-based data.
"""

from __future__ import annotations

# Pa, Pb, Pt (x100) and turn frequencies f(i), f(i+1), f(i+2), f(i+3)
# from Chou and Fasman (chou_fasman1978).
CF_PARAMS: dict[str, tuple[int, int, int, float, float, float, float]] = {
    "A": (142, 83, 66, 0.060, 0.076, 0.035, 0.058),
    "R": (98, 93, 95, 0.070, 0.106, 0.099, 0.085),
    "D": (101, 54, 146, 0.147, 0.110, 0.179, 0.081),
    "N": (67, 89, 156, 0.161, 0.083, 0.191, 0.091),
    "C": (70, 119, 119, 0.149, 0.050, 0.117, 0.128),
    "E": (151, 37, 74, 0.056, 0.060, 0.077, 0.064),
    "Q": (111, 110, 98, 0.074, 0.098, 0.037, 0.098),
    "G": (57, 75, 156, 0.102, 0.085, 0.190, 0.152),
    "H": (100, 87, 95, 0.140, 0.047, 0.093, 0.054),
    "I": (108, 160, 47, 0.043, 0.034, 0.013, 0.056),
    "L": (121, 130, 59, 0.061, 0.025, 0.036, 0.070),
    "K": (114, 74, 101, 0.055, 0.115, 0.072, 0.095),
    "M": (145, 105, 60, 0.068, 0.082, 0.014, 0.055),
    "F": (113, 138, 60, 0.059, 0.041, 0.065, 0.065),
    "P": (57, 55, 152, 0.102, 0.301, 0.034, 0.068),
    "S": (77, 75, 143, 0.120, 0.139, 0.125, 0.106),
    "T": (83, 119, 96, 0.086, 0.108, 0.065, 0.079),
    "W": (108, 137, 96, 0.077, 0.013, 0.064, 0.167),
    "Y": (69, 147, 114, 0.082, 0.065, 0.114, 0.125),
    "V": (106, 170, 50, 0.062, 0.048, 0.028, 0.053),
}

HELIX_WINDOW = 6
HELIX_MIN_FORMERS = 4
SHEET_WINDOW = 5
SHEET_MIN_FORMERS = 3
EXTEND_WINDOW = 4
TURN_THRESHOLD = 7.5e-5


def propensities(seq: str) -> dict[str, list[float]]:
    """Per-residue Pa, Pb and Pt normalised so 1.0 is the threshold (chou_fasman1978)."""
    return {
        "helix": [CF_PARAMS[a][0] / 100 for a in seq],
        "sheet": [CF_PARAMS[a][1] / 100 for a in seq],
        "turn": [CF_PARAMS[a][2] / 100 for a in seq],
    }


def _mean(v: list[float], i: int, j: int) -> float:
    return sum(v[i:j]) / max(1, j - i)


def _find_regions(vals: list[float], window: int, min_formers: int) -> list[tuple[int, int]]:
    """Nucleate and extend regions (chou_fasman1978).

    A nucleus is a window with at least ``min_formers`` residues whose
    parameter is at least 1.0. It extends in both directions until the
    average of a four-residue window falls below 1.0.
    """
    n = len(vals)
    marked = [False] * n
    for i in range(0, n - window + 1):
        if sum(1 for v in vals[i : i + window] if v >= 1.0) >= min_formers:
            s, e = i, i + window  # half-open
            while s > 0 and _mean(vals, s - 1, min(s - 1 + EXTEND_WINDOW, n)) >= 1.0:
                s -= 1
            while e < n and _mean(vals, max(0, e + 1 - EXTEND_WINDOW), e + 1) >= 1.0:
                e += 1
            for k in range(s, e):
                marked[k] = True
    regions: list[tuple[int, int]] = []
    k = 0
    while k < n:
        if marked[k]:
            s = k
            while k < n and marked[k]:
                k += 1
            regions.append((s, k))
        else:
            k += 1
    return regions


def _turn_candidates(seq: str, pa: list[float], pb: list[float], pt: list[float]) -> list[int]:
    """Start indices of tetrapeptide turn candidates (chou_fasman1978)."""
    out = []
    for i in range(len(seq) - 3):
        p = (
            CF_PARAMS[seq[i]][3]
            * CF_PARAMS[seq[i + 1]][4]
            * CF_PARAMS[seq[i + 2]][5]
            * CF_PARAMS[seq[i + 3]][6]
        )
        apt, apa, apb = _mean(pt, i, i + 4), _mean(pa, i, i + 4), _mean(pb, i, i + 4)
        if p > TURN_THRESHOLD and apt > 1.0 and apt > apa and apt > apb:
            out.append(i)
    return out


def chou_fasman(seq: str) -> dict:
    """Full Chou-Fasman assignment (chou_fasman1978).

    Returns the per-residue H/E/C string, propensity traces, segments and the
    number of turn candidates (reported within the coil class).
    """
    n = len(seq)
    if n == 0:
        return {"assignment": "", "segments": [], "turns": 0, "propensities": {"helix": [], "sheet": [], "turn": []}}
    prop = propensities(seq)
    pa, pb, pt = prop["helix"], prop["sheet"], prop["turn"]

    helix = [False] * n
    for s, e in _find_regions(pa, HELIX_WINDOW, HELIX_MIN_FORMERS):
        if _mean(pa, s, e) > 1.03 and _mean(pa, s, e) > _mean(pb, s, e):
            for k in range(s, e):
                helix[k] = True
    sheet = [False] * n
    for s, e in _find_regions(pb, SHEET_WINDOW, SHEET_MIN_FORMERS):
        if _mean(pb, s, e) > 1.05 and _mean(pb, s, e) > _mean(pa, s, e):
            for k in range(s, e):
                sheet[k] = True

    assign = ["C"] * n
    k = 0
    while k < n:
        if helix[k] and sheet[k]:
            s = k
            while k < n and helix[k] and sheet[k]:
                k += 1
            label = "H" if _mean(pa, s, k) >= _mean(pb, s, k) else "E"
            for j in range(s, k):
                assign[j] = label
        else:
            if helix[k]:
                assign[k] = "H"
            elif sheet[k]:
                assign[k] = "E"
            k += 1

    turns = _turn_candidates(seq, pa, pb, pt)
    for i in turns:
        if _mean(pt, i, i + 4) > max(_mean(pa, i, i + 4), _mean(pb, i, i + 4)):
            for j in range(i, i + 4):
                if assign[j] == "C":
                    assign[j] = "C"  # turns are reported within the coil class

    s = "".join(assign)
    segments = []
    k = 0
    while k < n:
        j = k
        while j < n and s[j] == s[k]:
            j += 1
        segments.append({"type": {"H": "Helix", "E": "Sheet", "C": "Coil"}[s[k]], "start": k + 1, "end": j, "length": j - k})
        k = j
    return {"assignment": s, "segments": segments, "turns": len(turns), "propensities": prop}


def predict_secondary_structure(seq: str) -> dict:
    """Backward-compatible wrapper returning H/E/C percentages (chou_fasman1978)."""
    res = chou_fasman(seq)
    s = res["assignment"]
    n = len(s) or 1
    return {
        "helix_pct": 100 * s.count("H") / n,
        "sheet_pct": 100 * s.count("E") / n,
        "coil_pct": 100 * s.count("C") / n,
        "predicted_sequence": s,
        "segments": res["segments"],
        "turns": res["turns"],
        "propensities": res["propensities"],
    }
