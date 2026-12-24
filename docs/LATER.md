# Later

Ideas and known limits that are out of scope for the current phase. Nothing here is promised;
each says what would trigger doing it.

## Performance

- **Database connection pool.** Django opens and closes a PostgreSQL connection per request,
  about 17 ms of a request that otherwise takes a few milliseconds (`docs/DECISIONS.md`, Phase 3).
  `CONN_MAX_AGE` did not help under ASGI. Django's pool (`DATABASES[...]["OPTIONS"]["pool"]`,
  needs `psycopg-pool`) would. Not adopted: the 200 ms target is met with a wide margin, and
  pool sizes multiply with the Celery workers' processes against PostgreSQL's `max_connections`.
  Do it if the latency budget tightens or the connection count becomes a concern.
- **Route history without the slug join.** Resolving `origin` / `destination` slugs to ids first
  would let a route index serve "newest on this route" in under a millisecond (now 18 ms for the
  busiest route's whole history). Worth it only if route pages become a main screen.
- **Several uvicorn workers.** One process runs Python on one CPU core at a time (the GIL).
  `--workers N` raises throughput, but the 500-stream cap (`STREAM_MAX_CONNECTIONS`) is then
  per process.

## Live stream

- **One shared reader.** Each open stream holds one Redis connection waiting on the log. For
  thousands of viewers a single reader per process fanning out to in-memory queues would replace
  that. Not needed for a demo.
- **Sharper resume check.** A client that is exactly at the trimmed edge of the log gets a
  `stream.resync` although nothing was missed. Harmless (one reload); could compare against the
  entry just before the oldest one kept.

## Operations

- **The reverse proxy's access log (Phase 7) must drop query strings too**, as the uvicorn one
  already does (`apps/core/log_filters.py`). Otherwise what visitors type into the search box is
  written there.
- **Free disk space on `C:` of the development machine** (99% full during Phase 3). Docker's data
  is on `D:`, but WSL and Windows need room on `C:` and ran into trouble once.
