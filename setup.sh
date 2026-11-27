#!/usr/bin/env bash
# ==============================================================
# Drug Repurposing Project — Setup Script
# ==============================================================
# Usage: bash setup.sh [--skip-frontend] [--skip-python]
# ==============================================================

set -euo pipefail

# ── Colors ────────────────────────────────────────────────────
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
BOLD='\033[1m'
NC='\033[0m' # No Color

# ── Helpers ───────────────────────────────────────────────────
log()     { echo -e "${CYAN}[DRP]${NC} $1"; }
success() { echo -e "${GREEN}[✓]${NC}  $1"; }
warn()    { echo -e "${YELLOW}[⚠]${NC}  $1"; }
error()   { echo -e "${RED}[✗]${NC}  $1" >&2; }
header()  { echo -e "\n${BOLD}${BLUE}══════════════════════════════════════${NC}"; echo -e "${BOLD}${BLUE}  $1${NC}"; echo -e "${BOLD}${BLUE}══════════════════════════════════════${NC}\n"; }
step()    { echo -e "${BOLD}→ $1${NC}"; }

# ── Argument parsing ──────────────────────────────────────────
SKIP_FRONTEND=false
SKIP_PYTHON=false
SKIP_DOCKER_CHECK=false

for arg in "$@"; do
  case $arg in
    --skip-frontend) SKIP_FRONTEND=true ;;
    --skip-python)   SKIP_PYTHON=true ;;
    --skip-docker)   SKIP_DOCKER_CHECK=true ;;
    --help|-h)
      echo "Usage: bash setup.sh [OPTIONS]"
      echo "Options:"
      echo "  --skip-frontend   Skip Node.js / npm frontend setup"
      echo "  --skip-python     Skip Python venv + requirements install"
      echo "  --skip-docker     Skip Docker prerequisite check"
      exit 0
      ;;
  esac
done

# ── Project root ──────────────────────────────────────────────
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_ROOT="$SCRIPT_DIR"

# ══════════════════════════════════════════════════════════════
header "Drug Repurposing Project — Setup"
# ══════════════════════════════════════════════════════════════

log "Project root: $PROJECT_ROOT"
echo ""

# ══════════════════════════════════════════════════════════════
# STEP 1 — Verify prerequisites
# ══════════════════════════════════════════════════════════════
header "Step 1: Prerequisite Check"

# Python
step "Checking Python 3.11+..."
if ! command -v python3 &>/dev/null; then
  error "Python 3 not found. Install Python 3.11+ from https://python.org"
  exit 1
fi
PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
PYTHON_MAJOR=$(echo "$PYTHON_VERSION" | cut -d. -f1)
PYTHON_MINOR=$(echo "$PYTHON_VERSION" | cut -d. -f2)
if [ "$PYTHON_MAJOR" -lt 3 ] || { [ "$PYTHON_MAJOR" -eq 3 ] && [ "$PYTHON_MINOR" -lt 11 ]; }; then
  error "Python 3.11+ required. Found: Python $PYTHON_VERSION"
  exit 1
fi
success "Python $PYTHON_VERSION"

# Node.js
if [ "$SKIP_FRONTEND" = false ]; then
  step "Checking Node.js 20+..."
  if ! command -v node &>/dev/null; then
    error "Node.js not found. Install from https://nodejs.org"
    exit 1
  fi
  NODE_VERSION=$(node --version | sed 's/v//')
  NODE_MAJOR=$(echo "$NODE_VERSION" | cut -d. -f1)
  if [ "$NODE_MAJOR" -lt 20 ]; then
    warn "Node.js 20+ recommended. Found: Node.js $NODE_VERSION"
  else
    success "Node.js $NODE_VERSION"
  fi

  # npm
  step "Checking npm..."
  if ! command -v npm &>/dev/null; then
    error "npm not found. It should come with Node.js."
    exit 1
  fi
  success "npm $(npm --version)"
fi

