"""Tests de autenticacion y proteccion de rutas admin (SQLite en archivo)."""
import os

os.environ.setdefault("DATABASE_URL", "sqlite:///./test_auth.db")

import pytest
from fastapi.testclient import TestClient
from app.database import Base, engine
from app import models
from app.auth import hash_password


@pytest.fixture(scope="module")
def client():
    from app.main import app

    # Reiniciar la BD de test para que la suite sea repetible (nombres unicos).
    engine.dispose()
    if os.path.exists("test_auth.db"):
        os.remove("test_auth.db")
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module")
def admin(client):
    from app.database import SessionLocal
    db = SessionLocal()
    db.query(models.AdminUser).delete()
    a = models.AdminUser(email="admin@test.dev", password_hash=hash_password("Secret1!"), name="Admin")
    db.add(a)
    db.commit()
    db.refresh(a)
    db.close()
    return a


def _login(client, email="admin@test.dev", password="Secret1!"):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def _crear_servicio(client, headers, slug):
    r = client.post("/api/services", headers=headers, json={"name": slug, "slug": slug})
    assert r.status_code == 200
    return r.json()["id"]


def test_login_ok(client, admin):
    r = _login(client)
    assert r.status_code == 200
    assert "access_token" in r.json()


def test_login_malo(client, admin):
    r = _login(client, password="wrong")
    assert r.status_code == 401


def test_rutas_protegidas_401(client, admin):
    assert client.get("/api/audit").status_code == 401
    assert client.get("/api/reports/income-by-plan").status_code == 401
    assert client.post("/api/plans", json={"name": "X", "price": 1}).status_code == 401


def test_rutas_protegidas_con_token(client, admin):
    token = _login(client).json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}
    assert client.get("/api/audit", headers=h).status_code == 200
    assert client.get("/api/auth/me", headers=h).status_code == 200
    sid = _crear_servicio(client, h, "svc-token")
    r = client.post("/api/plans", headers=h, json={"name": "T", "price": 1, "module_ids": [], "service_id": sid})
    assert r.status_code == 200


def test_plans_publicos_solo_activos(client, admin):
    token = _login(client).json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}
    sid = _crear_servicio(client, h, "svc-publico")
    client.post("/api/plans", headers=h, json={"name": "Inactivo", "price": 5, "is_active": False, "module_ids": [], "service_id": sid})
    pub = client.get("/api/plans").json()
    assert all(p["is_active"] for p in pub)
    adm = client.get("/api/plans", headers=h).json()
    assert any(not p["is_active"] for p in adm)


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["db"] is True
