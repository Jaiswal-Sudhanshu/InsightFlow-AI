#!/usr/bin/env bash
set -euo pipefail

python -m uvicorn main:app --app-dir /app/backend --host 127.0.0.1 --port 8000 &
api_pid=$!
HOSTNAME=0.0.0.0 PORT="${PORT:-3000}" node /app/frontend/server.js &
web_pid=$!

stop() {
    kill "$api_pid" "$web_pid" 2>/dev/null || true
    wait "$api_pid" "$web_pid" 2>/dev/null || true
}
trap 'stop; exit 0' TERM INT

status=0
wait -n "$api_pid" "$web_pid" || status=$?
stop
exit "$status"
