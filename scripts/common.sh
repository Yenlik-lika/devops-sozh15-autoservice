#!/usr/bin/env bash
# Ортақ функциялар (басқа скрипттер source арқылы қосады)
cd "$(dirname "${BASH_SOURCE[0]}")/.."
ROOT="$(pwd)"

log()  { echo "[$(date +%H:%M:%S)] $*"; }
fail() { echo "[$(date +%H:%M:%S)] ҚАТЕ: $*" >&2; exit 1; }

load_env() {
  [ -f .env ] || fail ".env табылмады. Алдымен ./scripts/deploy.sh іске қосыңыз"
  set -a; . ./.env; set +a
  APP_PORT="${APP_PORT:-8080}"
  BASE_URL="http://localhost:${APP_PORT}"
}

# /health 200 қайтарғанша күту (секунд)
wait_health() {
  local timeout="${1:-90}" i=0
  until curl -fsS "${BASE_URL}/health" >/dev/null 2>&1; do
    i=$((i + 2)); [ "$i" -ge "$timeout" ] && return 1
    sleep 2
  done
}
