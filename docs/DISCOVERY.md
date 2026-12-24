# Discovery: the existing Yuk Agregatori system

**Scope of this document.** Phase 0 of the Live Freight Map brief. Everything here comes from reading code, migrations, config and compose files.

- No database was opened (the local `db.sqlite3` and the Docker Postgres were not touched).
- No service was started.
- No call was made to Telegram or OpenAI.
- Nothing in the bot, scraper, backend or frontend folders was changed.
- Secret values, real group names and credentials are deliberately **not** reproduced here.

Where the brief and the code disagree, the code wins. Section 10 lists every disagreement.

---

## 1. What matters most

1. The "bot database" is owned by a Django REST service (`backend/`). The scraper and the aiogram bot **never connect to the database**; both talk to it over HTTP. A future `BotDatabaseSource` therefore has two honest options: a read-only DB role, or a new read-only internal endpoint. Both are described in section 12.
2. Real data is **much poorer than the brief's data model**. There are no coordinates, no districts, no money type, no pickup date, no expiry, no public id. The mapping will be lossy. This is fine for the demo (synthetic data follows the brief's model) but shapes `docs/REAL_DATA.md`.
3. The bot already deduplicates, in two places and three layers. It works but has real weaknesses (section 5). The brief asks me to check this first; the answer is "yes, reuse the idea, not the code".
4. The bot stores a lot of personal data (section 8): raw group messages, phone numbers, Telegram usernames, group titles, user profiles. The web project will receive **none** of it.
5. The existing backend has serious security problems that I **did not change** because of hard rule 1. They are listed in section 9.A and you should read them even if you ignore the rest.
6. Nothing in the existing frontend is reusable. It is a logged-in Telegram Mini App in plain JavaScript with emoji icons.

---

## 2. Real architecture

```
Telegram groups
     |  Telethon userbot ("scraper/")  -- reads every new message in the tracked groups
     v
 prefilter.looks_like_cargo  ->  in-memory exact-hash cache  ->  in-memory phone+region cache
     |  (cheap, no AI)             (LRU 5000)                      (3 h sliding window)
     v
 OpenAI gpt-4o-mini, strict JSON schema  ->  is_quality_listing gate
     |
     |  HTTP POST /api/cargo/create/   (no authentication)
     v
 Django 5 + DRF "backend/"  (gunicorn, 3 sync workers, WSGI)
     |-- 3-layer dedup, then INSERT --> PostgreSQL 15 (SQLite fallback when DATABASE_URL is empty)
     |
     |<-- HTTP + JWT --  aiogram 3.7 bot (long polling, FSM in memory)
     |<-- HTTP + JWT --  nginx in the "frontend" container proxies /api/ -> React 18 Mini App
```

| Part | Path | Tech | Notes |
|---|---|---|---|
| Backend | `backend/` | Django 5.0.6, DRF 3.15, SimpleJWT, whitenoise, gunicorn | Apps: `accounts`, `cargo`, `search`. Port 8000 is published. |
| Scraper | `scraper/` | Telethon 1.43.2, httpx, openai 1.35 | One Telegram user session in `scraper/session/` (secret). |
| Bot | `bot/` | aiogram 3.7.0, httpx | Phone-number registration, text search, cascading filter search, Mini App button. |
| Frontend | `frontend/` | React 18, Vite 5, axios, CSS Modules, **JavaScript** | Telegram Mini App; auth by Telegram `initData`. Served by nginx on port 3000. |
| Compose | `docker-compose.yml` | postgres:15-alpine, 4 app services | All services `restart: unless-stopped`. The `db` service publishes no port. |
| Helpers | `START.bat`, `STOP.bat` | Windows batch | Start Docker Desktop, `compose up -d`, restart the scraper. |

There is **no** Redis, Celery, SSE, OpenAPI schema, CI, Makefile or linting configuration. Tests are two trivial files (`cargo/tests.py` tests `normalize_region` and model creation; `accounts/tests.py` is small) and there is no test for parsing, dedup or the API.

---

## 3. Database schema (from models and migrations)

### `cargo_sourcegroup`
`id`, `telegram_chat_id` (bigint, unique), `title`, `username`, `is_active`, `last_scraped_at`, `created_at`.

### `cargo_cargolisting` (the main table)