# Docker
if [ "$SKIP_DOCKER_CHECK" = false ]; then
  step "Checking Docker..."
  if ! command -v docker &>/dev/null; then
    warn "Docker not found. You can still run the backend without Docker."
    warn "Install Docker from https://docker.com for full stack support."
  else
    success "Docker $(docker --version | awk '{print $3}' | tr -d ',')"
  fi

  step "Checking Docker Compose..."
  if docker compose version &>/dev/null 2>&1; then
    success "Docker Compose $(docker compose version --short 2>/dev/null || echo 'available')"
  elif command -v docker-compose &>/dev/null; then
    success "docker-compose $(docker-compose --version | awk '{print $3}' | tr -d ',')"
  else
    warn "Docker Compose not found. Install it with Docker Desktop."
  fi
fi

# Git
step "Checking Git..."
if ! command -v git &>/dev/null; then
  warn "Git not found. Version control will not be available."
else
  success "Git $(git --version | awk '{print $3}')"
fi

echo ""

# ══════════════════════════════════════════════════════════════
# STEP 2 — Create directory structure
# ══════════════════════════════════════════════════════════════
header "Step 2: Directory Structure"

step "Creating project directories..."
DIRS=(
  "$PROJECT_ROOT/data/raw"
  "$PROJECT_ROOT/data/processed"
  "$PROJECT_ROOT/data/embeddings"
  "$PROJECT_ROOT/src/api"
  "$PROJECT_ROOT/src/core"
  "$PROJECT_ROOT/src/kg"
  "$PROJECT_ROOT/src/models"
  "$PROJECT_ROOT/src/nlp"
  "$PROJECT_ROOT/src/safety"
  "$PROJECT_ROOT/src/survival"
  "$PROJECT_ROOT/src/active_learning"
  "$PROJECT_ROOT/src/etl"
  "$PROJECT_ROOT/scripts"
  "$PROJECT_ROOT/notebooks"
  "$PROJECT_ROOT/tests/unit"
  "$PROJECT_ROOT/tests/integration"
  "$PROJECT_ROOT/models/complex_checkpoint"
  "$PROJECT_ROOT/models/rgcn"
  "$PROJECT_ROOT/models/biobert_cache"
  "$PROJECT_ROOT/logs"
)

for dir in "${DIRS[@]}"; do
  mkdir -p "$dir"
done

# Create .gitkeep files for empty dirs
for dir in "$PROJECT_ROOT/data/raw" "$PROJECT_ROOT/data/embeddings" \
           "$PROJECT_ROOT/models/complex_checkpoint" "$PROJECT_ROOT/logs"; do
  touch "$dir/.gitkeep"
done

success "Directory structure created"
echo ""

# ══════════════════════════════════════════════════════════════
# STEP 3 — Environment file
# ══════════════════════════════════════════════════════════════
header "Step 3: Environment Configuration"

if [ -f "$PROJECT_ROOT/.env" ]; then
  warn ".env already exists — skipping copy to avoid overwriting your config."
  log  "To reset: cp .env.example .env"
else
  if [ -f "$PROJECT_ROOT/.env.example" ]; then
    cp "$PROJECT_ROOT/.env.example" "$PROJECT_ROOT/.env"
    success ".env created from .env.example"
    log "  → Edit .env to configure Neo4j password, NCBI API key, etc."
  else
    warn ".env.example not found — skipping."
  fi
fi
echo ""

