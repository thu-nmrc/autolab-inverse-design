PYTHON ?= python3
PROJECT_DIR := $(abspath $(dir $(lastword $(MAKEFILE_LIST))))
DB_PATH ?= $(PROJECT_DIR)/data/system.db
CONFIG_PATH ?= $(PROJECT_DIR)/examples/sample_task.json

.PHONY: install install-api install-dev install-botorch install-boosting test compile check-frontend demo-data serve demo release-check

install:
	$(PYTHON) -m pip install -r requirements.txt

install-api:
	$(PYTHON) -m pip install -r requirements-api.txt

install-dev:
	$(PYTHON) -m pip install -r requirements-dev.txt

install-botorch:
	$(PYTHON) -m pip install -r requirements-botorch.txt

install-boosting:
	$(PYTHON) -m pip install -r requirements-boosting.txt

test:
	$(PYTHON) -m unittest discover -s tests

compile:
	$(PYTHON) -m compileall src

check-frontend:
	node --check src/quant_inverse_system/api/static/demo.js
	node --check src/quant_inverse_system/api/static/dashboard.js
	node --check src/quant_inverse_system/api/static/workspace.js

demo-data:
	mkdir -p data
	$(PYTHON) -m quant_inverse_system.cli simulate-demo \
		--config $(CONFIG_PATH) \
		--db $(DB_PATH) \
		--iterations 2

serve:
	PYTHONPATH=src $(PYTHON) -m uvicorn quant_inverse_system.api.app:create_app --factory --reload

demo: demo-data serve

release-check:
	bash scripts/release_preflight.sh
