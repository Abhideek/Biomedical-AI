"""
tests/test_safety_filter.py
===========================
Unit tests for the SafetyFilter and contraindication penalty engine.
"""

import pytest
from src.safety_filter import SafetyFilter


def test_safety_filter_normal_drug():
    safety = SafetyFilter()
    # Aspirin in Alzheimer's (not strictly contraindicated)
    result = safety.evaluate_candidate(
        drug_id="Compound::DRUGBANK::DB00945",
        disease_id="Disease::MESH::D000544",
        raw_score=0.85,
        drug_name="Aspirin",
        disease_name="Alzheimer's Disease",
    )
    assert result.original_score == 0.85
    assert result.penalized_score <= result.original_score
    assert result.risk_level in ["LOW", "MODERATE", "HIGH"]
    assert "RESEARCH USE ONLY" in result.disclaimer


def test_safety_filter_severe_contraindication_penalty():
    safety = SafetyFilter()
    # Haloperidol in Alzheimer's / Dementia has severe contraindication (mortality risk / cognitive decline)
    result = safety.evaluate_candidate(
        drug_id="Compound::DRUGBANK::DB00502",
        disease_id="Disease::MESH::D000544",
        raw_score=0.90,
        drug_name="Haloperidol",
        disease_name="Alzheimer's Disease",
    )
    # Severe contraindication penalty: score * 0.3
    expected_penalized = pytest.approx(0.90 * 0.3, rel=1e-3)
    assert result.penalized_score == expected_penalized
    assert result.risk_level == "CONTRAINDICATED"
    assert result.safety_passed is False
    assert len(result.contraindications_found) > 0


def test_safety_filter_dexamethasone_diabetes_contraindication():
    safety = SafetyFilter()
    # Dexamethasone (corticosteroid) in Type 2 Diabetes
    result = safety.evaluate_candidate(
        drug_id="Compound::DRUGBANK::DB01234",
        disease_id="Disease::MESH::D003920",
        raw_score=0.80,
        drug_name="Dexamethasone",
        disease_name="Type 2 Diabetes",
    )
    assert result.penalized_score == pytest.approx(0.80 * 0.3, rel=1e-3)
    assert result.risk_level == "CONTRAINDICATED"
    assert "corticosteroid" in result.explanation.lower() or "hyperglycemia" in result.explanation.lower()
