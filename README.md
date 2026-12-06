# Автосервис және техникалық қызмет көрсету жүйесі

**СӨЖ №15 · DevOps қолданбалы аспектілері · вариант 22**
Клиенттерді, көліктерді, жөндеу тапсырыстарын және шеберлерді есепке алу; жөндеу құнын есептеу;
Docker-де орналастыру және `docker stats` арқылы бақылау.

## Архитектура

```mermaid
flowchart LR
    U[Пайдаланушы / браузер] -->|HTTP :8080| A
    subgraph frontend [frontend желісі]
        A[app: Flask + gunicorn<br/>non-root, read-only]
    end
    subgraph backend [backend желісі - internal]
        D[(db: PostgreSQL 16<br/>том pgdata)]
    end
    A -->|SQL :5432| D
    B[backup.sh / restore.sh] -.->|pg_dump / psql| D
    CI[GitHub Actions] -.->|lint, test, build| A
```

| Сервис | Бейне | Рөлі | Желі |
|---|---|---|---|
| `app` | `python:3.12.8-slim-bookworm` (өз Dockerfile) | REST API + веб-бет, `/health` | frontend + backend |
| `db` | `postgres:16.4-alpine` | деректер қоры, том `pgdata` | тек backend (internal) |

## Жылдам іске қосу

```bash
git clone https://github.com/Yenlik-lika/devops-sozh15-autoservice.git
cd devops-sozh15-autoservice
./scripts/deploy.sh          # .env жоқ болса, кездейсоқ құпиясөзбен жасайды
./scripts/seed.sh            # демо-деректер
./scripts/status.sh          # ps + /health + docker stats + лог деңгейлері
```

Веб-бет: <http://localhost:8080/> · денсаулық: <http://localhost:8080/health>

## API

| Әдіс | Жол | Сипаттама |
|---|---|---|
| GET | `/health` | 200 `{"status":"ok","db":"up"}` немесе 503, ДҚ жоқ болса |
| GET/POST | `/clients`, `/cars`, `/mechanics` | анықтамалықтар |
| GET | `/services` | қызметтер прайсы (норма-сағат) |
| POST/GET | `/orders`, `/orders/<id>` | жөндеу тапсырысы және құн есебі |
| POST | `/orders/<id>/items` | тапсырысқа қызмет қосу (`service_id`, `qty`, `parts_cost`) |
| PATCH | `/orders/<id>/status` | `new → in_progress → done` (немесе `cancelled`) |

**Құнды есептеу** (`app/pricing.py`): жұмыс = норма-сағат × саны × шебер ставкасы;
шұғыл тапсырыс — жұмысқа +20 %; тұрақты клиентке жеңілдік (5 орындалған тапсырыстан 5 %,
10-нан 10 %); ҚҚС (`VAT_RATE`, оқу мақсатындағы шартты 12 %).

## Скрипттер

| Скрипт | Міндеті |
|---|---|
| `scripts/deploy.sh` | `.env` дайындау, `docker compose up -d --build`, `/health` күту |
| `scripts/status.sh` | `docker compose ps`, `/health`, `docker stats`, лог деңгейлері |
| `scripts/backup.sh` | `pg_dump` → `backups/*.sql.gz`, тексеру, соңғы 7 көшірме |
| `scripts/restore.sh <файл> test\|main` | тексеру ДҚ-сына немесе негізгі ДҚ-ға қалпына келтіру |
| `scripts/simulate-failure.sh` | `db` тоқтатылады → `/health` 503 → қалпына келеді |
| `scripts/audit.sh` | non-root, ашық порттар, құпиялар, контейнер шектеулері |
| `scripts/seed.sh`, `scripts/load.sh` | демо-деректер және жеңіл жүктеме |

Автоматты бэкап (cron): `0 3 * * * /path/to/repo/scripts/backup.sh >> /var/log/autoservice-backup.log 2>&1`

## Қалпына келтіру регламенті

1. `ls -lt backups/` — қажетті көшірмені таңдау.
2. `./scripts/restore.sh backups/<файл>.sql.gz test` — алдымен уақытша ДҚ-да тексеру (жазбалар саны сәйкес пе).
3. `./scripts/restore.sh backups/<файл>.sql.gz main` — негізгі ДҚ-ны қайта жазу.
4. `./scripts/status.sh` және `/orders` арқылы тексеру.

## Қауіпсіздік

- құпиялар `.env` ішінде, `.gitignore` арқылы жасырылған, репозиторийде тек `.env.example`;
- қолданба `appuser` (UID 10001) атынан, `read_only` файлдық жүйемен, `cap_drop: ALL`;
- `db` порты сыртқа ашылмайды, `backend` желісі `internal`;
- бейнелердің нақты нұсқалары бекітілген (`latest` жоқ).

## CI/CD

- `.github/workflows/ci.yml` — әр push/PR: `flake8`, `pytest` (PostgreSQL service-пен), Docker бейнесін жинау, non-root тексеру.
- `.github/workflows/demo.yml` (қолмен іске қосылады) — толық сценарий: орналастыру, API, мониторинг, бэкап, апат, қалпына келтіру, аудит, скриншоттар.

## Git тармақтары

`main` — тұрақты нұсқа; `feature/*` — әр функционал бөлек тармақта, `main`-ге merge арқылы қосылады.
