.DEFAULT_GOAL := test
SHELL := /bin/bash
COMPOSE := docker compose -f $(CURDIR)/infra/docker-compose.yml

.PHONY: test test-backend test-frontend lint fmt dev-up dev-down migrate doctor counts help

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
	@printf 'backend tests: %s\n' "$$(find backend/tests -name 'test_*.py' -type f \
		-exec grep -hE '^[[:space:]]*(async )?def test_' {} + | wc -l | tr -d ' ')"
	@printf 'frontend e2e tests: %s\n' "$$(find frontend/e2e -name '*.spec.ts' -type f \
		-exec grep -hE '(^|[[:space:]])test\(' {} + | wc -l | tr -d ' ')"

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
		'make counts         count test definitions' \
		'KEEP_INFRA=1 keeps services started by make test running'
