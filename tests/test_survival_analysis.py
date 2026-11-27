"""
tests/test_survival_analysis.py
===============================
Unit tests for the SurvivalAnalysisEngine and Cox Proportional Hazards model.
"""

import pytest
from src.survival_analysis import SurvivalAnalysisEngine


def test_survival_analysis_synthetic_data(tmp_path):
    data_file = tmp_path / "survival_data.csv"
    engine = SurvivalAnalysisEngine(data_path=data_file)
    df = engine.load_data()
    assert len(df) >= 50
    assert "duration_months" in df.columns
    assert "event_observed" in df.columns


def test_survival_analysis_prediction(tmp_path):
    data_file = tmp_path / "survival_data.csv"
    engine = SurvivalAnalysisEngine(data_path=data_file)

    est = engine.predict_time_to_approval(
        drug_id="Compound::DRUGBANK::DB00331",
        disease_id="Disease::MESH::D000544",
        features={"phase": 3, "kg_score": 0.88, "safety_score": 0.90}
    )

    assert est.expected_months > 0
    assert est.expected_years == pytest.approx(est.expected_months / 12.0, rel=1e-3)
    assert 0.0 <= est.prob_approval_1yr <= 1.0
    assert 0.0 <= est.prob_approval_3yr <= 1.0
    assert 0.0 <= est.prob_approval_5yr <= 1.0
    assert est.confidence_interval[0] <= est.confidence_interval[1]
    assert len(est.summary_text) > 20
