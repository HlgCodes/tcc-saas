"""Tests de dominio: estados, facturacion, prorrateo, idempotencia y reconciliacion.
Correr con: pytest -q
Usa SQLite en memoria (no requiere PostgreSQL).
"""
import os

os.environ.setdefault("DATABASE_URL", "sqlite:///./test_tcc.db")

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from datetime import date, timedelta

from app.database import Base
from app import models, crud, schemas


@pytest.fixture()
def db():
    # Recrear esquema en archivo de test
    if os.path.exists("test_tcc.db"):
        os.remove("test_tcc.db")
    engine = create_engine("sqlite:///./test_tcc.db", future=True)
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()


def _mk_catalog(db):
    svc = models.Service(name="CatalogQR", slug="catalogqr")
    db.add(svc)
    db.commit()
    db.refresh(svc)

    mod = models.Module(code="core", name="Core", service_id=svc.id)
    db.add(mod)
    db.commit()
    db.refresh(mod)

    p_basic = models.Plan(name="Basic", price=30000, interval="monthly", yearly_discount=0, service_id=svc.id)
    p_basic.modules = [mod]
    p_pro = models.Plan(name="Pro", price=90000, interval="monthly", yearly_discount=0, service_id=svc.id)
    p_pro.modules = [mod]
    db.add_all([p_basic, p_pro])
    db.commit()
    db.refresh(p_basic)
    db.refresh(p_pro)

    cust = models.Customer(name="Acme", contact_name="Ann", email="acme@example.com")
    db.add(cust)
    db.commit()
    db.refresh(cust)
    return svc, p_basic, p_pro, cust


def test_subscribe_crea_factura_open(db):
    _, p1, _, cust = _mk_catalog(db)
    sub = crud.subscribe(db, cust.id, p1.id)
    assert sub.status == "trialing"
    invs = crud.get_invoices(db, subscription_id=sub.id)
    assert len(invs) == 1 and invs[0].status == "open" and invs[0].amount == p1.price


def test_pago_salda_factura_y_activa(db):
    _, p1, _, cust = _mk_catalog(db)
    sub = crud.subscribe(db, cust.id, p1.id)
    pay = crud.register_payment(
        db,
        schemas.PaymentCreate(subscription_id=sub.id, amount=p1.price, method="transfer", status="paid", reference="R1"),
    )
    inv = crud.get_invoices(db, subscription_id=sub.id)[0]
    assert inv.status == "paid" and inv.paid_at is not None
    assert pay.invoice_id == inv.id
    refreshed = crud.get_subscription(db, sub.id)
    assert refreshed.status == "active"


def test_renew_crea_factura_open(db):
    _, p1, _, cust = _mk_catalog(db)
    sub = crud.subscribe(db, cust.id, p1.id)
    crud.register_payment(
        db,
        schemas.PaymentCreate(subscription_id=sub.id, amount=p1.price, method="transfer", status="paid", reference="R1"),
    )
    crud.renew_subscription(db, sub.id)
    invs = crud.get_invoices(db, subscription_id=sub.id)
    # una paid + una open nueva
    statuses = sorted([i.status for i in invs])
    assert statuses == ["open", "paid"]


def test_prorrateo(db):
    _, p1, p2, cust = _mk_catalog(db)
    sub = crud.subscribe(db, cust.id, p1.id)
    r = crud.prorrateo_change_plan(db, sub.id, p2.id)
    # Recien creada: 30 dias restantes, sin cambio de precio relativo
    assert r["days_left"] == 30
    assert r["due"] >= 0


def test_webhook_idempotencia(db):
    r1 = crud.process_webhook(db, reference="REF-1", event_type="transaction.updated", raw_payload="{}")
    r2 = crud.process_webhook(db, reference="REF-1", event_type="transaction.updated", raw_payload="{}")
    assert r1["duplicate"] is False
    assert r2["duplicate"] is True


