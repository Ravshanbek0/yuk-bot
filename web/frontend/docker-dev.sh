#!/bin/sh
set -eu

sh docker-install.sh
exec npm run dev -- --host 0.0.0.0
