#!/usr/bin/env bash
set -euo pipefail

# Starts the FastAPI backend on http://127.0.0.1:8000
# Usage: ./scripts/start-backend.sh

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${ROOT_DIR}"

if [ ! -d ".venv" ]; then
  echo "[start-backend] .venv not found. Create it first: python -m venv .venv"
  exit 1
fi

# shellcheck disable=SC1091
source .venv/bin/activate

python -m uvicorn backend.app:app --reload --port 8000
