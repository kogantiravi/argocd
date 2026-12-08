from decimal import Decimal
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from database import get_db
from models import OrderModel, OrderStatus, RefundModel, RefundStatus
from schemas import OrderCreate, OrderResponse, OrderUpdate

router = APIRouter(prefix="/orders", tags=["Orders"])


def _refunded_total(db: Session, order_id: int) -> Decimal:
    total = (
        db.query(func.coalesce(func.sum(RefundModel.amount), 0))
        .filter(
            RefundModel.order_id == order_id,
            RefundModel.status != RefundStatus.REJECTED,
        )
        .scalar()
    )
    return Decimal(str(total))


def _to_order_response(db: Session, order: OrderModel) -> OrderResponse:
    refunded = _refunded_total(db, order.id)
    return OrderResponse(
        id=order.id,
        customer_email=order.customer_email,
        item_sku=order.item_sku,
        quantity=order.quantity,
        total_amount=Decimal(str(order.total_amount)),
        currency=order.currency,
        status=order.status,
        created_at=order.created_at,
        refunded_amount=refunded,
    )


@router.post("", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
def create_order(order: OrderCreate, db: Session = Depends(get_db)):
    db_order = OrderModel(
        customer_email=order.customer_email,
        item_sku=order.item_sku,
        quantity=order.quantity,
        total_amount=order.total_amount,
        currency=order.currency.upper(),
        status=OrderStatus.PENDING,
    )
    db.add(db_order)
    db.commit()
    db.refresh(db_order)
    return _to_order_response(db, db_order)


@router.get("", response_model=List[OrderResponse])
def list_orders(
    status_filter: Optional[OrderStatus] = Query(default=None, alias="status"),
    customer_email: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    query = db.query(OrderModel)
    if status_filter is not None:
        query = query.filter(OrderModel.status == status_filter)
    if customer_email is not None:
        query = query.filter(OrderModel.customer_email == customer_email)

    orders = query.order_by(OrderModel.id.desc()).offset(skip).limit(limit).all()
    return [_to_order_response(db, o) for o in orders]


@router.get("/{order_id}", response_model=OrderResponse)
def get_order(order_id: int, db: Session = Depends(get_db)):
    order = db.query(OrderModel).filter(OrderModel.id == order_id).first()
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Order not found."
        )
    return _to_order_response(db, order)


@router.patch("/{order_id}", response_model=OrderResponse)
def update_order(
    order_id: int, updates: OrderUpdate, db: Session = Depends(get_db)
):
    order = db.query(OrderModel).filter(OrderModel.id == order_id).first()
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Order not found."
        )

    update_data = updates.model_dump(exclude_unset=True)
    if "quantity" in update_data and order.status != OrderStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Quantity can only be changed while order is pending.",
        )

    for key, value in update_data.items():
        setattr(order, key, value)

    db.commit()
    db.refresh(order)
    return _to_order_response(db, order)
