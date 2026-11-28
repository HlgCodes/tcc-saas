from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from .. import crud, schemas, models, wompi, auth
from ..database import get_db
from dotenv import load_dotenv
load_dotenv()

router = APIRouter()


# ---------- Services ----------
@router.get("/services", response_model=List[schemas.ServiceOut], tags=["Services"])
def list_services(active_only: bool = True, db: Session = Depends(get_db), admin=Depends(auth.get_optional_admin)):
    # Sin token solo se ven servicios activos; el admin puede ver todos.
    if not admin:
        active_only = True
    return crud.get_services(db, active_only=active_only)


@router.post("/services", response_model=schemas.ServiceOut, tags=["Services"])
def create_service(data: schemas.ServiceCreate, db: Session = Depends(get_db), admin=Depends(auth.get_current_admin)):
    svc = crud.create_service(db, data.name, data.slug, data.description)
    crud.log_audit(db, admin.email, "create", "service", svc.id, data.name)
    return svc


@router.put("/services/{service_id}", response_model=schemas.ServiceOut, tags=["Services"])
def update_service(service_id: int, data: schemas.ServiceUpdate, db: Session = Depends(get_db), admin=Depends(auth.get_current_admin)):
    svc = crud.update_service(db, service_id, data)
    if not svc:
        raise HTTPException(404, "Servicio no encontrado")
    crud.log_audit(db, admin.email, "update", "service", svc.id, svc.name)
    return svc


@router.delete("/services/{service_id}", tags=["Services"])
def deactivate_service(service_id: int, db: Session = Depends(get_db), admin=Depends(auth.get_current_admin)):
    svc = crud.update_service(db, service_id, schemas.ServiceUpdate(is_active=False))
    if not svc:
        raise HTTPException(404, "Servicio no encontrado")
    crud.log_audit(db, admin.email, "deactivate", "service", svc.id, svc.name)
    return {"ok": True, "message": "Servicio desactivado"}


# ---------- Invoices ----------
@router.get("/invoices", response_model=List[schemas.InvoiceOut], tags=["Invoices"])
def list_invoices(subscription_id: int | None = None, service_id: int | None = None, db: Session = Depends(get_db), admin=Depends(auth.get_current_admin)):
    return crud.get_invoices(db, subscription_id=subscription_id, service_id=service_id)


@router.get("/invoices/{invoice_id}", response_model=schemas.InvoiceOut, tags=["Invoices"])
def get_invoice(invoice_id: int, db: Session = Depends(get_db)):
    inv = crud.get_invoice(db, invoice_id)
    if not inv:
        raise HTTPException(404, "Factura no encontrada")
    return inv


# ---------- Audit ----------
@router.get("/audit", response_model=List[schemas.AuditOut], tags=["Audit"])
def list_audit(entity: str | None = None, limit: int = 100, db: Session = Depends(get_db), admin=Depends(auth.get_current_admin)):
    return crud.get_audit_logs(db, entity=entity, limit=limit)


# ---------- Reconcile ----------
@router.post("/reconcile", tags=["Ops"])
def reconcile(db: Session = Depends(get_db), admin=Depends(auth.get_current_admin)):
    return crud.reconcile_pending_payments(db)


# ---------- Modules ----------
@router.post("/modules", response_model=schemas.ModuleOut, tags=["Modules"])
def create_module(data: schemas.ModuleCreate, db: Session = Depends(get_db), admin=Depends(auth.get_current_admin)):
    try:
        return crud.create_module(db, data)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.get("/modules", response_model=List[schemas.ModuleOut], tags=["Modules"])
def list_modules(service_id: int | None = None, db: Session = Depends(get_db), admin=Depends(auth.get_optional_admin)):
    # Sin token solo se exponen modulos activos; el filtro por servicio es publico.
    return crud.get_modules(db, service_id=service_id)


# ---------- Plans ----------
@router.post("/plans", response_model=schemas.PlanOut, tags=["Plans"])
def create_plan(data: schemas.PlanCreate, db: Session = Depends(get_db), admin=Depends(auth.get_current_admin)):
    try:
        p = crud.create_plan(db, data)
    except ValueError as e:
        raise HTTPException(400, str(e))
    crud.log_audit(db, admin.email, "create", "plan", p.id, p.name)
    return schemas.PlanOut(
        id=p.id, name=p.name, price=p.price, interval=p.interval,
        yearly_discount=p.yearly_discount, max_businesses=p.max_businesses, max_products=p.max_products,
        is_active=p.is_active, service_id=p.service_id,
        modules=[schemas.ModuleOut.model_validate(m) for m in p.modules],
    )


