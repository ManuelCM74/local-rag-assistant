#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

(
  cd backend
  python -m venv .venv
  source .venv/bin/activate
  pip install -U pip
  pip install -e .
)

(
  cd frontend
  npm install
  npm run build
)
