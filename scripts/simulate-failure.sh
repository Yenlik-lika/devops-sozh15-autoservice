#!/usr/bin/env bash
# Бір сервистің апатын модельдеу: ДҚ контейнерін тоқтатып, қолданбаның реакциясын көру
set -uo pipefail
source "$(dirname "$0")/common.sh"
load_env

log "1) бастапқы күй"
echo "   /health -> HTTP $(curl -s -o /dev/null -w '%{http_code}' "${BASE_URL}/health")"

log "2) АПАТ: db контейнері тоқтатылады"
docker compose stop db >/dev/null
sleep 3
code="$(curl -s -o /tmp/h.json -w '%{http_code}' "${BASE_URL}/health")"
echo "   /health -> HTTP ${code}  $(cat /tmp/h.json)"
echo "   /orders -> HTTP $(curl -s -o /dev/null -w '%{http_code}' "${BASE_URL}/orders")"

log "3) healthcheck 'unhealthy' болуын күтеміз (15 с * 3 сәтсіздік)"
for i in $(seq 1 30); do
  st="$(docker inspect --format '{{.State.Health.Status}}' autoservice-app)"
  [ "$st" = "unhealthy" ] && break
  sleep 3
done
echo "   autoservice-app health = ${st}"

log "4) логтағы ERROR жолдары (қолданба апатты тіркеді)"
docker compose logs --no-color --tail=100 app | grep 'level=ERROR' | tail -n 4

log "5) ҚАЛПЫНА КЕЛТІРУ: db қайта іске қосылады"
docker compose start db >/dev/null
if wait_health 90; then
  echo "   /health -> HTTP 200  $(curl -fsS "${BASE_URL}/health")"
  echo "   деректер сақталды (том): тапсырыс саны = $(curl -fsS "${BASE_URL}/orders" | jq length)"
else
  fail "қолданба қалпына келмеді"
fi
log "апат модельдеуі аяқталды: ${code} -> 200"
[ "${code}" = "503" ]