@router.get("/plans", response_model=List[schemas.PlanOut], tags=["Plans"])
def list_plans(active_only: bool = False, service_id: int | None = None, db: Session = Depends(get_db), admin=Depends(auth.get_optional_admin)):
    # Publico: solo activos. Admin autenticado: puede ver todos.
    if not admin:
        active_only = True
    plans = crud.get_plans(db, active_only=active_only, service_id=service_id)
    out = []
    for p in plans:
        out.append(schemas.PlanOut(
            id=p.id, name=p.name, price=p.price, interval=p.interval,
            yearly_discount=p.yearly_discount, max_businesses=p.max_businesses, max_products=p.max_products,
            is_active=p.is_active, service_id=p.service_id,
            modules=[schemas.ModuleOut.model_validate(m) for m in p.modules],
        ))
    return out


@router.get("/plans/{plan_id}", response_model=schemas.PlanOut, tags=["Plans"])
def get_plan(plan_id: int, db: Session = Depends(get_db), admin=Depends(auth.get_optional_admin)):
    p = crud.get_plan(db, plan_id)
    if not p or (not p.is_active and not admin):
        raise HTTPException(404, "Plan no encontrado")
    return schemas.PlanOut(
        id=p.id, name=p.name, price=p.price, interval=p.interval,
        yearly_discount=p.yearly_discount, max_businesses=p.max_businesses, max_products=p.max_products,
        is_active=p.is_active, service_id=p.service_id,
        modules=[schemas.ModuleOut.model_validate(m) for m in p.modules],
    )


@router.put("/plans/{plan_id}", response_model=schemas.PlanOut, tags=["Plans"])
def update_plan(plan_id: int, data: schemas.PlanUpdate, db: Session = Depends(get_db), admin=Depends(auth.get_current_admin)):
    try:
        p = crud.update_plan(db, plan_id, data)
    except ValueError as e:
        raise HTTPException(400, str(e))
    if not p:
        raise HTTPException(404, "Plan no encontrado")
    crud.log_audit(db, admin.email, "update", "plan", p.id, p.name)
    return schemas.PlanOut(
        id=p.id, name=p.name, price=p.price, interval=p.interval,
        yearly_discount=p.yearly_discount, max_businesses=p.max_businesses, max_products=p.max_products,
        is_active=p.is_active, service_id=p.service_id,
        modules=[schemas.ModuleOut.model_validate(m) for m in p.modules],
    )


@router.delete("/plans/{plan_id}", tags=["Plans"])
def deactivate_plan(plan_id: int, db: Session = Depends(get_db), admin=Depends(auth.get_current_admin)):
    p = crud.deactivate_plan(db, plan_id)
    if not p:
        raise HTTPException(404, "Plan no encontrado")
    crud.log_audit(db, admin.email, "deactivate", "plan", p.id, p.name)
    return {"ok": True, "message": "Plan desactivado"}


@router.put("/plans/{plan_id}/activate", tags=["Plans"])
def activate_plan(plan_id: int, db: Session = Depends(get_db), admin=Depends(auth.get_current_admin)):
    p = crud.activate_plan(db, plan_id)
    if not p:
        raise HTTPException(404, "Plan no encontrado")
    crud.log_audit(db, admin.email, "activate", "plan", p.id, p.name)
    return {"ok": True, "message": "Plan activado"}


# ---------- Customers ----------
@router.post("/customers", response_model=schemas.CustomerOut, tags=["Customers"])
def create_customer(data: schemas.CustomerCreate, db: Session = Depends(get_db)):
    try:
        c = crud.create_customer(db, data)
        return c
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.get("/customers", response_model=List[schemas.CustomerOut], tags=["Customers"])
def list_customers(service_id: int | None = None, db: Session = Depends(get_db), admin=Depends(auth.get_current_admin)):
    return crud.get_customers(db, service_id=service_id)

