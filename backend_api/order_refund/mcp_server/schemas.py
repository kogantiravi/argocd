from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from models import OrderStatus, RefundStatus


# --- Order Schemas ---
class OrderCreate(BaseModel):
    customer_email: EmailStr
    item_sku: str = Field(..., min_length=1, max_length=100)
    quantity: int = Field(..., ge=1, le=10000)
    total_amount: Decimal = Field(..., gt=0, decimal_places=2)
    currency: str = Field(default="USD", min_length=3, max_length=3)


class OrderUpdate(BaseModel):
    status: Optional[OrderStatus] = None
    quantity: Optional[int] = Field(default=None, ge=1, le=10000)


class OrderResponse(BaseModel):
    id: int
    customer_email: EmailStr
    item_sku: str
    quantity: int
    total_amount: Decimal
    currency: str
    status: OrderStatus
    created_at: datetime
    refunded_amount: Decimal = Decimal("0.00")

    model_config = ConfigDict(from_attributes=True)


# --- Refund Schemas ---
class RefundCreate(BaseModel):
    order_id: int = Field(..., gt=0)
    amount: Decimal = Field(..., gt=0, decimal_places=2)
    reason: Optional[str] = Field(default=None, max_length=255)


class RefundUpdate(BaseModel):
    status: RefundStatus
    reason: Optional[str] = Field(default=None, max_length=255)


class RefundResponse(BaseModel):
    id: int
    order_id: int
    amount: Decimal
    reason: Optional[str]
    status: RefundStatus
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
