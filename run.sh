#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")"
PORT="${TACOPS_PORT:-8898}"
python3 server.py &
PID=$!
trap 'kill "$PID" 2>/dev/null || true' INT TERM
sleep 1
URL="http://127.0.0.1:${PORT}/tacops"
(command -v xdg-open >/dev/null 2>&1 && xdg-open "$URL") || true
wait "$PID"
