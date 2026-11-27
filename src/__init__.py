"""
Drug Repurposing Project — src package
"""
from __future__ import annotations

__version__ = "1.0.0"

# Lazy-loading map to prevent eager cascading imports of heavy ML/GPU modules
_LAZY_IMPORTS = {
    "DataLoader": "src.data_loader",
    "run_data_ingestion": "src.data_loader",
    "EntityResolver": "src.entity_resolution",
    "BiomedicalGraphBuilder": "src.graph_builder",
    "ComplExTrainer": "src.train_complex",
    "train_complex_pipeline": "src.train_complex",
    "RGCNTrainer": "src.train_rgcn",
    "train_rgcn_pipeline": "src.train_rgcn",
    "RepurposingInferenceEngine": "src.inference",
    "TemporalEvaluator": "src.evaluate",
    "run_full_evaluation": "src.evaluate",
    "SafetyFilter": "src.safety_filter",
    "SurvivalAnalysisEngine": "src.survival_analysis",
    "ActiveLearningEngine": "src.active_learning",
    "Phi3RAGSummarizer": "src.llm_summarizer",
}


def __getattr__(name: str):
    if name in _LAZY_IMPORTS:
        module = __import__(_LAZY_IMPORTS[name], fromlist=[name])
        return getattr(module, name)
    raise AttributeError(f"module 'src' has no attribute '{name}'")


__all__ = list(_LAZY_IMPORTS.keys())
