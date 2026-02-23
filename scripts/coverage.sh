#!/usr/bin/env bash
set -euo pipefail

# Generates a coverage summary document at docs/coverage.txt
# and an HTML report in htmlcov/ (not intended to be committed).
#
# Usage:
#   ./scripts/coverage.sh

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${ROOT_DIR}"

if [ ! -d ".venv" ]; then
  echo "[coverage] .venv not found. Create it first: python -m venv .venv"
  exit 1
fi

# shellcheck disable=SC1091
source .venv/bin/activate

mkdir -p docs

coverage run -m pytest
coverage report -m > docs/coverage.txt
coverage html

echo "[coverage] Wrote docs/coverage.txt"
echo "[coverage] Wrote htmlcov/index.html"
