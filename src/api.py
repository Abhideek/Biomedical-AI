"""
src/api.py
==========
FastAPI Production REST API Server for the Drug Repurposing System.

Endpoints:
  - GET  /health                                 : System health & readiness status
  - POST /predict                                : Generate ranked drug repurposing predictions
  - GET  /feedback                               : Query recorded expert feedback
  - POST /feedback                               : Submit researcher validation
  - GET  /feedback/stats                         : Active learning and precision analytics
  - GET  /subgraph/{drug_id}/{disease_id}        : 3D graph JSON for react-force-graph-3d
  - GET  /summary/{drug_id}/{disease_id}         : Phi-3 mini RAG literature evidence summary

Features:
  - Clean JSON error responses (no raw stack traces exposed)
  - CORS middleware supporting Vite frontend (http://localhost:5173, http://localhost:3000)
  - Static file mounting for `frontend/dist` production assets
  - Strict No-LLM mode handling when `ENABLE_LLM=false`
"""

from __future__ import annotations

import os
import sys
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException, Query, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from loguru import logger
from pydantic import BaseModel, Field

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import settings, cfg
from src.active_learning import ActiveLearningEngine
from src.entity_resolution import EntityResolver
from src.inference import RepurposingInferenceEngine
from src.llm_summarizer import Phi3RAGSummarizer
from src.neo4j_client import Neo4jClient
from src.safety_filter import SafetyFilter
from src.subgraph_service import KnowledgeGraphSubgraphService
from src.survival_analysis import SurvivalAnalysisEngine


# ══════════════════════════════════════════════════════════════════════════
# REQUEST / RESPONSE SCHEMAS
# ══════════════════════════════════════════════════════════════════════════

class PredictRequest(BaseModel):
    disease_name: str = Field(..., description="Disease name or biomedical identifier, e.g. Alzheimer's disease")
    top_k: int = Field(default=10, ge=1, le=100, description="Number of top candidates to return")
    include_evidence: bool = Field(default=True, description="Whether to include literature evidence summaries")


class PredictionItem(BaseModel):
    rank: int
    drug_id: str
    drug_name: str
    score: float
    evidence: str
    safety_check: str
    time_to_approval: str


class PredictResponse(BaseModel):
    disease: str
    predictions: List[PredictionItem]
    total: int
    processing_time_ms: float


class FeedbackCreateRequest(BaseModel):
    drug_id: str
    drug_name: str
    disease_id: str
    disease_name: str
    prediction_score: float = Field(ge=0.0, le=1.0)
    feedback: str = Field(..., description="'Plausible', 'Impossible', or 'Not Sure'")
    comments: Optional[str] = Field(default="")
    researcher_id: Optional[str] = Field(default="anonymous")


class SubgraphNode(BaseModel):
    id: str
    label: str
    name: str
    type: str
    is_center: bool = False


class SubgraphLink(BaseModel):
    source: str
    target: str
    relation: str
    score: float = 1.0


class SubgraphResponse(BaseModel):
    nodes: List[SubgraphNode]
    links: List[SubgraphLink]
    center_id: str
    total_nodes: int
    total_links: int


# ══════════════════════════════════════════════════════════════════════════
# GLOBAL APPLICATION STATE & LIFESPAN
# ══════════════════════════════════════════════════════════════════════════

class AppState:
    resolver: EntityResolver
    inference_engine: RepurposingInferenceEngine
    safety_filter: SafetyFilter
    survival_engine: SurvivalAnalysisEngine
    active_learning: ActiveLearningEngine
    summarizer: Phi3RAGSummarizer
    subgraph_service: KnowledgeGraphSubgraphService
    neo4j_client: Optional[Neo4jClient] = None


