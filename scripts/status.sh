#!/usr/bin/env bash
# Күйді тексеру: ./scripts/status.sh
set -uo pipefail
source "$(dirname "$0")/common.sh"
load_env

echo "=== docker compose ps ==="
docker compose ps
echo
echo "=== /health ==="
code="$(curl -s -o /tmp/health.json -w '%{http_code}' "${BASE_URL}/health" || true)"
echo "HTTP ${code}  $(cat /tmp/health.json 2>/dev/null)"
echo
echo "=== docker stats (CPU / жад) ==="
docker stats --no-stream --format 'table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}\t{{.MemPerc}}\t{{.NetIO}}'
echo
echo "=== соңғы 200 лог жолындағы деңгейлер ==="
docker compose logs --no-color --tail=200 app 2>/dev/null \
  | grep -oE 'level=[A-Z]+' | sort | uniq -c
[ "${code}" = "200" ]
