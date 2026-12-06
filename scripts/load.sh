#!/usr/bin/env bash
# Жеңіл жүктеме: docker stats-та CPU/жад өзгерісін көру үшін. ./scripts/load.sh [сұраныс саны]
set -euo pipefail
BASE_URL="${BASE_URL:-http://localhost:8080}"
n="${1:-300}"
echo "жүктеме: ${n} сұраныс (/orders, /health, /services)"
for i in $(seq 1 "$n"); do
  curl -fsS -o /dev/null "${BASE_URL}/orders" &
  curl -fsS -o /dev/null "${BASE_URL}/health" &
  curl -fsS -o /dev/null "${BASE_URL}/services" &
  [ $((i % 20)) -eq 0 ] && wait
done
wait
echo "дайын"
