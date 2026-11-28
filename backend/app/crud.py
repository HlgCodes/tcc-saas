from datetime import date, timedelta
from sqlalchemy.orm import Session
from . import models, schemas, mailer


# ---------- Servicios: utilidades de aislamiento ----------
def _require_service(db: Session, service_id: int | None) -> models.Service:
    """Valida que el servicio exista; se usa al crear planes y modulos."""
    if service_id is None:
        raise ValueError("Debe seleccionar un servicio")
    svc = get_service(db, service_id)
    if not svc:
        raise ValueError("Servicio no encontrado")
    return svc


def _require_modules_of_service(db: Session, service_id: int | None, module_ids: list[int]) -> list[models.Module]:
    """Un plan solo puede usar modulos que pertenezcan a su servicio."""
    if not module_ids:
        return []
    mods = db.query(models.Module).filter(models.Module.id.in_(module_ids)).all()
    if len(mods) != len(set(module_ids)) or any(m.service_id != service_id for m in mods):
        raise ValueError("Los modulos deben pertenecer al servicio del plan")
    return mods


# ---------- Modules ----------
def create_module(db: Session, data: schemas.ModuleCreate) -> models.Module:
    _require_service(db, data.service_id)
    m = models.Module(**data.model_dump())
    db.add(m)
    db.commit()
    db.refresh(m)
    return m


def get_modules(db: Session, service_id: int | None = None) -> list[models.Module]:
    q = db.query(models.Module).filter(models.Module.is_active == True)
    if service_id is not None:
        q = q.filter(models.Module.service_id == service_id)
    return q.all()


def get_module(db: Session, module_id: int) -> models.Module | None:
    return db.query(models.Module).filter(models.Module.id == module_id).first()


# ---------- Plans ----------
def create_plan(db: Session, data: schemas.PlanCreate) -> models.Plan:
    _require_service(db, data.service_id)
    modules = _require_modules_of_service(db, data.service_id, data.module_ids)
    plan = models.Plan(
        name=data.name,
        price=data.price,
        interval=data.interval,
        yearly_discount=data.yearly_discount,
        max_businesses=data.max_businesses,
        max_products=data.max_products,
        is_active=data.is_active,
        service_id=data.service_id,
    )
    plan.modules = modules
    db.add(plan)
    db.commit()
    db.refresh(plan)
    return plan


def get_plans(db: Session, active_only: bool = False, service_id: int | None = None) -> list[models.Plan]:
    q = db.query(models.Plan)
    if active_only:
        q = q.filter(models.Plan.is_active == True)
    if service_id is not None:
        q = q.filter(models.Plan.service_id == service_id)
    return q.all()


def get_plan(db: Session, plan_id: int) -> models.Plan | None:
    return db.query(models.Plan).filter(models.Plan.id == plan_id).first()


def update_service(db: Session, service_id: int, data: schemas.ServiceUpdate) -> models.Service | None:
    svc = get_service(db, service_id)
    if not svc:
        return None
    payload = data.model_dump(exclude_unset=True)
    for k, v in payload.items():
        setattr(svc, k, v)
    db.commit()
    db.refresh(svc)
    return svc


def update_plan(db: Session, plan_id: int, data: schemas.PlanUpdate) -> models.Plan | None:
    plan = get_plan(db, plan_id)
    if not plan:
        return None
    payload = data.model_dump(exclude_unset=True)
    target_service = payload.get("service_id", plan.service_id)
    _require_service(db, target_service)
    module_ids = payload.pop("module_ids", None)
    for k, v in payload.items():
        setattr(plan, k, v)
    if module_ids is not None:
        plan.modules = _require_modules_of_service(db, target_service, module_ids)
    db.commit()
    db.refresh(plan)
    return plan


def deactivate_plan(db: Session, plan_id: int) -> models.Plan | None:
    plan = get_plan(db, plan_id)
    if not plan:
        return None
    plan.is_active = False
    db.commit()
    db.refresh(plan)
    return plan


def activate_plan(db: Session, plan_id: int) -> models.Plan | None:
    plan = get_plan(db, plan_id)
    if not plan:
        return None
    plan.is_active = True
    db.commit()
    db.refresh(plan)
    return plan


