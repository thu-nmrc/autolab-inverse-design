#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
DB_PATH="${DB_PATH:-$ROOT_DIR/data/system.db}"
CONFIG_PATH="${CONFIG_PATH:-$ROOT_DIR/examples/sample_task.json}"
ITERATIONS="${ITERATIONS:-2}"

mkdir -p "$ROOT_DIR/data"

python3 -m quant_inverse_system.cli simulate-demo \
  --config "$CONFIG_PATH" \
  --db "$DB_PATH" \
  --iterations "$ITERATIONS"
