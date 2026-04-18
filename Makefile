.PHONY: help install install-dev test test-unit lint format typecheck deploy deploy-prod remove logs

STAGE ?= dev
REGION ?= us-east-1
PYTHON ?= python3.12

help:
	@echo "Usage: make <target> [STAGE=dev|prod] [REGION=us-east-1]"
	@echo ""
	@echo "Setup"
	@echo "  install       Install production dependencies"
	@echo "  install-dev   Install all dependencies including dev/test tools"
	@echo ""
	@echo "Quality"
	@echo "  test          Run full test suite"
	@echo "  test-unit     Run only @pytest.mark.unittest tests"
	@echo "  lint          Run black in check mode"
	@echo "  format        Auto-format code with black"
	@echo "  typecheck     Run mypy type checker"
	@echo ""
	@echo "Deploy (requires AWS credentials)"
	@echo "  deploy        Deploy to STAGE (default: dev)"
	@echo "  deploy-prod   Deploy to prod (requires explicit confirmation)"
	@echo "  remove        Tear down the STAGE stack"
	@echo "  logs          Tail logs for a function (FUNCTION=<name>)"

# ── Setup ────────────────────────────────────────────────────────────────────

install:
	pip install --no-cache-dir -r requirements.txt

install-dev:
	pip install --no-cache-dir -r requirements-dev.txt

# ── Quality ──────────────────────────────────────────────────────────────────

test:
	PYTHONPATH=. pytest tests/ -v

test-unit:
	PYTHONPATH=. pytest tests/ -v -m unittest

lint:
	black --check src/ tests/

format:
	black src/ tests/

typecheck:
	mypy src/ --ignore-missing-imports

# ── Deploy ───────────────────────────────────────────────────────────────────

deploy:
	serverless deploy --stage $(STAGE) --region $(REGION) --verbose

deploy-prod:
	@echo "Deploying to PRODUCTION. Press Ctrl+C within 5s to abort..."
	@sleep 5
	serverless deploy --stage prod --region $(REGION) --verbose

remove:
	serverless remove --stage $(STAGE) --region $(REGION) --verbose

logs:
	@test -n "$(FUNCTION)" || (echo "Usage: make logs FUNCTION=<function-name>"; exit 1)
	serverless logs -f $(FUNCTION) --stage $(STAGE) --region $(REGION) --tail
