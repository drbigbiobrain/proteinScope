"""Needleman-Wunsch and Smith-Waterman with BLOSUM62 and affine gaps.

Expected scores were cross-checked with an independent affine-gap
implementation (Biopython PairwiseAligner, BLOSUM62, open -10, extend -0.5).
"""

import pytest

from src.alignment import align, alignment_report, format_alignment
from src.sequence import EXAMPLES
from src.tables import BLOSUM62

HBA = EXAMPLES["P69905"]["seq"]
LYZ = EXAMPLES["P61626"]["seq"]
HBB = (
    "MVHLTPEEKSAVTALWGKVNVDEVGGEALGRLLVVYPWTQRFFESFGDLSTPDAVMGNPKVKAHGKKVLGAFSDG"
    "LAHLDNLKGTFATLSELHCDKLHVDPENFRLLGNVLVCVLAHHFGKEFTPPVQAAYQKVVAGVANALAHKYH"
)


def test_blosum62_symmetric():
    for a in BLOSUM62:
        for b in BLOSUM62:
            assert BLOSUM62[a][b] == BLOSUM62[b][a]
    assert BLOSUM62["W"]["W"] == 11 and BLOSUM62["A"]["A"] == 4


def test_self_alignment():
    r = align(HBA, HBA, "global")
    assert r.identity_pct == 100 and r.gaps == 0
    assert r.score == sum(BLOSUM62[a][a] for a in HBA)


@pytest.mark.parametrize("mode, expected", [("global", -51.5), ("local", 23.0)])
def test_reference_scores(mode, expected):
    assert align(HBA, LYZ, mode, 10, 0.5).score == pytest.approx(expected)


def test_hba_hbb_global():
    r = align(HBA, HBB, "global", 10, 0.5)
    assert r.score == pytest.approx(284.0)
    assert 40 < r.identity_pct < 45


def test_aligned_strings_reproduce_inputs():
    r = align(HBA, HBB, "global")
    assert r.aligned_a.replace("-", "") == HBA
    assert r.aligned_b.replace("-", "") == HBB
    assert len(r.aligned_a) == len(r.aligned_b) == len(r.markers) == r.length


def test_local_subsequence():
    r = align("WWWWHEAGAWGHEEWWWW", "PAWHEAE", "local")
    assert r.score > 0
    assert r.aligned_a.replace("-", "") in "WWWWHEAGAWGHEEWWWW"


def test_affine_gap_cost():
    # One gap of length 2 costs open + extend.
    r = align("AAAWWAAA", "AAAAAA", "global", 10, 1)
    assert r.gaps == 2
    assert r.score == pytest.approx(6 * 4 - 11)


def test_invalid_inputs():
    with pytest.raises(ValueError):
        align("", "A")
    with pytest.raises(ValueError):
        align("A", "A", "semi")
    with pytest.raises(ValueError):
        align("A" * 5000, "A" * 5000)


def test_report_contains_statistics():
    r = align(HBA, HBB)
    rep = alignment_report(r, "HBA", "HBB", 10, 0.5)
    assert "Identity" in rep and "BLOSUM62" in rep
    assert "|" in format_alignment(r)
