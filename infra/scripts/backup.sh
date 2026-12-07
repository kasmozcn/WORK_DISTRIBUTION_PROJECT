#!/bin/sh
set -eu

# GorevAkis — Kurum Ici Gunluk Yedekleme Betigi (IOG-12)
# Kullanim: docker compose -f infra/docker-compose.yml exec -T db sh /scripts/backup.sh

DB_NAME="${POSTGRES_DB:-gorevakis}"
DB_USER="${POSTGRES_USER:-gorevakis_admin}"
BACKUP_DIR="/backups"
TIMESTAMP="$(date +%Y%m%d_%H%M%S)"
BACKUP_FILE="${BACKUP_DIR}/${DB_NAME}_${TIMESTAMP}.sql.gz"

mkdir -p "${BACKUP_DIR}"

START_TS="$(date +%s)"
echo "[BACKUP] Basladi: db=${DB_NAME}, hedef=${BACKUP_FILE}"

pg_dump -U "${DB_USER}" -d "${DB_NAME}" --no-owner --format=plain | gzip -c > "${BACKUP_FILE}"
gzip -t "${BACKUP_FILE}"

END_TS="$(date +%s)"
ELAPSED=$((END_TS - START_TS))
FILE_SIZE="$(wc -c < "${BACKUP_FILE}")"

echo "[BACKUP] Tamamlandi: dosya=${BACKUP_FILE}, boyut=${FILE_SIZE} bayt, sure=${ELAPSED} sn"
