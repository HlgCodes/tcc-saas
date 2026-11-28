from datetime import date, datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict


class ModuleBase(BaseModel):
    code: str
    name: str
    description: Optional[str] = None
    addon_price: float = 0.0
    is_active: bool = True
    service_id: Optional[int] = None


class ModuleCreate(ModuleBase):
    pass


class ModuleOut(ModuleBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    service_id: Optional[int] = None


class ServiceUpdate(BaseModel):
    name: Optional[str] = None
    slug: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None


class PlanBase(BaseModel):
    name: str
    price: float
    interval: str = "monthly"
    yearly_discount: float = 0.0
    max_businesses: int = 1
    max_products: Optional[int] = None
    is_active: bool = True
    service_id: Optional[int] = None
    module_ids: List[int] = []


class PlanCreate(PlanBase):
    pass


class PlanUpdate(BaseModel):
    name: Optional[str] = None
    price: Optional[float] = None
    interval: Optional[str] = None
    yearly_discount: Optional[float] = None
    max_businesses: Optional[int] = None
    max_products: Optional[int] = None
    is_active: Optional[bool] = None
    service_id: Optional[int] = None
    module_ids: Optional[List[int]] = None


class PlanOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    price: float
    interval: str
    yearly_discount: float
    max_businesses: int
    max_products: Optional[int]
    is_active: bool
    service_id: Optional[int] = None
    modules: List[ModuleOut] = []


class CustomerBase(BaseModel):
    name: str
    contact_name: str
    email: str
    is_active: bool = True


class CustomerCreate(CustomerBase):
    pass


class CustomerOut(CustomerBase):
    model_config = ConfigDict(from_attributes=True)
    id: int


class SubscriptionCreate(BaseModel):
    customer_id: int
    plan_id: int
    auto_renew: bool = True


class SubscriptionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    customer_id: int
    plan_id: int
    service_id: Optional[int] = None
    status: str
    start_date: date
    period_end: date
    auto_renew: bool
    days_remaining: int = 0
    is_active: bool = False
    plan_name: str = ""
    service_name: str = ""


class ServiceBase(BaseModel):
    name: str
    slug: str
    description: Optional[str] = None
    is_active: bool = True


class ServiceCreate(ServiceBase):
    pass


class ServiceOut(ServiceBase):
    model_config = ConfigDict(from_attributes=True)
    id: int


class InvoiceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    subscription_id: int
    amount: float
    status: str
    issued_at: date
    paid_at: Optional[date] = None


class AuditOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    actor: Optional[str]
    action: str
    entity: str
    entity_id: Optional[int]
    details: Optional[str]


class PaymentCreate(BaseModel):
    subscription_id: int
    amount: float
    method: str = "transfer"
    status: str = "paid"
    reference: Optional[str] = None
    paid_at: Optional[date] = None


class PaymentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    subscription_id: int
    amount: float
    method: str
    status: str
    reference: Optional[str]
    paid_at: date


class ChangePlanRequest(BaseModel):
    new_plan_id: int


class ReportIncomeByPlan(BaseModel):
    plan_id: int
    plan_name: str
    total_income: float
    payments_count: int


class ReportActiveByPlan(BaseModel):
    plan_id: int
    plan_name: str
    active_subscriptions: int


class ReportTopModule(BaseModel):
    module_id: int
    module_code: str
    module_name: str
    subscriptions_count: int