@router.get("/customers/by-email", response_model=schemas.CustomerOut, tags=["Customers"])
def get_customer_by_email(email: str, db: Session = Depends(get_db)):
    c = crud.get_customer_by_email(db, email)
    if not c:
        raise HTTPException(404, "Cliente no encontrado")
    return c


# ---------- Subscriptions ----------
@router.post("/subscriptions", response_model=schemas.SubscriptionOut, tags=["Subscriptions"])
def subscribe(data: schemas.SubscriptionCreate, db: Session = Depends(get_db)):
    try:
        sub = crud.subscribe(db, data.customer_id, data.plan_id, data.auto_renew)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return _sub_out(sub)


def _sub_out(s):
    plan_name = s.plan.name if getattr(s, "plan", None) else ""
    service_name = s.service.name if getattr(s, "service", None) else ""
    return schemas.SubscriptionOut(
        id=s.id, customer_id=s.customer_id, plan_id=s.plan_id, service_id=s.service_id,
        status=s.status,
        start_date=s.start_date, period_end=s.period_end, auto_renew=s.auto_renew,
        days_remaining=s.days_remaining(), is_active=s.is_active(),
        plan_name=plan_name, service_name=service_name,
    )


@router.get("/subscriptions", response_model=List[schemas.SubscriptionOut], tags=["Subscriptions"])
def list_subscriptions(status: str | None = None, customer_id: int | None = None, service_id: int | None = None, db: Session = Depends(get_db), admin=Depends(auth.get_current_admin)):
    subs = crud.get_subscriptions(db, status=status, customer_id=customer_id, service_id=service_id)
    return [_sub_out(s) for s in subs]


@router.get("/subscriptions/{sub_id}", response_model=schemas.SubscriptionOut, tags=["Subscriptions"])
def get_subscription(sub_id: int, db: Session = Depends(get_db)):
    s = crud.get_subscription(db, sub_id)
    if not s:
        raise HTTPException(404, "Suscripcion no encontrada")
    return _sub_out(s)


@router.put("/subscriptions/{sub_id}/change-plan", response_model=schemas.SubscriptionOut, tags=["Subscriptions"])
def change_plan(sub_id: int, data: schemas.ChangePlanRequest, db: Session = Depends(get_db), admin=Depends(auth.get_current_admin)):
    try:
        s = crud.change_plan(db, sub_id, data.new_plan_id)
    except ValueError as e:
        raise HTTPException(400, str(e))
    crud.log_audit(db, admin.email, "subscription.change_plan", "subscription", s.id, f"new_plan={data.new_plan_id}")
    return _sub_out(s)


@router.get("/subscriptions/{sub_id}/prorrateo", tags=["Subscriptions"])
def prorrateo(sub_id: int, new_plan_id: int, db: Session = Depends(get_db)):
    try:
        return crud.prorrateo_change_plan(db, sub_id, new_plan_id)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.put("/subscriptions/{sub_id}/cancel", response_model=schemas.SubscriptionOut, tags=["Subscriptions"])
def cancel_subscription(sub_id: int, db: Session = Depends(get_db)):
    try:
        s = crud.cancel_subscription(db, sub_id)
    except ValueError as e:
        raise HTTPException(404, str(e))
    return _sub_out(s)


@router.put("/subscriptions/{sub_id}/renew", response_model=schemas.SubscriptionOut, tags=["Subscriptions"])
def renew_subscription(sub_id: int, db: Session = Depends(get_db)):
    try:
        s = crud.renew_subscription(db, sub_id)
    except ValueError as e:
        raise HTTPException(404, str(e))
    return _sub_out(s)


@router.post("/subscriptions/mark-expired", tags=["Subscriptions"])
def mark_expired(db: Session = Depends(get_db), admin=Depends(auth.get_current_admin)):
    count = crud.mark_expired(db)
    return {"updated": count}


# ---------- Payments ----------
@router.post("/payments", response_model=schemas.PaymentOut, tags=["Payments"])
def register_payment(data: schemas.PaymentCreate, db: Session = Depends(get_db)):
    try:
        return crud.register_payment(db, data)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.get("/payments", response_model=List[schemas.PaymentOut], tags=["Payments"])
