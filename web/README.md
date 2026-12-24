# Live Freight Map

A public website that shows freight loads across Uzbekistan on a live map, with natural-language search. It runs on **synthetic demo data** and says so in the interface.

> **Status: work in progress, Phase 1 (foundation).** The stack, API contract and checks exist. The map, search and data do not yet. The full README (live link, architecture diagram, measured results) is written in Phase 7.

## Quick start

Requirements: Docker with Compose, and GNU Make.

```sh
cd web
make dev
```

Then open http://localhost:5180. The page shows the status the API reports for the database, Redis and the data source. No `.env` file is needed; copy `.env.example` to `.env` only to override defaults.

| Address | What |
|---|---|
| http://localhost:5180 | Frontend (Vite dev server, proxies `/api` to the backend) |
| http://localhost:8100/api/v1/health | API health check |
| http://localhost:8100/api/v1/schema | OpenAPI schema |
| localhost:5440 / localhost:6380 | PostgreSQL / Redis (development only) |

## Commands

Run `make help` for the full list. The main ones:

| Command | Does |
|---|---|
| `make dev` | Build and start everything |
| `make smoke` | Prove proxy, API, database, Redis and Celery are wired together |
| `make test` | Backend and frontend tests |
| `make lint` | Ruff, mypy, ESLint, Prettier, tsc |
| `make types` | Regenerate the OpenAPI schema and the TypeScript types |
| `make clean` | Stop everything and delete the database volume |

## Layout

```
web/
  backend/    Django 6, DRF, Celery. apps/core holds the health check.
  frontend/   React 19, Vite, strict TypeScript, TanStack Query, React Router.
  openapi/    schema.yaml, generated from the backend and committed.
  compose.yaml, Makefile, .env.example
```

The API contract is the seam between the two halves: the backend generates `openapi/schema.yaml`, the frontend generates its types from it, and CI fails if either is stale.

## Data

Only `DATA_SOURCE=demo` is supported. No real Telegram data, personal data or bot database is used. See `docs/DECISIONS.md` for the choices made so far.
