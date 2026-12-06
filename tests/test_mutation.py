"""Mutation parsing and effect estimation."""

import pytest

from src.mutation import Mutation, analyse_mutations, apply_mutations, mutation_flags, parse_mutations
from src.sequence import SAMPLE_HEMOGLOBIN, molecular_weight

S = SAMPLE_HEMOGLOBIN  # V1 L2 S3 P4 A5 D6 K7 ...


def test_parse_valid():
    r = parse_mutations("A5V, K7E\nH20P", S)
    assert [m.code for m in r.mutations] == ["A5V", "K7E", "H20P"] and not r.errors


@pytest.mark.parametrize(
    "text, fragment",
    [("Q5V", "residue 5 is A"), ("A500V", "outside"), ("A5A", "identical"), ("A5X", "standard"), ("5V", "one-letter"), ("A5V,A5L", "more than once")],
)
def test_parse_errors(text, fragment):
    r = parse_mutations(text, S)
    assert any(fragment in e for e in r.errors)


def test_apply_and_mass_change():
    muts = [Mutation("A", 5, "V")]
    mut = apply_mutations(S, muts)
    assert mut[4] == "V" and len(mut) == len(S)
    res = analyse_mutations(S, muts)
    assert res["rows"][0]["Delta MW (Da)"] == pytest.approx(molecular_weight(mut) - molecular_weight(S))
    assert res["rows"][0]["Delta MW (Da)"] == pytest.approx(99.1326 - 71.0788, abs=1e-6)


def test_charge_change_lowers_pi():
    res = analyse_mutations(S, [Mutation("K", 7, "E")])
    assert res["rows"][0]["Delta pI"] < 0
    assert res["rows"][0]["BLOSUM62"] == 1


def test_flags():
    flags = " ".join(mutation_flags(Mutation("H", 20, "P")))
    assert "proline" in flags
    assert "Charge change" in " ".join(mutation_flags(Mutation("K", 7, "E")))
    assert "Hydrophobicity" in " ".join(mutation_flags(Mutation("D", 6, "L")))
    assert "cysteine" in " ".join(mutation_flags(Mutation("A", 5, "C")))