| Column | Type | Notes |
|---|---|---|
| `source_group_id` | FK, SET NULL | Which Telegram group. |
| `telegram_message_id` | bigint, indexed | **No unique constraint** together with `source_group_id`. |
| `raw_text` | text | The full original message. **Personal data.** |
| `content_hash` | char(64), indexed | sha256 of normalised text. |
| `listing_key` | char(64), indexed | sha256 of `phone9 + origin + destination`. |
| `origin_region` | char(100), indexed | Region as a string. |
| `destination_region` | char(100), null, indexed | |
| `cargo_type` | char(100), indexed | Free text from the model. |
| `cargo_weight_kg` | integer, null | Kilograms. |
| `cargo_volume_m3` | float, null | |
| `vehicle_type` | char(100), null, indexed | Normalised by keyword table on write (`normalize_vehicle`). |
| `price` | char(255), null | **Free text** ("kelishiladi", "15 mln", ...). No amount, no currency. |
| `contact_info` | char(255), null | Phone number(s) as text. **Personal data.** |
| `posted_at` | datetime, indexed | Original Telegram timestamp (UTC). |
| `is_active` | bool, indexed | The only "status". Cleared by the archive command (48 h) or by a "closed" reply. |
| `ai_parsed`, `ai_confidence` | bool, float | |
| `created_at` | datetime | Ingestion time. |

Composite indexes: `(origin_region, is_active)`, `(destination_region, is_active)`, `(cargo_type, is_active)`, `(posted_at, is_active)`. A GIN trigram index on `raw_text` was created in migration 0001 (PostgreSQL only) and removed in 0002, so `fuzzy_search` (TrigramSimilarity on `raw_text`) has no index.

### `accounts_userprofile`
`telegram_user_id` (unique), `telegram_username`, `first_name`, `last_name`, `phone_number`, `is_registered`, `registration_step`, `subscription_tier`, `created_at`. **All personal data.** There is no Django `User`; JWTs carry a `user_profile_id` claim and a custom authentication class turns it into a `UserProfile`.

### `search_searchquery`
`user` FK, `query_text`, `parsed_filters` (JSON), `results_count`, `source` (bot/web), `created_at`. Stores what users typed, linked to a profile. **Personal data.**

Time handling: `USE_TZ=True`, `TIME_ZONE=Asia/Tashkent`, so values are stored in UTC and rendered in Tashkent time. This matches the brief.

---

## 4. How parsing works

Files: `scraper/scraper.py`, `scraper/prefilter.py`, `scraper/ai_parser.py`.

1. A single `events.NewMessage()` handler (deliberately without `chats=`, because Telethon resolved channel ids unreliably) receives every message the account can see, then keeps only chats present in `group_map`.
2. A reply that contains a "closed" word (`yopildi`, `ketdi`, `band`, `закрыт`, ...) archives the original listing through `POST /api/cargo/close/`. The word list contains very common words (`есть`, `bo'ldi`, `band`), so false closes are likely. The code comments already say so.
3. Messages shorter than 20 characters are dropped.
4. `looks_like_cargo`: pass if the text contains a phone-number pattern **or** at least 2 logistics keywords (Uzbek Latin, Cyrillic, Russian).
5. Exact-text duplicate check, then phone+region repost check (section 5).
6. OpenAI `gpt-4o-mini`, `temperature=0.1`, `max_tokens=500`, input cut to 2000 characters, strict JSON schema with 10 fields: `is_cargo_listing`, `origin_region`, `destination_region`, `cargo_type`, `cargo_weight_kg`, `cargo_volume_m3`, `vehicle_type`, `price`, `contact_info`, `confidence`.
7. `is_quality_listing`: keep only if it is a cargo listing and has origin, `cargo_type` **and** `vehicle_type`.
8. Save through the backend REST API.

Observations that matter for the new project:

