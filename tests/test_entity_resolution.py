"""
tests/test_entity_resolution.py
==============================
Unit tests for biomedical entity resolution and mapping table generation.
"""

import pandas as pd
import pytest
from src.entity_resolution import EntityResolver, normalize_text


def test_normalize_text():
    assert normalize_text("Alzheimer's Disease") == "alzheimer disease"
    assert normalize_text("Type-2 Diabetes") == "type 2 diabetes"
    assert normalize_text("   COVID-19   ") == "covid 19"


def test_entity_resolver_exact_and_fuzzy(tmp_path):
    mapping_csv = tmp_path / "entity_mapping.csv"
    resolver = EntityResolver(entity_mapping_path=mapping_csv)

    # 1. Exact match on drug
    match_aspirin = resolver.resolve_entity("Aspirin", "Drug")
    assert match_aspirin.canonical_name == "Aspirin"
    assert match_aspirin.canonical_id == "Compound::DRUGBANK::DB00945"
    assert match_aspirin.confidence == 1.0
    assert match_aspirin.match_method == "exact"

    # 2. Synonym match
    match_synonym = resolver.resolve_entity("glucophage", "Drug")
    assert match_synonym.canonical_name == "Metformin"
    assert match_synonym.canonical_id == "Compound::DRUGBANK::DB00331"

    # 3. Fuzzy match
    match_fuzzy = resolver.resolve_entity("Alzheimers Desease", "Disease")
    assert match_fuzzy.canonical_name == "Alzheimer's Disease"
    assert match_fuzzy.canonical_id == "Disease::MESH::D000544"
    assert match_fuzzy.confidence >= 0.8
    assert match_fuzzy.match_method == "fuzzy"


def test_create_mapping_table(tmp_path):
    mapping_csv = tmp_path / "entity_mapping.csv"
    resolver = EntityResolver(entity_mapping_path=mapping_csv)

    extra_ids = ["Compound::DRUGBANK::DB99999", "Gene::SYMBOL::NEWGENE"]
    df = resolver.create_mapping_table(additional_ids=extra_ids, save=True)

    assert isinstance(df, pd.DataFrame)
    assert set(df.columns) == {"id", "name", "type"}
    assert len(df) > 50
    assert mapping_csv.exists()

    # Validate output
    report = resolver.validate_mapping(df)
    assert report["missing_id"] == 0
    assert report["missing_name"] == 0
    assert report["duplicate_ids"] == 0
