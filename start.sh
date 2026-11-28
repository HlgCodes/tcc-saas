#!/usr/bin/env bash
# TCC SaaS - Levantar todo el sistema en local (backend + frontend)
# Uso:
#   ./start.sh            Todo en local (recomendado para la revision del TCC)
#   ./start.sh --local    Alias retrocompatible; hoy todo corre en local
set -e

ROOT="$(cd "$(dirname "$0")" && pwd)"
BACKEND="$ROOT/backend"
FRONTEND="$ROOT/frontend"
ENV_FILE="$BACKEND/.env"
if [ -n "${1:-}" ] && [ "$1" != "--local" ]; then
  echo "!! ERROR: opcion desconocida: $1 (usa './start.sh' o './start.sh --local')" >&2
  exit 1
fi

# ---------- 1. Verificar prerequisitos ----------
echo ">> Verificando prerequisitos..."
fail() { echo "!! ERROR: $1" >&2; echo "   Ver README.md (seccion Requisitos)." >&2; exit 1; }

command -v python3 >/dev/null 2>&1 || fail "Python 3 no encontrado"
command -v node >/dev/null 2>&1 || fail "Node.js no encontrado"
command -v npm >/dev/null 2>&1 || fail "npm no encontrado"
command -v psql >/dev/null 2>&1 || echo "   (aviso: psql no esta en PATH; solo necesario para backups)"

# Python: preferir venv del proyecto (raiz o backend), luego el sistema
PYTHON=""
for candidate in \
  "$ROOT/.venv/bin/python" \
  "$ROOT/../../.venv/bin/python" \
  "$BACKEND/.venv/bin/python" \
  "$(command -v python3 || true)"; do
  if [ -n "$candidate" ] && [ -x "$candidate" ]; then
    # Verificar que tenga fastapi
    if "$candidate" -c "import fastapi, sqlalchemy, jwt, bcrypt" >/dev/null 2>&1; then
      PYTHON="$candidate"
      break
    fi
  fi
done

# Ultimo recurso: usar el python del sistema e instalar deps si falta
if [ -z "$PYTHON" ]; then
  echo ">> No hay entorno con dependencias. Instalando en $ROOT/backend/.venv ..."
  python3 -m venv "$ROOT/backend/.venv" || fail "No se pudo crear el venv"
  "$ROOT/backend/.venv/bin/pip" install --quiet -e "$BACKEND" || fail "Instalacion de dependencias fallo"
  PYTHON="$ROOT/backend/.venv/bin/python"
fi
echo "   python OK: $PYTHON"

# Node modules del frontend
if [ ! -d "$FRONTEND/node_modules" ]; then
  echo ">> Instalando dependencias del frontend (npm install)..."
  (cd "$FRONTEND" && npm install --no-fund --no-audit > /tmp/tcc-npm.log 2>&1) || fail "npm install fallo. Revisa /tmp/tcc-npm.log"
fi

# ---------- 2. Base de datos accesible ----------
# Cargar .env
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
  fail "DATABASE_URL invalida en $ENV_FILE"
fi

echo ">> Verificando PostgreSQL en $DB_HOST:$DB_PORT/$DB_NAME..."
PG_OK=0
if command -v pg_isready >/dev/null 2>&1; then
  if PGPASSWORD="$DB_PASS" pg_isready -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" >/dev/null 2>&1; then
    PG_OK=1
  fi
else
  # Sin pg_isready, intentar conexion con python
  if "$PYTHON" - <<PYEOF >/dev/null 2>&1
import os
import psycopg2
u, p = "$DB_USER", "$DB_PASS"
h, port, db = "$DB_HOST", "$DB_PORT", "$DB_NAME"
conn = psycopg2.connect(host=h, port=port, user=u, password=p, dbname=db)
conn.close()
PYEOF
  then
    PG_OK=1
  fi
fi

if [ "$PG_OK" != "1" ]; then
  echo "   PostgreSQL no responde. Intentando iniciar el contenedor del proyecto (si existe)..."
  if command -v docker >/dev/null 2>&1 && docker ps -a --format '{{.Names}}' 2>/dev/null | grep -q '^tcc-saas-db$'; then
    docker start tcc-saas-db >/dev/null 2>&1 || true
    sleep 4
  fi
  # Reintentar
  if command -v pg_isready >/dev/null 2>&1 && PGPASSWORD="$DB_PASS" pg_isready -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" >/dev/null 2>&1; then
    PG_OK=1
  fi
fi
[ "$PG_OK" = "1" ] || fail "PostgreSQL no accesible en $DB_HOST:$DB_PORT. Revisa credenciales en $ENV_FILE."
echo "   postgres OK"