- **`vehicle_type` is partly invented.** The prompt tells the model to *guess* the vehicle from weight when the text does not name one ("heavy means Fura, medium means Isuzu, light means Gazel"), and the quality gate then requires a non-empty value. So some stored vehicle types are inferences, not facts, and there is no flag that says which. This is the opposite of the brief's rule "missing values are null, never a guess". A real-data source must either drop these values or mark them.
- The model call has **no timeout and no retry policy** set (SDK defaults apply). Any exception is swallowed and turned into "not a cargo listing", so an OpenAI outage silently loses messages. With the key empty (section 11) that is the current behaviour.
- The prompt asks for district-to-region normalisation ("Chirchiq" becomes "Toshkent viloyati"). So real data is mostly region-level, not district-level.
- There are two parsing modules. `scraper/ai_parser.py` has the detailed prompt and is the one in use. `backend/search/ai_parser.py` contains an older, shorter `parse_cargo_message` that nothing calls (dead code) and `parse_search_query`, which the AI search endpoint uses.
- `parse_search_query` has no timeout, no cache, no per-user limit and no spending cap. The user's text goes in as the user message (not concatenated into the system prompt), which is correct, but the result is trusted after OpenAI's own schema enforcement, with no server-side validation of values.
- There is **no evaluation set** and no test of parsing quality. Nobody can say how accurate it is today. The brief's rule 4 (no invented numbers) applies: I will not quote an accuracy for the existing parser.

---

## 5. How deduplication works

Two layers before the model (scraper, in memory), three after it (backend, in the database).

| # | Where | Key | Window | Notes |
|---|---|---|---|---|
| 1 | scraper | `sha256(normalised text)` in an LRU of 5000 | until restart | `normalize_text`: lowercase, strip URLs, collapse whitespace. |
| 2 | scraper | `last 9 phone digits : sorted region keywords found in text` | 3 h, sliding | Saves OpenAI cost. Admitted trade-off: a real second load on the same route within the window is skipped. |
| 3 | backend | `(source_group, telegram_message_id)` | forever | Same Telegram message saved twice. |
| 4 | backend | `content_hash` | 48 h on `created_at` | Same text, any group. |
| 5 | backend | `listing_key = sha256(phone9 | origin | destination)` | 48 h on `created_at` | Reworded repost by the same phone on the same route. |

Weaknesses (for my design, not for fixing in the bot):

- **Not atomic.** It is a check followed by an insert with no unique constraint, so two parallel requests can both insert.
- **The window uses `created_at` (ingestion time), not `posted_at`.** After a backlog import, old posts look new.
- **Layers 1 and 2 are lost on restart.**
- **No phone, no semantic dedup.** If the model finds no phone number, only exact text or message id can match.
- **Same phone + same route within 48 h is always one load.** Two genuinely different loads are merged.
- **`listing_key` is an unsalted hash of a short number.** A 9-digit phone space is small enough to brute-force, so this column is effectively the phone number in disguise. It must not be copied to the web database. My fingerprint will be an HMAC with a server-side secret, or will not use the phone at all.

The new fingerprint, window and formula will be documented in `docs/DECISIONS.md` when Phase 2 starts. The demo generator will deliberately create reposts so the dedup test has something real to catch.

---

## 6. HTTP surface of the existing backend

| Endpoint | Method | Permission | Returns / does |
|---|---|---|---|
| `/api/auth/telegram/` | POST | AllowAny | Verifies `initData` or Login Widget (HMAC, 24-48 h freshness), returns JWT (access 7 d, refresh 30 d). |
| `/api/auth/dev-login/` | POST | AllowAny, **only when `DEBUG=True`** | Returns a JWT for any `telegram_user_id`. |
| `/api/auth/profile/me/` | GET, PATCH | JWT | Profile including phone number. |
| `/api/cargo/search/` | GET | JWT | Filters (origin, destination, cargo_type, vehicle_type, weights). Falls back to trigram/`icontains` search when there are no hits. Returns `raw_text`, `contact_info`, `source_title`. |
| `/api/cargo/<id>/` | GET | JWT | Same fields. |
| `/api/cargo/ai-search/` | POST | JWT | Model-parsed filters, then results; logs the query text. |
| `/api/cargo/create/` | POST | **AllowAny** | Scraper writes here. |
| `/api/cargo/close/` | POST | **AllowAny** | Scraper archives a listing here. |
| `/api/regions/`, `/api/cargo-types/`, `/api/vehicle-types/` | GET | AllowAny | Cascading filter values from active listings. |
| `/api/internal/source-groups/` | GET | **AllowAny** | Lists tracked groups (chat id, title, username). |

