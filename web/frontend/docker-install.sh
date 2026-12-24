#!/bin/sh
# Installs dependencies into the node_modules volume, but only when package-lock.json
# changed. `npm install` is used instead of `npm ci` on purpose: npm ci deletes
# node_modules first, and a mounted volume cannot be removed (EBUSY).
set -eu

stamp=node_modules/.lock-hash
current=$(sha256sum package-lock.json | cut -d' ' -f1)

if [ ! -f "$stamp" ] || [ "$(cat "$stamp")" != "$current" ]; then
  npm install --no-audit --no-fund
  echo "$current" > "$stamp"
fi
