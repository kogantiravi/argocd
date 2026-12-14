from decimal import Decimal
import os
from typing import Optional

from mcp.server.fastmcp import FastMCP
from sqlalchemy import func
from starlette.requests import Request
from starlette.responses import PlainTextResponse
import uvicorn

from database import SessionLocal
from models import OrderModel, OrderStatus, RefundModel, RefundStatus

MCP_HOST = os.getenv("MCP_HOST", "0.0.0.0")
MCP_PORT = int(os.getenv("MCP_PORT", "8002"))

mcp = FastMCP(
    "Refunds MCP Server",
    host=MCP_HOST,
    port=MCP_PORT,
    streamable_http_path="/mcp",
)


@mcp.custom_route("/", methods=["GET", "HEAD"])
@mcp.custom_route("/healthz", methods=["GET", "HEAD"])
async def health_check(request: Request) -> PlainTextResponse:
    return PlainTextResponse("ok", status_code=200)


def _active_refunded_total(db, order_id: int) -> Decimal:
    total = (
        db.query(func.coalesce(func.sum(RefundModel.amount), 0))
        .filter(
            RefundModel.order_id == order_id,
            RefundModel.status != RefundStatus.REJECTED,
        )
        .scalar()
    )
    return Decimal(str(total))


def _sync_order_refund_status(db, order: OrderModel) -> None:
    if _active_refunded_total(db, order.id) >= Decimal(str(order.total_amount)):
        order.status = OrderStatus.REFUNDED


@mcp.tool()
def create_refund(
    order_id: int,
    amount: str,
    reason: Optional[str] = None,
) -> dict:
    """Create a refund request against an eligible order."""
    refund_amount = Decimal(amount)
    if refund_amount <= 0:
        raise ValueError("amount must be greater than 0.")

    db = SessionLocal()
    try:
        order = db.query(OrderModel).filter(OrderModel.id == order_id).first()
        if not order:
            raise ValueError(f"Order {order_id} not found.")
        if order.status in (OrderStatus.PENDING, OrderStatus.CANCELLED):
            raise ValueError(f"Cannot refund an order in '{order.status.value}' status.")

        already_refunded = _active_refunded_total(db, order.id)
        order_total = Decimal(str(order.total_amount))
        if already_refunded + refund_amount > order_total:
            remaining = max(Decimal("0.00"), order_total - already_refunded)
            raise ValueError(
                f"Refund amount exceeds remaining refundable balance ({remaining})."
            )

        refund = RefundModel(
            order_id=order_id,
            amount=refund_amount,
            reason=reason,
            status=RefundStatus.REQUESTED,
        )
        db.add(refund)
        db.flush()
        _sync_order_refund_status(db, order)
        db.commit()
        db.refresh(refund)
        return {
            "id": refund.id,
            "order_id": refund.order_id,
            "amount": str(refund.amount),
            "reason": refund.reason,
            "status": refund.status.value,
            "order_status": order.status.value,
        }
    finally:
        db.close()


@mcp.tool()
def get_refund(refund_id: int) -> dict:
    """Retrieve a refund record by ID."""
    db = SessionLocal()
    try:
        refund = db.query(RefundModel).filter(RefundModel.id == refund_id).first()
        if not refund:
            raise ValueError(f"Refund {refund_id} not found.")
        return {
            "id": refund.id,
            "order_id": refund.order_id,
            "amount": str(refund.amount),
            "reason": refund.reason,
            "status": refund.status.value,
        }
    finally:
        db.close()


@mcp.tool()
def list_refunds(
    order_id: Optional[int] = None,
    status: Optional[str] = None,
    limit: int = 50,
) -> list[dict]:
    """List refunds filtered by order_id or status (requested, approved, processed, rejected)."""
    db = SessionLocal()
    try:
        query = db.query(RefundModel)
        if order_id is not None:
            query = query.filter(RefundModel.order_id == order_id)
        if status:
            query = query.filter(RefundModel.status == RefundStatus(status))
        refunds = query.order_by(RefundModel.id.desc()).limit(limit).all()
        return [
            {
                "id": r.id,
                "order_id": r.order_id,
                "amount": str(r.amount),
                "reason": r.reason,
                "status": r.status.value,
            }
            for r in refunds
        ]
    finally:
        db.close()


@mcp.tool()
def update_refund_status(refund_id: int, status: str) -> dict:
    """Update a refund's status (requested, approved, processed, rejected)."""
    new_status = RefundStatus(status)
    db = SessionLocal()
    try:
        refund = db.query(RefundModel).filter(RefundModel.id == refund_id).first()
        if not refund:
            raise ValueError(f"Refund {refund_id} not found.")
        refund.status = new_status
        order = db.query(OrderModel).filter(OrderModel.id == refund.order_id).first()
        if order is not None:
            _sync_order_refund_status(db, order)
        db.commit()
        db.refresh(refund)
        return {
            "id": refund.id,
            "order_id": refund.order_id,
            "amount": str(refund.amount),
            "status": refund.status.value,
        }
    finally:
        db.close()


if __name__ == "__main__":
    app = mcp.streamable_http_app()
    uvicorn.run(app, host=MCP_HOST, port=MCP_PORT)
```[cite: 11]
