"""Point mutation parsing and biophysical effect estimation.

Property changes use the ProtParam definitions (REFERENCES keys
"gasteiger2005", "bjellqvist1993", "kyte_doolittle1982"); substitution scores
use BLOSUM62 (key "blosum62").
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from src.sequence import (
    KYTE_DOOLITTLE,
    RESIDUE_CLASS,
    STANDARD_AA,
    gravy,
    isoelectric_point,
    molecular_weight,
    net_charge,
)
from src.tables import BLOSUM62

MUT_RE = re.compile(r"^([A-Z])(\d{1,6})([A-Z])$")
CHARGE: dict[str, int] = {"D": -1, "E": -1, "K": 1, "R": 1}
SPECIAL: dict[str, str] = {
    "P": "proline (backbone rigidity, helix breaker)",
    "G": "glycine (backbone flexibility)",
    "C": "cysteine (possible disulfide bond)",
}
HYDROPATHY_FLAG = 3.0


@dataclass
class Mutation:
    """A single substitution, 1-based position."""

    wt: str
    pos: int
    mut: str

    @property
    def code(self) -> str:
        """Standard notation such as A23V."""
        return f"{self.wt}{self.pos}{self.mut}"


@dataclass
class ParseResult:
    """Parsed mutations and any validation errors."""

    mutations: list[Mutation] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


def parse_mutations(text: str, seq: str) -> ParseResult:
    """Parse comma, space or newline separated substitutions and validate
    them against the loaded sequence."""
    out = ParseResult()
    tokens = [t.strip().upper() for t in re.split(r"[,\s;]+", text or "") if t.strip()]
    seen: set[int] = set()
    for tok in tokens:
        m = MUT_RE.match(tok)
        if not m:
            out.errors.append(f"{tok}: use the one-letter code, position and replacement, for example A23V.")
            continue
        wt, pos, mut = m.group(1), int(m.group(2)), m.group(3)
        if wt not in STANDARD_AA or mut not in STANDARD_AA:
            out.errors.append(f"{tok}: only the 20 standard amino acids are accepted.")
            continue
        if pos < 1 or pos > len(seq):
            out.errors.append(f"{tok}: position {pos} is outside the sequence (1-{len(seq)}).")
            continue
        if seq[pos - 1] != wt:
            out.errors.append(f"{tok}: residue {pos} is {seq[pos - 1]}, not {wt}.")
            continue
        if wt == mut:
            out.errors.append(f"{tok}: the replacement is identical to the wild type.")
            continue
        if pos in seen:
            out.errors.append(f"{tok}: position {pos} is listed more than once.")
            continue
        seen.add(pos)
        out.mutations.append(Mutation(wt, pos, mut))
    return out


def apply_mutations(seq: str, muts: list[Mutation]) -> str:
    """Return the mutant sequence."""
    s = list(seq)
    for m in muts:
        s[m.pos - 1] = m.mut
    return "".join(s)


def mutation_flags(m: Mutation) -> list[str]:
    """Biophysical flags for one substitution."""
    flags: list[str] = []
    dh = KYTE_DOOLITTLE[m.mut] - KYTE_DOOLITTLE[m.wt]
    if abs(dh) >= HYDROPATHY_FLAG:
        flags.append(f"Hydrophobicity {'increase' if dh > 0 else 'decrease'} ({dh:+.1f} Kyte-Doolittle)")
    if RESIDUE_CLASS[m.wt] != RESIDUE_CLASS[m.mut]:
        flags.append(f"Class change: {RESIDUE_CLASS[m.wt].lower()} to {RESIDUE_CLASS[m.mut].lower()}")
    dc = CHARGE.get(m.mut, 0) - CHARGE.get(m.wt, 0)
    if dc:
        flags.append(f"Charge change ({dc:+d})")
    for aa in {m.wt, m.mut}:
        if aa in SPECIAL:
            role = "lost" if aa == m.wt else "introduced"
            flags.append(f"Special residue {role}: {SPECIAL[aa]}")
    if BLOSUM62[m.wt][m.mut] < 0:
        flags.append("Unfavourable substitution (negative BLOSUM62)")
    return flags


def analyse_mutations(seq: str, muts: list[Mutation]) -> dict:
    """Per-mutation and combined effects on MW, pI, GRAVY and charge."""
    wt_mw, wt_pi, wt_gr = molecular_weight(seq), isoelectric_point(seq), gravy(seq)
    rows = []
    for m in muts:
        s = apply_mutations(seq, [m])
        rows.append(
            {
                "Mutation": m.code,
                "Position": m.pos,
                "Wild type": m.wt,
                "Mutant": m.mut,
                "Delta MW (Da)": molecular_weight(s) - wt_mw,
                "Delta pI": isoelectric_point(s) - wt_pi,
                "Delta GRAVY": gravy(s) - wt_gr,
                "BLOSUM62": BLOSUM62[m.wt][m.mut],
                "Delta hydropathy": KYTE_DOOLITTLE[m.mut] - KYTE_DOOLITTLE[m.wt],
                "Flags": "; ".join(mutation_flags(m)) or "None",
            }
        )
    mut_seq = apply_mutations(seq, muts)
    comparison = [
        {"Property": "Molecular weight (Da)", "Wild type": wt_mw, "Mutant": molecular_weight(mut_seq)},
        {"Property": "Theoretical pI", "Wild type": wt_pi, "Mutant": isoelectric_point(mut_seq)},
        {"Property": "GRAVY", "Wild type": wt_gr, "Mutant": gravy(mut_seq)},
        {"Property": "Net charge at pH 7.0", "Wild type": net_charge(seq, 7.0), "Mutant": net_charge(mut_seq, 7.0)},
    ]
    for c in comparison:
        c["Change"] = c["Mutant"] - c["Wild type"]
    return {"rows": rows, "comparison": comparison, "mutant_seq": mut_seq}