Pagination is DRF `PageNumberPagination` (20 per page). There is no throttling, no OpenAPI schema and no versioning.

---

## 7. What can be reused

**Ideas and vocabulary to reuse (not copy-paste):**

- `cargo/constants.py` `VEHICLE_KEYWORDS`: the keyword-to-canonical-type approach is a good base for my truck type list and for the rule-based search fallback.
- `REGION_ALIASES`: a small seed for Location aliases. It covers Latin only; I need Cyrillic and Russian forms and common misspellings.
- `scraper/prefilter.py` `KEYWORDS`, `REGION_KEYWORDS`: uz/ru logistics vocabulary, useful for the demo message generator and the fallback parser.
- `scraper/ai_parser.py` `SYSTEM_PROMPT`: the few-shot idea (name the cargo exactly, do not confuse vehicle and cargo) is useful as inspiration for my own labelled evaluation. My evaluation set must be written separately, not taken from it.
- The three-layer dedup structure.

**Not reusable:**

- All of `frontend/` (JavaScript, Telegram-only auth, emoji icons, axios, session-storage JWT).
- The Django project itself: sync/WSGI, `AllowAny` writes, `raw_text` in serializers, JWT bound to Telegram profiles, no schema, no throttling.
- The data model (see section 3).

**Reused infrastructure knowledge only:** the nginx `resolver` trick for Docker DNS (variable `proxy_pass`) is correct and I will use the same idea in production Compose.

---

## 8. Personal data inventory

| Where | What | Reaches the web project? |
|---|---|---|
| `cargo_cargolisting.raw_text` | Full group messages: phone numbers, names, possibly Telegram usernames | **No, never** |
| `cargo_cargolisting.contact_info` | Phone numbers | **No** |
| `cargo_cargolisting.content_hash`, `listing_key` | Hashes of text and of `phone+route` (the latter is brute-forceable) | **No** (new fingerprint instead) |
| `cargo_sourcegroup.title`, `username`, `telegram_chat_id` | Real Telegram group names and handles | **No** |
| `cargo/management/commands/seed_groups.py` | The same group titles and handles, **hard-coded in source** | **No**; must never be committed to a public repository |
| `scraper/groups.json` | Account display name and the group list | **No**; same rule |
| `accounts_userprofile` | Telegram id, username, first/last name, phone number | **No** |
| `search_searchquery.query_text` + user FK | What each user searched | **No**; the web project will not log raw queries with identity |
| `scraper/session/*.session` | A logged-in Telegram account session | **No**; grants full access to that account |
| `.env` | Bot token, Telethon API hash, Django secret key, database password | **No**; stays in `.env`, which is git-ignored |

The web database will have **no column that can hold** a phone number, username, personal name, group name or raw message. The filter belongs in ingestion (`apps/ingest`), and a privacy test will feed messy inputs through it and search the database, API output and logs for leaks (brief section 7).

---

## 9. Risks and findings

### A. Security problems in the existing system (reported, not changed)

1. **Anyone who can reach the API can write and close listings and list source groups.** `/api/cargo/create/`, `/api/cargo/close/` and `/api/internal/source-groups/` are `AllowAny`. The README says nginx should restrict `/api/internal/`, but `frontend/nginx.conf` proxies all of `/api/` to the backend without any restriction, and the backend port 8000 is published as well.
2. **`DEBUG=True` in `.env`.** That enables `/api/auth/dev-login/`, which returns a valid JWT for **any** Telegram user id to anyone. It also turns on Django's debug pages. Earlier session notes say the stack was exposed to the internet through ngrok; I could not check whether that is still the case. If it is, items 1 and 2 are exploitable today.
3. **`START.bat` contains a plaintext Django admin password**, printed in its banner. It is not reproduced here. Earlier session notes also contain it. The folder is not a git repository yet, so nothing is "committed", but it would be the moment you `git init` at this level. Change that password and remove it from the file.
4. **Real group names and handles are hard-coded** in `seed_groups.py` (and listed in `groups.json`). Do not publish this folder as it stands.
5. `SECRET_KEY` falls back to a known default string when the environment variable is missing.
6. `/api/cargo/ai-search/` calls OpenAI with no per-user limit or spending cap, so an authenticated user can run up your bill.
7. The Telegram session file in `scraper/session/` is a full account credential. It is git-ignored, but there is no git yet, so the ignore rule has never been exercised.

