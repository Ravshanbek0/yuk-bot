#!/bin/sh
# Start command of the API on Render (`dockerCommand` in the repository's render.yaml).
#
# It lives in a file, not inline in render.yaml, because Render did not run a quoted
# `/bin/sh -c '...'` as written: the whole string was taken as one command name and the
# service exited with status 127 ("not found"). `sh start.sh` has nothing to quote.
#
# 1. Migrate through Neon's direct (unpooled) address; the app itself uses the pooled one.
#    `migrate` does nothing when nothing is new, so every deploy can run it.
# 2. Replace this shell with the server, so it receives Render's stop signal (SIGTERM).
set -e

: "${DATABASE_URL_UNPOOLED:?DATABASE_URL_UNPOOLED is not set (Render dashboard, Environment)}"

DATABASE_URL="$DATABASE_URL_UNPOOLED" python manage.py migrate --noinput

# Optional (SEED_DEMO_ON_START=true, set in render.yaml): fill an empty database with the
# synthetic demo dataset. Render has no shell on the free plan, and this way the database
# password never has to leave Render. `seed_demo` changes nothing when the data is already
# there, so it is safe on every start. It runs BEFORE the server starts on purpose: the demo
# clock must not shift loads while they are still being created. If it fails, the API still
# starts (empty) and the log says why, instead of the whole service being down.
if [ "${SEED_DEMO_ON_START:-}" = "true" ]; then
    DATABASE_URL="$DATABASE_URL_UNPOOLED" python manage.py seed_demo \
        || echo "seed_demo failed (exit $?); starting without demo data"
fi

# Render sets PORT (10000 by default) and expects the service to listen on it.
exec uvicorn config.asgi:application --host 0.0.0.0 --port "${PORT:-10000}"