# ---------- Customers ----------
def create_customer(db: Session, data: schemas.CustomerCreate) -> models.Customer:
    existing = db.query(models.Customer).filter(models.Customer.email == data.email).first()
    if existing:
        # idempotente: si ya existe, devuelve el existente (util para integracion)
        return existing
    c = models.Customer(**data.model_dump())
    db.add(c)
    db.commit()
    db.refresh(c)
    return c


def get_customers(db: Session, service_id: int | None = None) -> list[models.Customer]:
    q = db.query(models.Customer).filter(models.Customer.is_active == True)
    if service_id is not None:
        q = q.join(models.Subscription, models.Subscription.customer_id == models.Customer.id)
        q = q.filter(models.Subscription.service_id == service_id)
    return q.distinct().all()


def get_customer(db: Session, customer_id: int) -> models.Customer | None:
    return db.query(models.Customer).filter(models.Customer.id == customer_id).first()

def get_customer_by_email(db: Session, email: str) -> models.Customer | None:
    return db.query(models.Customer).filter(models.Customer.email == email).first()


# ---------- Subscriptions ----------
def _period_end(start: date, interval: str) -> date:
    if interval == "yearly":
        try:
            return start.replace(year=start.year + 1)
        except ValueError:
            return start.replace(year=start.year + 1, day=28)
    return start + timedelta(days=30)


# ---------- Services ----------
def get_services(db: Session, active_only: bool = True) -> list[models.Service]:
    q = db.query(models.Service)
    if active_only:
        q = q.filter(models.Service.is_active == True)
    return q.order_by(models.Service.id).all()


def get_service(db: Session, service_id: int) -> models.Service | None:
    return db.query(models.Service).filter(models.Service.id == service_id).first()


def create_service(db: Session, name: str, slug: str, description: str | None = None) -> models.Service:
    svc = models.Service(name=name, slug=slug, description=description)
    db.add(svc)
    db.commit()
    db.refresh(svc)
    return svc


# ---------- Invoices ----------
def get_invoices(db: Session, subscription_id: int | None = None, service_id: int | None = None) -> list[models.Invoice]:
    q = db.query(models.Invoice)
    if subscription_id is not None:
        q = q.filter(models.Invoice.subscription_id == subscription_id)
    if service_id is not None:
        q = q.join(models.Subscription, models.Subscription.id == models.Invoice.subscription_id)
        q = q.filter(models.Subscription.service_id == service_id)
    return q.all()


def get_invoice(db: Session, invoice_id: int) -> models.Invoice | None:
    return db.query(models.Invoice).filter(models.Invoice.id == invoice_id).first()


def _crear_factura(db: Session, subscription_id: int, amount: float, status: str = "open") -> models.Invoice:
    inv = models.Invoice(subscription_id=subscription_id, amount=amount, status=status)
    db.add(inv)
    db.flush()
    return inv


def subscribe(db: Session, customer_id: int, plan_id: int, auto_renew: bool = True) -> models.Subscription:
    customer = get_customer(db, customer_id)
    plan = get_plan(db, plan_id)
    if not customer or not plan or not plan.is_active:
        raise ValueError("Cliente o plan no valido/inactivo")
    if plan.service_id is None:
        raise ValueError("El plan no pertenece a ningun servicio")
    # Multi-servicio: un cliente puede tener suscripciones a distintos servicios,
    # pero solo una activa por servicio.
    service_id = plan.service_id
    existing = db.query(models.Subscription).filter(
        models.Subscription.customer_id == customer_id,
        models.Subscription.status.in_(["trialing", "active", "past_due"]),
    ).all()
    for e in existing:
        if e.service_id == service_id:
            raise ValueError("El cliente ya tiene una suscripcion activa para este servicio. Use cambio de plan.")
    sub = models.Subscription(
        customer_id=customer_id,
        plan_id=plan_id,
        service_id=service_id,
        status="trialing",
        start_date=date.today(),
        period_end=_period_end(date.today(), plan.interval),
        auto_renew=auto_renew,
    )
    db.add(sub)
    db.commit()
    db.refresh(sub)
    # Factura inicial en estado open (se salda con el primer pago)
    _crear_factura(db, sub.id, plan.price, status="open")
    db.commit()
    db.refresh(sub)
    try:
        if customer.email:
            mailer.email_bienvenida(customer.email, customer.name)
    except Exception:
        pass
    return sub


