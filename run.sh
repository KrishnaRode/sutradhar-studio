#!/usr/bin/env bash
# Start (or restart) Sutradhar Studio — backend :8000 + frontend :3000.
# Usage:  ./run.sh          (start/restart both, run in background)
#         ./run.sh stop     (stop both)
#         ./run.sh logs      (tail both logs)
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BE_LOG=/tmp/sutradhar-backend.log
FE_LOG=/tmp/sutradhar-frontend.log

stop() {
  echo "Stopping…"
  lsof -ti:8000 | xargs kill -9 2>/dev/null || true
  lsof -ti:3000 | xargs kill -9 2>/dev/null || true
}

case "${1:-start}" in
  stop) stop; echo "Stopped."; exit 0 ;;
  logs) tail -n 40 -f "$BE_LOG" "$FE_LOG"; exit 0 ;;
esac

stop
sleep 1

echo "Starting backend  (:8000)…"
( cd "$ROOT/backend" && source .venv/bin/activate && nohup uvicorn app.main:app --port 8000 > "$BE_LOG" 2>&1 & )

echo "Starting frontend (:3000)…"
( cd "$ROOT/frontend" && nohup npm run dev > "$FE_LOG" 2>&1 & )

printf "Waiting for servers"
for _ in $(seq 1 20); do
  if curl -s -o /dev/null http://localhost:3000/ 2>/dev/null && curl -s -o /dev/null http://localhost:8000/health 2>/dev/null; then
    echo " ready."
    echo "  → http://localhost:3000   (backend http://localhost:8000/docs)"
    echo "  logs: ./run.sh logs   |   stop: ./run.sh stop"
    exit 0
  fi
  printf "."; sleep 2
done
echo
echo "Servers didn't come up in time. Check logs:  ./run.sh logs"
exit 1
