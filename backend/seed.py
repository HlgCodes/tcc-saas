"""Seed de datos de prueba para el TCC SaaS (servicios aislados)."""
import os
from datetime import date, timedelta

from app.database import SessionLocal, Base, engine
from app import models, crud, schemas
from app.auth import hash_password

Base.metadata.create_all(bind=engine)
db = SessionLocal()

# ---------- Limpiar (seed destructivo: se ejecuta al arrancar Docker) ----------
for t in [
    models.Payment, models.Invoice, models.WebhookEvent, models.AuditLog,
    models.Subscription, models.Customer, models.plan_modules, models.Plan,
    models.Module, models.AdminUser, models.Service,
]:
    try:
        db.query(t).delete()
    except Exception:
        db.rollback()
db.commit()

# ---------- Admin ----------
admin_email = os.getenv("ADMIN_EMAIL", "admin@hlgcodes.dev")
admin_pass = os.getenv("ADMIN_PASSWORD", "Admin123!")
db.add(models.AdminUser(email=admin_email, password_hash=hash_password(admin_pass), name="Admin HlgCodes"))
db.commit()
print(f"Admin creado: {admin_email} / {admin_pass}")

# ---------- Catalogos por servicio (modulos y planes propios) ----------
CATALOGOS = [
    {
        "name": "CatalogQR", "slug": "catalogqr", "description": "Catalogo digital con QR",
        "modules": [
            ("core", "Core", "Funcionalidades base del SaaS", 0),
            ("analytics", "Analytics", "Reportes y metricas avanzadas", 12000),
            ("api_access", "API Access", "Acceso a la API REST", 18000),
            ("priority_support", "Soporte prioritario", "Soporte 24/7", 25000),
        ],
        "plans": [
            ("Starter", 29000, 15, 1, 25, ["core"]),
            ("Growth", 79000, 20, 5, 250, ["core", "analytics", "api_access"]),
            ("Scale", 149000, 25, 20, None, ["core", "analytics", "api_access", "priority_support"]),
        ],
    },
    {
        "name": "QR Generator", "slug": "qr-generator", "description": "Generador de codigos QR",
        "modules": [
            ("core", "Core", "Funcionalidades base del SaaS", 0),
            ("bulk_qr", "Generacion masiva", "Lotes de cientos de QR", 9000),
            ("api_access", "API Access", "Acceso a la API REST", 15000),
        ],
        "plans": [
            ("Basic", 19000, 10, 1, 50, ["core"]),
            ("Pro", 49000, 20, 3, 500, ["core", "bulk_qr", "api_access"]),
        ],
    },
    {
        "name": "MotoLedger", "slug": "motoledger", "description": "Control de flota y combustible",
        "modules": [
            ("core", "Core", "Funcionalidades base del SaaS", 0),
            ("fleet", "Gestion de flota", "Vehiculos y conductores", 15000),
            ("analytics", "Analytics", "Reportes y metricas avanzadas", 12000),
        ],
        "plans": [
            ("Free", 0, 0, 1, 10, ["core"]),
            ("Team", 59000, 20, 10, None, ["core", "fleet", "analytics"]),
        ],
    },
]

planes_por_servicio = {}
total_modulos = 0
total_planes = 0
for cat in CATALOGOS:
    svc = models.Service(name=cat["name"], slug=cat["slug"], description=cat["description"], is_active=True)
    db.add(svc)
    db.commit()
    db.refresh(svc)

    mods = {}
    for code, name, desc, addon in cat["modules"]:
        m = models.Module(code=code, name=name, description=desc, addon_price=addon, is_active=True, service_id=svc.id)
        db.add(m)
        db.commit()
        db.refresh(m)
        mods[code] = m
        total_modulos += 1

    planes = {}
    for name, price, discount, maxb, maxp, codes in cat["plans"]:
        p = models.Plan(
            name=name, price=price, interval="monthly", yearly_discount=discount,
            max_businesses=maxb, max_products=maxp, is_active=True, service_id=svc.id,
        )
        p.modules = [mods[c] for c in codes]
        db.add(p)
        db.commit()
        db.refresh(p)
        planes[name] = p
        total_planes += 1
    planes_por_servicio[svc.slug] = planes

# ---------- Clientes ----------
b1 = models.Customer(name="Tienda Don Pepe", contact_name="Jose Perez", email="pepe@example.com")
b2 = models.Customer(name="Cafeteria La Esquina", contact_name="Maria Lopez", email="maria@example.com")
b3 = models.Customer(name="Panaderia El Trigo", contact_name="Carlos Ruiz", email="carlos@example.com")
db.add_all([b1, b2, b3])
db.commit()

# ---------- Suscripciones (una por servicio, con factura generada) ----------
s1 = crud.subscribe(db, b1.id, planes_por_servicio["catalogqr"]["Growth"].id)
s1.status = "active"
s1.period_end = date.today() + timedelta(days=30)
db.commit()
crud.register_payment(db, schemas.PaymentCreate(
    subscription_id=s1.id, amount=79000, method="transfer", status="paid", reference="PAY-001",
))

s2 = crud.subscribe(db, b2.id, planes_por_servicio["qr-generator"]["Basic"].id)
s2.status = "trialing"
s2.period_end = date.today() + timedelta(days=15)
db.commit()
crud.register_payment(db, schemas.PaymentCreate(
    subscription_id=s2.id, amount=0, method="transfer", status="paid", reference="TRIAL-001",
))

s3 = crud.subscribe(db, b3.id, planes_por_servicio["motoledger"]["Team"].id)
s3.status = "past_due"
s3.start_date = date.today() - timedelta(days=40)
s3.period_end = date.today() - timedelta(days=10)
db.commit()

print(
    f"Seed completado: {len(CATALOGOS)} servicios, {total_modulos} modulos, "
    f"{total_planes} planes, 3 negocios, 3 suscripciones, 2 pagos."
)
db.close()
