"""
config/config_loader.py

Loads project configuration from:
  1. config/config.yaml     — static defaults
  2. .env file              — environment overrides (via pydantic-settings)
  3. Environment variables  — highest priority

All modules should import via:
    from config import settings, cfg
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# ---------------------------------------------------------------------------
# Path resolution
# ---------------------------------------------------------------------------
_PROJECT_ROOT = Path(__file__).parent.parent
_CONFIG_YAML = _PROJECT_ROOT / "config" / "config.yaml"
_ENV_FILE = _PROJECT_ROOT / ".env"


# ---------------------------------------------------------------------------
# YAML loader
# ---------------------------------------------------------------------------
@lru_cache(maxsize=1)
def load_yaml_config() -> Dict[str, Any]:
    """Load and return the raw config.yaml as a nested dict."""
    if not _CONFIG_YAML.exists():
        return {}
    with open(_CONFIG_YAML, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


# ---------------------------------------------------------------------------
# Pydantic Settings  (env vars override .env, which overrides config.yaml)
# ---------------------------------------------------------------------------
class Settings(BaseSettings):
    """
    Application settings.
    Pydantic-settings reads from environment variables and .env file.
    YAML config is available via load_yaml_config() for hierarchical config.
    """

    model_config = SettingsConfigDict(
        env_file=str(_ENV_FILE),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ------------------------------------------------------------------
    # Project
    # ------------------------------------------------------------------
    project_name: str = Field(default="Drug Repurposing Project")
    project_env: str = Field(default="development")
    debug: bool = Field(default=False)
    log_level: str = Field(default="INFO")

    # ------------------------------------------------------------------
    # Neo4j
    # ------------------------------------------------------------------
    neo4j_uri: str = Field(default="bolt://localhost:7687")
    neo4j_user: str = Field(default="neo4j")
    neo4j_password: str = Field(default="drp_secure_password")
    neo4j_database: str = Field(default="neo4j")
    neo4j_max_connection_pool_size: int = Field(default=50)
    neo4j_connection_timeout: int = Field(default=30)

    # ------------------------------------------------------------------
    # Data Paths
    # ------------------------------------------------------------------
    data_dir: Path = Field(default=Path("./data"))
    raw_data_dir: Path = Field(default=Path("./data/raw"))
    processed_data_dir: Path = Field(default=Path("./data/processed"))
    embeddings_dir: Path = Field(default=Path("./data/embeddings"))
    drkg_edges_path: Path = Field(default=Path("./data/raw/drkg.tsv"))
    entity_mapping_path: Path = Field(default=Path("./data/processed/entity_mapping.csv"))
    known_associations_path: Path = Field(default=Path("./data/processed/drug_disease_known.csv"))
    feedback_db_path: Path = Field(default=Path("./data/processed/feedback.db"))
    survival_data_path: Path = Field(default=Path("./data/processed/survival_data.csv"))
    adverse_events_path: Path = Field(default=Path("./data/processed/adverse_events.csv"))

    # ------------------------------------------------------------------
    # Model Paths
    # ------------------------------------------------------------------
    models_dir: Path = Field(default=Path("./models"))
    complex_model_path: Path = Field(default=Path("./models/complex_checkpoint"))
    rgcn_model_path: Path = Field(default=Path("./models/rgcn_checkpoint.pt"))
    biobert_model_name: str = Field(default="dmis-lab/biobert-base-cased-v1.2")
    biobert_cache_dir: Path = Field(default=Path("./models/biobert_cache"))
    vector_store_path: Path = Field(default=Path("./data/embeddings/chroma_db"))
    faiss_index_path: Path = Field(default=Path("./data/embeddings/faiss_index.bin"))

    # ------------------------------------------------------------------
    # LLM — ONLY phi3:mini via Ollama
    # ------------------------------------------------------------------
    enable_llm: bool = Field(default=True)
    ollama_base_url: str = Field(default="http://localhost:11434")
    ollama_model: str = Field(default="phi3:mini")
    ollama_timeout: int = Field(default=120)
    ollama_max_tokens: int = Field(default=512)
    ollama_temperature: float = Field(default=0.2)
    ollama_num_parallel: int = Field(default=1)

    @field_validator("ollama_model")
    @classmethod
    def validate_ollama_model(cls, v: str) -> str:
        """Enforce: only phi3 variants are permitted."""
        allowed_prefixes = ("phi3", "phi-3")
        if not any(v.lower().startswith(p) for p in allowed_prefixes):
            raise ValueError(
                f"LLM model '{v}' is not permitted. "
                f"The ONLY allowed LLM is phi3:mini via Ollama."
            )
        return v

    # ------------------------------------------------------------------
    # API
    # ------------------------------------------------------------------
    api_host: str = Field(default="0.0.0.0")
    api_port: int = Field(default=8000)
    api_reload: bool = Field(default=True)
    api_workers: int = Field(default=1)
    api_prefix: str = Field(default="/api/v1")
    api_cors_origins: str = Field(
        default="http://localhost:5173,http://localhost:3000"
    )
    api_rate_limit_per_minute: int = Field(default=60)
    api_key: Optional[str] = Field(default=None)

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.api_cors_origins.split(",") if o.strip()]

    # ------------------------------------------------------------------
    # NCBI
    # ------------------------------------------------------------------
    ncbi_api_key: str = Field(default="")
    ncbi_email: str = Field(default="researcher@example.com")
    pubmed_max_results: int = Field(default=10)

    # ------------------------------------------------------------------
    # Feature Flags
    # ------------------------------------------------------------------
    enable_neo4j: bool = Field(default=True)
    enable_biobert: bool = Field(default=True)
    enable_complex: bool = Field(default=True)
    enable_rgcn: bool = Field(default=True)
    enable_safety_filter: bool = Field(default=True)
    enable_survival_analysis: bool = Field(default=True)
    enable_active_learning: bool = Field(default=True)
    enable_pubmed: bool = Field(default=True)
    enable_rag: bool = Field(default=True)
    enable_3d_graph: bool = Field(default=True)
    enable_feedback: bool = Field(default=True)

    # ------------------------------------------------------------------
    # Inference
    # ------------------------------------------------------------------
    top_k_candidates: int = Field(default=20)
    min_score_threshold: float = Field(default=0.3)
    device: str = Field(default="cpu")

    # ------------------------------------------------------------------
    # Safety
    # ------------------------------------------------------------------
    safety_threshold: float = Field(default=0.3)
    contraindication_strict: bool = Field(default=True)

    # ------------------------------------------------------------------
    # Active Learning
    # ------------------------------------------------------------------
    active_learning_batch_size: int = Field(default=10)
    retrain_threshold: int = Field(default=50)

    # ------------------------------------------------------------------
    # Logging
    # ------------------------------------------------------------------
    log_dir: Path = Field(default=Path("./logs"))
    log_file: Path = Field(default=Path("./logs/drp.log"))

    def ensure_directories(self) -> None:
        """Create all required directories if they do not exist."""
        dirs = [
            self.data_dir,
            self.raw_data_dir,
            self.processed_data_dir,
            self.embeddings_dir,
            self.models_dir,
            self.biobert_cache_dir,
            self.log_dir,
            self.feedback_db_path.parent,
        ]
        for d in dirs:
            d.mkdir(parents=True, exist_ok=True)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Returns the cached Settings singleton."""
    s = Settings()
    return s