def get_subscriptions(db: Session, status: str | None = None, customer_id: int | None = None, service_id: int | None = None) -> list[models.Subscription]:
    q = db.query(models.Subscription)
    if status:
        q = q.filter(models.Subscription.status == status)
    if customer_id is not None:
        q = q.filter(models.Subscription.customer_id == customer_id)
    if service_id is not None:
        q = q.filter(models.Subscription.service_id == service_id)
    return q.all()


def get_subscription(db: Session, sub_id: int) -> models.Subscription | None:
    return db.query(models.Subscription).filter(models.Subscription.id == sub_id).first()


def change_plan(db: Session, sub_id: int, new_plan_id: int) -> models.Subscription:
    sub = get_subscription(db, sub_id)
    new_plan = get_plan(db, new_plan_id)
    if not sub or not new_plan or not new_plan.is_active:
        raise ValueError("Suscripcion o plan no valido")
    if new_plan.service_id is None or new_plan.service_id != sub.service_id:
        raise ValueError("El plan debe pertenecer al mismo servicio de la suscripcion")
    sub.plan_id = new_plan.id
    sub.service_id = new_plan.service_id
    sub.period_end = _period_end(date.today(), new_plan.interval)
    sub.status = "active"
    db.commit()
    db.refresh(sub)
    return sub


def cancel_subscription(db: Session, sub_id: int) -> models.Subscription:
    sub = get_subscription(db, sub_id)
    if not sub:
        raise ValueError("Suscripcion no encontrada")
    sub.status = "cancelled"
    sub.auto_renew = False
    db.commit()
    db.refresh(sub)
    return sub


def renew_subscription(db: Session, sub_id: int) -> models.Subscription:
    sub = get_subscription(db, sub_id)
    if not sub:
        raise ValueError("Suscripcion no encontrada")
    plan = sub.plan
    sub.period_end = _period_end(sub.period_end, plan.interval)
    sub.status = "active"
    db.commit()
    db.refresh(sub)
    # Nueva factura open para el periodo renovado
    _crear_factura(db, sub.id, plan.price, status="open")
    db.commit()
    db.refresh(sub)
    return sub


def mark_expired(db: Session) -> int:
    today = date.today()
    subs = db.query(models.Subscription).filter(
        models.Subscription.status.in_(["trialing", "active", "past_due"]),
        models.Subscription.period_end < today,
    ).all()
    for s in subs:
        s.status = "past_due"
    db.commit()
    return len(subs)


# ---------- Payments ----------
def register_payment(db: Session, data: schemas.PaymentCreate) -> models.Payment:
    sub = get_subscription(db, data.subscription_id)
    if not sub:
        raise ValueError("Suscripcion no encontrada")
    payment = models.Payment(
        subscription_id=data.subscription_id,
        amount=data.amount,
        method=data.method,
        status=data.status,
        reference=data.reference,
        paid_at=data.paid_at or date.today(),
    )
    db.add(payment)
    if data.status == "paid":
        # Saldar la factura abierta mas reciente de la suscripcion
        inv = (
            db.query(models.Invoice)
            .filter(models.Invoice.subscription_id == sub.id, models.Invoice.status == "open")
            .order_by(models.Invoice.issued_at.desc())
            .first()
        )
        if inv:
            inv.status = "paid"
            inv.paid_at = date.today()
            payment.invoice_id = inv.id
        if sub.status in ("trialing", "past_due"):
            sub.status = "active"
        db.commit()
        db.refresh(payment)
        try:
            if sub.customer and sub.customer.email:
                mailer.email_pago_aprobado(
                    sub.customer.email,
                    sub.plan.name if sub.plan else "-",
                    data.amount,
                    inv.id if inv else None,
                )
        except Exception:
            pass
    elif data.status == "failed":
        db.commit()
        db.refresh(payment)
        try:
            if sub.customer and sub.customer.email:
                mailer.email_pago_fallido(sub.customer.email, sub.plan.name if sub.plan else "-")
        except Exception:
            pass
    else:
        db.commit()
    db.refresh(payment)
    return payment


