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
MCP_PORT = int(os.getenv("MCP_PORT", "8001"))

mcp = FastMCP(
    "Orders MCP Server",
    host=MCP_HOST,
    port=MCP_PORT,
    streamable_http_path="/mcp",
)


@mcp.custom_route("/", methods=["GET", "HEAD"])
@mcp.custom_route("/healthz", methods=["GET", "HEAD"])
async def health_check(request: Request) -> PlainTextResponse:
    return PlainTextResponse("ok", status_code=200)


def _refunded_total(db, order_id: int) -> Decimal:
    total = (
        db.query(func.coalesce(func.sum(RefundModel.amount), 0))
        .filter(
            RefundModel.order_id == order_id,
            RefundModel.status != RefundStatus.REJECTED,
        )
        .scalar()
    )
    return Decimal(str(total))


@mcp.tool()
def create_order(
    customer_email: str,
    item_sku: str,
    quantity: int,
    total_amount: str,
    currency: str = "USD",
) -> dict:
    """Create a new order in pending status."""
    amount = Decimal(total_amount)
    if amount <= 0:
        raise ValueError("total_amount must be greater than 0.")
    if quantity < 1:
        raise ValueError("quantity must be at least 1.")

    db = SessionLocal()
    try:
        order = OrderModel(
            customer_email=customer_email,
            item_sku=item_sku,
            quantity=quantity,
            total_amount=amount,
            currency=currency.upper(),
            status=OrderStatus.PENDING,
        )
        db.add(order)
        db.commit()
        db.refresh(order)
        return {
            "id": order.id,
            "customer_email": order.customer_email,
            "item_sku": order.item_sku,
            "quantity": order.quantity,
            "total_amount": str(order.total_amount),
            "refunded_amount": "0.00",
            "currency": order.currency,
            "status": order.status.value,
        }
    finally:
        db.close()


@mcp.tool()
def get_order(order_id: int) -> dict:
    """Retrieve a single order by ID, including total refunded amount."""
    db = SessionLocal()
    try:
        order = db.query(OrderModel).filter(OrderModel.id == order_id).first()
        if not order:
            raise ValueError(f"Order {order_id} not found.")
        refunded = _refunded_total(db, order.id)
        return {
            "id": order.id,
            "customer_email": order.customer_email,
            "item_sku": order.item_sku,
            "quantity": order.quantity,
            "total_amount": str(order.total_amount),
            "refunded_amount": str(refunded),
            "currency": order.currency,
            "status": order.status.value,
        }
    finally:
        db.close()


@mcp.tool()
def list_orders(
    status: Optional[str] = None,
    customer_email: Optional[str] = None,
    limit: int = 50,
) -> list[dict]:
    """List orders with optional status or customer_email filter."""
    db = SessionLocal()
    try:
        query = db.query(OrderModel)
        if status:
            query = query.filter(OrderModel.status == OrderStatus(status))
        if customer_email:
            query = query.filter(OrderModel.customer_email == customer_email)
        orders = query.order_by(OrderModel.id.desc()).limit(limit).all()
        return [
            {
                "id": o.id,
                "customer_email": o.customer_email,
                "item_sku": o.item_sku,
                "quantity": o.quantity,
                "total_amount": str(o.total_amount),
                "refunded_amount": str(_refunded_total(db, o.id)),
                "currency": o.currency,
                "status": o.status.value,
            }
            for o in orders
        ]
    finally:
        db.close()


@mcp.tool()
def update_order_status(order_id: int, status: str) -> dict:
    """Update an order's status (pending, paid, fulfilled, cancelled, refunded)."""
    new_status = OrderStatus(status)
    db = SessionLocal()
    try:
        order = db.query(OrderModel).filter(OrderModel.id == order_id).first()
        if not order:
            raise ValueError(f"Order {order_id} not found.")
        order.status = new_status
        db.commit()
        db.refresh(order)
        return {
            "id": order.id,
            "status": order.status.value,
            "total_amount": str(order.total_amount),
            "refunded_amount": str(_refunded_total(db, order.id)),
        }
    finally:
        db.close()


if __name__ == "__main__":
    app = mcp.streamable_http_app()
    uvicorn.run(app, host=MCP_HOST, port=MCP_PORT)
```[cite: 12]
