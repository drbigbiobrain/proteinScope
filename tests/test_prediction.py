"""Chou-Fasman estimation (chou_fasman1978)."""

from src.prediction import chou_fasman, predict_secondary_structure, propensities
from src.sequence import SAMPLE_HEMOGLOBIN


def test_percentages_sum_to_100():
    r = predict_secondary_structure(SAMPLE_HEMOGLOBIN)
    assert abs(r["helix_pct"] + r["sheet_pct"] + r["coil_pct"] - 100) < 1e-9
    assert len(r["predicted_sequence"]) == len(SAMPLE_HEMOGLOBIN)
    assert set(r["predicted_sequence"]) <= {"H", "E", "C"}


def test_helix_former_sequence_is_helical():
    r = predict_secondary_structure("AEELLKKAEELLKKAEELLKK")
    assert r["helix_pct"] > 80


def test_sheet_former_sequence_is_strand():
    r = predict_secondary_structure("VIVTYVIVTYVIVTY")
    assert r["sheet_pct"] > 80


def test_breaker_sequence_is_coil():
    r = predict_secondary_structure("GPNGPDGSPNGPDGS")
    assert r["coil_pct"] == 100


def test_segments_cover_sequence():
    res = chou_fasman(SAMPLE_HEMOGLOBIN)
    assert sum(s["length"] for s in res["segments"]) == len(SAMPLE_HEMOGLOBIN)
    assert res["segments"][0]["start"] == 1 and res["segments"][-1]["end"] == len(SAMPLE_HEMOGLOBIN)


def test_propensity_normalisation():
    p = propensities("AEG")
    assert p["helix"] == [1.42, 1.51, 0.57]


def test_empty_sequence():
    assert predict_secondary_structure("")["predicted_sequence"] == ""