def get_payments(db: Session, subscription_id: int | None = None, service_id: int | None = None) -> list[models.Payment]:
    q = db.query(models.Payment)
    if subscription_id is not None:
        q = q.filter(models.Payment.subscription_id == subscription_id)
    if service_id is not None:
        q = q.join(models.Subscription, models.Subscription.id == models.Payment.subscription_id)
        q = q.filter(models.Subscription.service_id == service_id)
    return q.all()


def get_audit_logs(db: Session, entity: str | None = None, limit: int = 100) -> list[models.AuditLog]:
    q = db.query(models.AuditLog)
    if entity:
        q = q.filter(models.AuditLog.entity == entity)
    return q.order_by(models.AuditLog.created_at.desc()).limit(limit).all()


def process_webhook(db: Session, *, reference: str, event_type: str, raw_payload: str, provider: str = "wompi", actor: str | None = "wompi") -> dict:
    """Idempotencia: si ya existe un evento con el mismo reference+event_type, se ignora."""
    existing = (
        db.query(models.WebhookEvent)
        .filter(models.WebhookEvent.reference == reference, models.WebhookEvent.event_type == event_type)
        .first()
    )
    if existing:
        return {"ok": True, "duplicate": True}
    evt = models.WebhookEvent(provider=provider, reference=reference, event_type=event_type, raw_payload=raw_payload[:4000])
    db.add(evt)
    db.commit()
    db.refresh(evt)
    return {"ok": True, "duplicate": False, "event_id": evt.id}


def mark_webhook_processed(db: Session, event_id: int) -> None:
    evt = db.query(models.WebhookEvent).filter(models.WebhookEvent.id == event_id).first()
    if evt:
        from datetime import datetime

        evt.processed_at = datetime.utcnow()
        db.commit()


def log_audit(db: Session, actor: str | None, action: str, entity: str, entity_id: int | None = None, details: str | None = None) -> models.AuditLog:
    entry = models.AuditLog(actor=actor, action=action, entity=entity, entity_id=entity_id, details=details)
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


def prorrateo_change_plan(db: Session, sub_id: int, new_plan_id: int) -> dict:
    """Calcula el monto a cobrar al cambiar de plan (prorrateo simple por dias)."""
    sub = get_subscription(db, sub_id)
    new_plan = get_plan(db, new_plan_id)
    if not sub or not new_plan:
        raise ValueError("Suscripcion o plan no valido")
    if new_plan.service_id != sub.service_id:
        raise ValueError("El plan debe pertenecer al mismo servicio de la suscripcion")
    old_plan = sub.plan
    from datetime import date

    today = date.today()
    days_left = max(0, (sub.period_end - today).days)
    total_days = max(1, (sub.period_end - sub.start_date).days)
    # Fraccion consumida
    unused = days_left / total_days if total_days else 0
    # Credito por el tiempo no usado del plan actual
    credit = old_plan.price * unused if old_plan else 0
    # Costo parcial del nuevo plan por el mismo periodo restante
    charge = new_plan.price * unused
    due = max(0.0, charge - credit)
    return {"days_left": days_left, "credit": round(credit, 2), "charge": round(charge, 2), "due": round(due, 2)}


def reconcile_pending_payments(db: Session, notify: bool = True) -> dict:
    """Job de reconciliacion: pagos pendientes, vencimientos y emails de aviso."""
    pending = db.query(models.Payment).filter(models.Payment.status == "pending").all()
    today = date.today()
    vencidas = (
        db.query(models.Subscription)
        .filter(
            models.Subscription.status.in_(["trialing", "active", "past_due"]),
            models.Subscription.period_end < today,
        )
        .all()
    )
    for s in vencidas:
        s.status = "past_due"
    db.commit()

    emails_sent = 0
    if notify:
        for s in vencidas:
            if s.customer and s.customer.email:
                if mailer.email_vencimiento(s.customer.email, s.customer.name):
                    emails_sent += 1

    return {
        "pending_payments": len(pending),
        "expired_marked": len(vencidas),
        "emails_sent": emails_sent,
    }


