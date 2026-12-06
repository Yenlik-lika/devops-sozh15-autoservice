#!/usr/bin/env bash
# SQL-дамп жасау: ./scripts/backup.sh   (cron: 0 3 * * * /path/scripts/backup.sh)
set -euo pipefail
source "$(dirname "$0")/common.sh"
load_env

BACKUP_DIR="${BACKUP_DIR:-./backups}"
KEEP="${BACKUP_KEEP:-7}"           # соңғы 7 көшірме сақталады
mkdir -p "$BACKUP_DIR"
file="${BACKUP_DIR}/${POSTGRES_DB}_$(date +%Y%m%d_%H%M%S).sql.gz"

log "дамп жасалуда -> ${file}"
docker compose exec -T db sh -c \
  'pg_dump -U "$POSTGRES_USER" --clean --if-exists --no-owner "$POSTGRES_DB"' \
  | gzip > "$file"

gzip -t "$file" || fail "мұрағат бүлінген"
[ -s "$file" ] || fail "дамп бос"
tables="$(gunzip -c "$file" | grep -c '^CREATE TABLE')"
log "дайын: $(du -h "$file" | cut -f1), кестелер саны: ${tables}"

# ескі көшірмелерді жою (соңғы KEEP қалады)
ls -1t "${BACKUP_DIR}"/*.sql.gz 2>/dev/null | tail -n +"$((KEEP + 1))" | xargs -r rm -v
log "қолжетімді көшірмелер:"; ls -1t "${BACKUP_DIR}"/*.sql.gz
echo "$file" > "${BACKUP_DIR}/.last"
