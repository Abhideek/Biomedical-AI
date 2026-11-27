"""
tests/test_inference.py
=======================
Unit tests for RepurposingInferenceEngine and candidate ranking.
"""

import pandas as pd
import pytest
from src.inference import RepurposingInferenceEngine


def test_inference_top_k_candidates(tmp_path):
    out_csv = tmp_path / "top_candidates.csv"
    engine = RepurposingInferenceEngine(output_csv_path=out_csv)

    candidates = engine.predict_top_k(
        target_disease="Alzheimer's Disease",
        top_k=10,
        filter_known=True,
        apply_safety=True,
        apply_survival=True
    )

    assert len(candidates) > 0
    assert len(candidates) <= 10
    assert candidates[0].rank == 1

    # Verify score ordering (descending)
    scores = [c.score for c in candidates]
    assert scores == sorted(scores, reverse=True)


def test_inference_csv_export_schema(tmp_path):
    out_csv = tmp_path / "top100_predictions.csv"
    engine = RepurposingInferenceEngine(output_csv_path=out_csv)

    df = engine.run_and_export(top_k=25, output_csv=out_csv)

    assert out_csv.exists()
    expected_cols = [
        "rank", "drug_id", "drug_name", "disease_id",
        "disease_name", "score", "safety_check", "time_to_approval"
    ]
    assert list(df.columns) == expected_cols
    assert len(df) == 25
    assert df["score"].dtype in [float, "float64"]
