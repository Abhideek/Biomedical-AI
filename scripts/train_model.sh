#!/usr/bin/env bash
# ==============================================================================
# scripts/train_model.sh
# ==============================================================================
# Model Training & Link Prediction Pipeline
#
# Steps:
#   1. Train ComplEx model via PyKEEN (saves data/embeddings/complex_model.pkl)
#   2. Train Relational Graph Convolutional Network (RGCN) + DistMult decoder (saves data/embeddings/rgcn_best.pt)
#   3. Evaluate link prediction performance, Hits@K, MRR, and temporal validation
# ==============================================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

cd "${PROJECT_ROOT}"

if [ -f "${PROJECT_ROOT}/venv/bin/activate" ]; then
  source "${PROJECT_ROOT}/venv/bin/activate"
fi

echo "======================================================================"
echo " [TRAIN] Starting Graph ML Link Prediction Training Pipeline"
echo "======================================================================"

mkdir -p data/embeddings logs/tensorboard

# 1. Train ComplEx
echo ""
echo "--> [Step 1/3] Training ComplEx Knowledge Graph Embedding Model..."
python3 -c "
from src.train_complex import train_complex_pipeline
train_complex_pipeline()
"

# 2. Train RGCN
echo ""
echo "--> [Step 2/3] Training Relational Graph Convolutional Network (RGCN)..."
python3 -c "
from src.train_rgcn import train_rgcn_pipeline
train_rgcn_pipeline()
"

# 3. Comprehensive Evaluation
echo ""
echo "--> [Step 3/3] Running Temporal Validation & ClinicalTrials.gov Concordance..."
python3 -c "
from src.evaluate import run_full_evaluation
run_full_evaluation()
"

echo ""
echo "======================================================================"
echo " [TRAIN] Graph Learning Pipeline Complete! Models saved to data/embeddings/"
echo "======================================================================"
