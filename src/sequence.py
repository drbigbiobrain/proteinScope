"""Sequence parsing, validation, translation and physicochemical properties.

All physicochemical values follow the ProtParam definitions
(REFERENCES key "gasteiger2005") and are theoretical.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from src.tables import DIWV

STANDARD_AA: str = "ACDEFGHIKLMNPQRSTVWY"

# Average residue masses (Da), as used by ProtParam (gasteiger2005).
RESIDUE_MASS: dict[str, float] = {
    "A": 71.0788, "R": 156.1875, "N": 114.1038, "D": 115.0886, "C": 103.1388,
    "E": 129.1155, "Q": 128.1307, "G": 57.0519, "H": 137.1411, "I": 113.1594,
    "L": 113.1594, "K": 128.1741, "M": 131.1926, "F": 147.1766, "P": 97.1167,
    "S": 87.0782, "T": 101.1051, "W": 186.2132, "Y": 163.1760, "V": 99.1326,
}
WATER_MASS: float = 18.01524

# Kyte-Doolittle hydropathy (kyte_doolittle1982).
KYTE_DOOLITTLE: dict[str, float] = {
    "A": 1.8, "R": -4.5, "N": -3.5, "D": -3.5, "C": 2.5, "Q": -3.5, "E": -3.5,
    "G": -0.4, "H": -3.2, "I": 4.5, "L": 3.8, "K": -3.9, "M": 1.9, "F": 2.8,
    "P": -1.6, "S": -0.8, "T": -0.7, "W": -0.9, "Y": -1.3, "V": 4.2,
}
# Hopp-Woods hydrophilicity (hopp_woods1981).
HOPP_WOODS: dict[str, float] = {
    "A": -0.5, "R": 3.0, "N": 0.2, "D": 3.0, "C": -1.0, "Q": 0.2, "E": 3.0,
    "G": 0.0, "H": -0.5, "I": -1.8, "L": -1.8, "K": 3.0, "M": -1.3, "F": -2.5,
    "P": 0.0, "S": 0.3, "T": -0.4, "W": -3.4, "Y": -2.3, "V": -1.5,
}
# Normalised flexibility (vihinen1994).
FLEXIBILITY: dict[str, float] = {
    "A": 0.984, "C": 0.906, "E": 1.094, "D": 1.068, "G": 1.031, "F": 0.915,
    "I": 0.927, "H": 0.950, "K": 1.102, "M": 0.952, "L": 0.935, "N": 1.048,
    "Q": 1.037, "P": 1.049, "S": 1.046, "R": 1.008, "T": 0.997, "W": 0.904,
    "V": 0.931, "Y": 0.929,
}

SCALES: dict[str, tuple[dict[str, float], str]] = {
    "Kyte-Doolittle hydropathy": (KYTE_DOOLITTLE, "kyte_doolittle1982"),
    "Hopp-Woods hydrophilicity": (HOPP_WOODS, "hopp_woods1981"),
    "Flexibility (Vihinen)": (FLEXIBILITY, "vihinen1994"),
}

# pK values (bjellqvist1993), as implemented in ProtParam.
PK_POS: dict[str, float] = {"Nterm": 7.5, "K": 10.0, "R": 12.0, "H": 5.98}
PK_NEG: dict[str, float] = {"Cterm": 3.55, "D": 4.05, "E": 4.45, "C": 9.0, "Y": 10.0}
PK_NTERM: dict[str, float] = {"A": 7.59, "M": 7.0, "S": 6.93, "P": 8.36, "T": 6.82, "V": 7.44, "E": 7.7}
PK_CTERM: dict[str, float] = {"D": 4.55, "E": 4.75}

HYDROPHOBIC = set("AVILMFWC")
CHARGED = set("DEKRH")
POLAR = set("STNQGPY")
RESIDUE_CLASS: dict[str, str] = {
    **{a: "Hydrophobic" for a in HYDROPHOBIC},
    **{a: "Charged" for a in CHARGED},
    **{a: "Polar" for a in POLAR},
}

CODON_TABLE: dict[str, str] = {}
_bases = "TCAG"
_aas = "FFLLSSSSYY**CC*WLLLLPPPPHHQQRRRRIIIMTTTTNNKKSSRRVVVVAAAADDEEGGGG"
_i = 0
for _b1 in _bases:
    for _b2 in _bases:
        for _b3 in _bases:
            CODON_TABLE[_b1 + _b2 + _b3] = _aas[_i]
            _i += 1

MIN_LENGTH = 2
MAX_LENGTH = 35000


@dataclass
class FastaRecord:
    """One FASTA record."""

    header: str
    seq: str


EXAMPLES: dict[str, dict[str, str]] = {
    "P69905": {
        "name": "Haemoglobin subunit alpha",
        "description": "Human haemoglobin alpha chain, 141 residues.",
        "organism": "Homo sapiens",
        "seq": "VLSPADKTNVKAAWGKVGAHAGEYGAEALERMFLSFPTTKTYFPHFDLSHGSAQVKGHGKKVADALTNAV"
        "AHVDDMPNALSALSDLHAHKLRVDPVNFKLLSHCLLVTLAAHLPAEFTPAVHASLDKFLASVSTVLTSKYR",
    },
    "P01308": {
        "name": "Insulin precursor",
        "description": "Human preproinsulin, 110 residues.",
        "organism": "Homo sapiens",
        "seq": "MALWMRLLPLLALLALWGPDPAAAFVNQHLCGSHLVEALYLVCGERGFFYTPKTRREAEDLQVGQVELGGG"
        "PGAGSLQPLALEGSLQKRGIVEQCCTSICSLYQLENYCN",
    },
    "P61626": {
        "name": "Lysozyme C",
        "description": "Human lysozyme, 148 residues.",
        "organism": "Homo sapiens",
        "seq": "MKALIVLGLVLLSVTVQGKVFERCELARTLKRLGMDGYRGISLANWMCLAKWESGYNTRATNYNAGDRST"
        "DYGIFQINSRYWCNDGKTPGAVNACHLSCSALLQDNIADAVACAKRVVRDPQGIRAWVAWRNRCQNRDVRQYVQGCGV",
    },
}

SAMPLE_HEMOGLOBIN: str = EXAMPLES["P69905"]["seq"]


# ------------------------------------------------------------------- parsing
def parse_multi_fasta(raw: str) -> list[FastaRecord]:
    """Parse one or more FASTA records. Text without a header is one record."""
    if not raw or not raw.strip():
        return []
    text = raw.replace("\r\n", "\n").replace("\r", "\n")
    records: list[FastaRecord] = []
    header: str | None = None
    chunks: list[str] = []
    for line in text.split("\n"):
        s = line.strip()
        if not s or s.startswith(";"):
            continue
        if s.startswith(">"):
            if header is not None or chunks:
                records.append(FastaRecord(header or "Untitled sequence", clean_sequence("".join(chunks))))
            header = s[1:].strip() or "Untitled sequence"
            chunks = []
        else:
            chunks.append(s)
    if header is not None or chunks:
        records.append(FastaRecord(header or "Untitled sequence", clean_sequence("".join(chunks))))
    return [r for r in records if r.seq]


def parse_fasta(raw: str) -> tuple[str, str]:
    """Parse the first FASTA record. Returns (header, sequence)."""
    recs = parse_multi_fasta(raw)
    if not recs:
        return "", ""
    return recs[0].header, recs[0].seq


def clean_sequence(seq: str) -> str:
    """Upper-case and strip whitespace, digits and terminal stop symbols."""
    s = re.sub(r"[\s\d]", "", seq or "").upper()
    return s.rstrip("*")


def describe_header(header: str) -> dict[str, str]:
    """Extract name, accession and organism from a UniProt-style header."""
    info = {"name": header.strip() or "Untitled sequence", "accession": "", "organism": ""}
    m = re.match(r"^(?:sp|tr)\|([A-Z0-9]+)\|\S+\s+(.*)$", header)
    if m:
        info["accession"] = m.group(1)
        rest = m.group(2)
        name = re.split(r"\s+OS=", rest)[0].strip()
        info["name"] = name or info["name"]
        os_m = re.search(r"OS=(.*?)(?:\s+OX=|\s+GN=|\s+PE=|\s+SV=|$)", rest)
        if os_m:
            info["organism"] = os_m.group(1).strip()
    return info


def is_nucleotide(seq: str) -> bool:
    """True when the sequence consists only of A, C, G, T/U (and N)."""
    s = clean_sequence(seq)
    if len(s) < 6:
        return False
    return bool(re.fullmatch(r"[ACGTUN]+", s)) and len(set(s) - {"N"}) >= 2


def translate(seq: str, frame: int = 0, to_stop: bool = False) -> str:
    """Translate DNA or RNA in the given forward frame (0, 1 or 2).

    Codons containing ambiguous bases translate to X. Internal stops are
    kept as '*' unless ``to_stop`` is set, in which case translation ends.
    """
    s = clean_sequence(seq).replace("U", "T")[frame:]
    out: list[str] = []
    for i in range(0, len(s) - 2, 3):
        aa = CODON_TABLE.get(s[i : i + 3], "X")
        if aa == "*" and to_stop:
            break
        out.append(aa)
    return "".join(out)


def validate_sequence(seq: str) -> tuple[bool, str]:
    """Check that a protein sequence uses only the 20 standard residues."""
    s = clean_sequence(seq)
    if not s:
        return False, "The sequence is empty."
    if len(s) < MIN_LENGTH:
        return False, f"Sequences shorter than {MIN_LENGTH} residues cannot be analysed."
    if len(s) > MAX_LENGTH:
        return False, f"The sequence exceeds the {MAX_LENGTH:,}-residue limit."
    bad: dict[str, list[int]] = {}
    for i, ch in enumerate(s, start=1):
        if ch not in STANDARD_AA:
            bad.setdefault(ch, []).append(i)
    if bad:
        parts = []
        for ch, pos in sorted(bad.items()):
            shown = ", ".join(str(p) for p in pos[:5]) + (" and others" if len(pos) > 5 else "")
            parts.append(f"'{ch}' at position {shown}")
        return False, "Non-standard characters found: " + "; ".join(parts) + "."
    return True, f"Valid protein sequence of {len(s)} residues."


# ------------------------------------------------------------- properties
def molecular_weight(seq: str) -> float:
    """Average molecular weight in Da (gasteiger2005)."""
    if not seq:
        return 0.0
    return sum(RESIDUE_MASS[a] for a in seq) + WATER_MASS


def net_charge(seq: str, ph: float) -> float:
    """Net charge at a given pH using Bjellqvist pK values (bjellqvist1993)."""
    if not seq:
        return 0.0
    counts = {a: seq.count(a) for a in "KRHDECY"}
    pk_n = PK_NTERM.get(seq[0], PK_POS["Nterm"])
    pk_c = PK_CTERM.get(seq[-1], PK_NEG["Cterm"])
    pos = 1.0 / (1.0 + 10 ** (ph - pk_n))
    for a in "KRH":
        pos += counts[a] / (1.0 + 10 ** (ph - PK_POS[a]))
    neg = 1.0 / (1.0 + 10 ** (pk_c - ph))
    for a in "DECY":
        neg += counts[a] / (1.0 + 10 ** (PK_NEG[a] - ph))
    return pos - neg


def isoelectric_point(seq: str) -> float:
    """Theoretical pI by bisection on net charge (bjellqvist1993, gasteiger2005)."""
    if not seq:
        return 0.0
    lo, hi = 0.0, 14.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if net_charge(seq, mid) > 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def gravy(seq: str) -> float:
    """Grand average of hydropathy (kyte_doolittle1982)."""
    return sum(KYTE_DOOLITTLE[a] for a in seq) / len(seq) if seq else 0.0


def aromaticity(seq: str) -> float:
    """Relative frequency of F, W and Y (lobry1994)."""
    return sum(seq.count(a) for a in "FWY") / len(seq) if seq else 0.0


def instability_index(seq: str) -> float:
    """Instability index from dipeptide weights (guruprasad1990)."""
    if len(seq) < 2:
        return 0.0
    total = sum(DIWV[seq[i]][seq[i + 1]] for i in range(len(seq) - 1))
    return (10.0 / len(seq)) * total


def aliphatic_index(seq: str) -> float:
    """Aliphatic index from mole percents of A, V, I and L (ikai1980)."""
    if not seq:
        return 0.0
    n = len(seq)
    a, v = 100 * seq.count("A") / n, 100 * seq.count("V") / n
    il = 100 * (seq.count("I") + seq.count("L")) / n
    return a + 2.9 * v + 3.9 * il


def extinction_coefficients(seq: str) -> dict[str, int]:
    """Molar extinction coefficients at 280 nm in water (pace1995).

    Returns ``reduced`` (all Cys reduced) and ``cystines`` (all Cys pairs
    form cystines).
    """
    w, y, c = seq.count("W"), seq.count("Y"), seq.count("C")
    reduced = 5500 * w + 1490 * y
    return {"reduced": reduced, "cystines": reduced + 125 * (c // 2)}


def composition_by_class(seq: str) -> dict[str, int]:
    """Residue counts grouped into hydrophobic, polar and charged classes."""
    out = {"Hydrophobic": 0, "Polar": 0, "Charged": 0}
    for a in seq:
        out[RESIDUE_CLASS[a]] += 1
    return out


def calculate_sequence_properties(seq: str, ph: float = 7.0) -> dict:
    """All ProtParam-style properties of a protein sequence (gasteiger2005).

    Keeps the original keys ``molecular_weight``, ``isoelectric_point`` and
    ``amino_acid_counts`` and adds the extended set.
    """
    seq = clean_sequence(seq)
    ext = extinction_coefficients(seq)
    mw = molecular_weight(seq)
    counts = {a: seq.count(a) for a in STANDARD_AA}
    n = len(seq)
    return {
        "length": n,
        "molecular_weight": mw,
        "isoelectric_point": isoelectric_point(seq),
        "amino_acid_counts": counts,
        "amino_acid_percent": {a: (100 * c / n if n else 0.0) for a, c in counts.items()},
        "gravy": gravy(seq),
        "aromaticity": aromaticity(seq),
        "instability_index": instability_index(seq),
        "aliphatic_index": aliphatic_index(seq),
        "extinction_reduced": ext["reduced"],
        "extinction_cystines": ext["cystines"],
        "abs01_reduced": ext["reduced"] / mw if mw else 0.0,
        "abs01_cystines": ext["cystines"] / mw if mw else 0.0,
        "net_charge": net_charge(seq, ph),
        "ph": ph,
        "class_counts": composition_by_class(seq),
        "negative_residues": seq.count("D") + seq.count("E"),
        "positive_residues": seq.count("K") + seq.count("R"),
    }


def titration_curve(seq: str, step: float = 0.1) -> tuple[list[float], list[float]]:
    """Net charge from pH 0 to 14 (bjellqvist1993)."""
    phs = [round(i * step, 4) for i in range(int(14 / step) + 1)]
    return phs, [net_charge(seq, p) for p in phs]


def sliding_window(seq: str, scale: dict[str, float], window: int) -> tuple[list[int], list[float]]:
    """Window-averaged scale values centred on the middle residue (kyte_doolittle1982).

    Returns 1-based centre positions and averages. If the sequence is shorter
    than the window, the window shrinks to the largest odd size that fits.
    """
    n = len(seq)
    if n == 0:
        return [], []
    w = max(1, min(window, n))
    if w % 2 == 0:
        w -= 1
    vals = [scale[a] for a in seq]
    half = w // 2
    s = sum(vals[:w])
    pos, avg = [half + 1], [s / w]
    for i in range(w, n):
        s += vals[i] - vals[i - w]
        pos.append(i - half + 1)
        avg.append(s / w)
    return pos, avg


def transmembrane_segments(seq: str, window: int = 19, threshold: float = 1.6) -> list[dict]:
    """Estimate hydrophobic segments where the Kyte-Doolittle window average
    meets the threshold (kyte_doolittle1982 suggest 1.6 with a window of 19).

    This is a heuristic estimate, not a topology prediction.
    """
    pos, avg = sliding_window(seq, KYTE_DOOLITTLE, window)
    w = min(window, len(seq))
    if w % 2 == 0:
        w -= 1
    half = w // 2
    segs: list[dict] = []
    start = None
    peak = -99.0
    for p, v in zip(pos + [None], avg + [None]):  # type: ignore[operator]
        if v is not None and v >= threshold:
            if start is None:
                start, peak = p, v
            peak = max(peak, v)
            last = p
        elif start is not None:
            s, e = max(1, start - half), min(len(seq), last + half)
            segs.append({"start": s, "end": e, "length": e - s + 1, "peak": peak, "segment": seq[s - 1 : e]})
            start = None
    return segs


def hydrophobic_moment(segment: str, angle_deg: float = 100.0) -> tuple[float, float]:
    """Mean hydrophobic moment and its direction (eisenberg1982), Kyte-Doolittle scale."""
    import math

    if not segment:
        return 0.0, 0.0
    sx = sy = 0.0
    for i, a in enumerate(segment):
        t = math.radians(i * angle_deg)
        h = KYTE_DOOLITTLE[a]
        sx += h * math.cos(t)
        sy += h * math.sin(t)
    mu = math.hypot(sx, sy) / len(segment)
    ang = math.degrees(math.atan2(sy, sx)) % 360
    return mu, ang
