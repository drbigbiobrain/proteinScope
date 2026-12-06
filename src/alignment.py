"""Pairwise alignment with affine gaps and BLOSUM62.

Global: Needleman-Wunsch (REFERENCES key "needleman_wunsch1970").
Local: Smith-Waterman (key "smith_waterman1981").
Affine gap recurrences follow Gotoh (key "gotoh1982"); scores use BLOSUM62
(key "blosum62"). A gap of length L costs open + (L - 1) * extend.
"""

from __future__ import annotations

from dataclasses import dataclass

from src.tables import BLOSUM62

NEG_INF = float("-inf")
MAX_CELLS = 6_000_000


@dataclass
class AlignmentResult:
    """Outcome of a pairwise alignment."""

    mode: str
    score: float
    aligned_a: str
    aligned_b: str
    markers: str
    start_a: int
    end_a: int
    start_b: int
    end_b: int
    length: int
    identities: int
    similarities: int
    gaps: int

    @property
    def identity_pct(self) -> float:
        """Identity as a percentage of alignment length."""
        return 100 * self.identities / self.length if self.length else 0.0

    @property
    def similarity_pct(self) -> float:
        """Similarity (positive BLOSUM62 scores) as a percentage of alignment length."""
        return 100 * self.similarities / self.length if self.length else 0.0

    @property
    def gap_pct(self) -> float:
        """Gaps as a percentage of alignment length."""
        return 100 * self.gaps / self.length if self.length else 0.0


def substitution_score(a: str, b: str) -> int:
    """BLOSUM62 score for a residue pair (blosum62)."""
    return BLOSUM62[a][b]


def align(a: str, b: str, mode: str = "global", gap_open: float = 10.0, gap_extend: float = 0.5) -> AlignmentResult:
    """Align two protein sequences.

    ``mode`` is "global" (needleman_wunsch1970) or "local"
    (smith_waterman1981); affine gaps as in gotoh1982, BLOSUM62 scoring.
    """
    if mode not in ("global", "local"):
        raise ValueError("mode must be 'global' or 'local'")
    if not a or not b:
        raise ValueError("Both sequences must be non-empty.")
    if gap_open < 0 or gap_extend < 0:
        raise ValueError("Gap penalties must be non-negative.")
    if len(a) * len(b) > MAX_CELLS:
        raise ValueError(
            f"The alignment matrix would have {len(a) * len(b):,} cells; the limit is {MAX_CELLS:,}."
        )
    local = mode == "local"
    n, m = len(a), len(b)
    go, ge = float(gap_open), float(gap_extend)

    # M: match/mismatch, X: gap in b (consume a), Y: gap in a (consume b)
    M = [[NEG_INF] * (m + 1) for _ in range(n + 1)]
    X = [[NEG_INF] * (m + 1) for _ in range(n + 1)]
    Y = [[NEG_INF] * (m + 1) for _ in range(n + 1)]
    # traceback: 0 = from M, 1 = from X, 2 = from Y, 3 = stop (local)
    TM = [bytearray(m + 1) for _ in range(n + 1)]
    TX = [bytearray(m + 1) for _ in range(n + 1)]
    TY = [bytearray(m + 1) for _ in range(n + 1)]

    M[0][0] = 0.0
    if not local:
        for i in range(1, n + 1):
            X[i][0] = -go - (i - 1) * ge
            TX[i][0] = 1 if i > 1 else 0
        for j in range(1, m + 1):
            Y[0][j] = -go - (j - 1) * ge
            TY[0][j] = 2 if j > 1 else 0

    best, bi, bj = 0.0, 0, 0
    rows = {k: BLOSUM62[k] for k in BLOSUM62}
    for i in range(1, n + 1):
        ai = rows[a[i - 1]]
        Mi, Mp = M[i], M[i - 1]
        Xi, Xp = X[i], X[i - 1]
        Yi, Yp = Y[i], Y[i - 1]
        TMi, TXi, TYi = TM[i], TX[i], TY[i]
        for j in range(1, m + 1):
            # M
            pm, px, py = Mp[j - 1], Xp[j - 1], Yp[j - 1]
            if pm >= px and pm >= py:
                v, t = pm, 0
            elif px >= py:
                v, t = px, 1
            else:
                v, t = py, 2
            if local and v < 0:
                v, t = 0.0, 3
            Mi[j] = v + ai[b[j - 1]]
            TMi[j] = t
            # X (gap in b, vertical move)
            o, e = Mp[j] - go, Xp[j] - ge
            yo = Yp[j] - go
            if o >= e and o >= yo:
                Xi[j], TXi[j] = o, 0
            elif e >= yo:
                Xi[j], TXi[j] = e, 1
            else:
                Xi[j], TXi[j] = yo, 2
            # Y (gap in a, horizontal move)
            o, e = Mi[j - 1] - go, Yi[j - 1] - ge
            xo = Xi[j - 1] - go
            if o >= e and o >= xo:
                Yi[j], TYi[j] = o, 0
            elif e >= xo:
                Yi[j], TYi[j] = e, 2
            else:
                Yi[j], TYi[j] = xo, 1
            if local and Mi[j] > best:
                best, bi, bj = Mi[j], i, j

    if local:
        i, j, state, score = bi, bj, 0, best
        if best <= 0:
            return AlignmentResult(mode, 0.0, "", "", "", 0, 0, 0, 0, 0, 0, 0, 0)
    else:
        i, j = n, m
        cands = [(M[n][m], 0), (X[n][m], 1), (Y[n][m], 2)]
        score, state = max(cands, key=lambda c: c[0])

    end_a, end_b = i, j
    ra: list[str] = []
    rb: list[str] = []
    while i > 0 or j > 0:
        if state == 0:
            if i == 0 or j == 0:
                break
            t = TM[i][j]
            ra.append(a[i - 1])
            rb.append(b[j - 1])
            i -= 1
            j -= 1
            if t == 3:
                break
            state = t
            if local and i == 0 and j == 0:
                break
        elif state == 1:
            t = TX[i][j]
            ra.append(a[i - 1])
            rb.append("-")
            i -= 1
            state = t
        else:
            t = TY[i][j]
            ra.append("-")
            rb.append(b[j - 1])
            j -= 1
            state = t
        if local and state == 0 and (i == 0 or j == 0):
            break
    aa, bb = "".join(reversed(ra)), "".join(reversed(rb))
    start_a, start_b = i + 1, j + 1
    markers, ident, sim, gaps = [], 0, 0, 0
    for x, y in zip(aa, bb):
        if x == "-" or y == "-":
            markers.append(" ")
            gaps += 1
        elif x == y:
            markers.append("|")
            ident += 1
            sim += 1
        elif BLOSUM62[x][y] > 0:
            markers.append(":")
            sim += 1
        elif BLOSUM62[x][y] == 0:
            markers.append(".")
        else:
            markers.append(" ")
    return AlignmentResult(
        mode=mode,
        score=float(score),
        aligned_a=aa,
        aligned_b=bb,
        markers="".join(markers),
        start_a=start_a,
        end_a=end_a,
        start_b=start_b,
        end_b=end_b,
        length=len(aa),
        identities=ident,
        similarities=sim,
        gaps=gaps,
    )


