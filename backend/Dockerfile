FROM python:3.12-slim

WORKDIR /app

COPY pyproject.toml .
COPY app/ ./app/
COPY seed.py .

RUN pip install --no-cache-dir -e .

EXPOSE 8000

# Migraciones siempre; seed solo si RUN_SEED=1 (por defecto en la demo local).
# En produccion (Dokploy) se define RUN_SEED=0 para no borrar datos reales.
CMD ["sh", "-c", "python -m app.migrate && if [ \"${RUN_SEED:-1}\" = \"1\" ]; then python seed.py; fi && exec uvicorn app.main:app --host 0.0.0.0 --port 8000"]
