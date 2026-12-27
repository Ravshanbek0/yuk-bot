# Deploying on free tiers

The site on three free services: the **website** on Vercel, the **API** on Render, the
**database** on Neon. Nothing here is a promise that it stays free or stays up: free tiers
change, so read their pages again before relying on it (links at the end).

```
browser ──► Vercel (static site, web/frontend)
   │
   └──────► Render free web service (API + live stream, web/backend, Docker)
                 ├──► Neon Postgres (pooled address; direct address for migrations)
                 └──► Render free Key Value (Redis: cache, throttling, live event log)
```

No Celery worker runs: Render has none on the free plan. With `DEMO_CLOCK=inprocess` the demo's
clock runs inside the API process, **only while someone watches** (see "How the demo stays alive").

Everything the owner has to do is below. Claude never creates accounts, enters secrets in a
dashboard, or pushes; those steps are yours.

## 0. Before anything: the exposed password

A Neon connection string with its password was pasted into a chat. Treat that password as
public: in the Neon console reset the role's password (project → Roles & Databases → the role → Reset password)
and use the new strings below. Never write the strings into a file in this repository; they go
only into the dashboards and, for step 2, into your own shell.

## 1. The code on GitHub (private)

Render and Vercel deploy from a Git host. The repository holds the bot system too, and
`CLAUDE.md` says it must not be public until the three bot files named at the end of
`.gitignore` are cleaned. They are git-ignored and were never committed, but keep the
repository **private**. Both Render and Vercel can read a private repository once you let their
GitHub app see it.

Pushing is your decision; Claude does not push. Two layouts work:

- **The whole repository** (this one): paths below are as written.
- **Only `web/` as its own repository** (a clean portfolio repo): in `web/render.yaml` change
  `rootDir: web/backend` to `rootDir: backend`, and the Vercel root directory is `frontend`.

## 2. Create the tables and the demo data (once, from your machine)

Render has no shell on the free plan, so seed the database from your computer, through Neon's
**direct** address (the one without `-pooler`). From `web/`, in PowerShell:

```powershell
docker build -t lfm-seed backend
docker run --rm -e DJANGO_SECRET_KEY=seed-only -e REDIS_URL=redis://localhost:6379/0 -e DATABASE_URL="PASTE_THE_DIRECT_URL_HERE" lfm-seed sh -c "python manage.py migrate --noinput && python manage.py seed_demo"
```

The same two commands were run against an empty local database: 34 017 loads and 99 places in
about 9 s over a local network, and the loads table with its indexes is 24 MB. Over the
internet to Neon it takes longer; that was **not measured**. If it is too slow, add
`--days 30` to `seed_demo`. Running it again changes nothing ("already there"); `--reset`
rebuilds it around the current time.

## 3. The API on Render

1. Dashboard → New → **Blueprint** → pick the repository.
2. Blueprint path: `web/render.yaml` (Render added custom Blueprint paths in February 2026; if
   your dashboard has no such field, use the second layout in step 1).
3. Render asks for the variables marked `sync: false`:
   - `DATABASE_URL`: Neon's **pooled** address (has `-pooler`).
   - `DATABASE_URL_UNPOOLED`: Neon's direct address.
   - `CORS_ALLOWED_ORIGINS`: put `https://placeholder.invalid` now, fix it in step 5.
4. Deploy. Every deploy runs `migrate` first (it does nothing when nothing is new).
5. Open `https://<your-service>.onrender.com/api/v1/health`. Expected: HTTP 200 with
   `"data_source": "demo"`. The first request after a sleep takes about a minute.

Do **not** add a `healthCheckPath` or an uptime pinger. The health route queries the database
and Redis; calling it every few minutes would keep the service awake and Neon's compute running,
which spends the free hours for nothing.

## 4. The website on Vercel

1. New Project → import the repository.
2. Root directory: `web/frontend` (or `frontend`). Framework: Vite (auto-detected; `vercel.json`
   adds the fallback to `index.html` so deep links such as `/loads/…` work).
3. Environment variable (build time): `VITE_API_BASE_URL=https://<your-service>.onrender.com`
   (no slash, no path; the build refuses anything else).
4. Deploy. Vercel's Hobby plan is for personal, non-commercial use.

## 5. Tell the API which site may read it

In Render, set `CORS_ALLOWED_ORIGINS` to the website's exact address, e.g.
`https://<project>.vercel.app` (comma-separated if there are several, for example a custom
domain). Render redeploys. Without it the browser blocks every answer.

