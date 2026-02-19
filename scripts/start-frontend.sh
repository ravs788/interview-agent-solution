#!/usr/bin/env bash
set -euo pipefail

# Serves the static frontend on http://127.0.0.1:5173/frontend/index.html
# Usage: ./scripts/start-frontend.sh

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${ROOT_DIR}"

python3 -m http.server 5173
