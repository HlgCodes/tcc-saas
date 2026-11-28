#!/usr/bin/env bash
# Restaurar la base de datos PostgreSQL del TCC SaaS desde un backup
# Uso: ./restore.sh backups/tcc_saas_YYYYMMDD_HHMMSS.dump
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ENV_FILE="$ROOT/backend/.env"

if [ -z "$1" ]; then
  echo "Uso: $0 <archivo.dump>"
  ls -t "$ROOT/backups/"*.dump 2>/dev/null | head -5
  exit 1
fi
FILE="$1"

set -a
[ -f "$ENV_FILE" ] && source "$ENV_FILE"
set +a

DB_URL="${DATABASE_URL:-postgresql+psycopg2://decosuite:decosuite@localhost:5432/tcc_saas}"
REGEX='postgresql\+psycopg2://([^:]+):([^@]+)@([^:/]+):([0-9]+)/(.+)'
if [[ "$DB_URL" =~ $REGEX ]]; then
  DB_USER="${BASH_REMATCH[1]}"; DB_PASS="${BASH_REMATCH[2]}"
  DB_HOST="${BASH_REMATCH[3]}"; DB_PORT="${BASH_REMATCH[4]}"
  DB_NAME="${BASH_REMATCH[5]}"
else
  echo "No se pudo parsear DATABASE_URL"; exit 1
fi

read -p "Esto REEMPLAZARA la base '$DB_NAME' con $FILE. Continuar? (y/N): " ok
[ "$ok" = "y" ] || exit 1

echo ">> Restaurando..."
PGPASSWORD="$DB_PASS" pg_restore -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" \
  -d "$DB_NAME" --clean --if-exists "$FILE"
echo "OK restaurado."