### B. Operational

- Docker Desktop is not running now. Because every service has `restart: unless-stopped`, **starting Docker Desktop brings the whole bot stack back up by itself**, including the scraper reading Telegram and ports 3000 and 8000. My web stack will use a separate Compose project name, network, volumes and different host ports so both can coexist, but you should know it will happen.
- `OPENAI_API_KEY` in `.env` is **empty**. The scraper cannot parse new messages right now and, because errors are swallowed, it will not say so loudly.
- Migration `0002` removes an index that migration `0001` only creates on PostgreSQL. I did not run it, but it looks likely to fail on a fresh SQLite database. Not my concern for the web project; noted for your own local runs.

### C. Data quality (matters for the later real-data source)

- `price` is free text, so there is no reliable amount or currency.
- `cargo_type` and `vehicle_type` have a history of mixed-up values (your own notes record cargo types containing vehicle names and mojibake). Vehicle types are now normalised by a keyword table; cargo types are not.
- Locations are strings. "Toshkent viloyati" is produced by the prompt but is not in the constants list, so the alias table and the prompt disagree.
- No `pickup_date`, no `expires_at`. Expiry is "archived after 48 h" by a cron-style command that nothing schedules by itself (the README tells you to add crontab).

### D. Risks for the web project

- **Cost of the AI evaluation.** `make eval` with real OpenAI calls needs a key and money. I will ask before the first paid run (Phase 5). The rule-based fallback can be evaluated offline for free.
- **SSE on Django.** DRF views are synchronous. The stream endpoint will be a plain async Django view under an ASGI server reading Redis pub/sub, documented in OpenAPI by hand. This is a known pattern but it is the riskiest backend piece, so it gets a real test (resume with `Last-Event-ID`).
- **Map tiles.** "Needs no paid key" and "demo never breaks" pull against using the public OpenStreetMap tile servers (their usage policy does not allow a production site to depend on them). Candidates: a self-hosted regional vector-tile file, or a free hosted OSM-based vector tile service. To be researched against current docs and licences in Phase 4A, not decided now.
- **Fonts.** Uzbek Cyrillic needs `ў қ ғ ҳ`. The type family will be chosen by testing real strings, not from a font's marketing page.
- **Windows tooling.** `make` is not installed here (section 11).

---

## 10. The brief versus reality

| Brief says | Code says | Effect |
|---|---|---|
| Userbot reads "100+ groups" | `seed_groups.py` and `groups.json` list **7** groups. Older notes mention 5 to 10. The live count is in the database, which I did not open. | The demo is synthetic, so no impact. Please tell me the real number if the README will quote it. |
| OpenAI parses messages into loads | True (`gpt-4o-mini`, strict schema), but the key is **empty** now and nothing measures accuracy. | I will not claim any parser accuracy. |
| PostgreSQL storage | PostgreSQL in Compose; SQLite fallback locally. The DB is behind a Django REST service; bot and scraper never open it. | `BotDatabaseSource` may read over HTTP or with a read-only role. |
| aiogram bot | True, aiogram 3.7.0, long polling, in-memory FSM. | None. |
| "Possibly an early React/Vite frontend" | Exists: React 18, Vite 5, JavaScript, CSS Modules, axios, Telegram-only login. | Replace entirely. TypeScript strict and the new design system start from zero. |
| Load has `origin`, `destination` FKs to Location | Strings, mostly region-level. No coordinates. | Real-data mapping must resolve strings through aliases; unresolved ones are dropped or flagged. |
| `price_amount` Decimal + currency + negotiable | One free-text `price`. | Needs a price parser in the future real source. |
| `weight_tons` Decimal | `cargo_weight_kg` integer | Divide by 1000 into a Decimal. |
| `truck_type` | `vehicle_type` string (sometimes guessed by the model) | Map through a table; mark inferred values. |
| `pickup_date`, `expires_at`, `public_id`, `source_ref` | Not present | Derive or leave null. `source_ref` can be a keyed hash of `(group, message id)`. |
| `status` | `is_active` boolean | Map to active/expired. |
| `parse_confidence` | `ai_confidence` | Direct. |
| `fingerprint` | `content_hash` / `listing_key` | Use a new keyed fingerprint, not these. |
| Redis, Celery, SSE, OpenAPI, CI, tests | None exist | All new. |
| `make seed`, `make dev` | No Makefile; `make` is not installed on this machine | See section 12. |
| Paths `web/backend`, `docs/` | `backend/` and `frontend/` are the bot system's names | New code goes in a separate `web/` tree. Repository layout is the one open question (section 13). |