def log_audit(db: Session, actor: str | None, action: str, entity: str, entity_id: int | None = None, details: str | None = None) -> models.AuditLog:
    entry = models.AuditLog(actor=actor, action=action, entity=entity, entity_id=entity_id, details=details)
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


# ---------- Reports (multi-servicio) ----------
def income_by_service(db: Session) -> list[dict]:
    from sqlalchemy import func

    rows = (
        db.query(models.Service.id, models.Service.name,
                 func.coalesce(func.sum(models.Payment.amount), 0.0),
                 func.count(models.Payment.id))
        .join(models.Subscription, models.Subscription.service_id == models.Service.id)
        .join(models.Payment, models.Payment.subscription_id == models.Subscription.id)
        .filter(models.Payment.status == "paid")
        .group_by(models.Service.id, models.Service.name)
        .all()
    )
    return [{"service_id": r[0], "service_name": r[1], "total_income": float(r[2]), "payments_count": int(r[3])} for r in rows]


def active_by_service(db: Session) -> list[dict]:
    from sqlalchemy import func

    rows = (
        db.query(models.Service.id, models.Service.name, func.count(models.Subscription.id))
        .join(models.Subscription, models.Subscription.service_id == models.Service.id)
        .filter(models.Subscription.status.in_(["trialing", "active"]))
        .group_by(models.Service.id, models.Service.name)
        .all()
    )
    return [{"service_id": r[0], "service_name": r[1], "active_subscriptions": int(r[2])} for r in rows]


def income_by_plan(db: Session, service_id: int | None = None) -> list[dict]:
    from sqlalchemy import func
    q = (
        db.query(models.Plan.id, models.Plan.name, func.coalesce(func.sum(models.Payment.amount), 0.0), func.count(models.Payment.id))
        .join(models.Subscription, models.Subscription.plan_id == models.Plan.id)
        .join(models.Payment, models.Payment.subscription_id == models.Subscription.id)
        .filter(models.Payment.status == "paid")
    )
    if service_id is not None:
        q = q.filter(models.Subscription.service_id == service_id)
    rows = q.group_by(models.Plan.id, models.Plan.name).all()
    return [{"plan_id": r[0], "plan_name": r[1], "total_income": float(r[2]), "payments_count": int(r[3])} for r in rows]


def active_by_plan(db: Session, service_id: int | None = None) -> list[dict]:
    from sqlalchemy import func
    q = (
        db.query(models.Plan.id, models.Plan.name, func.count(models.Subscription.id))
        .join(models.Subscription, models.Subscription.plan_id == models.Plan.id)
        .filter(models.Subscription.status.in_(["trialing", "active"]))
    )
    if service_id is not None:
        q = q.filter(models.Subscription.service_id == service_id)
    rows = q.group_by(models.Plan.id, models.Plan.name).all()
    return [{"plan_id": r[0], "plan_name": r[1], "active_subscriptions": int(r[2])} for r in rows]


def top_modules(db: Session, service_id: int | None = None) -> list[dict]:
    from sqlalchemy import func
    q = (
        db.query(models.Module.id, models.Module.code, models.Module.name, func.count(models.Subscription.id))
        .join(models.plan_modules, models.plan_modules.c.module_id == models.Module.id)
        .join(models.Plan, models.Plan.id == models.plan_modules.c.plan_id)
        .join(models.Subscription, models.Subscription.plan_id == models.Plan.id)
        .filter(models.Subscription.status.in_(["trialing", "active"]))
    )
    if service_id is not None:
        q = q.filter(models.Subscription.service_id == service_id)
    rows = (
        q.group_by(models.Module.id, models.Module.code, models.Module.name)
        .order_by(func.count(models.Subscription.id).desc())
        .all()
    )
    return [{"module_id": r[0], "module_code": r[1], "module_name": r[2], "subscriptions_count": int(r[3])} for r in rows]