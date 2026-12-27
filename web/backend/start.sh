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

# Render sets PORT (10000 by default) and expects the service to listen on it.
exec uvicorn config.asgi:application --host 0.0.0.0 --port "${PORT:-10000}"
