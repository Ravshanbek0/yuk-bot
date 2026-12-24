# Single command interface for the web project. Run from this folder.
#
# Recipes stay portable on purpose: they work in cmd.exe, PowerShell and sh, so
# no pipes, no grep/awk, no shell conditionals. Everything real happens in
# Docker Compose, which is why a clean clone needs only Docker and make.

COMPOSE := docker compose
.DEFAULT_GOAL := help

define HELP
Live Freight Map. Usage: make <target>

  dev            Build and start everything in the foreground (http://localhost:5180)
  up             Same, but detached; returns when all services are healthy
  down           Stop the stack, keep the data
  clean          Stop the stack and delete the database volume
  logs           Follow the logs
  ps             Show service state
  smoke          Prove browser proxy, API, database, Redis and Celery are wired together
  seed           Fill the database with the demo dataset (does nothing if already filled)
  reset-demo     Delete the demo loads and rebuild them relative to now

  test           Backend and frontend tests
  lint           Ruff, mypy, ESLint, Prettier, tsc
  format         Rewrite code to the project style
  schema         Regenerate openapi/schema.yaml from the backend
  types          Regenerate the TypeScript API types from the schema
endef

.PHONY: help dev up down clean logs ps smoke seed reset-demo test test-backend test-frontend \
        lint lint-backend lint-frontend format schema types

help:
	$(info $(HELP))

dev:
	$(COMPOSE) up --build

up:
	$(COMPOSE) up --build --detach --wait

down:
	$(COMPOSE) down

clean:
	$(COMPOSE) down --volumes --remove-orphans

logs:
	$(COMPOSE) logs --follow --tail=100

ps:
	$(COMPOSE) ps

smoke:
	curl --fail --silent --show-error http://localhost:8100/api/v1/health
	curl --fail --silent --show-error http://localhost:5180/api/v1/health
	$(COMPOSE) exec -T backend python manage.py shell -c "from apps.core.tasks import ping; print('celery:', ping.delay().get(timeout=15))"

seed: up
	$(COMPOSE) exec -T backend python manage.py seed_demo

reset-demo: up
	$(COMPOSE) exec -T backend python manage.py seed_demo --reset

test: test-backend test-frontend

test-backend:
	$(COMPOSE) run --rm backend pytest --ds=config.settings.test

test-frontend:
	$(COMPOSE) run --rm --no-deps frontend sh -c "sh docker-install.sh && npm test"

lint: lint-backend lint-frontend

lint-backend:
	$(COMPOSE) run --rm --no-deps backend sh -c "ruff check . && ruff format --check . && mypy ."

lint-frontend:
	$(COMPOSE) run --rm --no-deps frontend sh -c "sh docker-install.sh && npm run lint && npm run typecheck && npm run format:check"

format:
	$(COMPOSE) run --rm --no-deps backend sh -c "ruff check --fix . && ruff format ."
	$(COMPOSE) run --rm --no-deps frontend sh -c "sh docker-install.sh && npm run format"

schema:
	$(COMPOSE) run --rm --no-deps backend python manage.py spectacular --file /openapi/schema.yaml --validate --fail-on-warn

types: schema
	$(COMPOSE) run --rm --no-deps frontend sh -c "sh docker-install.sh && npm run types"