# ---------- 3. Aplicar esquema y seed (idempotente) ----------
echo ">> Verificando esquema y datos iniciales..."
cd "$BACKEND"
DATABASE_URL="$DB_URL" "$PYTHON" - <<'PYEOF' > /tmp/tcc-migrate.log 2>&1 || fail "Migracion fallo. Revisa /tmp/tcc-migrate.log"
from app.database import Base, engine, SessionLocal
from app import models
from app.auth import hash_password
import os

Base.metadata.create_all(bind=engine)
db = SessionLocal()

# Asegurar admin (credenciales via ADMIN_EMAIL/ADMIN_PASSWORD o default demo)
email = os.getenv("ADMIN_EMAIL", "admin@hlgcodes.dev")
password = os.getenv("ADMIN_PASSWORD", "Admin123!")
if not db.query(models.AdminUser).filter(models.AdminUser.email == email).first():
    db.add(models.AdminUser(email=email, password_hash=hash_password(password), name="Admin HlgCodes"))
    db.commit()
    print(f"admin creado: {email}")

# Asegurar al menos un servicio y sus planes (idempotente)
if not db.query(models.Service).filter(models.Service.slug == "catalogqr").first():
    svc = models.Service(name="CatalogQR", slug="catalogqr", description="Catalogo digital con QR")
    db.add(svc); db.commit(); db.refresh(svc)
    core = models.Module(code="core", name="Core", description="Funcionalidades base")
    db.add(core); db.commit(); db.refresh(core)
    for name, price, discount, maxb, maxp in [
        ("Starter", 29000, 15, 1, 25),
        ("Growth", 79000, 20, 5, 250),
        ("Scale", 149000, 25, 20, None),
    ]:
        p = models.Plan(name=name, price=price, interval="monthly", yearly_discount=discount,
                        max_businesses=maxb, max_products=maxp, is_active=True, service_id=svc.id)
        p.modules = [core]
        db.add(p)
    db.commit()
    print("servicio y planes demo creados")
db.close()
PYEOF
echo "   esquema OK"

# ---------- 4. Limpiar procesos previos ----------
echo ">> Deteniendo instancias previas..."
pkill -f "uvicorn app.main" 2>/dev/null || true
pkill -f "vite" 2>/dev/null || true
# Sin tuneles: todo corre en local
sleep 1

# ---------- 5. Backend ----------
echo ">> Levantando backend..."
cd "$BACKEND"
nohup env DATABASE_URL="$DB_URL" CORS_ORIGINS="http://localhost:5173" \
  "$PYTHON" -m uvicorn app.main:app --host 127.0.0.1 --port 8000 \
  > /tmp/tcc-backend.log 2>&1 &
BACKEND_PID=$!

# Esperar backend
for i in $(seq 1 30); do
  if curl -s http://127.0.0.1:8000/api/health 2>/dev/null | grep -q '"db":true'; then
    echo "   backend OK"
    break
  fi
  sleep 1
  if [ "$i" = "30" ]; then
    echo "!! ERROR: Backend no responde. Revisa /tmp/tcc-backend.log" >&2
    kill $BACKEND_PID 2>/dev/null || true
    exit 1
  fi
done

# ---------- 6. Frontend ----------
echo ">> Levantando frontend..."
cd "$FRONTEND"
nohup npm run dev > /tmp/tcc-frontend.log 2>&1 &
FRONTEND_PID=$!

for i in $(seq 1 30); do
  if curl -s http://localhost:5173/ >/dev/null 2>&1; then
    echo "   frontend OK"
    break
  fi
  sleep 1
  if [ "$i" = "30" ]; then
    echo "!! ERROR: Frontend no responde. Revisa /tmp/tcc-frontend.log" >&2
    kill $BACKEND_PID 2>/dev/null || true
    exit 1
  fi
done

# ---------- 7. Sin tunel ----------
# El TCC se revisa en local: el pago se confirma por polling o pago manual
# (ver docs/GUIA_REVISION.md, seccion 5). El webhook es opcional.

# ---------- 8. Guardar PIDs ----------
echo "$BACKEND_PID $FRONTEND_PID" > /tmp/tcc-pids

# ---------- 9. Resumen ----------
echo ""
echo "========================================="
echo " TCC SaaS listo! (modo local)"
echo " Checkout         : http://localhost:5173"
echo " Admin            : http://localhost:5173/#/admin"
echo "   credenciales    : $ADMIN_EMAIL / $ADMIN_PASSWORD"
echo " API docs         : http://localhost:8000/docs"
echo "========================================="
echo ""
echo "Pagos Wompi (sandbox): tras el checkout, verifica el ID de la"
echo "transaccion en /pagos (polling), o usa 'Registrar pago manual'."
echo "No se necesita tunel ni webhook para el flujo completo."
echo ""
echo "Para detener todo: ./stop.sh"