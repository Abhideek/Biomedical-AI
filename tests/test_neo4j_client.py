"""
tests/test_neo4j_client.py
==========================
Unit tests for Neo4jClient class structure, properties, and mapping.
"""

from unittest.mock import MagicMock, patch
import pytest
from src.neo4j_client import Neo4jClient, Neo4jNode, Neo4jRelationship, _to_cypher_rel


def test_neo4j_relationship_label_mapping():
    assert _to_cypher_rel("treats") == "TREATS"
    assert _to_cypher_rel("inhibits") == "INHIBITS"
    assert _to_cypher_rel("has_side_effect") == "HAS_SIDE_EFFECT"
    assert _to_cypher_rel("expressed-in") == "EXPRESSED_IN"


def test_neo4j_node_properties():
    node = Neo4jNode(
        id="Compound::DRUGBANK::DB00945",
        name="Aspirin",
        type="Drug",
        extra={"smiles": "CC(=O)Oc1ccccc1C(=O)O"}
    )
    props = node.as_properties()
    assert props["id"] == "Compound::DRUGBANK::DB00945"
    assert props["name"] == "Aspirin"
    assert props["type"] == "Drug"
    assert props["smiles"] == "CC(=O)Oc1ccccc1C(=O)O"


def test_neo4j_client_offline_handling():
    client = Neo4jClient(uri="bolt://127.0.0.1:9999", user="neo4j", password="bad")
    assert client.is_connected() is False
    with pytest.raises(ConnectionError):
        client.connect()
