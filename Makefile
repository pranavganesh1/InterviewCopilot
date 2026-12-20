.DEFAULT_GOAL := test
SHELL := /bin/bash
COMPOSE := docker compose -f "$(CURDIR)/infra/docker-compose.yml"

.PHONY: test test-backend test-frontend lint fmt dev-up dev-down migrate doctor counts docs-check help

# The default: required infra only, test DB migrated, pytest.
test test-backend:
	KEEP_INFRA=$(KEEP_INFRA) USE_TESTCONTAINERS=$(USE_TESTCONTAINERS) WAIT_TIMEOUT=$(WAIT_TIMEOUT) \
		bash backend/scripts/test.sh $(PYTEST_ARGS)

test-frontend:
	cd frontend && npm run build && npx playwright test

lint:
	cd backend && uv run ruff check app tests scripts
	cd frontend && npm run lint

fmt:
	cd backend && uv run ruff format app tests scripts

dev-up:
	@if [ -f .env ]; then $(COMPOSE) --env-file .env up -d --build; \
	else $(COMPOSE) up -d --build; fi

dev-down:
	$(COMPOSE) down

migrate:
	cd backend && uv run alembic upgrade head

doctor:
	cd backend && uv run python scripts/doctor.py

counts:
	cd backend && uv run python scripts/count_tests.py

docs-check:
	cd backend && uv run python scripts/docs_check.py

help:
	@printf '%s\n' \
		'make test           required infra + migrated test DB + backend pytest' \
		'make test-backend   same as make test' \
		'make test-frontend  build SPA + Playwright e2e tests' \
		'make lint           ruff check + frontend lint' \
		'make fmt            ruff format' \
		'make dev-up         full stack (all compose services)' \
		'make dev-down       stop/remove the full stack' \
		'make migrate        alembic upgrade head against $$DATABASE_URL' \
		'make doctor         diagnose docker, services, keys, head, ports, disk' \
		'make counts         count backend definitions/files and e2e specs/blocks' \
		'make docs-check     verify README paths, .env keys and test counts' \
		'KEEP_INFRA=1 keeps services started by make test running'
