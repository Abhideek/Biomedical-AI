"""
tests/test_api.py
=================
Unit tests for FastAPI endpoints: /health, /predict, /feedback, /subgraph, /summary.
"""

import pytest
from fastapi.testclient import TestClient
from src.api import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "components" in data
    assert data["components"]["llm_provider"] == "Phi-3 mini (Ollama)"


def test_predict_endpoint(client):
    payload = {
        "disease_name": "Alzheimer's disease",
        "top_k": 5,
        "include_evidence": True
    }
    response = client.post("/predict", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "predictions" in data
    assert len(data["predictions"]) <= 5
    assert data["total"] > 0
    first_pred = data["predictions"][0]
    assert "drug_name" in first_pred
    assert "score" in first_pred
    assert "safety_check" in first_pred
    assert "time_to_approval" in first_pred


def test_predict_empty_disease_fails(client):
    response = client.post("/predict", json={"disease_name": ""})
    assert response.status_code == 400


def test_feedback_endpoints(client):
    # 1. Post feedback
    fb_data = {
        "drug_id": "Compound::DRUGBANK::DB00331",
        "drug_name": "Metformin",
        "disease_id": "Disease::MESH::D000544",
        "disease_name": "Alzheimer's Disease",
        "prediction_score": 0.89,
        "feedback": "Plausible",
        "comments": "AMPK neuroprotection."
    }
    post_res = client.post("/feedback", json=fb_data)
    assert post_res.status_code == 201
    assert post_res.json()["success"] is True

    # 2. Get feedback list
    get_res = client.get("/feedback?limit=10")
    assert get_res.status_code == 200
    assert get_res.json()["total"] >= 1

    # 3. Get stats
    stats_res = client.get("/feedback/stats")
    assert stats_res.status_code == 200
    assert "total_feedback" in stats_res.json()


def test_subgraph_endpoint(client):
    drug_id = "Compound::DRUGBANK::DB00331"
    disease_id = "Disease::MESH::D000544"
    response = client.get(f"/subgraph/{drug_id}/{disease_id}")
    assert response.status_code == 200
    data = response.json()
    assert "nodes" in data
    assert "links" in data
    assert data["total_nodes"] >= 2
    for n in data["nodes"]:
        assert "id" in n
        assert "label" in n
        assert "name" in n
        assert "type" in n


def test_summary_endpoint(client):
    drug_id = "Compound::DRUGBANK::DB00331"
    disease_id = "Disease::MESH::D000544"
    response = client.get(f"/summary/{drug_id}/{disease_id}")
    assert response.status_code == 200
    data = response.json()
    assert "summary" in data
    assert "citations" in data