# ══════════════════════════════════════════════════════════════
# STEP 4 — Python virtual environment
# ══════════════════════════════════════════════════════════════
if [ "$SKIP_PYTHON" = false ]; then
  header "Step 4: Python Environment"

  VENV_DIR="$PROJECT_ROOT/.venv"

  step "Creating Python virtual environment at .venv ..."
  if [ -d "$VENV_DIR" ]; then
    warn "Virtual environment already exists at .venv — skipping creation."
  else
    python3 -m venv "$VENV_DIR"
    success "Virtual environment created"
  fi

  # Activate
  source "$VENV_DIR/bin/activate"
  success "Virtual environment activated"

  step "Upgrading pip..."
  pip install --quiet --upgrade pip setuptools wheel
  success "pip upgraded"

  step "Installing Python dependencies from requirements.txt..."
  if [ -f "$PROJECT_ROOT/requirements.txt" ]; then
    pip install -r "$PROJECT_ROOT/requirements.txt" 2>&1 | tail -5
    success "Python dependencies installed"
  else
    warn "requirements.txt not found — skipping."
  fi

  # SciSpacy model
  step "Installing SciSpacy language model (en_core_sci_lg)..."
  if python3 -c "import spacy; spacy.load('en_core_sci_lg')" 2>/dev/null; then
    success "en_core_sci_lg already installed"
  else
    log "Downloading en_core_sci_lg model (~800MB)..."
    pip install --quiet \
      https://s3-us-west-2.amazonaws.com/ai2-s3-scispacy/releases/v0.5.4/en_core_sci_lg-0.5.4.tar.gz \
      || warn "SciSpacy model install failed. Install manually if needed."
    success "SciSpacy model installed"
  fi

  echo ""
fi

# ══════════════════════════════════════════════════════════════
# STEP 5 — Frontend setup
# ══════════════════════════════════════════════════════════════
if [ "$SKIP_FRONTEND" = false ]; then
  header "Step 5: Frontend Setup"

  FRONTEND_DIR="$PROJECT_ROOT/frontend"

  if [ ! -d "$FRONTEND_DIR" ]; then
    warn "frontend/ directory not found — skipping frontend setup."
  else
    step "Installing frontend dependencies with npm..."
    cd "$FRONTEND_DIR"
    npm install --silent
    success "Frontend dependencies installed"
    cd "$PROJECT_ROOT"

    # Create Vite config if not present
    if [ ! -f "$FRONTEND_DIR/vite.config.ts" ]; then
      log "Creating vite.config.ts..."
      cat > "$FRONTEND_DIR/vite.config.ts" << 'VITE_EOF'
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import path from 'path'

export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
    },
  },
  server: {
    host: '0.0.0.0',
    port: 5173,
    proxy: {
      '/api': {
        target: process.env.VITE_API_BASE_URL || 'http://localhost:8000',
        changeOrigin: true,
      },
      '/ws': {
        target: process.env.VITE_WS_BASE_URL || 'ws://localhost:8000',
        ws: true,
      },
    },
  },
  build: {
    outDir: 'dist',
    sourcemap: false,
    rollupOptions: {
      output: {
        manualChunks: {
          'react-vendor': ['react', 'react-dom', 'react-router-dom'],
          'three-vendor': ['three', '@react-three/fiber', '@react-three/drei'],
          'chart-vendor': ['recharts', 'framer-motion'],
          'query-vendor': ['@tanstack/react-query'],
        },
      },
    },
  },
})
VITE_EOF
      success "vite.config.ts created"
    fi

    # Create tsconfig.json if not present
    if [ ! -f "$FRONTEND_DIR/tsconfig.json" ]; then
      log "Creating tsconfig.json..."
      cat > "$FRONTEND_DIR/tsconfig.json" << 'TS_EOF'
{
  "compilerOptions": {
    "target": "ES2020",
    "useDefineForClassFields": true,
    "lib": ["ES2020", "DOM", "DOM.Iterable"],
    "module": "ESNext",
    "skipLibCheck": true,
    "moduleResolution": "bundler",
    "allowImportingTsExtensions": true,
    "resolveJsonModule": true,
    "isolatedModules": true,
    "noEmit": true,
    "jsx": "react-jsx",
    "strict": true,
    "noUnusedLocals": false,
    "noUnusedParameters": false,
    "noFallthroughCasesInSwitch": true,
    "baseUrl": ".",
    "paths": {
      "@/*": ["./src/*"]
    }
  },
  "include": ["src"],
  "references": [{ "path": "./tsconfig.node.json" }]
}
TS_EOF
      success "tsconfig.json created"
    fi

    # Create postcss.config.js if not present
    if [ ! -f "$FRONTEND_DIR/postcss.config.js" ]; then
      cat > "$FRONTEND_DIR/postcss.config.js" << 'PC_EOF'
