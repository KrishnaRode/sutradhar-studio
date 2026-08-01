.DEFAULT_GOAL := help
SHELL := /bin/bash

BACKEND := backend
FRONTEND := frontend
PY := $(BACKEND)/.venv/bin/python
UVICORN := $(BACKEND)/.venv/bin/uvicorn

.PHONY: help setup setup-backend setup-frontend dev dev-backend dev-frontend \
        test test-backend test-frontend lint build run clean

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
	 awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-16s\033[0m %s\n", $$1, $$2}'

setup: setup-backend setup-frontend ## Install backend venv + frontend deps

setup-backend: ## Create backend venv and install deps (uv preferred)
	cd $(BACKEND) && (uv venv .venv 2>/dev/null || python3 -m venv .venv) && \
	  (uv pip install -e ".[dev]" 2>/dev/null || .venv/bin/pip install -e ".[dev]")

setup-frontend: ## Install frontend dependencies
	cd $(FRONTEND) && npm install

dev: ## Run backend (:8000) and frontend (:3000) together
	@echo "Starting Sutradhar Studio — backend :8000, frontend :3000"
	@$(MAKE) -j2 dev-backend dev-frontend

dev-backend: ## Run FastAPI with reload
	cd $(BACKEND) && .venv/bin/uvicorn app.main:app --reload --port 8000

dev-frontend: ## Run Next.js dev server
	cd $(FRONTEND) && npm run dev

test: test-backend ## Run backend test suite

test-backend: ## Run pytest
	cd $(BACKEND) && .venv/bin/pytest -q

test-frontend: ## Run frontend unit tests
	cd $(FRONTEND) && npm test --silent

lint: ## Ruff + tsc
	cd $(BACKEND) && .venv/bin/ruff check app && .venv/bin/ruff format --check app
	cd $(FRONTEND) && npm run lint

build: ## Build the frontend for production
	cd $(FRONTEND) && npm run build

run: dev ## Alias for dev

clean: ## Remove caches and build artifacts
	rm -rf $(BACKEND)/.venv $(BACKEND)/.pytest_cache $(BACKEND)/.ruff_cache
	rm -rf $(FRONTEND)/node_modules $(FRONTEND)/.next
