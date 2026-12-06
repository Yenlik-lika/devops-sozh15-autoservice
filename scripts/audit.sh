#!/usr/bin/env bash
# Базалық қауіпсіздік аудиті: ./scripts/audit.sh  (кез келген FAIL болса, нөлден өзге код қайтарады)
set -uo pipefail
source "$(dirname "$0")/common.sh"
load_env
bad=0
ok()   { echo "PASS  $*"; }
nok()  { echo "FAIL  $*"; bad=1; }
chk()  { if eval "$2"; then ok "$1"; else nok "$1"; fi; }

echo "=== 1. Пайдаланушылар (non-root) ==="
uid="$(docker compose exec -T app id -u)"
echo "app контейнері: $(docker compose exec -T app id)"
chk "app root емес пайдаланушымен жұмыс істейді (uid=${uid})" '[ "$uid" != "0" ]'
echo "db процестері (алғашқы 4):"; docker exec autoservice-db ps -o user,pid,comm | head -4
chk "postgres процесі root емес пайдаланушымен жұмыс істейді" 'docker exec autoservice-db ps -o user,comm | grep -q "^postgres "'

echo; echo "=== 2. Ашық порттар ==="
docker ps --filter name=autoservice --format 'table {{.Names}}\t{{.Ports}}'
chk "db порты сыртқа ашылмаған" '! docker ps --format "{{.Names}} {{.Ports}}" | grep autoservice-db | grep -q "0.0.0.0"'
chk "app тек бір порт (${APP_PORT}) жариялайды" '[ "$(docker port autoservice-app | wc -l)" -le 2 ]'
chk "backend желісі internal (интернетсіз)" '[ "$(docker network inspect autoservice_backend --format "{{.Internal}}")" = "true" ]'

echo; echo "=== 3. Контейнер шектеулері ==="
docker inspect autoservice-app --format 'ReadonlyRootfs={{.HostConfig.ReadonlyRootfs}} CapDrop={{.HostConfig.CapDrop}} SecurityOpt={{.HostConfig.SecurityOpt}} Memory={{.HostConfig.Memory}}'
chk "app: файлдық жүйе тек оқуға" '[ "$(docker inspect autoservice-app --format "{{.HostConfig.ReadonlyRootfs}}")" = "true" ]'
chk "app: барлық capabilities алынған (cap_drop ALL)" 'docker inspect autoservice-app --format "{{.HostConfig.CapDrop}}" | grep -q ALL'
chk "app: жад шектелген" '[ "$(docker inspect autoservice-app --format "{{.HostConfig.Memory}}")" -gt 0 ]'

echo; echo "=== 4. Құпиялар ==="
if git rev-parse --git-dir >/dev/null 2>&1; then
  chk ".env .gitignore арқылы жасырылған" 'git check-ignore -q .env'
  chk ".env Git-те бақыланбайды" '[ -z "$(git ls-files .env)" ]'
  chk "құпиясөз бақыланатын файлдарда жоқ" '! git grep -qF "$POSTGRES_PASSWORD" -- . ":!.env.example" 2>/dev/null'
else
  echo "(git-репозиторий емес, бұл тексеру өткізілді)"
fi
chk ".env рұқсаты 600" '[ "$(stat -c %a .env)" = "600" ]'

echo; [ "$bad" = "0" ] && echo "НӘТИЖЕ: барлық тексеру өтті" || echo "НӘТИЖЕ: ескертулер бар"
exit "$bad"