---

## 11. Environment on this machine

| Tool | State |
|---|---|
| Python | 3.12.10 (the existing Dockerfiles use 3.11-slim) |
| Node / npm | 22.20.0 / 11.7.0 |
| Docker | 29.5.3, Compose 5.1.4, **daemon not running** |
| git | 2.46.2; the project folder is **not** a repository |
| GNU make | **not installed** |
| psql, redis-server | not installed |
| Port 5432 | A native `postgres.exe` Windows service is listening. I did not connect to it and will not. |
| Port 5173 | A Node process is listening (probably a Vite dev server). |
| Ports 3000, 8000 | Used by the bot stack when it runs. |

The web stack will therefore avoid 3000, 5173, 5432 and 8000. Proposed host ports: API 8100, frontend dev server 5180, PostgreSQL 5440 (dev only), Redis 6380.

---

## 12. Proposed plan

Phases follow the brief. Adjustments I propose:

- **Phase 1:** new tree under its own folder, Compose project name `lfm`, `Makefile` as the single command interface (I install GNU Make with `winget` at the start of Phase 1 and record it in `docs/DECISIONS.md`), uvicorn as the ASGI server, PostgreSQL and Redis from official images, Celery with beat, GitHub Actions workflow. I will check current stable versions of Django, DRF, drf-spectacular, Celery, Vite, React, MapLibre and Tailwind in their docs before pinning anything.
- **Phase 2:** location seed from an open dataset with Uzbek, Russian and English names (GeoNames is the first candidate; its licence and the Uzbek/Russian name coverage are checked before I commit to it). The generator is seeded and deterministic and emits the three writing styles. Fingerprint formula and window are written to `docs/DECISIONS.md`.
- **`docs/REAL_DATA.md`** (written in Phase 2) will describe `BotDatabaseSource`: field mapping from section 10, the read-only role or read-only HTTP endpoint, and the privacy filter. Nothing is built.
- **Phases 3 to 7** as in the brief. Map tile source and font family are decided in Phase 4A with evidence.

### Three questions an interviewer would likely ask about this phase

1. **Why not simply read the bot's database for the website?**
   The bot's schema stores raw messages and phone numbers, and its API was never designed to be public. A separate database with a schema that has no personal columns makes a leak structurally impossible, and a `LoadSource` interface lets real data in later through a filter at the boundary.
2. **How did you find out how the existing system really works?**
   By reading code and migrations rather than trusting memory or the brief, then checking each claim (for example that the bot and scraper never open the database, and that the "parse" function in the backend is dead code). Where code and brief disagreed I recorded it in section 10.
3. **What would you fix first in the existing backend?**
   Authentication on the write and internal endpoints, `DEBUG` off in anything reachable from the internet, and removing `raw_text` and phone numbers from public serializers. I reported them but did not change them, because the task forbade touching the bot.

---

## 13. Repository layout (resolved)

**Decision (2026-12-24, owner): option B, one repository.** `git init` was run at the root, the bot system was committed unchanged as the baseline, and the three files with a plaintext password or real group names are listed in `.gitignore` so they never enter history. Consequence: the repository must not be made public until those files are cleaned and the ignore lines removed (recorded in `docs/DECISIONS.md`).

The options as they were put to the owner:

**Where does the web project live, and will it be published?**

The existing folder is not a git repository and contains real group names (`seed_groups.py`, `groups.json`), a plaintext password (`START.bat`) and a Telegram session path. A hiring manager is meant to read the code. Options:

- **A (recommended).** A git repository rooted at `web/` inside this folder (or a sibling folder). It contains only the new project, so it can be made public without a clean-up pass, and the bot tree stays untouched and untracked.
- **B.** One repository at the root of this folder. Simplest layout, but nothing can be published until the secrets and group names are removed from history-to-be.
