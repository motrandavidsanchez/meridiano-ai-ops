# Comandos del proyecto. `make help` lista los disponibles.
SHELL := /bin/bash
.DEFAULT_GOAL := help

COMPOSE := docker compose --env-file .env -f deploy/compose/docker-compose.yml

# Exporta las variables de .env a los comandos que corren en el host (tests, seed).
-include .env
export

.env:
	cp .env.example .env
	@echo "Creado .env a partir de .env.example"

.PHONY: help
help: ## Lista los comandos
	@grep -hE '^[a-z-]+:.*## ' Makefile | awk -F':.*## ' '{printf "  make %-10s %s\n", $$1, $$2}'

.PHONY: install
install: ## Instala dependencias de Python con uv
	uv sync --all-packages

.PHONY: lint
lint: ## Lint y formato con ruff
	uv run ruff check .
	uv run ruff format --check .

.PHONY: up
up: .env ## Levanta la base (ParadeDB) y aplica migraciones
	$(COMPOSE) up -d --wait db
	$(MAKE) migrate

.PHONY: migrate
migrate: ## Aplica las migraciones SQL pendientes
	uv run python -m search_api.migrate

.PHONY: down
down: ## Detiene los contenedores (conserva los datos)
	$(COMPOSE) down

.PHONY: reset
reset: ## Borra la base y la vuelve a crear desde cero
	$(COMPOSE) down -v
	$(MAKE) up

.PHONY: psql
psql: ## Abre psql como administrador
	$(COMPOSE) exec db psql -U $(POSTGRES_ADMIN_USER) -d $(POSTGRES_DB)

.PHONY: test
test: .env ## Corre los tests (requiere `make up`)
	uv run pytest

.PHONY: corpus
corpus: .env ## Genera los PDFs sintéticos en data/synthetic/output (en contenedor)
	mkdir -p data/synthetic/output
	$(COMPOSE) run --rm --build --user $$(id -u):$$(id -g) corpus

.PHONY: seed
seed: corpus ## Genera el corpus y carga los documentos en la base
	uv run python -m search_api.seed data/synthetic/output
