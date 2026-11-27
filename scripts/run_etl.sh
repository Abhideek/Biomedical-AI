#!/usr/bin/env bash
# ==============================================================================
# scripts/run_etl.sh
# ==============================================================================
# End-to-end Biomedical Data Extraction, Entity Resolution & Knowledge Graph ETL
#
# Steps:
#   1. Ingest raw biomedical data from 8 configured adapters (DrugBank, SIDER, etc.)
#   2. Resolve entities, synonyms, and UMLS mappings (generates entity_mapping.csv)
#   3. Construct NetworkX MultiDiGraph, extract ECFP6 & GO features, export triples.tsv
#   4. Sync nodes and edges to Neo4j database if running
# ==============================================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

cd "${PROJECT_ROOT}"

if [ -f "${PROJECT_ROOT}/venv/bin/activate" ]; then
  source "${PROJECT_ROOT}/venv/bin/activate"
fi

echo "======================================================================"
echo " [ETL] Starting Biomedical Knowledge Graph Data Pipeline"
echo "======================================================================"

# Ensure directories exist
mkdir -p data/raw data/processed data/embeddings logs

# 1. Ingest Datasets
echo ""
echo "--> [Step 1/4] Ingesting multi-omics biomedical relationships..."
python3 -c "
from src.data_loader import run_data_ingestion
run_data_ingestion()
"

# 2. Entity Resolution
echo ""
echo "--> [Step 2/4] Running Entity Resolution & Normalization..."
python3 -c "
from src.entity_resolution import EntityResolver
resolver = EntityResolver()
mapping_df = resolver.create_mapping_table()
print(f'Entity resolution complete: {len(mapping_df)} entities mapped to data/processed/entity_mapping.csv')
"

# 3. Knowledge Graph Construction
echo ""
echo "--> [Step 3/4] Building MultiDiGraph & Computing Molecular/GO Embeddings..."
python3 -c "
from src.graph_builder import BiomedicalGraphBuilder
builder = BiomedicalGraphBuilder()
builder.build_graph()
builder.export_triples()
builder.compute_node_features()
print('Graph construction complete. Triples & features exported.')
"

# 4. Neo4j Synchronization (Optional / if container active)
echo ""
echo "--> [Step 4/4] Checking Neo4j Graph Database Synchronization..."
python3 -c "
import os
from src.neo4j_client import Neo4jClient
try:
    client = Neo4jClient()
    connected = client.connect()
    if connected:
        print('Connected to Neo4j successfully. Syncing knowledge graph...')
        client.sync_from_triples()
        client.close()
    else:
        print('Neo4j not reachable. In-memory NetworkX graph will serve as primary graph store.')
except Exception as e:
    print(f'Neo4j sync skipped ({e}). Continuing with in-memory graph store.')
"

echo ""
echo "======================================================================"
echo " [ETL] Biomedical Pipeline Complete! Triples & Mappings Ready."
echo "======================================================================"
