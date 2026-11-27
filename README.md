# Drug Repurposing System

> **A production-grade biomedical AI research platform** that discovers candidate repurposed drugs for any disease using Biomedical Knowledge Graphs, graph machine learning (ComplEx + RGCN), BioBERT, safety analysis, survival analysis, active learning, and Phi-3 mini for literature summarisation.

---

<div align="center">

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-18.3-61DAFB?logo=react&logoColor=black)
![Neo4j](https://img.shields.io/badge/Neo4j-5.x-008CC1?logo=neo4j&logoColor=white)
![PyTorch](https://img.shields.io/badge/PyTorch-2.5-EE4C2C?logo=pytorch&logoColor=white)
![Ollama](https://img.shields.io/badge/LLM-Phi--3_mini_(Ollama)-blueviolet)

</div>

---

## Table of Contents

1. [System Architecture](#1-system-architecture)
2. [Installation](#2-installation)
3. [Configuration](#3-configuration)
4. [Data Sources & ETL](#4-data-sources--etl)
5. [Entity Resolution](#5-entity-resolution)
6. [Neo4j Knowledge Graph](#6-neo4j-knowledge-graph)
7. [BioBERT](#7-biobert)
8. [ComplEx — Link Prediction](#8-complex--link-prediction)
9. [RGCN — Node Embeddings](#9-rgcn--node-embeddings)
10. [Safety Filter](#10-safety-filter)
11. [Survival Analysis](#11-survival-analysis)
12. [Active Learning](#12-active-learning)
13. [Phi-3 RAG Pipeline](#13-phi-3-rag-pipeline)
14. [FastAPI Backend](#14-fastapi-backend)
15. [React Frontend](#15-react-frontend)
16. [Interactive 3D Graph](#16-interactive-3d-graph)
17. [Researcher Feedback](#17-researcher-feedback)
18. [Deployment](#18-deployment)
19. [LLM Mode vs No-LLM Mode](#19-llm-mode-vs-no-llm-mode)
20. [Troubleshooting](#20-troubleshooting)

---

## 1. System Architecture

### Prediction Pipeline

```
                     ┌─────────────────────────────────┐
                     │        USER / RESEARCHER         │
                     │    "Find drugs for Alzheimer's"  │
                     └───────────────┬─────────────────┘
                                     │
                     ┌───────────────▼─────────────────┐
                     │       REACT FRONTEND             │
                     │  Premium Biomedical AI Interface │
                     │  Dark/Light · 3D Graph · Tables  │
                     └───────────────┬─────────────────┘
                                     │ REST / WebSocket
                     ┌───────────────▼─────────────────┐
                     │         FASTAPI BACKEND          │
                     │       /api/v1/*  endpoints       │
                     └──┬──────┬──────┬──────┬─────────┘
                        │      │      │      │
              ┌─────────▼─┐ ┌──▼───┐ ┌▼────┐ ┌▼──────────┐
              │ Entity    │ │ KG   │ │ ML  │ │ NLP        │
              │ Resolver  │ │Engine│ │Stack│ │ Stack      │
              │ (SciSpacy │ │(Neo4j│ │     │ │            │
              │  + UMLS)  │ │+Netw-│ │Comp │ │ BioBERT    │
              └─────┬─────┘ │  orX)│ │-leX │ │ + Phi-3   │
                    │       └──┬───┘ │RGCN │ │   mini     │
                    │          │     └──┬──┘ └─────┬──────┘
                    │          │        │           │
                    └──────────┴────────┴───────────┘
                                        │
                     ┌──────────────────▼──────────────┐
                     │      SAFETY + SURVIVAL FILTER    │
                     │  Contraindication · AE · KM/Cox  │
                     └──────────────────┬──────────────┘
                                        │
                     ┌──────────────────▼──────────────┐
                     │      RANKED DRUG CANDIDATES      │
                     │   Human-readable names · Scores  │
                     └──────────────────┬──────────────┘
                                        │
                     ┌──────────────────▼──────────────┐
                     │     PUBMED EVIDENCE RETRIEVAL    │
                     │       Biopython Entrez API       │
                     └──────────────────┬──────────────┘
                                        │
                     ┌──────────────────▼──────────────┐
                     │  PHI-3 MINI (Ollama) — RAG       │
                     │  Literature Summarisation ONLY   │
                     │  Evidence Explanation            │
                     └─────────────────────────────────┘
```

### Important Architectural Principle

> ⚠️ **Phi-3 mini is NOT the drug prediction model.**
>
> Drug predictions are made by the **KG + ComplEx + RGCN + BioBERT** pipeline.
> Phi-3 mini is used **exclusively** for literature summarisation and RAG-based evidence explanation.
> No other LLM (Llama, Mistral, GPT, Claude, Gemini) is used anywhere in this system.

### Technology Stack

| Layer | Technology |
|---|---|
| **Knowledge Graph** | Neo4j 5.x + APOC + NetworkX fallback |
| **KG Data** | DRKG — Drug Repurposing Knowledge Graph (5.87M edges) |
| **Link Prediction** | PyKEEN / ComplEx |
| **Node Embedding** | PyTorch Geometric / RGCN |
| **Biomedical NLP** | BioBERT (`dmis-lab/biobert-base-cased-v1.2`) |
| **Entity Resolution** | SciSpacy + en_core_sci_lg + UMLS |
| **LLM** | **Phi-3 mini (`phi3:mini`) via Ollama** |
| **PubMed** | Biopython Entrez API |
| **Survival Analysis** | lifelines (Kaplan-Meier + Cox PH) |
| **Safety Filter** | Custom rule engine + DrugBank AE data |
| **Active Learning** | modAL + SQLite |
| **Vector Store** | ChromaDB + FAISS |
| **Backend API** | FastAPI + Uvicorn + Pydantic v2 |
| **Frontend** | React 18 + Vite + TypeScript + Tailwind CSS |
| **3D Graph** | Three.js via @react-three/fiber + @react-three/drei |
| **Charts** | Recharts + Framer Motion |
| **State** | TanStack Query + Zustand |

---

## 2. Installation

### Prerequisites

| Requirement | Version | Notes |
|---|---|---|
| Python | >= 3.11 | Required |
| Node.js | >= 20.0 | Required for frontend |
| Docker + Compose | >= 24.0 | Required for Neo4j + Ollama |
| RAM | >= 16 GB | 32 GB recommended for training |
| Disk | >= 20 GB | DRKG full: ~7 GB + models |

### Quick Start

```bash
# 1. Clone the repository
git clone <repo-url> drug_repurposing_project
cd drug_repurposing_project

# 2. Run the setup script (handles everything below automatically)
bash setup.sh

# 3. Edit environment config
nano .env   # Set Neo4j password, NCBI API key, etc.

# 4. Start infrastructure
docker compose up -d                                      # Neo4j
docker compose -f docker-compose.ollama.yml up -d        # Ollama

# 5. Pull Phi-3 mini (only needed once)
docker compose -f docker-compose.ollama.yml exec ollama ollama pull phi3:mini

# 6. Run data pipeline
source .venv/bin/activate
python scripts/01_download_drkg.py
python scripts/02_build_entity_mapping.py
python scripts/03_preprocess_edges.py
python scripts/04_load_neo4j.py

# 7. Train ML models (optional — pre-trained stubs included)
python scripts/05_train_complex.py
python scripts/06_train_rgcn.py

# 8. Start backend
uvicorn src.api.main:app --reload --port 8000

# 9. Start frontend
cd frontend && npm run dev

# 10. Open browser
open http://localhost:5173
```

### Manual Step-by-Step

#### 2.1 Python Environment

```bash
python3.11 -m venv .venv
source .venv/bin/activate          # Linux/macOS
# .venv\Scripts\activate           # Windows

pip install --upgrade pip setuptools wheel
pip install -r requirements.txt

# Install SciSpacy language model
pip install https://s3-us-west-2.amazonaws.com/ai2-s3-scispacy/releases/v0.5.4/en_core_sci_lg-0.5.4.tar.gz
```

#### 2.2 Neo4j

```bash
# Start Neo4j via Docker
docker compose up -d neo4j

# Wait for health check to pass (~60s)
docker compose ps neo4j

# Neo4j Browser: http://localhost:7474
# Bolt: bolt://localhost:7687
# Default credentials: neo4j / drp_secure_password (see .env)
```

#### 2.3 Ollama + Phi-3 mini

```bash
# Option A: Docker (recommended)
docker compose -f docker-compose.ollama.yml up -d
docker compose -f docker-compose.ollama.yml exec ollama ollama pull phi3:mini

# Option B: Local Ollama install
curl -fsSL https://ollama.ai/install.sh | sh
ollama pull phi3:mini
# Ollama runs on http://localhost:11434
```

---

## 3. Configuration

All configuration lives in two places:

| File | Purpose |
|---|---|
| `config/config.yaml` | Static defaults (checked into git) |
| `.env` | Secrets and environment overrides (NOT in git) |

Environment variables override YAML values. Import config anywhere:

```python
from config import settings, cfg

# Pydantic-settings (env-driven)
print(settings.neo4j_uri)
print(settings.ollama_model)   # Always "phi3:mini"

# Raw YAML dict
print(cfg["llm"]["model_primary"])   # "phi3:mini"
print(cfg["models"]["complex"]["embedding_dim"])
```

### Key Configuration Sections

| Section | Description |
|---|---|
| `project` | Name, version, environment |
| `data` | All data file paths |
| `neo4j` | URI, auth, schema, indexes |
| `models` | BioBERT, ComplEx, RGCN hyperparameters |
| `graph` | Hop depth, relation weights |
| `features` | Enable/disable each pipeline component |
| `inference` | Top-K, score weights, normalization |
| `safety` | Safety threshold, hard blocks |
| `survival` | KM/Cox parameters |
| `api` | Host, port, CORS, rate limits |
| `logging` | Level, rotation, format |
| `frontend` | Theme, graph limits |
| `llm` | Phi-3 mini config, RAG settings, prompts |

---

## 4. Data Sources & ETL

### 4.1 Drug Repurposing Knowledge Graph (DRKG)

DRKG is the primary data source. It integrates 6 major biomedical databases:

| Database | Entities | Edge Types |
|---|---|---|
| GNBR | Genes, Diseases, Compounds | Gene-Disease, Compound-Disease |
| Hetionet | All | 24 metaedge types |
| STRING | Gene-Gene | Protein-Protein Interactions |
| DrugBank | Drugs | Drug-Target, Drug-Drug |
| DGIdb | Drugs, Genes | Drug-Gene Interactions |
| SIDER | Drugs, Side Effects | Adverse Events |

**Statistics**: ~5.87 million edges, 97,238 entities, 107 relation types.

### 4.2 ETL Pipeline

```bash
# Step 1: Download DRKG (curated ~50K subset by default; --full for all 5.87M)
python scripts/01_download_drkg.py [--full]

# Step 2: Build entity_mapping.csv (internal ID → human-readable name)
python scripts/02_build_entity_mapping.py

# Step 3: Preprocess edges (train/val/test split, known-pair extraction)
python scripts/03_preprocess_edges.py

# Step 4: Load into Neo4j graph database
python scripts/04_load_neo4j.py

# Outputs:
# data/processed/entity_mapping.csv      — id, name, type
# data/processed/edges_train.tsv         — 80% training triples
# data/processed/edges_val.tsv           — 10% validation
# data/processed/edges_test.tsv          — 10% test
# data/processed/drug_disease_known.csv  — known pairs (filtered from predictions)
# data/processed/survival_data.csv       — time-to-approval data
# data/processed/adverse_events.csv      — adverse event database
```

### 4.3 Entity Name Mapping

The `entity_mapping.csv` is the authoritative source for all human-readable names in the UI.

```
id,name,type
Compound::DRUGBANK::DB00945,Aspirin,Drug
Disease::MESH::D000544,Alzheimer's Disease,Disease
Gene::NCBI::351,APP,Gene
```

> **Rule**: Every API response must expose `name` (human-readable), never just the raw internal `id`. The frontend must never display `DB00945`, `MESH:D000544`, or `Gene::NCBI::351`.

---

## 5. Entity Resolution

### How It Works

When a user types a disease name (e.g. "Alzheimer's"), the system must map it to a DRKG entity ID.

```
"Alzheimer's disease"
        │
        ▼
  SciSpacy NER (en_core_sci_lg)
        │  Extracts: "Alzheimer's disease" → entity span
        ▼
  UMLS Concept Lookup
        │  Maps to: MESH:D000544
        ▼
  Fuzzy Matching (rapidfuzz)
        │  If exact match fails, finds nearest entity name
        ▼
  entity_mapping.csv lookup
        │
        ▼
  "Disease::MESH::D000544" → Alzheimer's Disease ✓
```

### Supported Input Formats

- Natural language: `"alzheimer's disease"`, `"type 2 diabetes"`
- MESH IDs: `D000544`
- OMIM IDs: `104300`
- DrugBank IDs: `DB00945`
- Gene symbols: `BRCA1`, `EGFR`

---

## 6. Neo4j Knowledge Graph

### Schema

```
(Drug)-[:TREATS]->(Disease)
(Drug)-[:PALLIATES]->(Disease)
(Drug)-[:BINDS]->(Gene)
(Drug)-[:INHIBITS]->(Gene)
(Drug)-[:ACTIVATES]->(Gene)
(Gene)-[:ASSOCIATED_WITH]->(Disease)
(Gene)-[:INTERACTS_WITH]->(Gene)
(Drug)-[:CONTRAINDICATED_WITH]->(Drug)
(Drug)-[:METABOLIZED_BY]->(Gene)
```

### Indexes

Automatically created on startup:
- `Drug(id)`, `Drug(name)`
- `Disease(id)`, `Disease(name)`
- `Gene(id)`, `Gene(symbol)`

### Querying

```python
from src.kg.neo4j_client import Neo4jClient

client = Neo4jClient()

# Get disease neighbors
neighbors = client.get_neighborhood("Disease::MESH::D000544", max_hops=2)

# Find drug-disease paths
paths = client.find_paths(
    source="Compound::DRUGBANK::DB00331",
    target="Disease::MESH::D000544",
    max_length=4
)
```

### NetworkX Fallback

If Neo4j is unavailable, the system automatically falls back to a NetworkX in-memory graph loaded from the edge TSV file. Set `ENABLE_NEO4J=false` to force this.

---

## 7. BioBERT

BioBERT (`dmis-lab/biobert-base-cased-v1.2`) is used for:

1. **Biomedical Relation Extraction** — Given text about a drug-disease pair, extract the relationship type and confidence.
2. **Semantic Similarity** — Compute similarity between drug/disease entity embeddings.
3. **Candidate Scoring** — Contributes 20% of the ensemble prediction score.

```python
from src.nlp.biobert_extractor import BioBERTExtractor

extractor = BioBERTExtractor()

# Extract relation from abstract
relation = extractor.extract_relation(
    text="Metformin inhibits complex I of the mitochondrial...",
    drug="Metformin",
    disease="Type 2 Diabetes"
)
# → {"relation": "treats", "confidence": 0.87}

# Get entity embedding
embedding = extractor.get_embedding("Alzheimer's disease")
# → numpy array (768,)
```

---

## 8. ComplEx — Link Prediction

ComplEx is a Knowledge Graph Embedding model that learns complex-valued embeddings for all entities and relations, then scores (head, relation, tail) triples.

### Why ComplEx?

- Handles asymmetric and antisymmetric relations (critical for drug-disease: a drug treats a disease but a disease doesn't treat a drug)
- Efficient training with PyKEEN
- State-of-the-art on biomedical KG benchmarks

### Training

```bash
# Train ComplEx on DRKG edges
python scripts/05_train_complex.py

# Key hyperparameters (from config.yaml):
# embedding_dim: 256
# num_epochs: 300
# learning_rate: 0.001
# loss: SoftplusLoss
# negative_sampler: BasicNegativeSampler (5 negatives per positive)
```

### Inference

```python
from src.models.complex_model import ComplExPredictor

predictor = ComplExPredictor.from_checkpoint("models/complex_checkpoint")

# Score a (drug, treats, disease) triple
score = predictor.score_triple(
    head="Compound::DRUGBANK::DB00641",   # Simvastatin
    relation="GNBR::T::Compound:Disease",
    tail="Disease::MESH::D000544"          # Alzheimer's
)
# → 0.73  (higher = more likely to treat)

# Get top-K candidate drugs for a disease
candidates = predictor.predict_drugs(
    disease_id="Disease::MESH::D000544",
    top_k=50
)
```

### Score Contribution

ComplEx contributes **40%** of the final ensemble score (largest weight due to direct link prediction).

---

## 9. RGCN — Node Embeddings

The Relational Graph Convolutional Network (RGCN) learns node embeddings by aggregating information from multi-hop graph neighborhoods, aware of relation types.

### Why RGCN?

- Captures structural context beyond direct edges (2-hop, 3-hop)
- Relation-type-aware message passing
- Complements ComplEx: ComplEx sees global KG structure, RGCN sees local topology

### Architecture

```
Input: One-hot entity IDs
  │
  ▼
R-GCN Layer 1 (128 hidden, 30 relation bases)
  │  Message passing across all relation types
  ▼
R-GCN Layer 2 (128 hidden)
  │
  ▼
Entity Embeddings (128-dim)
  │
  ▼
Drug-Disease Similarity Score
```

### Training

```bash
python scripts/06_train_rgcn.py
# Saves: models/rgcn_checkpoint.pt
```

### Score Contribution

RGCN contributes **30%** of the final ensemble score.

---

## 10. Safety Filter

Every candidate drug passes through a two-stage safety filter before being shown to the researcher.

### Stage 1: Contraindication Check (Hard Block)

```python
# If strict mode enabled (CONTRAINDICATION_STRICT=true):
# Any drug in the contraindication list for this disease is REMOVED entirely.
contraindications = safety_filter.get_contraindications(disease_id)
candidates = [c for c in candidates if c.drug_id not in contraindications]
```

### Stage 2: Adverse Event Scoring (Soft Filter)

Each remaining drug receives a **safety score** (0–1, higher = safer):

```
safety_score = 1.0 - weighted_adverse_event_burden

where:
  AE burden = Σ(severity_weight × frequency) for each adverse event

severity weights:
  mild:     0.10
  moderate: 0.30
  severe:   0.70
  fatal:    1.00
```

Drugs with `safety_score < SAFETY_THRESHOLD` (default 0.3) are filtered out.

### Hard Block Conditions

The following properties automatically disqualify a drug regardless of score:
- Teratogenic (pregnancy category X)
- Cardiotoxic (established QT prolongation)
- Hepatotoxic (black-box liver warning)
- Nephrotoxic (black-box kidney warning)

---

## 11. Survival Analysis

Survival analysis estimates a drug's **time-to-approval** probability — how long it might take for a repurposed drug to reach clinical use based on historical patterns of similar repurposing events.

### Kaplan-Meier Estimator

```python
from src.survival.time_to_approval import SurvivalEngine

engine = SurvivalEngine()

# Estimate survival curve for a candidate drug
result = engine.estimate_approval_probability(
    drug_id="Compound::DRUGBANK::DB00641",
    disease_id="Disease::MESH::D000544",
    features={"phase": 2, "target_count": 3, "safety_score": 0.72}
)

result.median_time_to_approval  # e.g. 1825 days (~5 years)
result.probability_at_5y        # e.g. 0.42 (42% chance of approval in 5 years)
result.confidence_interval      # (0.31, 0.53)
```

### Cox Proportional Hazards

For multivariate analysis incorporating drug features:

```python
cox_result = engine.cox_ph_score(features_df)
cox_result.hazard_ratio   # Higher = faster approval
cox_result.p_value        # Statistical significance
```

---

## 12. Active Learning

The active learning module closes the feedback loop: researcher feedback improves the prediction model over time.

### Feedback Loop

```
1. Researcher reviews candidates
        │
        ▼
2. Submits feedback (positive / negative / uncertain)
        │
        ▼
3. FeedbackStore saves to SQLite
        │
        ▼
4. ActiveLearner queries uncertain samples (entropy strategy)
        │
        ▼
5. When feedback_count >= RETRAIN_THRESHOLD (default 50):
        │
        ▼
6. Model fine-tuned on feedback data (background task)
        │
        ▼
7. Updated predictions served on next request
```

### Uncertainty Strategies

| Strategy | Description |
|---|---|
| `entropy` | Select samples with highest prediction entropy |
| `margin` | Select samples where top-2 class probabilities are closest |
| `least_confident` | Select samples with lowest maximum probability |

### Feedback API

```http
POST /api/v1/feedback
{
  "drug_id": "Compound::DRUGBANK::DB00641",
  "disease_id": "Disease::MESH::D000544",
  "label": "positive",        # positive | negative | uncertain
  "confidence": 0.8,
  "comment": "Strong mechanistic evidence from literature",
  "researcher_id": "optional-anonymous-id"
}
```

---

## 13. Phi-3 RAG Pipeline

### Role of Phi-3 mini

> **Phi-3 mini is used ONLY for:**
> - Summarising PubMed abstract evidence for a drug-disease pair
> - Explaining WHY a candidate drug was predicted (evidence-based explanation)
> - Answering researcher questions about biomedical mechanisms (RAG)

### Architecture

```
PubMed abstracts (retrieved by Biopython)
        │
        ▼
Text chunking (512 tokens, 64 overlap)
        │
        ▼
BioBERT sentence embeddings
        │
        ▼
ChromaDB vector store (persisted)
        │
        ▼
Researcher question (or auto-query)
        │
        ▼
FAISS similarity search → Top-K relevant chunks
        │
        ▼
Prompt construction:
  [System: "You are a biomedical researcher assistant..."]
  [Context: chunk1 + chunk2 + chunk3 + ...]
  [Query: "Summarise evidence for Simvastatin in Alzheimer's"]
        │
        ▼
Phi-3 mini (Ollama) → Summary / Explanation
        │
        ▼
Response returned to frontend
```

### PubMed Retrieval

```python
from src.nlp.pubmed_client import PubMedClient

client = PubMedClient(email="researcher@example.com", api_key="")

# Search for abstracts
abstracts = client.search(
    query="Simvastatin Alzheimer's disease treatment",
    max_results=10
)
# → List[PubMedAbstract] with pmid, title, abstract, year, authors
```

### Phi-3 Summarisation

```python
from src.nlp.phi3_summariser import Phi3Summariser

summariser = Phi3Summariser(
    ollama_url="http://localhost:11434",
    model="phi3:mini"
)

summary = summariser.summarise_evidence(
    drug="Simvastatin",
    disease="Alzheimer's Disease",
    abstracts=abstracts
)
# → "Based on 8 PubMed abstracts, Simvastatin shows..."
```

### Enabling/Disabling LLM

```yaml
# config.yaml
llm:
  enabled: true   # Set to false to disable all Phi-3 calls
```

```bash
# .env
ENABLE_LLM=true   # false → skip summarisation, return raw abstracts
```

---

## 14. FastAPI Backend

### Base URL: `http://localhost:8000`

### Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/health` | System health + readiness |
| `POST` | `/api/v1/predict` | Predict repurposing candidates |
| `GET` | `/api/v1/graph/{disease_id}` | KG subgraph for 3D visualization |
| `GET` | `/api/v1/evidence/{drug_id}/{disease_id}` | PubMed evidence + Phi-3 summary |
| `POST` | `/api/v1/feedback` | Submit researcher feedback |
| `GET` | `/api/v1/feedback/analytics` | Active learning analytics |
| `GET` | `/api/v1/stats` | Dashboard statistics |
| `GET` | `/api/v1/entities/search` | Search entity names |
| `WS` | `/ws/predict` | Streaming prediction progress |

### Example: Predict

```http
POST /api/v1/predict
Content-Type: application/json

{
  "disease": "Alzheimer's disease",
  "top_k": 20,
  "include_evidence": false,
  "filter_known": true
}
```

```json
{
  "disease_id": "Disease::MESH::D000544",
  "disease_name": "Alzheimer's Disease",
  "candidates": [
    {
      "rank": 1,
      "drug_id": "Compound::DRUGBANK::DB00641",
      "drug_name": "Simvastatin",
      "score": 0.847,
      "complex_score": 0.891,
      "rgcn_score": 0.823,
      "biobert_score": 0.779,
      "safety_score": 0.82,
      "survival_score": 0.61,
      "mechanism": "HMGCR inhibition → reduced APP processing",
      "evidence_count": 23,
      "safety_flags": []
    }
  ],
  "total_candidates": 20,
  "filtered_known": 3,
  "filtered_unsafe": 2,
  "processing_time_ms": 1240
}
```

### Interactive API Docs

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

---

## 15. React Frontend

### Pages

| Page | Route | Description |
|---|---|---|
| Dashboard | `/` | Statistics, recent queries, system status |
| Search | `/search` | Disease search + ranked drug results table |
| Graph | `/graph/:disease` | Interactive 3D knowledge graph |
| Evidence | `/evidence/:drug/:disease` | PubMed papers + Phi-3 summary |
| Feedback | `/feedback` | Researcher feedback submission form |
| Analytics | `/analytics` | Active learning metrics + feedback history |
| About | `/about` | System info, architecture, LLM disclosure |

### Design System

The frontend uses a centralized design token system (`src/styles/theme.ts` + `src/styles/globals.css`).

**Do not hardcode any colors, spacing, or shadows in component files.** Always use CSS variables or Tailwind utility classes mapped to tokens.

```tsx
// ✓ CORRECT — uses design tokens
<div className="bg-bg-surface border border-border rounded-card shadow-card">

// ✗ WRONG — hardcoded values
<div style={{ background: '#0D1424', border: '1px solid rgba(148,163,184,0.12)' }}>
```

### Theme Switching

The theme is controlled by the `data-theme` attribute on `<html>`:

```ts
// Set dark mode
document.documentElement.setAttribute('data-theme', 'dark');

// Set light mode
document.documentElement.setAttribute('data-theme', 'light');
```

---

## 16. Interactive 3D Graph

The Knowledge Graph Visualization uses **Three.js** via `@react-three/fiber`.

### Node Types

| Type | Color | Size |
|---|---|---|
| Drug | `#22D3EE` (cyan) | 1.0 |
| Disease | `#A78BFA` (purple) | 1.2 |
| Gene | `#34D399` (green) | 0.8 |
| Pathway | `#F59E0B` (amber) | 0.7 |
| Symptom | `#F87171` (red) | 0.6 |

### Interactions

- **Click** a node → open detail panel (name, type, connections)
- **Drag** → rotate the graph
- **Scroll** → zoom in/out
- **Right-click** → focus (center on node, hide distant nodes)
- **Double-click** → expand node (fetch neighbors)

### Graph Limits

Default limits (configurable in `config.yaml`):
- Max nodes: 150
- Max edges: 400

---

## 17. Researcher Feedback

### Feedback Form Fields

| Field | Type | Options |
|---|---|---|
| `drug_id` | Select | (auto-populated from results) |
| `disease_id` | Hidden | (from search context) |
| `label` | Radio | Positive · Negative · Uncertain |
| `confidence` | Slider | 0.0 – 1.0 |
| `comment` | Textarea | Free text (optional) |
| `researcher_id` | Text | Anonymous ID (optional) |

### Analytics Dashboard

The Analytics page shows:
- Feedback volume over time (bar chart)
- Label distribution (pie chart)
- Top-rated candidates (table)
- Active learning uncertainty queue
- Retrain trigger status

---

## 18. Deployment

### Full Stack (Docker Compose)

```bash
# Start all services
docker compose up --build
docker compose -f docker-compose.ollama.yml up -d

# Pull Phi-3 mini (first time)
docker compose -f docker-compose.ollama.yml exec ollama ollama pull phi3:mini

# View logs
docker compose logs -f backend
docker compose logs -f neo4j

# Stop all
docker compose down
```

### Services & Ports

| Service | Port | URL |
|---|---|---|
| React Frontend | 5173 | http://localhost:5173 |
| FastAPI Backend | 8000 | http://localhost:8000 |
| Neo4j HTTP | 7474 | http://localhost:7474 |
| Neo4j Bolt | 7687 | bolt://localhost:7687 |
| Ollama | 11434 | http://localhost:11434 |

### Production Considerations

- Set `API_RELOAD=false` in `.env` for production
- Set `DEBUG=false`
- Use a reverse proxy (Nginx) in front of the backend
- Secure Neo4j with a strong password
- Set `API_KEY` for authenticated endpoints
- Mount `data/` and `models/` as persistent Docker volumes

---

## 19. LLM Mode vs No-LLM Mode

The system supports two operation modes:

### LLM Mode (default, `ENABLE_LLM=true`)

- Full pipeline active
- PubMed abstracts retrieved for top candidates
- Phi-3 mini summarises evidence
- RAG-based researcher Q&A available
- Evidence page shows AI-generated summary

### No-LLM Mode (`ENABLE_LLM=false`)

- Prediction pipeline unchanged (KG + ComplEx + RGCN + BioBERT still run)
- PubMed abstracts still retrieved and displayed raw
- Phi-3 mini summarisation skipped
- Evidence page shows raw PubMed abstracts only
- No dependency on Ollama running

```bash
# Switch to No-LLM mode
echo "ENABLE_LLM=false" >> .env
# or
export ENABLE_LLM=false
```

No-LLM mode is useful for:
- Environments where Ollama cannot run
- Faster predictions without the LLM overhead
- Offline / air-gapped deployments

---

## 20. Troubleshooting

### Neo4j won't start

```bash
# Check logs
docker compose logs neo4j

# Common fix: memory too low
# Edit .env:
NEO4J_HEAP_MAX=1g
NEO4J_PAGE_CACHE=512m
docker compose restart neo4j
```

### Ollama / Phi-3 mini not responding

```bash
# Check Ollama is running
curl http://localhost:11434/api/tags

# Re-pull model
docker compose -f docker-compose.ollama.yml exec ollama ollama pull phi3:mini

# Check model is loaded
curl http://localhost:11434/api/tags | python3 -m json.tool
```

### ComplEx training is slow

```bash
# Enable GPU (if available)
echo "DEVICE=cuda" >> .env

# Reduce epochs for a quick test
echo "COMPLEX_NUM_EPOCHS=50" >> .env
python scripts/05_train_complex.py
```

### SciSpacy model not found

```bash
source .venv/bin/activate
pip install https://s3-us-west-2.amazonaws.com/ai2-s3-scispacy/releases/v0.5.4/en_core_sci_lg-0.5.4.tar.gz
python -c "import spacy; spacy.load('en_core_sci_lg'); print('OK')"
```

### NCBI rate limit errors

```bash
# Get a free API key: https://www.ncbi.nlm.nih.gov/account/
# Add to .env:
NCBI_API_KEY=your_key_here
# Increases rate limit from 3/sec to 10/sec
```

### Frontend can't connect to backend

```bash
# Check API is running
curl http://localhost:8000/api/v1/health

# Check CORS config
# In .env:
API_CORS_ORIGINS=http://localhost:5173,http://localhost:3000

# Check Vite proxy in frontend/vite.config.ts:
# proxy: { '/api': { target: 'http://localhost:8000' } }
```

### `ModuleNotFoundError` on backend start

```bash
source .venv/bin/activate
pip install -r requirements.txt
# If specific package fails:
pip install <package> --no-cache-dir
```

### Out of memory during training

```bash
# Reduce batch size
echo "COMPLEX_BATCH_SIZE=256" >> .env
echo "RGCN_HIDDEN_CHANNELS=64" >> .env
# Or use CPU only
echo "DEVICE=cpu" >> .env
```

---

## Citation

If you use this system in research, please cite:

```bibtex
@software{drug_repurposing_system_2024,
  title   = {Drug Repurposing System: A Biomedical Knowledge Graph AI Platform},
  year    = {2024},
  note    = {Built with DRKG, PyKEEN (ComplEx), PyTorch Geometric (RGCN),
             BioBERT, SciSpacy, lifelines, and Phi-3 mini (Ollama)},
}
```

**DRKG:**
```bibtex
@article{drkg2020,
  title  = {Drug repurposing using knowledge graph embeddings with the DRKG},
  author = {Ioannidis, Vassilis N. and others},
  year   = {2020}
}
```

**BioBERT:**
```bibtex
@article{biobert2020,
  title   = {BioBERT: a pre-trained biomedical language representation model},
  author  = {Lee, Jinhyuk and others},
  journal = {Bioinformatics},
  year    = {2020}
}
```

---

## LLM Transparency Statement

This system uses **Phi-3 mini (`phi3:mini`) via Ollama** — exclusively for:

- Literature summarisation of PubMed abstracts
- RAG-based biomedical evidence explanation

**Drug predictions are generated by:**
Knowledge Graph (Neo4j/NetworkX + DRKG) + ComplEx (link prediction) + RGCN (node embedding) + BioBERT (relation extraction).

**No proprietary or cloud LLM** (GPT, Claude, Gemini, Llama, Mistral) is used anywhere in this system.

---

*Drug Repurposing System — Built for biomedical research. Not for clinical diagnosis.*
