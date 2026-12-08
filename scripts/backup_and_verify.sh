#!/usr/bin/env bash
set -euo pipefail

# Загружаем переменные из .env, если файл существует
if [[ -f ".env" ]]; then
  set -a
  source .env
  set +a
fi

# Параметры (подставьте имя сервиса PostgreSQL из вашего compose.yaml, если оно отличается от "postgres")
PG_SERVICE="${PG_SERVICE:-postgres}"
PG_USER="${POSTGRES_USER:-postgres}"
PG_DB="${POSTGRES_DB:-social_analytics_test}"
BACKUP_DIR="${BACKUP_DIR:-./backups}"
RETENTION_DAYS="${RETENTION_DAYS:-14}"

TIMESTAMP="$(date +%Y%m%d_%H%M%S)"
DUMP_FILE="${BACKUP_DIR}/${PG_DB}_${TIMESTAMP}.dump"
VERIFY_DB="${PG_DB}_restore_check"

mkdir -p "${BACKUP_DIR}"

cleanup() {
  docker compose exec -T "${PG_SERVICE}" \
    psql -U "${PG_USER}" -d postgres -v ON_ERROR_STOP=1 \
    -c "DROP DATABASE IF EXISTS ${VERIFY_DB} WITH (FORCE);" >/dev/null 2>&1 || true
}
trap cleanup EXIT

echo "[1/4] Создание логического бэкапа (pg_dump -Fc) -> ${DUMP_FILE}"
docker compose exec -T "${PG_SERVICE}" \
  pg_dump -U "${PG_USER}" -d "${PG_DB}" -Fc --no-acl --verbose \
  > "${DUMP_FILE}"

if [[ ! -s "${DUMP_FILE}" ]]; then
  echo "Ошибка: файл дампа пуст." >&2
  exit 1
fi

echo "[2/4] Проверка читаемости архива (pg_restore -l)"
docker compose exec -T "${PG_SERVICE}" pg_restore -l < "${DUMP_FILE}" >/dev/null

echo "[3/4] Тестовое восстановление в изолированную БД ${VERIFY_DB}"
docker compose exec -T "${PG_SERVICE}" \
  psql -U "${PG_USER}" -d postgres -v ON_ERROR_STOP=1 \
  -c "DROP DATABASE IF EXISTS ${VERIFY_DB} WITH (FORCE);" \
  -c "CREATE DATABASE ${VERIFY_DB};"

docker compose exec -T "${PG_SERVICE}" \
  pg_restore -U "${PG_USER}" -d "${VERIFY_DB}" --exit-on-error --no-owner \
  < "${DUMP_FILE}"

echo "[4/4] Контрольная сверка количества строк после восстановления"
docker compose exec -T "${PG_SERVICE}" \
  psql -U "${PG_USER}" -d "${VERIFY_DB}" -v ON_ERROR_STOP=1 -c "
    SELECT 'platforms' AS table_name, COUNT(*) AS rows FROM platforms
    UNION ALL SELECT 'companies', COUNT(*) FROM companies
    UNION ALL SELECT 'communities', COUNT(*) FROM communities
    UNION ALL SELECT 'ad_campaigns', COUNT(*) FROM ad_campaigns
    UNION ALL SELECT 'posts', COUNT(*) FROM posts
    UNION ALL SELECT 'metric_snapshots', COUNT(*) FROM metric_snapshots
    UNION ALL SELECT 'mv_latest_post_metrics', COUNT(*) FROM mv_latest_post_metrics;
  "

# Ротация старых копий
find "${BACKUP_DIR}" -type f -name "${PG_DB}_*.dump" -mtime +"${RETENTION_DAYS}" -delete

echo "Готово: бэкап сохранен (${DUMP_FILE}) и успешно проверен восстановлением."