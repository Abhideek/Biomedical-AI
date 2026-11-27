"""
tests/test_evaluate.py
======================
Unit tests for the TemporalEvaluator and metrics calculation.
"""

import pytest
from src.evaluate import TemporalEvaluator


def test_temporal_evaluator_metrics(tmp_path):
    reports_dir = tmp_path / "reports"
    evaluator = TemporalEvaluator(cutoff_year=2020, reports_dir=reports_dir)

    metrics = evaluator.run_temporal_validation()

    assert 0.0 <= metrics.mrr <= 1.0
    assert 0.0 <= metrics.hits_at_1 <= 1.0
    assert 0.0 <= metrics.hits_at_10 <= 1.0
    assert metrics.cutoff_year == 2020
    assert len(metrics.verified_candidates) > 0

    # Ensure reports were generated
    assert (reports_dir / "temporal_evaluation_metrics.json").exists()
    assert (reports_dir / "temporal_evaluation_report.md").exists()
