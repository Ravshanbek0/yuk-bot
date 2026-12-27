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

Render and Vercel deploy from a Git host. The repository is `Ravshanbek0/yuk-bot` on GitHub and
holds the bot system too. The owner chose to keep it **public**. The three bot files named at the
end of `.gitignore` (a plaintext password, real group names) were never committed and must stay
git-ignored; the whole history was scanned for secrets before the first push. Re-scan new commits
before each push. Render and Vercel both need their GitHub app to be allowed to see the
repository (Render: Account Settings, GitHub; Vercel: Add GitHub Account or Configure).

Two layouts work:

- **The whole repository** (this one): paths below are as written. The website's Blueprint is
  `render.yaml` at the repository root, which is where Render looks by default.
- **Only `web/` as its own repository** (a clean portfolio repo): in `render.yaml` change
  `rootDir: web/backend` to `rootDir: backend`, and the Vercel root directory is `frontend`.

## 2. The tables and the demo data (the API creates them when it starts)

**You do not need to do anything here.** The Blueprint sets `SEED_DEMO_ON_START=true`, so each
time the API starts, `web/backend/start.sh` runs `migrate` and then `seed_demo` through
`DATABASE_URL_UNPOOLED`. On an empty database the first start fills it; every later start prints
"Demo data is already there" and goes on. The database password never leaves Render. The log
line to look for is `Demo data ready in … s`. Run locally on an empty database under a 512 MB
memory limit (the free plan's), it took 20 s and the container's peak memory was 214 MB; the
time on Render and Neon was **not measured**. A failed seed does not stop the API: it starts
empty and the log says `seed_demo failed`.

By hand, from your computer, is still possible (for example for `--days 30` or `--reset`), through
Neon's **direct** address (the one without `-pooler`). From `web/`, in PowerShell:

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
2. Leave the **Blueprint Path** field empty: the default is `render.yaml` at the repository root,
   and that is where this file is. (Render has allowed other paths since February 2026, but the
   file used to live in `web/` and Render did not show it, so it was moved to the root.) If the
   repository itself is not in the list, Render's GitHub app cannot see it yet: allow it in
   Render's account settings, GitHub section.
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

## The Telegram bot (a small demo bot, free)

The original bot system is not part of this deployment: it holds real data and runs all day,
which no free host allows (`docs/DEPLOY_BOT.md` is the paid way). For the free setup the API has
its own small bot, `web/backend/apps/tgbot/`, that works in a different way:

- **Telegram calls the API.** The bot is a *webhook*: Telegram posts every message to
  `/api/v1/telegram/webhook`. That request wakes a sleeping Render service, so nothing has to
  run all day, and there is no worker, no scraper and no second database.
- **The reply is the response.** The API answers Telegram's request with the message to send
  (`{"method": "sendMessage", ...}`), so the server never holds the bot's token and never calls
  Telegram itself.
- **What it does:** `/start` greets in Uzbek, Russian or English (by the user's Telegram
  language) and shows a button that opens the site as a Telegram Web App; `/loads` lists the
  five newest demo loads, `/loads Toshkent - Samarqand` filters by route, `/loads Toshkent` by
  origin. Every list says the data is a demo. Places are found with the same search the site's
  boxes use, so Uzbek, Russian and English spellings all work.
- **Privacy:** the chat id, the sender and the text of a message are used to build the reply and
  then dropped: not stored, not logged (only the command name is: `command=loads`), and what the
  user typed is never repeated back.

### Set it up (about 10 minutes)

1. **Make a new bot.** In Telegram, talk to @BotFather: `/newbot`. Keep the token it gives you
   out of the repository and out of chat. **Do not reuse the token of the original bot**:
   Telegram delivers a bot's messages either by webhook or by polling, never both, so
   `setWebhook` on that token would silence the original bot (it polls) until the webhook is
   deleted.
2. **Make a secret** (any 16 to 256 letters, digits, `_` or `-`), for example:

   ```powershell
   python -c "import secrets; print(secrets.token_urlsafe(32))"
   ```

3. **In Render** (the API service → Environment) set `TELEGRAM_WEBHOOK_SECRET` to that secret
   and `TELEGRAM_WEBAPP_URL` to the site's address (`https://<project>.vercel.app`). Render
   redeploys. Leave both empty and the bot is off: the address answers 404.
4. **Point Telegram at the API**, from your machine, in `web/` (the command needs no database;
   the three dummy values only let Django start). Replace the three `PASTE_...` values:

   ```powershell
   docker build -t lfm-seed backend
   docker run --rm -e DJANGO_SECRET_KEY=seed-only -e REDIS_URL=redis://localhost:6379/0 -e DATABASE_URL=postgres://x:x@localhost:5432/x -e TELEGRAM_BOT_TOKEN=PASTE_THE_BOT_TOKEN -e TELEGRAM_WEBHOOK_SECRET=PASTE_THE_SECRET -e TELEGRAM_WEBAPP_URL=PASTE_THE_SITE_ADDRESS lfm-seed python manage.py telegram_webhook set --api https://PASTE_THE_API_ADDRESS
   ```

   It registers the webhook (only `message` updates, with the secret) and makes the chat's menu
   button open the site. The same command with `info` instead of `set ...` shows where Telegram
   sends messages, how many are waiting and the last delivery error; `delete` removes the
   webhook. The token is read from the environment only and is never printed.
5. **Try it:** open the bot, send `/start`, then `/loads`.

### What was and was not tested

- **Tested** (`make test-backend`, and by hand against a local API with fake Telegram updates):
  the secret check (wrong, missing and right), the reply format, all three languages, the route
  filter, the demo notice, the privacy rules (nothing about the sender in any log), the settings
  checks, and the command with Telegram's answers replaced. After a pause with the in-process
  clock, `/loads` first moves the demo forward, as the site does: a local run after a 3 h 24 min
  pause listed 5 loads posted "just now".
- **Not tested, because it needs the real services:** Telegram itself (no bot was created or
  contacted), Render waking up from a Telegram request, and the Web App button inside Telegram.
- **Expect a slow first answer after a quiet spell.** The service sleeps after 15 minutes and
  takes about a minute to wake. Telegram's published behaviour is to deliver again when its
  request fails, but how long it waits and whether the user then sees one answer or two was
  **not verified**. Open the site or message the bot once before showing it to someone.
- A user can send any text; only `/start`, `/help` and `/loads` do anything. Groups, channels,
  photos and edited messages are ignored.