def list_payments(subscription_id: int | None = None, service_id: int | None = None, db: Session = Depends(get_db), admin=Depends(auth.get_current_admin)):
    return crud.get_payments(db, subscription_id=subscription_id, service_id=service_id)


# ---------- Reports ----------
@router.get("/reports/income-by-plan", response_model=List[schemas.ReportIncomeByPlan], tags=["Reports"])
def income_by_plan(service_id: int | None = None, db: Session = Depends(get_db), admin=Depends(auth.get_current_admin)):
    return crud.income_by_plan(db, service_id=service_id)


@router.get("/reports/active-by-plan", response_model=List[schemas.ReportActiveByPlan], tags=["Reports"])
def active_by_plan(service_id: int | None = None, db: Session = Depends(get_db), admin=Depends(auth.get_current_admin)):
    return crud.active_by_plan(db, service_id=service_id)


@router.get("/reports/top-modules", response_model=List[schemas.ReportTopModule], tags=["Reports"])
def top_modules(service_id: int | None = None, db: Session = Depends(get_db), admin=Depends(auth.get_current_admin)):
    return crud.top_modules(db, service_id=service_id)


@router.get("/reports/income-by-service", tags=["Reports"])
def income_by_service(db: Session = Depends(get_db), admin=Depends(auth.get_current_admin)):
    return crud.income_by_service(db)


@router.get("/reports/active-by-service", tags=["Reports"])
def active_by_service(db: Session = Depends(get_db), admin=Depends(auth.get_current_admin)):
    return crud.active_by_service(db)


# ---------- Wompi (pasarela de pagos) ----------
@router.get("/wompi/config", tags=["Wompi"])
def wompi_config():
    cfg = wompi.get_config()
    if not cfg:
        return {"available": False, "public_key": None, "environment": None}
    return {"available": True, "public_key": cfg["public_key"], "environment": cfg["environment"]}


from pydantic import BaseModel


class SigReq(BaseModel):
    reference: str
    amount: float


@router.post("/wompi/signature", tags=["Wompi"])
def wompi_signature(data: SigReq):
    cfg = wompi.get_config()
    if not cfg:
        raise HTTPException(503, "Wompi no configurado. Define las variables de entorno.")
    amount_cents = wompi.centavos(data.amount)
    signature = wompi.firma_integridad(data.reference, amount_cents, cfg["integrity_secret"])
    from urllib.parse import quote
    import os
    public_url = os.getenv("PUBLIC_URL", "").strip().rstrip("/")
    # Wompi rechaza redirect-url a localhost (CloudFront 403). Solo lo enviamos si
    # es una URL publica (no localhost/127.0.0.1). Sin redirect, Wompi muestra su
    # pantalla de resultado propia; el frontend igual verifica por polling.
    checkout_params = (
        f"public-key={cfg['public_key']}&currency=COP"
        f"&amount-in-cents={amount_cents}&reference={quote(data.reference, safe='')}"
        f"&signature:integrity={signature}"
    )
    # Local (o vacio) => Wompi rechaza redirect a localhost; solo enviar si es publico
    is_local = (not public_url) or public_url.startswith(("http://localhost", "http://127.0.0.1"))
    if not is_local:
        checkout_params += f"&redirect-url={quote(f'{public_url}/pagos', safe='')}"
    return {
        "public_key": cfg["public_key"],
        "environment": cfg["environment"],
        "reference": data.reference,
        "amount_in_cents": amount_cents,
        "currency": "COP",
        "signature": signature,
        "checkout_url": f"https://checkout.wompi.co/p/?{checkout_params}",
    }


from fastapi import Request


