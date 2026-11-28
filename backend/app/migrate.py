"""Migracion ligera e idempotente para despliegues Docker (sin Alembic).

Agrega columnas, backfills e indices faltantes. En una base limpia,
``create_all`` ya crea todo con el esquema actual y este script no cambia nada.
"""
from sqlalchemy import inspect, text

from app.database import Base, engine
from app import models  # noqa: F401  (importar para registrar metadata)


# (tabla, columna, DDL del ALTER TABLE)
COLUMNAS = [
    ("plans", "service_id", "INTEGER REFERENCES services(id) ON DELETE CASCADE"),
    ("subscriptions", "service_id", "INTEGER REFERENCES services(id)"),
    ("payments", "invoice_id", "INTEGER REFERENCES invoices(id)"),
    ("modules", "service_id", "INTEGER REFERENCES services(id) ON DELETE CASCADE"),
]

# Indices de unicidad por servicio (sustituyen a los antiguos UNIQUE globales)
INDICES = [
    ("plans", "name", "uq_plan_service_name"),
    ("modules", "code", "uq_module_service_code"),
]


def run() -> None:
    Base.metadata.create_all(bind=engine)

    with engine.begin() as conn:
        inspector = inspect(conn)
        tables = inspector.get_table_names()

        # 1. Columnas nuevas
        for table, column, ddl in COLUMNAS:
            if table in tables:
                cols = [c["name"] for c in inspector.get_columns(table)]
                if column not in cols:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}"))

        # 2. Backfill: las suscripciones heredan el servicio de su plan
        if {"subscriptions", "plans"} <= set(tables):
            conn.execute(text(
                "UPDATE subscriptions SET service_id = ("
                "SELECT p.service_id FROM plans p WHERE p.id = subscriptions.plan_id"
                ") WHERE service_id IS NULL"
            ))

        # 3. Backfill: los modulos historicos se asignan al primer servicio
        if {"modules", "services"} <= set(tables):
            conn.execute(text(
                "UPDATE modules SET service_id = (SELECT id FROM services ORDER BY id LIMIT 1) "
                "WHERE service_id IS NULL"
            ))

        # 4. Unicidad compuesta por servicio y retirada de la antigua global
        for table, column, index in INDICES:
            if table in tables:
                try:
                    conn.execute(text(
                        f"CREATE UNIQUE INDEX IF NOT EXISTS {index} "
                        f"ON {table}(service_id, {column})"
                    ))
                except Exception:
                    # SQLite ya creo el indice desde el metadata de SQLAlchemy.
                    pass
        for stmt in (
            "ALTER TABLE plans DROP CONSTRAINT IF EXISTS plans_name_key",
            "ALTER TABLE modules DROP CONSTRAINT IF EXISTS modules_code_key",
        ):
            try:
                conn.execute(text(stmt))
            except Exception:
                # SQLite no soporta DROP CONSTRAINT; el esquema se crea limpio.
                pass


if __name__ == "__main__":
    run()
