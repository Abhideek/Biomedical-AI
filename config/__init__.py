"""
config/__init__.py

Exports a singleton Settings object loaded from config.yaml + .env.
Usage anywhere in the project:

    from config import settings, cfg
    print(settings.neo4j_uri)      # pydantic-settings (env-driven)
    print(cfg["llm"]["model_primary"])  # raw YAML dict
"""

from __future__ import annotations

from .config_loader import Settings, get_settings, load_yaml_config

settings = get_settings()
cfg = load_yaml_config()

__all__ = ["settings", "cfg", "Settings", "get_settings", "load_yaml_config"]