def format_alignment(res: AlignmentResult, name_a: str = "Query", name_b: str = "Subject", width: int = 60) -> str:
    """Render an alignment in blocks with position numbers and match markers."""
    la, lb = name_a[:14], name_b[:14]
    pad = max(len(la), len(lb), 5)
    out: list[str] = []
    ia, ib = res.start_a, res.start_b
    for k in range(0, res.length, width):
        sa, sb, sm = res.aligned_a[k : k + width], res.aligned_b[k : k + width], res.markers[k : k + width]
        na = len(sa) - sa.count("-")
        nb = len(sb) - sb.count("-")
        out.append(f"{la:<{pad}} {ia:>6} {sa} {ia + na - 1 if na else ia - 1}")
        out.append(f"{'':<{pad}} {'':>6} {sm}")
        out.append(f"{lb:<{pad}} {ib:>6} {sb} {ib + nb - 1 if nb else ib - 1}")
        out.append("")
        ia += na
        ib += nb
    return "\n".join(out)


def alignment_report(res: AlignmentResult, name_a: str, name_b: str, gap_open: float, gap_extend: float) -> str:
    """Plain-text summary plus formatted alignment."""
    algo = "Needleman-Wunsch (global)" if res.mode == "global" else "Smith-Waterman (local)"
    lines = [
        f"Algorithm: {algo}",
        "Matrix: BLOSUM62",
        f"Gap open: {gap_open}  Gap extend: {gap_extend}",
        f"Sequence A: {name_a}",
        f"Sequence B: {name_b}",
        f"Length: {res.length}",
        f"Identity: {res.identities}/{res.length} ({res.identity_pct:.1f}%)",
        f"Similarity: {res.similarities}/{res.length} ({res.similarity_pct:.1f}%)",
        f"Gaps: {res.gaps}/{res.length} ({res.gap_pct:.1f}%)",
        f"Score: {res.score:.1f}",
        "",
        format_alignment(res, name_a, name_b),
    ]
    return "\n".join(lines)
