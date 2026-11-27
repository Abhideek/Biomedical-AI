"""
tests/test_data_loader.py
=========================
Unit tests for data loaders and schema validation.
"""

import pytest
from src.data_loader import BiomedicalRelationship, DataLoader, ValidationReport


def test_biomedical_relationship_validation():
    # Valid relationship
    rel = BiomedicalRelationship(
        source_id="Compound::DRUGBANK::DB00945",
        source_type="Drug",
        relation="treats",
        target_id="Disease::MESH::D000544",
        target_type="Disease",
        score=0.95,
        publication_year=2020,
        source_db="DrugBank",
    )
    valid, reason = rel.is_valid()
    assert valid is True
    assert reason == "OK"

    # Self-loop should be rejected
    invalid_rel = BiomedicalRelationship(
        source_id="Compound::DRUGBANK::DB00945",
        source_type="Drug",
        relation="treats",
        target_id="Compound::DRUGBANK::DB00945",
        target_type="Drug",
        score=0.9,
    )
    valid, reason = invalid_rel.is_valid()
    assert valid is False
    assert "Self-loop" in reason

    # Out of range score
    invalid_score_rel = BiomedicalRelationship(
        source_id="A",
        source_type="Drug",
        relation="treats",
        target_id="B",
        target_type="Disease",
        score=1.5,
    )
    valid, reason = invalid_score_rel.is_valid()
    assert valid is False
    assert "Score out of range" in reason


def test_validation_report_deduplication(tmp_path):
    loader = DataLoader(raw_dir=tmp_path / "raw", processed_dir=tmp_path / "processed")
    rel1 = BiomedicalRelationship(
        source_id="DB001", source_type="Drug", relation="treats",
        target_id="DIS001", target_type="Disease", score=0.8
    )
    rel2 = BiomedicalRelationship(
        source_id="DB001", source_type="Drug", relation="treats",
        target_id="DIS001", target_type="Disease", score=0.8
    )
    rel3 = BiomedicalRelationship(
        source_id="DB002", source_type="Drug", relation="binds",
        target_id="GENE001", target_type="Gene", score=0.7
    )

    clean, report = loader._adapters["DrugBank"].validate([rel1, rel2, rel3])
    assert len(clean) == 2
    assert report.total == 3
    assert report.duplicates_removed == 1
    assert report.valid == 2
