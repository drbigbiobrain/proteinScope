"""Core physicochemical calculations.

Reference values are for the mature human haemoglobin alpha chain
(UniProt P69905 without the initiator methionine, 141 residues), the
sample sequence bundled with the app. They follow the ExPASy ProtParam
definitions (gasteiger2005). Tolerances: molecular weight +/- 0.5 Da,
pI +/- 0.05, GRAVY +/- 0.002, instability and aliphatic index +/- 0.05,
extinction coefficients exact.
"""

import pytest

from src.sequence import (
    SAMPLE_HEMOGLOBIN,
    calculate_sequence_properties,
    clean_sequence,
    describe_header,
    is_nucleotide,
    net_charge,
    parse_fasta,
    parse_multi_fasta,
    sliding_window,
    translate,
    transmembrane_segments,
    validate_sequence,
)

# ExPASy ProtParam values for the 141-residue chain.
PROTPARAM_HBA = {
    "molecular_weight": (15126.36, 0.5),
    "isoelectric_point": (8.73, 0.05),
    "gravy": (0.035, 0.002),
    "instability_index": (6.95, 0.05),
    "aliphatic_index": (91.42, 0.05),
}


@pytest.fixture(scope="module")
def props():
    return calculate_sequence_properties(SAMPLE_HEMOGLOBIN)


def test_length(props):
    assert props["length"] == 141


@pytest.mark.parametrize("key", list(PROTPARAM_HBA))
def test_protparam_values(props, key):
    expected, tol = PROTPARAM_HBA[key]
    assert props[key] == pytest.approx(expected, abs=tol)


def test_extinction_coefficients(props):
    # 1 Trp, 3 Tyr, 1 Cys (no cystine possible): 5500 + 3 * 1490
    assert props["extinction_reduced"] == 9970
    assert props["extinction_cystines"] == 9970


def test_extinction_with_cystines():
    from src.sequence import extinction_coefficients

    assert extinction_coefficients("WYCC") == {"reduced": 6990, "cystines": 7115}


def test_aromaticity(props):
    seq = SAMPLE_HEMOGLOBIN
    expected = sum(seq.count(a) for a in "FWY") / len(seq)
    assert props["aromaticity"] == pytest.approx(expected)


def test_charge_sign_around_pi(props):
    pi = props["isoelectric_point"]
    assert net_charge(SAMPLE_HEMOGLOBIN, pi - 1) > 0 > net_charge(SAMPLE_HEMOGLOBIN, pi + 1)
    assert abs(net_charge(SAMPLE_HEMOGLOBIN, pi)) < 1e-3


def test_counts_sum(props):
    assert sum(props["amino_acid_counts"].values()) == 141
    assert sum(props["class_counts"].values()) == 141


def test_parse_fasta_single():
    header, seq = parse_fasta(">sp|P69905|HBA_HUMAN Hemoglobin subunit alpha OS=Homo sapiens OX=9606\nVLSP ADKT\n12NV*\n")
    assert header.startswith("sp|P69905")
    assert seq == "VLSPADKTNV"


def test_parse_multi_fasta():
    recs = parse_multi_fasta(">a\nACDE\n>b\nFGHI\nKL\n")
    assert [(r.header, r.seq) for r in recs] == [("a", "ACDE"), ("b", "FGHIKL")]


def test_parse_plain_text():
    assert parse_fasta("acde fghi")[1] == "ACDEFGHI"


def test_describe_header():
    info = describe_header("sp|P00750|TPA_HUMAN Tissue-type plasminogen activator OS=Homo sapiens OX=9606 GN=PLAT PE=1 SV=1")
    assert info == {"name": "Tissue-type plasminogen activator", "accession": "P00750", "organism": "Homo sapiens"}


@pytest.mark.parametrize(
    "seq, ok",
    [("", False), ("A", False), ("AC", True), ("ACDXZ", False), ("ACDEFGHIKLMNPQRSTVWY", True), ("A" * 40000, False)],
)
def test_validate(seq, ok):
    assert validate_sequence(seq)[0] is ok


def test_validate_reports_positions():
    ok, msg = validate_sequence("ACBDJ")
    assert not ok and "'B' at position 3" in msg and "'J' at position 5" in msg


def test_nucleotide_detection_and_translation():
    dna = "ATGGCCATTGTAATGGGCCGCTGAAAGGGTGCCCGATAG"
    assert is_nucleotide(dna)
    assert not is_nucleotide("MKTAYIAKQR")
    assert translate(dna, 0, to_stop=True) == "MAIVMGR"
    assert translate(dna.replace("T", "U"), 0) == "MAIVMGR*KGAR*"


def test_clean_sequence():
    assert clean_sequence(" ac de\r\n12* ") == "ACDE"


def test_sliding_window_centre():
    pos, vals = sliding_window("AAAAA", {"A": 1.0}, 3)
    assert pos == [2, 3, 4] and vals == [1.0, 1.0, 1.0]


def test_sliding_window_short_sequence():
    pos, _ = sliding_window("ACD", {"A": 1, "C": 1, "D": 1}, 9)
    assert pos == [2]


def test_transmembrane_detection():
    soluble = "DEKRDEKRDEKRDEKRDEKRDEKRDEKR"
    tm = "DEKR" * 5 + "LLLLIIIIVVVVLLLLIIIVAL" + "DEKR" * 5
    assert transmembrane_segments(soluble, 19) == []
    segs = transmembrane_segments(tm, 19)
    assert len(segs) == 1 and segs[0]["start"] <= 21 and segs[0]["end"] >= 40