## 6. Check it

- Open the site: the list fills and the map shows routes.
- DevTools → Network: requests go to `onrender.com`; the `stream` request is `text/event-stream`
  and stays open; no CORS error in the Console.
- Wait 15 minutes with the tab closed, open it again: the first load is slow (Render waking),
  then loads are fresh, not expired (the catch-up described below).

## How the demo stays alive without a worker

On the normal (Docker Compose) setup, Celery beat adds a demo load every 10–25 s and expires old
ones. Here the same functions run inside the API process (`apps/ingest/clock.py`):

- While at least one live stream is open, a task ticks once a second. A minute after the last
  viewer leaves it stops, and the database is left alone so Neon can suspend.
- While nobody watches, demo time stands still. The next data request (or stream) finds that the
  newest demo load is older than `DEMO_STALE_AFTER_SECONDS` (120) and moves every *active* demo
  load forward by the length of the pause (`posted_at`, `expires_at`, and `pickup_date` by whole
  days), under a database lock so two processes cannot both do it, then tells open pages to
  reload. History (expired loads) is not touched.
- Only synthetic loads and only the demo source take part; a real source would never use this.

Streams are renewed every 10 minutes (`STREAM_MAX_SECONDS=600`), which is inside Render's
15-minute idle limit, so a visitor who keeps the page open does not see the service go to sleep.
Whether an open stream itself counts as traffic for Render is not stated in its docs, so this
was **not verified**; the renewal is there so it does not matter.

## Limits to know (read in Render's, Neon's and Vercel's published pages in December 2026; not tested)

| Service | Free tier, as published | What it means here |
| --- | --- | --- |
| Render web | Sleeps after 15 min without inbound traffic; about a minute to wake | First visit after idle is slow; the UI has no "waking up" screen yet |
| Render Key Value | 25 MB, 50 connections, no persistence (the figures come from a Render article, not from the docs page) | `STREAM_MAX_CONNECTIONS=30` so streams cannot use them all; a restart empties it (the page reloads its data) |
| Render Postgres | Not used: a free one expires after 30 days | The reason for Neon |
| Neon | 100 compute-unit hours a month per project, 1 GB storage; compute suspends after 5 min idle | Idle site = no hours used. 24 h a day at 0.25 CU would be about 17 days of quota; that is arithmetic, not a measurement. The demo's data is 32 MB locally |
| Vercel Hobby | Personal, non-commercial use only | Fine for a portfolio; not for a paid product |

Render counts HTTP requests and WebSocket messages as traffic. Whether an open event stream
counts is not stated, which is why the streams are renewed (above).

Sources: [Render: deploy for free](https://render.com/docs/free),
[Render: free tiers in 2026](https://render.com/articles/platforms-with-a-real-free-tier-for-developers-in-2026),
[Render: Blueprint reference](https://render.com/docs/blueprint-spec),
[Neon: plans](https://neon.com/docs/introduction/plans),
[Vercel: fair use guidelines](https://vercel.com/docs/limits/fair-use-guidelines).

## When something goes wrong

- **`DisallowedHost` / HTTP 400 on a custom domain:** add the domain to `DJANGO_ALLOWED_HOSTS` in
  Render (the `onrender.com` name is added automatically).
- **Browser console: blocked by CORS:** `CORS_ALLOWED_ORIGINS` is missing the site's exact
  origin (scheme and host, no trailing slash).
- **Stream answers 503 `Retry-After`:** `STREAM_MAX_CONNECTIONS` reached; raise it only together
  with the Key Value plan's connection limit.
- **The list shows old times after a long pause:** the catch-up did not run; look for
  `demo clock resumed` in the Render logs. It runs on the first request to `/api/v1/loads…` or
  `/api/v1/stats…`.
- **`prepared statement … does not exist`:** the app is using the pooled address without
  `DATABASE_POOLED=true`. `render.yaml` sets it.
- **Migrations fail with a timeout:** Neon was asleep; deploy again. `DATABASE_URL_UNPOOLED`
  must be the address *without* `-pooler`.

## The Telegram bot

Not part of this deployment, on purpose: it touches the bot system (`CLAUDE.md`, rule 1). If it
is ever hosted, it needs its **own** database (never this one: the web project must not hold real
messages), a paid always-on background worker, and its secrets only in that host's dashboard.
