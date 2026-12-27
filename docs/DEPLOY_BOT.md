# Deploying the Telegram bot system on Render

The original project (`backend/`, `bot/`, `scraper/`) running on Render, next to (and separate
from) the website in `docs/DEPLOY.md`. Nothing in those folders was changed for this: the
blueprint `web/deploy/bot/render.yaml` builds them with their own Dockerfiles and only adds the
start commands and settings that `docker-compose.yml` supplies today.

This is **paid**. The bot, the scraper and the backend must run all day, and Render has no free
always-on worker.

A free demo bot exists too (a small webhook bot inside the website's API, demo data only, no
scraper): see "The Telegram bot" in `docs/DEPLOY.md`. It is a different bot, with its own token;
it does not run this system.

| What | Plan (from Render's pricing page, December 2026) | Per month |
| --- | --- | --- |
| `yukbot-backend` (private service) | `0.5c-512mb` | $7 |
| `yukbot-bot` (background worker) | `0.5c-512mb` | $7 |
| `yukbot-scraper` (background worker) | `0.5c-512mb` | $7 |
| Disk for the Telegram login, 1 GB | $0.25 per GB | $0.25 |
| Database | Neon (see step 2) or Render Postgres `0.1c-256mb` | $0 to $6 |
| OpenAI | Per use, one call per candidate post | not estimated |

```
Telegram users ◄──► yukbot-bot ──┐
                                 ├──► yukbot-backend (private, no public address) ──► its own database
Telegram groups ──► yukbot-scraper ──► OpenAI
```

## Read this first

1. **Only one copy may run.** Two programs polling one bot token get Telegram's "Conflict:
   terminated by other getUpdates request", and a Telegram login used from two places is revoked
   by Telegram. Stop the bot and the scraper wherever they run now (your computer, a server)
   before step 3. For the same reason step 4 makes a **new** login instead of copying your old
   session file.
2. **Not the website's database.** The website's database must never hold real messages
   (`CLAUDE.md`, rule 2); this one holds real phone numbers and listings. Make a second Neon
   project. Never put these values into the website's variables, or the reverse.
3. **The new database starts empty.** Moving the existing data is your decision: `pg_dump` from
   the current database and restore into the new one yourself. Claude did not and must not connect
   to the bot's database.
4. **Secrets only in Render's dashboard.** The values are the ones in your local `.env`. Nothing
   in this repository contains them, and the blueprint asks for each one when you create it.

## 1. The code on GitHub (private)

The same private repository as the website (`docs/DEPLOY.md`, step 1). The bot's blueprint needs
the whole repository, because it points at `backend/`, `bot/` and `scraper/`. The three
git-ignored bot files (`START.bat`, `scraper/groups.json`, `seed_groups.py`) are not pushed and
are not needed. Keep the repository private.

## 2. The database

Create a new Neon project and copy its **direct** connection string, the one **without**
`-pooler` (the code opens a connection per request and may use server-side cursors, which a
transaction pooler does not allow). The password must be plain letters and digits: `settings.py`
does not decode `%` escapes, so reset the password in Neon if it has special characters.

Neon's free plan gives a project 100 compute-hours a month, and the scraper and the bot touch this
database all day, so it will probably not suspend. 24 h a day at the smallest compute (0.25 CU) is
about 17 days of that quota: arithmetic, not a measurement. After that Neon pauses the compute until
the next month and the bot would stop answering. For something that must stay up, use a paid Neon
plan or Render Postgres (`0.1c-256mb`, $6 a month; create it in the dashboard in Frankfurt and use
its internal URL). Not tested with Render Postgres.

## 3. The services on Render

1. Dashboard → New → **Blueprint** → pick the repository.
2. Blueprint path: `web/deploy/bot/render.yaml`. It is a separate Blueprint from the website's.
3. Render asks for the variables marked `sync: false`:
   - `yukbot-backend`: `DATABASE_URL` (step 2), `BOT_TOKEN`, `OPENAI_API_KEY`
   - `yukbot-bot`: `BOT_TOKEN`
   - `yukbot-scraper`: `TELETHON_API_ID`, `TELETHON_API_HASH`, `OPENAI_API_KEY`
4. Deploy. The backend creates its tables on start. The scraper will say it is waiting for the
   Telegram login: that is step 4. The bot answers once the backend is up.

## 4. The scraper's Telegram login (once)

A login needs your phone number and a code, which a background process cannot answer. In the
dashboard open `yukbot-scraper` → **Shell** (a feature of paid services) and run:

```sh
cd /app && python create_session.py
touch session/.ready
```

`create_session.py` asks for the phone number and the code Telegram sends, writes the login to
`session/` (the 1 GB disk, so it survives redeploys) and lists the groups the account is in. The
scraper checks every minute for `session/.ready` and then starts by itself. The login is as
sensitive as a password: it is on the disk only, and `*.session` is git-ignored.

Telegram may treat a login from a data-centre address as suspicious (a code that does not arrive,
or a block). That was not tested. If it happens, wait, retry from the Shell, or ask Telegram support.

## 5. Add the source groups

The new database has none. In `yukbot-backend` → Shell, for each group (the chat ids are the ones
`create_session.py` listed):

```sh
python manage.py add_source_group -1001234567890 "Group title"
```

The scraper reads the list when it starts, so restart `yukbot-scraper` afterwards (Manual Deploy
→ Restart). `seed_groups.py` is not on Render: it is git-ignored on purpose, because it holds real
group names.

## 6. Check it

- `yukbot-backend` logs end with `Listening at: http://0.0.0.0:10000`.
- `yukbot-scraper` logs `Kuzatilyapti: N ta guruh` after the restart.
- Write to the bot in Telegram.

## Why the backend has no public address

`InternalSourceGroupsView` (`backend/cargo/internal_views.py`) is `AllowAny` and
`/api/internal/source-groups/` returns every source group's title and chat id. On a public address
anyone could read the real group names. The bot and the scraper reach the backend over Render's
private network (`http://yukbot-backend:10000`), so it is a private service. Consequences:

- no Django admin in a browser (behind Render's HTTPS proxy it would also need CSRF settings that
  `settings.py` does not have); manage the data from the Shell and Neon's SQL editor;
- the old React dashboard (`frontend/`) is not deployed, and `WEBAPP_URL` stays unset, so the bot
  shows no Web App button (the code handles that).

The proper fix is a shared secret on that endpoint. It is a change in the bot system, so it was
not made; say so if you want it. If the server the bot runs on today publishes port 8000 to the
internet, the same endpoint is open there. That was not checked; no server was contacted.

## What was checked, and what was not

Checked on this machine (no secret, no Render, no Neon, not the bot's database):

- The backend image was built from a clean `git archive` copy with the bot's own Dockerfile, and the
  blueprint's start command was run exactly as written (extracted from the YAML) against a scratch
  database that was deleted afterwards: all migrations applied, gunicorn listened on 10000 with 2
  workers.
- From a second container, `http://yukbot-backend:10000/api/internal/source-groups/` answered 200
  with `[]`, and a request with a foreign `Host` header got 400 (`ALLOWED_HOSTS` works).
- `PGSSLMODE=require` is honoured: against a server without SSL the backend fails with "server
  does not support SSL, but SSL was required", so against Neon the connection will use SSL.
- The scraper's start command prints the waiting message without `session/.ready`, and starts
  `scraper.py` with it (a stand-in script, no Telegram).
- The blueprint parses as YAML and its plan names, `pserv`, `worker` and `disk` fields were checked
  against Render's published reference.

Not checked: that Render accepts the Blueprint; the bot and scraper images running (no Telegram or
OpenAI was contacted); a login from a Render address; Neon; memory use with 2 workers on 512 MB;
OpenAI's cost; that a disk can be attached to a worker exactly as written (the pricing page says
workers can have one; the Blueprint reference only says "a compatible service").

## When something goes wrong

- **Bot log "Conflict: terminated by other getUpdates request":** another copy of the bot still
  runs somewhere. Stop it.
- **Scraper `AuthKeyDuplicatedError` or logged out:** the same login is used in two places. Delete
  the files in `session/` from the Shell and repeat step 4.
- **Scraper: no groups, or it keeps retrying the backend:** the backend is not up yet (it retries
  and Render restarts it), or step 5 was not done.
- **Backend `DisallowedHost`:** the caller used a name other than `yukbot-backend`. Keep the
  service's name, or add the new name to `ALLOWED_HOSTS`.
- **Backend cannot connect to the database:** use the direct address, keep `PGSSLMODE=require`, and
  check the password has no special characters.
