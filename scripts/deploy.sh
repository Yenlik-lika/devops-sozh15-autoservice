#!/usr/bin/env bash
# Қосымшаны бір командамен орналастыру: ./scripts/deploy.sh
set -euo pipefail
source "$(dirname "$0")/common.sh"

command -v docker >/dev/null || fail "docker орнатылмаған"
docker compose version >/dev/null 2>&1 || fail "docker compose плагині жоқ"

if [ ! -f .env ]; then
  log ".env жоқ: .env.example негізінде кездейсоқ құпиясөзбен жасалады"
  cp .env.example .env
  pw="$(head -c 48 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | head -c 24)"
  sed -i "s/^POSTGRES_PASSWORD=.*/POSTGRES_PASSWORD=${pw}/" .env
  chmod 600 .env
fi
load_env

log "1/4 compose файлын тексеру"
docker compose config -q

log "2/4 бейнені жинау және сервистерді іске қосу"
docker compose up -d --build

log "3/4 /health күту (ең көбі 90 с)"
if wait_health 90; then
  log "қолданба дайын: ${BASE_URL}/health -> $(curl -fsS "${BASE_URL}/health")"
else
  docker compose logs --tail=50 app >&2
  fail "қолданба 90 секундта дайын болмады"
fi

log "4/4 сервистер күйі"
docker compose ps