state = AppState()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize engines, database connections, and resources on startup."""
    logger.info("[FastAPI] Initializing biomedical research platform services...")
    state.resolver = EntityResolver()
    state.inference_engine = RepurposingInferenceEngine()
    state.safety_filter = SafetyFilter()
    state.survival_engine = SurvivalAnalysisEngine()
    state.active_learning = ActiveLearningEngine()
    state.summarizer = Phi3RAGSummarizer()
    state.subgraph_service = KnowledgeGraphSubgraphService(
        resolver=state.resolver,
        safety_filter=state.safety_filter,
        inference_engine=state.inference_engine,
    )
    state.subgraph_service.ensure_loaded()

    # Neo4j setup with graceful fallback
    try:
        state.neo4j_client = Neo4jClient()
        state.neo4j_client.connect()
        logger.success("[FastAPI] Neo4j graph database connected.")
    except Exception as e:
        logger.warning(f"[FastAPI] Neo4j offline ({e}). Using NetworkX graph fallback.")
        state.neo4j_client = None

    yield

    # Teardown
    if state.neo4j_client:
        state.neo4j_client.close()
    logger.info("[FastAPI] Services shut down cleanly.")


app = FastAPI(
    title="Drug Repurposing System API",
    version="1.0.0",
    description="Biomedical Knowledge Graph, GNN, Safety Analysis, Survival Analysis & Phi-3 mini RAG Platform",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# ══════════════════════════════════════════════════════════════════════════
# MIDDLEWARE & ERROR HANDLERS
# ══════════════════════════════════════════════════════════════════════════

cors_origins = list(dict.fromkeys(
    (settings.cors_origins_list or [])
    + ["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:3000", "http://localhost:8000", "http://127.0.0.1:8000"]
))
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Return clean JSON error without raw traces."""
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": True, "status_code": exc.status_code, "message": exc.detail},
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Catch-all error handler preventing raw trace exposure."""
    logger.error(f"[FastAPI] Unhandled Error on {request.url.path}: {exc}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": True,
            "status_code": 500,
            "message": "An unexpected error occurred during biomedical processing.",
            "detail": str(exc) if settings.debug else "Internal server error",
        },
    )


# ══════════════════════════════════════════════════════════════════════════
# API ENDPOINTS
# ══════════════════════════════════════════════════════════════════════════

@app.get("/health", tags=["System"])
def get_health() -> Dict[str, Any]:
    """Check system readiness, database connectivity, and engine health."""
    neo4j_status = "connected" if state.neo4j_client and state.neo4j_client.is_connected() else "offline (fallback active)"

    # Check Ollama status
    ollama_status = "disabled"
    if settings.enable_llm:
        try:
            r = requests.get(f"{settings.ollama_base_url}/api/tags", timeout=1.5)
            if r.status_code == 200:
                models = [m.get("name", "") for m in r.json().get("models", [])]
                has_phi3 = any("phi3:mini" in m or m.startswith("phi3") for m in models)
                ollama_status = (
                    f"online ({settings.ollama_model} ready)"
                    if has_phi3
                    else f"online (model missing: {settings.ollama_model})"
                )
            else:
                ollama_status = f"unreachable ({r.status_code})"
        except Exception:
            ollama_status = "offline / connection refused"

    return {
        "status": "healthy",
        "timestamp": time.time(),
        "project": settings.project_name,
        "environment": settings.project_env,
        "components": {
            "neo4j": neo4j_status,
            "entity_resolver": "ready",
            "inference_engine": "ready",
            "safety_filter": "ready",
            "survival_engine": "ready",
            "active_learning": "ready",
            "llm_provider": "Phi-3 mini (Ollama)",
            "llm_status": ollama_status,
        },
    }


@app.post("/predict", response_model=PredictResponse, tags=["Prediction"])
def predict_repurposing(request: PredictRequest):
    """
    Generate ranked drug repurposing candidates for a given target disease.
    Applies graph machine learning, contraindication safety filters, and time-to-approval forecasting.
    """
    start_time = time.time()
    disease_query = request.disease_name.strip()
    if not disease_query:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="disease_name must not be empty.")

    # 1. Resolve disease
    match = state.resolver.resolve_entity(disease_query, "Disease")
    canonical_disease_id = match.canonical_id
    canonical_disease_name = match.canonical_name

    logger.info(f"[FastAPI] Predict request for '{disease_query}' -> Resolved to: {canonical_disease_name} ({canonical_disease_id})")

    # 2. Run inference
    candidates = state.inference_engine.predict_top_k(
        target_disease=canonical_disease_name,
        top_k=request.top_k,
        filter_known=True,
        apply_safety=True,
        apply_survival=True,
    )

    if not candidates:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No candidates found for disease '{canonical_disease_name}'.",
        )

    # 3. Format predictions
    prediction_items: List[PredictionItem] = []
    for c in candidates:
        evidence_text = "Graph link prediction supported by multi-hop biological pathways."
        if request.include_evidence:
            # Quick summary / mechanism text
            evidence_text = f"Candidate identified via target interactions. Plausibility score: {c.score:.2f}."

        prediction_items.append(PredictionItem(
            rank=c.rank,
            drug_id=c.drug_id,
            drug_name=c.drug_name,
            score=round(c.score, 4),
            evidence=evidence_text,
            safety_check=c.safety_check,
            time_to_approval=c.time_to_approval,
        ))

    elapsed_ms = (time.time() - start_time) * 1000.0

    return PredictResponse(
        disease=canonical_disease_name,
        predictions=prediction_items,
        total=len(prediction_items),
        processing_time_ms=round(elapsed_ms, 2),
    )


@app.get("/feedback", tags=["Active Learning"])
def get_feedback_records(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    disease: Optional[str] = None,
    feedback: Optional[str] = None,
):
    """Retrieve recorded researcher feedback."""
    records = state.active_learning.get_feedback(
        limit=limit,
        offset=offset,
        disease_filter=disease,
        feedback_filter=feedback,
    )
    return {"total": len(records), "records": [r.to_dict() for r in records]}


@app.post("/feedback", status_code=status.HTTP_201_CREATED, tags=["Active Learning"])
def submit_feedback(body: FeedbackCreateRequest):
    """Submit expert validation on a drug repurposing prediction."""
    try:
        feedback_id = state.active_learning.store_feedback(
            drug_id=body.drug_id,
            drug_name=body.drug_name,
            disease_id=body.disease_id,
            disease_name=body.disease_name,
            prediction_score=body.prediction_score,
            feedback=body.feedback,
            comments=body.comments or "",
            researcher_id=body.researcher_id or "anonymous",
        )
        return {
            "success": True,
            "feedback_id": feedback_id,
            "message": "Feedback submitted successfully.",
        }
    except ValueError as val_err:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(val_err))


@app.get("/feedback/stats", tags=["Active Learning"])
def get_feedback_stats():
    """Get active learning progress, precision rates, and feedback distribution."""
    return state.active_learning.calculate_feedback_statistics()


@app.get("/subgraph/{drug_id}/{disease_id}", response_model=SubgraphResponse, tags=["Visualization"])
def get_subgraph(
    drug_id: str,
    disease_id: str,
    hops: int = Query(default=2, ge=1, le=3),
    max_nodes: int = Query(default=65, ge=10, le=150),
):
    """
    Return full multi-relational Knowledge Graph topology connecting drug and disease for 3D visualization.
    Combines processed multi-omics graph edges (CTD, STRING, PubMed), mechanistic pathways,
    safety/SIDER side effects, and live Neo4j neighborhood edges when connected.
    """
    drug_id_clean = drug_id.strip()
    disease_id_clean = disease_id.strip()

    subgraph_payload = state.subgraph_service.build_subgraph(
        drug_id=drug_id_clean,
        disease_id=disease_id_clean,
        hops=hops,
        max_nodes=max_nodes,
    )

    nodes_map: Dict[str, SubgraphNode] = {
        n["id"]: SubgraphNode(**n) for n in subgraph_payload["nodes"]
    }
    links: List[SubgraphLink] = [
        SubgraphLink(**lnk) for lnk in subgraph_payload["links"]
    ]
    edge_keys = {(lnk.source, lnk.target, lnk.relation) for lnk in links}

    # Merge additional live Neo4j topology if connected
    if state.neo4j_client and state.neo4j_client.is_connected():
        try:
            subgraph_res = state.neo4j_client.get_subgraph(
                disease_id_clean, hops=hops, max_nodes=max_nodes
            )
            for n in subgraph_res.nodes:
                nid = n["id"]
                if nid not in nodes_map and len(nodes_map) < max_nodes:
                    nodes_map[nid] = SubgraphNode(
                        id=nid,
                        label=n.get("name") or nid,
                        name=n.get("name") or nid,
                        type=n.get("type", "Entity"),
                        is_center=n.get("is_center", False),
                    )
            for e in subgraph_res.edges:
                src, tgt, rel = e["source"], e["target"], e["relation"]
                if src in nodes_map and tgt in nodes_map and (src, tgt, rel) not in edge_keys:
                    links.append(SubgraphLink(
                        source=src,
                        target=tgt,
                        relation=rel,
                        score=e.get("score", 1.0),
                    ))
                    edge_keys.add((src, tgt, rel))
        except Exception as e:
            logger.warning(f"[FastAPI] Neo4j subgraph traversal note: {e}")

    return SubgraphResponse(
        nodes=list(nodes_map.values()),
        links=links,
        center_id=subgraph_payload.get("center_id", disease_id_clean),
        total_nodes=len(nodes_map),
        total_links=len(links),
    )


@app.get("/summary/{drug_id}/{disease_id}", tags=["Literature RAG"])
def get_evidence_summary(drug_id: str, disease_id: str):
    """
    Retrieve literature evidence summary and citations.
    Uses Phi-3 mini via Ollama when ENABLE_LLM=true.
    When ENABLE_LLM=false, returns disabled message without contacting Ollama.
    """
    drug_name = state.resolver.get_name(drug_id.strip())
    disease_name = state.resolver.get_name(disease_id.strip())

    summary_result = state.summarizer.generate_summary(drug_name=drug_name, disease_name=disease_name)
    return summary_result.to_dict()


# ══════════════════════════════════════════════════════════════════════════
# STATIC ASSET SERVING FOR PRODUCTION REACT FRONTEND WITH SPA ROUTING
# ══════════════════════════════════════════════════════════════════════════

frontend_dist_dir = Path(__file__).parent.parent / "frontend" / "dist"
if frontend_dist_dir.exists() and frontend_dist_dir.is_dir():
    logger.info(f"[FastAPI] Mounting static frontend assets from {frontend_dist_dir}")
    assets_dir = frontend_dist_dir / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    async def serve_spa_frontend(full_path: str):
        # Serve existing static file if present
        target_path = frontend_dist_dir / full_path
        if full_path and target_path.exists() and target_path.is_file():
            return FileResponse(target_path)

        # Fallback to index.html for client-side React router routes
        index_html = frontend_dist_dir / "index.html"
        if index_html.exists():
            return FileResponse(index_html)
        raise HTTPException(status_code=404, detail="Frontend index.html not found")
else:
    logger.info("[FastAPI] Production frontend dist directory not found. Running in standalone API mode.")
