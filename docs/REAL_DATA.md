# Real data: how the bot's database could feed the web project later

**Status: design only. Nothing here is built, and no code in this repository connects to the
bot's database.** `DATA_SOURCE=demo` is the only value the settings accept. This note exists
so that switching to real data later is a matter of writing one class, not redesigning
ingestion, and so that the privacy problems are decided before anyone is tempted to
shortcut them.

Source of facts: `docs/DISCOVERY.md` (sections 3, 4, 5, 8, 9C), read from the bot's models
and migrations, not from its running database.

## The seam

Ingestion only knows `LoadSource` (`apps/ingest/sources/base.py`): a `name` and a
`fetch()` that yields validated `SourceLoad` objects. The demo generator is one
implementation. A `BotDatabaseSource` would be a second one. Everything downstream
(place matching, classification, fingerprint, de-duplication, storage, live events) is the
same code and does not know which source it is reading.

## Where the privacy boundary sits

The first line of defence is **the database role, not the Python code**:

- A dedicated read-only PostgreSQL role for the bot database, with **column-level
  `GRANT SELECT`** on `cargo_cargolisting` for only the columns in the table below. The
  role cannot read `raw_text`, `contact_info`, the hashes, the group or the Telegram ids,
  so a bug or a typo in the source cannot leak them.
- Its connection string lives in `.env` as a separate variable and never appears in
  Compose files, logs or git.
- A test would assert that the SQL the source runs names none of the forbidden columns.

The second line is the structure the web database already has: no free-text column, so
text from the bot database cannot be stored even by mistake.

## Field mapping

| Bot column (`cargo_cargolisting`) | Web field | Rule |
|---|---|---|
| `id` | `source_ref` | `HMAC-SHA256(server secret, id)`. Never the row id, never a Telegram id. |
| `origin_region`, `destination_region` | `origin`, `destination` | Matched with the alias table. The bot's prompt turns districts into regions ("Chirchiq" becomes "Toshkent viloyati"), so most real places resolve to the regional centre, not the town. The map would show an approximate point. Strings with no alias are rejected and counted. |
| `destination_region` is null | rejected | The web project needs a route. Counted as `missing_destination`. |
| `cargo_type` (free text) | `cargo_type` | `classify_cargo`; anything unrecognised becomes `other`. The bot's own history shows vehicle names and broken encodings in this column, so expect a large `other` share. Measure it and publish the number. |
| `cargo_weight_kg` | `weight_tons` | Kilograms to tonnes (`Decimal`). Null, zero, negative or above 100 t becomes null (the record is kept, the value is dropped). |
| `cargo_volume_m3` | `volume_m3` | Same treatment, upper bound 500. |
| `vehicle_type` | `truck_type` | **Always null.** The bot's prompt tells the model to guess the vehicle from the weight and the quality gate then requires a value, so a stored vehicle type may be an inference, and nothing records which. The project rule is "missing is null, never a guess". Revisit only if the scraper starts recording whether the text named the vehicle. |
| `price` (free text) | `price_amount`, `price_currency`, `price_negotiable` | Needs a small parser: "kelishiladi", "договорная" set `price_negotiable`; "1500$", "1500 USD" is USD; "4 500 000 so'm" is UZS. A bare "15 mln" has no currency, so the amount stays null. The parser needs its own labelled test set before it is trusted. |
| `posted_at` | `posted_at` | Already UTC. |
| none | `expires_at` | The bot has no expiry. It archives after 48 hours, so `posted_at + 48 h`, the same default the demo uses. |
| `is_active` | `status` | False becomes `closed` (the bot also clears it when a reply says the load is gone). True and inside 48 hours is `active`. |
| `ai_confidence` | `parse_confidence` | As is. |
| `raw_text`, `contact_info` | not read | Never selected. |
| `content_hash`, `listing_key` | not read | `listing_key` is an unsalted hash of the last 9 phone digits plus the route, so it is the phone number in disguise. The web fingerprint uses no phone. |
| `source_group_id`, `telegram_message_id` | not read | Group names and ids are personal data in this project's rules. |

## Running it

- **Backlog first, then a poll.** One pass in batches over rows by `id`, then a loop that
  asks for rows above the last `id` seen. The watermark is a convenience only: ingestion is
  idempotent on `(source, source_ref)`, so replaying rows is harmless.
- **De-duplication differs on purpose.** The bot already merges by phone and route inside
  48 hours. The web project merges by route, cargo, weight and truck inside 48 hours of
  `posted_at`, without the phone (`docs/DECISIONS.md`). Counts will not match the bot's
  and that is expected.
- **Fresh data only matters if the bot runs.** The OpenAI key in the bot's `.env` was empty
  when this was written, so the scraper stored nothing new. A real feed would be as stale
  as the bot's own pipeline.

## Before this is allowed to run

These are decisions for the owner, not for the code:

1. **The messages come from groups whose members did not agree to a public map.** Even with
   every personal field removed, a live public feed of real loads, routes and prices could
   harm the group owners or the shippers. Decide whether that is acceptable, or whether
   real data stays on a private deployment.
2. **The bot system has open security findings** (`docs/DISCOVERY.md` section 9A). They
   should be fixed before a second system is given a read role on its database.
3. **The three ignored bot files** (`START.bat`, `scraper/groups.json`,
   `seed_groups.py`) must be cleaned before the repository can ever be public.

## Tests that must exist before the source is enabled

- The privacy end-to-end test from `apps/ingest/tests/test_privacy.py`, run against a
  stand-in bot table that contains phone numbers, handles and names in `raw_text` and
  `contact_info`.
- A test that the source's SQL selects only the allowed columns.
- Price-parser accuracy on a labelled set, measured by a command in this repository.
- The reject report: how many real rows are rejected, and why.
