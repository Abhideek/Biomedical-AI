"""
tests/test_llm_summarizer.py
============================
Unit tests for the Phi3RAGSummarizer and no-LLM mode guarantees.
"""

import pytest
from src.llm_summarizer import Citation, Phi3RAGSummarizer


def test_summarizer_no_llm_mode():
    summarizer = Phi3RAGSummarizer(enable_llm=False)
    result = summarizer.generate_summary("Metformin", "Alzheimer's Disease")

    assert result.llm_enabled is False
    assert "LLM summaries are currently disabled" in result.summary
    assert result.model_name == "Phi-3 mini (Ollama)"


def test_summarizer_insufficient_evidence():
    summarizer = Phi3RAGSummarizer(enable_llm=True)
    # Empty abstracts passed
    result = summarizer.generate_summary("UnknownChemical999", "RareDiseaseXYZ", abstracts=[])

    assert "Evidence is limited" in result.summary
    assert len(result.citations) == 0


def test_citation_extraction():
    summarizer = Phi3RAGSummarizer()
    abstracts = [
        {
            "pmid": "31980512",
            "title": "Metformin attenuates Alzheimer's pathology.",
            "year": 2020,
            "authors": "Campbell et al.",
            "journal": "Neurotherapeutics",
        }
    ]
    citations = summarizer.extract_citations(abstracts)
    assert len(citations) == 1
    assert citations[0].pmid == "31980512"
    assert "https://pubmed.ncbi.nlm.nih.gov/31980512/" in citations[0].url
