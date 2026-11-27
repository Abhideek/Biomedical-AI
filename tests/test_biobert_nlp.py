"""
tests/test_biobert_nlp.py
=========================
Unit tests for BioBERT NLP extraction pipeline.
"""

import pytest
from src.biobert_nlp import BioBERTNLP


def test_biobert_nlp_entity_and_relation_extraction():
    nlp = BioBERTNLP()

    sample_abstract = {
        "pmid": "31000001",
        "title": "Metformin treats Type 2 Diabetes by activating PRKAA1.",
        "abstract": "We found that Aspirin attenuates Alzheimer's Disease symptoms and inhibits APP processing.",
        "year": 2023
    }

    triples = nlp.process_abstracts([sample_abstract])
    assert isinstance(triples, list)
    assert len(triples) > 0

    relations = [t["relation"] for t in triples]
    assert any(r in ["treats", "activates", "inhibits", "associated_with"] for r in relations)

    # Validate triple format
    for t in triples:
        assert "head" in t
        assert "relation" in t
        assert "tail" in t
        assert "confidence" in t
        assert "evidence" in t
        assert 0.0 <= t["confidence"] <= 1.0


def test_sentence_splitting():
    nlp = BioBERTNLP()
    text = "Metformin is an antidiabetic drug. It activates AMPK in hepatic tissue! Does it improve longevity?"
    sentences = nlp.split_sentences(text)
    assert len(sentences) == 3
    assert "Metformin is an antidiabetic drug." in sentences[0]