def test_mark_expired_y_reconcile(db):
    _, p1, _, cust = _mk_catalog(db)
    sub = crud.subscribe(db, cust.id, p1.id)
    # Forzar vencimiento
    sub.period_end = date.today() - timedelta(days=1)
    db.commit()
    n = crud.mark_expired(db)
    assert n >= 1
    assert crud.get_subscription(db, sub.id).status == "past_due"
    rc = crud.reconcile_pending_payments(db)
    assert "pending_payments" in rc and "expired_marked" in rc


def test_multi_servicio(db):
    """Un cliente puede tener suscripciones a servicios distintos, pero no dos activas del mismo."""
    from app import models

    svc1 = models.Service(name="S1", slug="s1")
    svc2 = models.Service(name="S2", slug="s2")
    db.add_all([svc1, svc2])
    db.commit()
    db.refresh(svc1); db.refresh(svc2)

    mod = models.Module(code="core", name="Core", service_id=svc1.id)
    mod2 = models.Module(code="core", name="Core", service_id=svc2.id)
    db.add_all([mod, mod2]); db.commit(); db.refresh(mod); db.refresh(mod2)

    p1 = models.Plan(name="S1 Basic", price=10000, interval="monthly", service_id=svc1.id)
    p1.modules = [mod]
    p1b = models.Plan(name="S1 Pro", price=20000, interval="monthly", service_id=svc1.id)
    p1b.modules = [mod]
    p2 = models.Plan(name="S2 Basic", price=15000, interval="monthly", service_id=svc2.id)
    p2.modules = [mod2]
    db.add_all([p1, p1b, p2]); db.commit(); db.refresh(p1); db.refresh(p1b); db.refresh(p2)

    cust = models.Customer(name="Multi Co", contact_name="MC", email="multi@example.com")
    db.add(cust); db.commit(); db.refresh(cust)

    # Primera suscripcion a S1: OK
    sub1 = crud.subscribe(db, cust.id, p1.id)
    assert sub1.service_id == svc1.id

    # Segunda suscripcion al MISMO servicio S1: rechazada
    import pytest
    with pytest.raises(ValueError):
        crud.subscribe(db, cust.id, p1b.id)

    # Suscripcion al OTRO servicio S2: permitida
    sub2 = crud.subscribe(db, cust.id, p2.id)
    assert sub2.service_id == svc2.id
    assert sub1.id != sub2.id


def test_reportes_por_servicio(db):
    svc = models.Service(name="SvcRep", slug="svcrep")
    db.add(svc); db.commit(); db.refresh(svc)
    mod = models.Module(code="core3", name="Core3", service_id=svc.id)
    db.add(mod); db.commit(); db.refresh(mod)
    p = models.Plan(name="RepPlan", price=50000, interval="monthly", service_id=svc.id)
    p.modules = [mod]
    db.add(p); db.commit(); db.refresh(p)
    cust = models.Customer(name="Rep Co", contact_name="R", email="rep@example.com")
    db.add(cust); db.commit(); db.refresh(cust)
    sub = crud.subscribe(db, cust.id, p.id)
    crud.register_payment(db, schemas.PaymentCreate(
        subscription_id=sub.id, amount=p.price, method="transfer", status="paid", reference="REP-1"))

    inc = crud.income_by_service(db)
    act = crud.active_by_service(db)
    assert any(x["service_id"] == svc.id and x["total_income"] >= p.price for x in inc)
    assert any(x["service_id"] == svc.id and x["active_subscriptions"] >= 1 for x in act)


def _dos_servicios(db):
    s1 = models.Service(name="Aislamiento A", slug="aisla")
    s2 = models.Service(name="Aislamiento B", slug="aislb")
    db.add_all([s1, s2]); db.commit(); db.refresh(s1); db.refresh(s2)
    m1 = crud.create_module(db, schemas.ModuleCreate(code="core", name="Core", service_id=s1.id))
    m2 = crud.create_module(db, schemas.ModuleCreate(code="core", name="Core", service_id=s2.id))
    return s1, s2, m1, m2


