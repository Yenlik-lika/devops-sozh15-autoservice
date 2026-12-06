#!/usr/bin/env bash
# Қалпына келтіру:
#   ./scripts/restore.sh <файл.sql.gz> test     -> уақытша ДҚ-ға (тексеру үшін, негізгі ДҚ-ға тиіспейді)
#   ./scripts/restore.sh <файл.sql.gz> main     -> негізгі ДҚ-ны дамптан толық қайта жазады
set -euo pipefail
source "$(dirname "$0")/common.sh"
load_env

file="${1:-}"; mode="${2:-test}"
[ -n "$file" ] && [ -f "$file" ] || fail "қолданылуы: $0 <файл.sql.gz> [test|main]"
gzip -t "$file" || fail "мұрағат бүлінген"

case "$mode" in
  test) target="${POSTGRES_DB}_restore_test"
        log "тексеру ДҚ-сы жасалады: ${target}"
        docker compose exec -T db sh -c "dropdb -U \"\$POSTGRES_USER\" --if-exists ${target} && createdb -U \"\$POSTGRES_USER\" ${target}" ;;
  main) target="${POSTGRES_DB}"
        log "НЕГІЗГІ ДҚ қайта жазылады: ${target}" ;;
  *)    fail "режим test немесе main болуы керек" ;;
esac

gunzip -c "$file" | docker compose exec -T db sh -c \
  "psql -q -v ON_ERROR_STOP=1 -U \"\$POSTGRES_USER\" -d ${target}" >/dev/null
log "дамп қайта жүктелді -> ${target}"

echo "--- ${target}: жазбалар саны ---"
docker compose exec -T db sh -c "psql -U \"\$POSTGRES_USER\" -d ${target} -At -F ' = ' -c \
 \"SELECT 'clients', count(*) FROM clients UNION ALL SELECT 'cars', count(*) FROM cars \
   UNION ALL SELECT 'mechanics', count(*) FROM mechanics UNION ALL SELECT 'orders', count(*) FROM orders \
   UNION ALL SELECT 'order_items', count(*) FROM order_items\""
