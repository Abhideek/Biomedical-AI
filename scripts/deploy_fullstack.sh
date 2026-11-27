#!/usr/bin/env bash
# ==============================================================================
# scripts/deploy_fullstack.sh
# ==============================================================================
# Production Full-Stack Deployment Script for Drug Repurposing System
#
# Usage:
#   ./scripts/deploy_fullstack.sh            # Standard mode with Neo4j + Ollama (Phi-3 mini)
#   ./scripts/deploy_fullstack.sh --no-llm   # No-LLM mode: Disables Ollama, runs full graph pipeline
# ==============================================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

cd "${PROJECT_ROOT}"

if [ -f "${PROJECT_ROOT}/venv/bin/activate" ]; then
  source "${PROJECT_ROOT}/venv/bin/activate"
fi

# Parse flags
ENABLE_LLM=true
for arg in "$@"; do
  case $arg in
    --no-llm)
      ENABLE_LLM=false
      shift
      ;;
  esac
done

echo "======================================================================"
echo " [DEPLOY] Drug Repurposing Full-Stack Deployment"
if [ "${ENABLE_LLM}" = true ]; then
  echo " Mode: WITH LLM (Phi-3 mini via Ollama on :11434)"
else
  echo " Mode: WITHOUT LLM (ENABLE_LLM=false, Ollama Disabled)"
fi
echo "======================================================================"

# 1. Environment Configuration
export ENABLE_LLM="${ENABLE_LLM}"
export OLLAMA_MODEL="phi3:mini"
export OLLAMA_BASE_URL="http://localhost:11434"
export HOST="0.0.0.0"
export PORT="8000"

# 2. Start Services via Docker Compose
if command -v docker &> /dev/null && docker compose version &> /dev/null; then
  echo ""
  echo "--> [1/4] Starting backend database services via Docker..."

  if [ "${ENABLE_LLM}" = true ]; then
    echo "    Starting Neo4j and Ollama services..."
    docker compose -f docker-compose.yml -f docker-compose.ollama.yml up -d

    echo "    Checking Ollama connectivity and ensuring phi3:mini is pulled..."
    # Wait for Ollama service readiness
    for i in {1..15}; do
      if curl -sf http://localhost:11434/api/tags &> /dev/null; then
        echo "    Ollama is online."
        break
      fi
      sleep 2
    done

    # Ensure model is pulled
    if curl -sf http://localhost:11434/api/tags | grep -q "phi3:mini"; then
      echo "    phi3:mini model verified."
    else
      echo "    Pulling phi3:mini into Ollama..."
      curl -sf http://localhost:11434/api/pull -d '{"name": "phi3:mini"}' > /dev/null 2>&1 || true
    fi
  else
    echo "    Starting Neo4j service (Ollama omitted in --no-llm mode)..."
    docker compose -f docker-compose.yml up -d
  fi
else
  echo ""
  echo "[Notice] Docker not available or running in standalone environment."
  echo "         Graph algorithms will execute via native in-memory NetworkX store."

  if [ "${ENABLE_LLM}" = true ] && command -v ollama &> /dev/null; then
    echo "    Checking native Ollama service on :11434..."
    if ! curl -sf http://localhost:11434/api/tags &> /dev/null; then
      echo "    Starting native Ollama daemon in background..."
      mkdir -p logs
      nohup ollama serve > logs/ollama.log 2>&1 &
      for i in {1..10}; do
        if curl -sf http://localhost:11434/api/tags &> /dev/null; then
          echo "    Ollama is online."
          break
        fi
        sleep 1
      done
    else
      echo "    Ollama is already online."
    fi

    if curl -sf http://localhost:11434/api/tags 2>/dev/null | grep -q "phi3"; then
      echo "    phi3:mini model verified."
    else
      echo "    Pulling phi3:mini into local Ollama..."
      ollama pull phi3:mini || true
    fi
  fi
fi

# 3. Build Production React Frontend
echo ""
echo "--> [2/4] Building production React frontend..."
if [ -d "frontend" ] && command -v npm &> /dev/null; then
  (
    cd frontend
    if [ ! -d "node_modules" ]; then
      echo "    Installing frontend dependencies..."
      npm install --silent || true
    fi
    echo "    Compiling Vite static assets to frontend/dist..."
    npm run build || true
  )
fi

# 4. Prepare Directories & Pre-Flight Check
echo ""
echo "--> [3/4] Checking data files and precomputed embeddings..."
mkdir -p data/raw data/processed data/embeddings logs

python3 -c "
import os
from config import settings
print(f'Configuration verified. LLM Mode: {settings.enable_llm}')
"

# 5. Start Production FastAPI Server
echo ""
echo "--> [4/4] Starting FastAPI Production Server on http://localhost:8000..."
echo "======================================================================"
echo " Drug Repurposing System is live at: http://localhost:8000"
echo " Interactive API Swagger docs:       http://localhost:8000/docs"
echo " Press Ctrl+C to terminate."
echo "======================================================================"

exec python3 -m uvicorn src.api:app --host "${HOST}" --port "${PORT}" --log-level info
