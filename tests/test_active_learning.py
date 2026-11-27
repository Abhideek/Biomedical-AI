"""
tests/test_active_learning.py
=============================
Unit tests for the ActiveLearningEngine.
"""

import pytest
from src.active_learning import ActiveLearningEngine


def test_active_learning_storage_and_query(tmp_path):
    db_file = tmp_path / "test_feedback.db"
    engine = ActiveLearningEngine(db_path=db_file)

    # 1. Store feedback
    fb_id = engine.store_feedback(
        drug_id="Compound::DRUGBANK::DB00331",
        drug_name="Metformin",
        disease_id="Disease::MESH::D000544",
        disease_name="Alzheimer's Disease",
        prediction_score=0.88,
        feedback="Plausible",
        comments="Strong neuroprotective rationale.",
        researcher_id="dr_smith"
    )
    assert fb_id == 1

    # 2. Retrieve feedback
    records = engine.get_feedback(limit=10)
    assert len(records) == 1
    assert records[0].drug_name == "Metformin"
    assert records[0].feedback == "Plausible"
    assert records[0].researcher_id == "dr_smith"

    # 3. Invalid feedback should raise ValueError
    with pytest.raises(ValueError):
        engine.store_feedback(
            drug_id="DB1", drug_name="Drug1", disease_id="DIS1", disease_name="Dis1",
            prediction_score=0.5, feedback="Maybe"
        )


def test_uncertainty_sampling(tmp_path):
    db_file = tmp_path / "test_feedback.db"
    engine = ActiveLearningEngine(db_path=db_file)

    candidates = [
        {"drug_name": "A", "score": 0.95},
        {"drug_name": "B", "score": 0.52},  # most uncertain (closest to 0.5)
        {"drug_name": "C", "score": 0.48},  # second most uncertain
        {"drug_name": "D", "score": 0.10},
    ]

    uncertain = engine.get_uncertain_samples(candidates, top_k=2)
    assert len(uncertain) == 2
    names = [c["drug_name"] for c in uncertain]
    assert names == ["B", "C"] or names == ["C", "B"]


def test_feedback_statistics_and_retrain(tmp_path):
    db_file = tmp_path / "test_feedback.db"
    engine = ActiveLearningEngine(db_path=db_file)

    engine.store_feedback("DB1", "Drug1", "DIS1", "Dis1", 0.9, "Plausible")
    engine.store_feedback("DB2", "Drug2", "DIS1", "Dis1", 0.3, "Impossible")
    engine.store_feedback("DB3", "Drug3", "DIS2", "Dis2", 0.5, "Not Sure")

    stats = engine.calculate_feedback_statistics()
    assert stats["total_feedback"] == 3
    assert stats["plausible_count"] == 1
    assert stats["impossible_count"] == 1
    assert stats["not_sure_count"] == 1
    assert stats["unique_drugs_evaluated"] == 3

    # Retrain trigger
    retrain_res = engine.trigger_retraining(3)
    assert retrain_res["status"] == "COMPLETED"
    assert retrain_res["samples_used"] == 3