@router.get("/wompi/verify/{transaction_id}", tags=["Wompi"])
def wompi_verify(transaction_id: str, db: Session = Depends(get_db)):
    """Verificacion por polling: consulta el estado de la transaccion en Wompi
    y actualiza el pago/factura/suscripcion asociados.

    Ideal para entornos sin webhook publico (ej. revision local en Docker).
    El frontend llama a este endpoint cuando Wompi redirige con ?id=<transaccion>.
    """
    cfg = wompi.get_config()
    if not cfg:
        raise HTTPException(503, "Wompi no configurado")
    tx = wompi.consultar_transaccion(cfg, transaction_id)
    if not tx:
        return {"ok": False, "found": False, "status": None}

    reference = tx.get("reference")
    status = tx.get("status")
    amount_in_cents = tx.get("amount_in_cents", 0)
    if not reference:
        return {"ok": True, "found": True, "updated": False}

    # Idempotencia: registrar el evento
    import json as _json

    raw = _json.dumps({"source": "polling", "transaction": tx})[:4000]
    result = crud.process_webhook(
        db, reference=reference, event_type="transaction.updated", raw_payload=raw
    )
    if result.get("duplicate"):
        return {"ok": True, "found": True, "updated": False, "duplicate": True}

    payment = db.query(models.Payment).filter(models.Payment.reference == reference).first()
    if payment:
        if status == "APPROVED":
            payment.status = "paid"
            sub = payment.subscription
            if sub and sub.status in ("trialing", "past_due"):
                sub.status = "active"
            inv = (
                db.query(models.Invoice)
                .filter(models.Invoice.subscription_id == payment.subscription_id, models.Invoice.status == "open")
                .order_by(models.Invoice.issued_at.desc())
                .first()
            )
            if inv:
                from datetime import date

                inv.status = "paid"
                inv.paid_at = date.today()
                payment.invoice_id = inv.id
            crud.log_audit(db, "wompi", "payment.approved", "payment", payment.id, reference)
        elif status in ("DECLINED", "VOIDED", "ERROR"):
            payment.status = "failed"
            crud.log_audit(db, "wompi", "payment.failed", "payment", payment.id, reference)
        db.commit()
        crud.mark_webhook_processed(db, result.get("event_id"))
        return {"ok": True, "found": True, "updated": True, "status": status,
                "payment_status": payment.status, "subscription_status": payment.subscription.status}
    return {"ok": True, "found": True, "updated": False}


@router.post("/wompi/webhook", tags=["Wompi"])
async def wompi_webhook(request: Request, db: Session = Depends(get_db)):
    cfg = wompi.get_config()
    if not cfg:
        raise HTTPException(503, "Wompi no configurado")
    body = await request.body()
    import json

    try:
        payload = json.loads(body)
    except Exception:
        raise HTTPException(400, "Payload invalido")

    event = payload.get("event")
    if event != "transaction.updated":
        return {"ok": True, "ignored": True}

    tx = (payload.get("data") or {}).get("transaction") or {}
    reference = tx.get("reference")
    status = tx.get("status")
    if not reference:
        return {"ok": True, "ignored": True}

    # 1. VALIDAR CHECKSUM (formato oficial de Wompi) ANTES de registrar el evento.
    # Asi un evento invalido no bloquea un reintento legitimo por idempotencia.
    events_secret = cfg.get("events_secret", "")
    if events_secret and not wompi.verificar_checksum_webhook(payload, events_secret):
        crud.log_audit(db, "wompi", "webhook.bad_checksum", "webhook", None, f"ref={reference}")
        db.commit()
        raise HTTPException(401, "Checksum invalido")

    # 2. IDEMPOTENCIA: registrar el evento y evitar duplicados
    raw = json.dumps(payload)[:4000]
    result = crud.process_webhook(
        db, reference=reference, event_type=event, raw_payload=raw
    )
    if result.get("duplicate"):
        return {"ok": True, "duplicate": True}
    # Buscar pago por referencia
    payment = db.query(models.Payment).filter(models.Payment.reference == reference).first()
    if payment:
        if status == "APPROVED":
            payment.status = "paid"
            sub = payment.subscription
            if sub and sub.status in ("trialing", "past_due"):
                sub.status = "active"
            # Saldar factura abierta asociada
            inv = (
                db.query(models.Invoice)
                .filter(models.Invoice.subscription_id == payment.subscription_id, models.Invoice.status == "open")
                .order_by(models.Invoice.issued_at.desc())
                .first()
            )
            if inv:
                from datetime import date

                inv.status = "paid"
                inv.paid_at = date.today()
                payment.invoice_id = inv.id
            crud.log_audit(db, "wompi", "payment.approved", "payment", payment.id, reference)
        elif status in ("DECLINED", "VOIDED", "ERROR"):
            payment.status = "failed"
            crud.log_audit(db, "wompi", "payment.failed", "payment", payment.id, reference)
        db.commit()
    crud.mark_webhook_processed(db, result.get("event_id"))
    return {"ok": True}