from decimal import Decimal
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from database import get_db
from models import OrderModel, OrderStatus, RefundModel, RefundStatus
from schemas import RefundCreate, RefundResponse, RefundUpdate

router = APIRouter(prefix="/refunds", tags=["Refunds"])


def _active_refunded_total(
    db: Session, order_id: int, exclude_refund_id: Optional[int] = None
) -> Decimal:
    query = db.query(func.coalesce(func.sum(RefundModel.amount), 0)).filter(
        RefundModel.order_id == order_id,
        RefundModel.status != RefundStatus.REJECTED,
    )
    if exclude_refund_id is not None:
        query = query.filter(RefundModel.id != exclude_refund_id)
    total = query.scalar()
    return Decimal(str(total))


def _sync_order_refund_status(db: Session, order: OrderModel) -> None:
    total_refunded = _active_refunded_total(db, order.id)
    order_total = Decimal(str(order.total_amount))
    if total_refunded >= order_total:
        order.status = OrderStatus.REFUNDED


@router.post("", response_model=RefundResponse, status_code=status.HTTP_201_CREATED)
def create_refund(refund: RefundCreate, db: Session = Depends(get_db)):
    order = db.query(OrderModel).filter(OrderModel.id == refund.order_id).first()
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Order not found."
        )

    if order.status in (OrderStatus.PENDING, OrderStatus.CANCELLED):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot refund an order in '{order.status.value}' status.",
        )

    already_refunded = _active_refunded_total(db, order.id)
    order_total = Decimal(str(order.total_amount))
    if already_refunded + refund.amount > order_total:
        remaining = max(Decimal("0.00"), order_total - already_refunded)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Refund amount exceeds remaining refundable balance ({remaining}).",
        )

    db_refund = RefundModel(
        order_id=refund.order_id,
        amount=refund.amount,
        reason=refund.reason,
        status=RefundStatus.REQUESTED,
    )
    db.add(db_refund)
    db.flush()
    _sync_order_refund_status(db, order)
    db.commit()
    db.refresh(db_refund)
    return db_refund


@router.get("", response_model=List[RefundResponse])
def list_refunds(
    order_id: Optional[int] = None,
    status_filter: Optional[RefundStatus] = Query(default=None, alias="status"),
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    query = db.query(RefundModel)
    if order_id is not None:
        query = query.filter(RefundModel.order_id == order_id)
    if status_filter is not None:
        query = query.filter(RefundModel.status == status_filter)

    return query.order_by(RefundModel.id.desc()).offset(skip).limit(limit).all()


@router.get("/{refund_id}", response_model=RefundResponse)
def get_refund(refund_id: int, db: Session = Depends(get_db)):
    refund = db.query(RefundModel).filter(RefundModel.id == refund_id).first()
    if not refund:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Refund not found."
        )
    return refund


@router.patch("/{refund_id}", response_model=RefundResponse)
def update_refund(
    refund_id: int, updates: RefundUpdate, db: Session = Depends(get_db)
):
    refund = db.query(RefundModel).filter(RefundModel.id == refund_id).first()
    if not refund:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Refund not found."
        )

    order = db.query(OrderModel).filter(OrderModel.id == refund.order_id).first()
    update_data = updates.model_dump(exclude_unset=True)

    for key, value in update_data.items():
        setattr(refund, key, value)

    if order is not None:
        _sync_order_refund_status(db, order)

    db.commit()
    db.refresh(refund)
    return refund