def test_modulos_aislados_por_servicio(db):
    """El mismo codigo puede existir en servicios distintos y nunca se mezclan."""
    s1, s2, m1, m2 = _dos_servicios(db)
    assert [m.id for m in crud.get_modules(db, service_id=s1.id)] == [m1.id]
    assert [m.id for m in crud.get_modules(db, service_id=s2.id)] == [m2.id]
    with pytest.raises(ValueError):
        crud.create_module(db, schemas.ModuleCreate(code="core", name="Sin servicio"))


def test_plan_rechaza_modulo_ajeno(db):
    """Un plan solo puede usar modulos de su propio servicio."""
    s1, s2, m1, m2 = _dos_servicios(db)
    with pytest.raises(ValueError):
        crud.create_plan(db, schemas.PlanCreate(
            name="Mal", price=1000, service_id=s1.id, module_ids=[m2.id]))
    plan = crud.create_plan(db, schemas.PlanCreate(
        name="Bien", price=1000, service_id=s1.id, module_ids=[m1.id]))
    with pytest.raises(ValueError):
        crud.update_plan(db, plan.id, schemas.PlanUpdate(module_ids=[m2.id]))
    assert [m.id for m in plan.modules] == [m1.id]


def test_change_plan_no_cruza_servicios(db):
    """Cambiar de plan no puede sacar una suscripcion de su servicio."""
    s1, s2, m1, m2 = _dos_servicios(db)
    p1 = crud.create_plan(db, schemas.PlanCreate(name="P1", price=1000, service_id=s1.id, module_ids=[m1.id]))
    p2 = crud.create_plan(db, schemas.PlanCreate(name="P2", price=2000, service_id=s2.id, module_ids=[m2.id]))
    p1b = crud.create_plan(db, schemas.PlanCreate(name="P1B", price=3000, service_id=s1.id, module_ids=[m1.id]))
    cust = models.Customer(name="Cruce Co", contact_name="C", email="cruce@example.com")
    db.add(cust); db.commit(); db.refresh(cust)
    sub = crud.subscribe(db, cust.id, p1.id)
    with pytest.raises(ValueError):
        crud.change_plan(db, sub.id, p2.id)
    cambiada = crud.change_plan(db, sub.id, p1b.id)
    assert cambiada.service_id == s1.id and cambiada.plan_id == p1b.id


def test_filtros_y_reportes_por_servicio(db):
    """Listados y reportes respetan el servicio activo."""
    s1, s2, m1, m2 = _dos_servicios(db)
    p1 = crud.create_plan(db, schemas.PlanCreate(name="PA", price=1000, service_id=s1.id, module_ids=[m1.id]))
    p2 = crud.create_plan(db, schemas.PlanCreate(name="PB", price=2000, service_id=s2.id, module_ids=[m2.id]))
    c1 = models.Customer(name="C A", contact_name="A", email="a@aisla.com")
    c2 = models.Customer(name="C B", contact_name="B", email="b@aislb.com")
    db.add_all([c1, c2]); db.commit(); db.refresh(c1); db.refresh(c2)
    sub1 = crud.subscribe(db, c1.id, p1.id)
    sub2 = crud.subscribe(db, c2.id, p2.id)
    crud.register_payment(db, schemas.PaymentCreate(
        subscription_id=sub1.id, amount=1000, status="paid", reference="A-1"))

    assert [s.id for s in crud.get_subscriptions(db, service_id=s1.id)] == [sub1.id]
    assert [s.id for s in crud.get_subscriptions(db, service_id=s2.id)] == [sub2.id]
    assert [c.id for c in crud.get_customers(db, service_id=s1.id)] == [c1.id]
    assert [p.id for p in crud.get_payments(db, service_id=s1.id)] == [1]
    assert [i.id for i in crud.get_invoices(db, service_id=s1.id)] == [sub1.id]
    assert [r["plan_id"] for r in crud.income_by_plan(db, service_id=s1.id)] == [p1.id]
    assert [r["module_id"] for r in crud.top_modules(db, service_id=s1.id)] == [m1.id]
