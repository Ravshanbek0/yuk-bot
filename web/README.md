# Live Freight Map

A public website that shows freight loads across Uzbekistan on a live map, with natural-language search. It runs on **synthetic demo data** and says so in the interface.

> **Status: work in progress, Phase 3 (API and live stream).** The stack, the data model, ingestion with its privacy filter, the demo generator, the REST API and the live event stream exist and are tested. The map and the search do not yet. The full README (live link, architecture diagram, measured results) is written in Phase 7.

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
| http://localhost:8100/api/v1/schema | OpenAPI schema (also committed as `openapi/schema.yaml`) |
| localhost:5440 / localhost:6380 | PostgreSQL / Redis (development only) |

## Commands

Run `make help` for the full list. The main ones:

| Command | Does |
|---|---|
| `make dev` | Build and start everything |
| `make smoke` | Prove proxy, API, database, Redis and Celery are wired together |
| `make seed` | Fill the database with the demo dataset (does nothing if already filled) |
| `make reset-demo` | Delete the demo loads and rebuild them around the current time |
| `make test` | Backend and frontend tests |
| `make lint` | Ruff, mypy, ESLint, Prettier, tsc |
| `make types` | Regenerate the OpenAPI schema and the TypeScript types |
| `make clean` | Stop everything and delete the database volume |

## API

Base path `/api/v1`, JSON, no sign-in. Every error has the same body, `{"error": {"code", "message", "details"}}`; every public endpoint is rate-limited (429 with `Retry-After`).

| Endpoint | Returns |
|---|---|
| `GET /loads` | Loads, newest first. Filters: `origin`, `destination`, `origin_region`, `destination_region`, `cargo_type`, `truck_type`, `weight_min/max`, `currency` with `price_min/max`, `pickup_from/to`, `posted_from/to`, `status` (`active` default, `expired`, `all`). Cursor pagination: `limit` (up to 100) and `cursor`, answer `{results, next_cursor}`. Unknown parameters are a 400. |
| `GET /loads/{public_id}` | One load; expired ones stay readable. |
| `GET /loads/map` | Active loads folded into one entry per route, with the places they use. Same filters, cached 5 s. |
| `GET /loads/stream` | Server-Sent Events: `load.created`, `load.expired`, `heartbeat`, `stream.resync`. Resume with the `Last-Event-ID` header (or `?last_event_id=`). |
| `GET /locations?q=` | Autocomplete over names and aliases in Uzbek Latin, Uzbek Cyrillic, Russian and English. |
| `GET /stats/overview`, `GET /stats/routes` | Counts, and medians per route and currency. A median is withheld (`null`) below 5 priced loads; currencies are never mixed; every response says `is_demo`. |
| `GET /health` | Database, Redis and data source status. |

Watch the stream while the demo is running (a new load arrives every 10 to 25 seconds):

```sh
curl -N -H "Accept: text/event-stream" http://localhost:8100/api/v1/loads/stream
# pick an "id:" line, then, as a client that dropped and came back would:
curl -N -H "Accept: text/event-stream" -H "Last-Event-ID: <that id>" http://localhost:8100/api/v1/loads/stream
```

The worker and beat containers do not reload on code changes; after editing task code run `docker compose -p lfm restart worker beat`.

## Measuring `GET /loads`

`tools/bench_loads.py` times the list over eleven filter scenarios, one request after another, and prints p50, p95 and the slowest request. It only means something on a big table, so build one in a separate database (about 105 000 loads, 30 seconds), start a second server on it with the rate limit off and `DEBUG` off, and run the script. In Git Bash, from `web/`:

```sh
docker compose -p lfm exec -T db psql -U lfm -d postgres -c "CREATE DATABASE lfm_bench"
docker compose -p lfm exec -T backend sh -c 'export DATABASE_URL=$(echo "$DATABASE_URL" | sed "s#/lfm\$#/lfm_bench#"); python manage.py migrate --noinput && python manage.py seed_demo --days 276'
docker compose -p lfm exec -d -T backend sh -c 'export DATABASE_URL=$(echo "$DATABASE_URL" | sed "s#/lfm\$#/lfm_bench#"); export DJANGO_SETTINGS_MODULE=config.settings.base THROTTLE_PUBLIC=1000000/min; exec uvicorn config.asgi:application --host 127.0.0.1 --port 8200 --log-level warning'
docker compose -p lfm exec -T backend python - --base-url http://127.0.0.1:8200 --rounds 40 < tools/bench_loads.py
```

Afterwards `docker compose -p lfm restart backend` stops the second server and `... exec -T db psql -U lfm -d postgres -c "DROP DATABASE lfm_bench"` removes the database. The numbers move with how busy the machine is; `docs/DECISIONS.md` lists what was measured and under which conditions.

## Layout

```
web/
  backend/    Django 6, DRF, Celery.
    apps/core    health check, the error format, rate limits, caching helper, log filters
    apps/geo     places, aliases, the seed file, the place resolver and autocomplete
    apps/loads   the Load model, list/detail/map queries, the event log and the SSE stream
    apps/ingest  the privacy filter, ingestion, the LoadSource interface, the demo source and
                 the scheduled jobs that keep the demo alive
    apps/stats   overview and per-route statistics
  frontend/   React 19, Vite, strict TypeScript, TanStack Query, React Router.
  openapi/    schema.yaml, generated from the backend and committed.
  tools/      build_locations.py (one-off place list builder), bench_loads.py (the /loads timing script)
  compose.yaml, Makefile, .env.example
```

The API contract is the seam between the two halves: the backend generates `openapi/schema.yaml`, the frontend generates its types from it, and CI fails if either is stale.

## Data

Only `DATA_SOURCE=demo` is supported. No real Telegram data, personal data or bot database is used. The demo data is generated (`apps/ingest/sources/demo`): about 34 000 loads over 90 days, around 800 of them active when it is seeded, with deliberately fake phone numbers and names. While the stack runs, a new load is released every 10 to 25 seconds and old ones expire, so the total stays bounded. Its figures are made up to look alive and are not statistics about real freight.

See `docs/DECISIONS.md` for the choices made and what was measured, and `docs/REAL_DATA.md` for how a real source could be added later (design only).

### Attribution

Place coordinates and identifiers come from [GeoNames](https://www.geonames.org/), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), read with the `geonamescache` package. Place names and aliases were written by hand; some Russian spellings are not confirmed by GeoNames (see `docs/DECISIONS.md`).
