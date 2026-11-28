from datetime import datetime, date, timedelta
from sqlalchemy import Column, Integer, String, Float, Boolean, Date, DateTime, ForeignKey, Table, UniqueConstraint
from sqlalchemy.orm import relationship
from .database import Base

# Tabla de asociacion Plan <-> Module (N:M)
plan_modules = Table(
    "plan_modules",
    Base.metadata,
    Column("plan_id", Integer, ForeignKey("plans.id", ondelete="CASCADE"), primary_key=True),
    Column("module_id", Integer, ForeignKey("modules.id", ondelete="CASCADE"), primary_key=True),
)


class Service(Base):
    __tablename__ = "services"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, unique=True)
    slug = Column(String(100), nullable=False, unique=True)
    description = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    plans = relationship("Plan", back_populates="service")
    modules = relationship("Module", back_populates="service")
    subscriptions = relationship("Subscription", back_populates="service")


class Plan(Base):
    __tablename__ = "plans"
    # El nombre se repite por servicio (Starter en CatalogQR y en MenuQR).
    __table_args__ = (UniqueConstraint("service_id", "name", name="uq_plan_service_name"),)

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    price = Column(Float, nullable=False, default=0.0)  # precio mensual
    interval = Column(String(20), nullable=False, default="monthly")  # monthly / yearly
    yearly_discount = Column(Float, nullable=False, default=0.0)  # % descuento anual (0-100)
    max_businesses = Column(Integer, nullable=False, default=1)
    max_products = Column(Integer, nullable=True)  # None = ilimitado
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    service_id = Column(Integer, ForeignKey("services.id", ondelete="CASCADE"), nullable=True)

    service = relationship("Service", back_populates="plans")
    modules = relationship("Module", secondary=plan_modules, back_populates="plans")
    subscriptions = relationship("Subscription", back_populates="plan")


class Module(Base):
    __tablename__ = "modules"
    # El codigo se repite por servicio (core en CatalogQR y en MenuQR).
    __table_args__ = (UniqueConstraint("service_id", "code", name="uq_module_service_code"),)

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(50), nullable=False)
    name = Column(String(100), nullable=False)
    description = Column(String(255), nullable=True)
    addon_price = Column(Float, nullable=False, default=0.0)
    is_active = Column(Boolean, default=True)
    service_id = Column(Integer, ForeignKey("services.id", ondelete="CASCADE"), nullable=True)

    service = relationship("Service", back_populates="modules")
    plans = relationship("Plan", secondary=plan_modules, back_populates="modules")


class Customer(Base):
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), nullable=False)
    contact_name = Column(String(150), nullable=False)
    email = Column(String(150), nullable=False, unique=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    subscriptions = relationship("Subscription", back_populates="customer")


class Subscription(Base):
    __tablename__ = "subscriptions"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id", ondelete="CASCADE"), nullable=False)
    plan_id = Column(Integer, ForeignKey("plans.id"), nullable=False)
    service_id = Column(Integer, ForeignKey("services.id"), nullable=True)  # snapshot del servicio
    status = Column(String(20), nullable=False, default="trialing")  # trialing/active/past_due/cancelled/expired
    start_date = Column(Date, nullable=False, default=date.today)
    period_end = Column(Date, nullable=False)
    auto_renew = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    service = relationship("Service", back_populates="subscriptions")
    customer = relationship("Customer", back_populates="subscriptions")
    plan = relationship("Plan", back_populates="subscriptions")
    payments = relationship("Payment", back_populates="subscription", cascade="all, delete-orphan")
    invoices = relationship("Invoice", back_populates="subscription", cascade="all, delete-orphan")

    def is_active(self) -> bool:
        return self.status in ("trialing", "active") and self.period_end >= date.today()

    def days_remaining(self) -> int:
        return (self.period_end - date.today()).days


class Payment(Base):
    __tablename__ = "payments"

    id = Column(Integer, primary_key=True, index=True)
    subscription_id = Column(Integer, ForeignKey("subscriptions.id", ondelete="CASCADE"), nullable=False)
    amount = Column(Float, nullable=False)
    method = Column(String(30), nullable=False, default="transfer")  # transfer/card/cash/other
    status = Column(String(20), nullable=False, default="paid")  # pending/paid/failed
    reference = Column(String(100), nullable=True)
    paid_at = Column(Date, nullable=False, default=date.today)
    created_at = Column(DateTime, default=datetime.utcnow)

    invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=True)
    invoice = relationship("Invoice", back_populates="payments")

    subscription = relationship("Subscription", back_populates="payments")


class Invoice(Base):
    __tablename__ = "invoices"

    id = Column(Integer, primary_key=True, index=True)
    subscription_id = Column(Integer, ForeignKey("subscriptions.id", ondelete="CASCADE"), nullable=False)
    amount = Column(Float, nullable=False)
    status = Column(String(20), nullable=False, default="open")  # open/paid/void
    issued_at = Column(Date, nullable=False, default=date.today)
    paid_at = Column(Date, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    subscription = relationship("Subscription", back_populates="invoices")
    payments = relationship("Payment", back_populates="invoice")


class WebhookEvent(Base):
    __tablename__ = "webhook_events"

    id = Column(Integer, primary_key=True, index=True)
    provider = Column(String(30), nullable=False, default="wompi")
    reference = Column(String(100), nullable=True, index=True)
    event_type = Column(String(50), nullable=True)
    raw_payload = Column(String(4000), nullable=True)
    processed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    actor = Column(String(100), nullable=True)
    action = Column(String(50), nullable=False)
    entity = Column(String(50), nullable=False)
    entity_id = Column(Integer, nullable=True)
    details = Column(String(1000), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class AdminUser(Base):
    __tablename__ = "admins"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(150), nullable=False, unique=True)
    password_hash = Column(String(255), nullable=False)
    name = Column(String(150), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)