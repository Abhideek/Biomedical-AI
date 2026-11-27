"""
tests/test_graph_builder.py
===========================
Unit tests for knowledge graph builder and feature generation.
"""

import numpy as np
import pytest
from src.data_loader import BiomedicalRelationship
from src.graph_builder import BiomedicalGraphBuilder


def test_graph_builder_and_features(tmp_path):
    builder = BiomedicalGraphBuilder(processed_dir=tmp_path)

    # Build graph with test relationships
    rels = [
        BiomedicalRelationship(
            source_id="Compound::DRUGBANK::DB00945",
            source_type="Drug",
            relation="treats",
            target_id="Disease::MESH::D000544",
            target_type="Disease",
            score=0.9,
            publication_year=2019,
        ),
        BiomedicalRelationship(
            source_id="Compound::DRUGBANK::DB00945",
            source_type="Drug",
            relation="inhibits",
            target_id="Gene::NCBI::351",
            target_type="Gene",
            score=0.85,
            publication_year=2020,
        ),
        BiomedicalRelationship(
            source_id="Gene::NCBI::351",
            source_type="Gene",
            relation="associated_with",
            target_id="Disease::MESH::D000544",
            target_type="Disease",
            score=0.8,
            publication_year=2022,
        ),
    ]

    G = builder.build_from_relationships(rels)
    assert G.number_of_nodes() == 3
    assert G.number_of_edges() == 3

    # Export triples
    triples_path = tmp_path / "edges.tsv"
    df_triples = builder.export_triples(triples_path)
    assert len(df_triples) == 3
    assert triples_path.exists()

    # Generate node features
    feats = builder.generate_node_features(feature_dim=64)
    assert len(feats) == 3
    for nid, vec in feats.items():
        assert vec.shape == (64,)

    # Check npz export
    feat_npz = tmp_path / "node_features.npz"
    assert feat_npz.exists()
    loaded = np.load(feat_npz)
    assert "ids" in loaded and "features" in loaded

    # Time split
    train, val, test = builder.create_train_val_test_split(
        method="time",
        cutoff_year_val=2020,
        cutoff_year_test=2022
    )
    assert len(train) >= 1
    assert len(val) >= 1
    assert len(test) >= 1


def test_graph_queries(tmp_path):
    builder = BiomedicalGraphBuilder(processed_dir=tmp_path)
    builder.add_node("A", "Drug A", "Drug")
    builder.add_node("B", "Gene B", "Gene")
    builder.add_node("C", "Disease C", "Disease")
    builder.add_relationship("A", "binds", "B")
    builder.add_relationship("B", "associated_with", "C")

    # Shortest path
    paths = builder.get_paths("A", "C", max_length=3)
    assert len(paths) > 0
    assert paths[0] == ["A", "B", "C"]

    # Subgraph neighborhood
    sub = builder.get_neighborhood("A", hops=2)
    assert sub.number_of_nodes() == 3
