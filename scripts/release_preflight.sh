#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"

cd "$ROOT_DIR"

echo "[1/6] checking for hard-coded local absolute paths"
if rg -n '/Users/gsdata/quant-inverse-system|/Users/gsdata/' \
  README.md DEMO_GUIDE.md REQUIREMENTS.md CONTRIBUTING.md CURRENT_LIMITS.md FAQ.md \
  ALGORITHM.md RELEASE_NOTES_v0.1.0.md ARCHITECTURE.md USAGE_GUIDE.md \
  ROADMAP.md POSITIONING.md SECURITY.md CHANGELOG.md \
  Makefile src; then
  echo "Found hard-coded local absolute paths."
  exit 1
fi

echo "[2/6] checking documentation links"
python3 - <<'PY'
import os, re, sys

files = [
    "README.md",
    "ARCHITECTURE.md",
    "USAGE_GUIDE.md",
    "CONTRIBUTING.md",
    "DEMO_GUIDE.md",
    "FAQ.md",
    "CURRENT_LIMITS.md",
    "ALGORITHM.md",
    "ROADMAP.md",
    "POSITIONING.md",
    "SECURITY.md",
    "CHANGELOG.md",
    "RELEASE_CHECKLIST.md",
    "RELEASE_NOTES_v0.1.0.md",
]
pattern = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
missing = []
for path in files:
    text = open(path, "r", encoding="utf-8").read()
    for match in pattern.finditer(text):
        target = match.group(1)
        if target.startswith(("http://", "https://", "#", "mailto:")):
            continue
        if not os.path.exists(target):
            missing.append((path, target))
if missing:
    for path, target in missing:
        print(f"{path} -> {target}")
    sys.exit(1)
print("documentation links OK")
PY

echo "[3/6] checking local release hygiene"
python3 - <<'PY'
from pathlib import Path

root = Path(".")
warn_paths = [
    root / "catboost_info",
    root / ".DS_Store",
    root / "src" / ".DS_Store",
    root / "src" / "quant_inverse_system" / ".DS_Store",
    root / "deliverables" / ".DS_Store",
    root / "src" / "quant_inverse_system.egg-info",
]
present = [path for path in warn_paths if path.exists()]
if present:
    print("warning: local runtime/build artifacts detected (safe if ignored, but do not publish them):")
    for path in present:
        print(f"  - {path}")
else:
    print("release hygiene OK")
PY

echo "[4/6] running unit tests"
python3 -m unittest discover -s tests

echo "[5/6] compiling source"
python3 -m compileall src

echo "[6/6] checking frontend syntax"
node --check src/quant_inverse_system/api/static/dashboard.js
node --check src/quant_inverse_system/api/static/demo.js

echo "release preflight OK"