export default {
  plugins: {
    tailwindcss: {},
    autoprefixer: {},
  },
}
PC_EOF
      success "postcss.config.js created"
    fi

    # Create index.html if not present
    if [ ! -f "$FRONTEND_DIR/index.html" ]; then
      cat > "$FRONTEND_DIR/index.html" << 'HTML_EOF'
<!DOCTYPE html>
<html lang="en" data-theme="dark">
  <head>
    <meta charset="UTF-8" />
    <link rel="icon" type="image/svg+xml" href="/favicon.svg" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <meta name="description" content="Drug Repurposing System — Biomedical AI Research Platform" />
    <meta name="theme-color" content="#080D1A" />
    <title>Drug Repurposing System</title>
    <link rel="preconnect" href="https://fonts.googleapis.com" />
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
    <link
      href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800;900&family=JetBrains+Mono:wght@400;500;600&display=swap"
      rel="stylesheet"
    />
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.tsx"></script>
  </body>
</html>
HTML_EOF
      success "index.html created"
    fi
  fi
  echo ""
fi

# ══════════════════════════════════════════════════════════════
# STEP 6 — Data pipeline scripts
# ══════════════════════════════════════════════════════════════
header "Step 6: Data Pipeline Initialization"

step "Checking for DRKG data..."
if [ -f "$PROJECT_ROOT/data/raw/drkg.tsv" ]; then
  success "DRKG data found."
else
  log "DRKG data not found. Run the data pipeline after setup:"
  log "  python scripts/01_download_drkg.py"
  log "  python scripts/02_build_entity_mapping.py"
  log "  python scripts/03_preprocess_edges.py"
fi
echo ""

# ══════════════════════════════════════════════════════════════
# STEP 7 — Ollama check
# ══════════════════════════════════════════════════════════════
header "Step 7: Ollama / Phi-3 mini"

step "Checking for Ollama..."
if command -v ollama &>/dev/null; then
  success "Ollama is installed: $(ollama --version 2>/dev/null || echo 'version unknown')"
  step "Checking for phi3:mini model..."
  if ollama list 2>/dev/null | grep -q "phi3:mini"; then
    success "phi3:mini is already pulled"
  else
    log "phi3:mini not yet pulled. Run:"
    log "  ollama pull phi3:mini"
    log "Or use Docker Compose:"
    log "  docker compose -f docker-compose.ollama.yml up -d"
  fi
else
  warn "Ollama not found locally."
  log "Option A — Install locally: https://ollama.ai/download"
  log "Option B — Use Docker:     docker compose -f docker-compose.ollama.yml up -d"
fi
echo ""

# ══════════════════════════════════════════════════════════════
# FINAL SUMMARY
# ══════════════════════════════════════════════════════════════
header "Setup Complete 🎉"

echo -e "${BOLD}Next steps:${NC}"
echo ""
echo -e "  ${CYAN}1. Configure environment:${NC}"
echo "     nano .env"
echo ""
echo -e "  ${CYAN}2. Start Neo4j:${NC}"
echo "     docker compose up -d neo4j"
echo ""
echo -e "  ${CYAN}3. Start Ollama (Phi-3 mini):${NC}"
echo "     docker compose -f docker-compose.ollama.yml up -d"
echo "     docker compose -f docker-compose.ollama.yml exec ollama ollama pull phi3:mini"
echo ""
echo -e "  ${CYAN}4. Run data pipeline:${NC}"
echo "     source .venv/bin/activate"
echo "     python scripts/01_download_drkg.py"
echo "     python scripts/02_build_entity_mapping.py"
echo "     python scripts/03_preprocess_edges.py"
echo ""
echo -e "  ${CYAN}5. Start backend:${NC}"
echo "     source .venv/bin/activate"
echo "     uvicorn src.api.main:app --reload --port 8000"
echo ""
echo -e "  ${CYAN}6. Start frontend:${NC}"
echo "     cd frontend && npm run dev"
echo ""
echo -e "  ${CYAN}7. Open browser:${NC}"
echo "     http://localhost:5173"
echo ""
success "Drug Repurposing System is ready to run."
echo ""
