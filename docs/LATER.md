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

## Hosting (Phase 7)

The free-tier deployment (Vercel + Render + Neon) is prepared: `docs/DEPLOY.md`. What is left:

- **A "waking up" state in the UI.** The first visit after Render's idle sleep waits about a minute;
  today the page shows its ordinary connection state. A message that says the demo server is waking
  up would explain it.
- **Measure it on the real hosts**: the seed over the internet, the first request after a pause
  (catch-up), `/loads` p95 against Neon. Phase 3's p95 was measured with the database on the same
  machine; a new connection per request costs more over a network. Record the numbers, or leave
  the figures out.
- **Re-read the free tiers' limits before launch**; they change (`docs/DEPLOY.md` lists where).
- **If the demo ever needs to be always on and fast**: one small VPS running the existing
  `compose.yaml` needs no code change (Celery included).
- **The free demo bot, once it runs on the real services** (`apps/tgbot`, `docs/DEPLOY.md`): measure
  the first answer after a sleep, check that Telegram's re-delivery gives one reply and not two,
  and open the site inside Telegram's Web App frame (theme colours, safe areas, back button).
  Possible later: a `/search` command once Phase 5's search exists; a "waking up" reply is not
  possible with the inline-reply design (the service must be awake to say anything).
- **The Telegram bot in the cloud**: prepared in `web/deploy/bot/render.yaml` and
  `docs/DEPLOY_BOT.md`, not deployed. Open for the owner: a shared secret on the bot backend's
  `/api/internal/source-groups/` (it is `AllowAny`), moving the existing data, and a check of
  whether the current server exposes port 8000.
