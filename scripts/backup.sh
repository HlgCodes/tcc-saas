#!/usr/bin/env bash
# Backup de la base de datos PostgreSQL del TCC SaaS
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ENV_FILE="$ROOT/backend/.env"
BACKUP_DIR="$ROOT/backups"
mkdir -p "$BACKUP_DIR"

# Cargar .env
set -a
[ -f "$ENV_FILE" ] && source "$ENV_FILE"
set +a

# Extraer credenciales de DATABASE_URL (postgresql+psycopg2://user:pass@host:port/db)
DB_URL="${DATABASE_URL:-postgresql+psycopg2://decosuite:decosuite@localhost:5432/tcc_saas}"
REGEX='postgresql\+psycopg2://([^:]+):([^@]+)@([^:/]+):([0-9]+)/(.+)'
if [[ "$DB_URL" =~ $REGEX ]]; then
  DB_USER="${BASH_REMATCH[1]}"
  DB_PASS="${BASH_REMATCH[2]}"
  DB_HOST="${BASH_REMATCH[3]}"
  DB_PORT="${BASH_REMATCH[4]}"
  DB_NAME="${BASH_REMATCH[5]}"
else
  echo "No se pudo parsear DATABASE_URL"
  exit 1
fi

STAMP=$(date +%Y%m%d_%H%M%S)
FILE="$BACKUP_DIR/${DB_NAME}_$STAMP.dump"

echo ">> Backup de $DB_NAME -> $FILE"
PGPASSWORD="$DB_PASS" pg_dump -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -Fc -f "$FILE"
echo "OK: $FILE ($(du -h "$FILE" | cut -f1))"

# Rotacion: mantener solo los ultimos 10
ls -t "$BACKUP_DIR/${DB_NAME}_"*.dump 2>/dev/null | tail -n +11 | xargs -r rm --