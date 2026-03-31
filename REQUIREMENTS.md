# Requirements Guide

## Python

- Python `>=3.9`

## Install Profiles

### 1. Core engine only

Use when you only need CLI, storage, task orchestration, the builtin optimizer, and the default model-zoo path.

```bash
cd /path/to/quant-inverse-system
python3 -m pip install -r requirements.txt
```

### 2. Demo / API / dashboard

Use when you want to run the FastAPI service, `/demo`, and `/dashboard`.

```bash
cd /path/to/quant-inverse-system
python3 -m pip install -r requirements-api.txt
```

Then start:

```bash
cd /path/to/quant-inverse-system
PYTHONPATH=src python3 -m uvicorn quant_inverse_system.api.app:create_app --factory --reload
```

Open:

- `http://127.0.0.1:8000/demo`
- `http://127.0.0.1:8000/dashboard`

### 3. Dev / CI / full local validation

Use when you want the dependency set that matches repository validation and GitHub CI.

```bash
cd /path/to/quant-inverse-system
python3 -m pip install -r requirements-dev.txt
```

This is the recommended baseline for contributors because the default test path assumes the core `scikit-learn`-backed model zoo is available.

### 4. Real BoTorch backend

Use when you want the `optimizer_backend="botorch"` path to run real Bayesian Optimization instead of builtin fallback.

```bash
cd /path/to/quant-inverse-system
python3 -m pip install -r requirements-api.txt
python3 -m pip install -r requirements-botorch.txt
```

### 5. Industrial boosting models

Use when you want the optional model zoo entries below to become available:

- `xgb_regressor`
- `lightgbm_regressor`
- `catboost_regressor`

```bash
cd /path/to/quant-inverse-system
python3 -m pip install -r requirements-boosting.txt
```

These models are optional. Without the extra dependencies, they remain visible in `/system/models` and the dashboard model catalog, but will be marked as unavailable and rejected from explicit `model_zoo` validation.
In the current workspace snapshot, `xgb_regressor`, `lightgbm_regressor`, and `catboost_regressor` are all available. On a fresh macOS setup, install `libomp` first and then install `requirements-boosting.txt`.

Recommended macOS sequence:

```bash
brew install libomp
cd /path/to/quant-inverse-system
python3 -m pip install -r requirements-boosting.txt
```

## Dependency Layers

- `requirements.txt`
  Core package install via `pyproject.toml` (`numpy + scikit-learn`)
- `requirements-api.txt`
  Core package + FastAPI + Uvicorn for service, demo page, and dashboard
- `requirements-dev.txt`
  Core + API + development/test extras used by CI
- `requirements-botorch.txt`
  Optional BO stack: `torch`, `gpytorch`, `linear-operator`, `botorch`
- `requirements-boosting.txt`
  Optional industrial boosting stack: `xgboost`, `lightgbm`, `catboost`

## Notes

- `ax-platform` is not required for the current production path.
- If you only want the demo page and dashboard, `requirements-api.txt` is enough.
- If you want to run the repository's default test path, use `requirements-dev.txt`.
- If you want the strongest optimization demo, also install `requirements-botorch.txt`.
- If you want the richest tree/boosting model zoo, also install `requirements-boosting.txt`. On a fresh macOS setup, install `libomp` first.
- You can also use `make install-boosting` after `libomp` is installed.
