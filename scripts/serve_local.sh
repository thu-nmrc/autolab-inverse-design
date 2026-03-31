#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
PORT="${PORT:-8000}"

cd "$ROOT_DIR"
PYTHONPATH=src python3 -m uvicorn quant_inverse_system.api.app:create_app --factory --reload --port "$PORT"
