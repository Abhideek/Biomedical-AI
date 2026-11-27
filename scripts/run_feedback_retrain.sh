#!/usr/bin/env bash
# ==============================================================================
# scripts/run_feedback_retrain.sh
# ==============================================================================
# Active Learning Feedback Processing & Model Weight Retraining Script
#
# Steps:
#   1. Query un-processed expert feedback records from SQLite
#   2. Compute consensus statistics, uncertainty scores, and precision rates
#   3. Trigger fine-tuning cycle for RGCN link prediction decoder weights
#   4. Record retrain event and reset active learning threshold counter
# ==============================================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

cd "${PROJECT_ROOT}"

if [ -f "${PROJECT_ROOT}/venv/bin/activate" ]; then
  source "${PROJECT_ROOT}/venv/bin/activate"
fi

echo "======================================================================"
echo " [RETRAIN] Starting Active Learning Human-in-the-Loop Retraining"
echo "======================================================================"

python3 -c "
import sys
from src.active_learning import ActiveLearningEngine

engine = ActiveLearningEngine()
stats = engine.calculate_feedback_statistics()

print(f'Total feedback collected : {stats.get(\"total_feedback\", 0)}')
print(f'Plausible consensus rate : {stats.get(\"precision_rate\", 0):.2%}')
print(f'Unprocessed evaluations  : {stats.get(\"unprocessed_feedback\", 0)} / {stats.get(\"retrain_threshold\", 50)}')

if stats.get('unprocessed_feedback', 0) >= 1:
    print('\n--> Triggering GNN model weight update from expert ratings...')
    result = engine.trigger_retraining(force=True)
    print(f'Retraining completed: {result.get(\"message\", \"Success\")}')
else:
    print('\n[Notice] Feedback queue is currently empty. Awaiting new clinical ratings.')
"

echo "======================================================================"
echo " [RETRAIN] Active learning cycle complete."
echo "======================================================================"
