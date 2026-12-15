import os
from decimal import Decimal
from typing import Any, Optional

import httpx
from mcp.server.mcpserver import MCPServer
from mcp.server.transport_security import TransportSecuritySettings
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from starlette.requests import Request
from starlette.responses import JSONResponse

API_BASE_URL = os.getenv("ORDERS_API_BASE_URL", "http://orders-refunds-api").rstrip("/")
REQUEST_TIMEOUT = float(os.getenv("API_TIMEOUT_SECONDS", "10.0"))
ALLOWED_HOSTS_ENV = os.getenv("MCP_ALLOWED_HOSTS", "*")

if ALLOWED_HOSTS_ENV.strip() == "*":
    transport_security = TransportSecuritySettings(enable_dns_rebinding_protection=False)
else:
    allowed_hosts = [h.strip() for h in ALLOWED_HOSTS_ENV.split(",") if h.strip()]
    transport_security = TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=allowed_hosts,
    )

mcp = MCPServer("OrdersMCPServer")


# --- Domain Models (mirrored from orders-refunds-api schemas) ---
class OrderCreateInput(BaseModel):
    customer_email: EmailStr
    item_sku: str = Field(..., min_length=1, max_length=100)
    quantity: int = Field(..., ge=1, le=10000)
    total_amount: Decimal = Field(..., gt=0)
    currency: str = Field(default="USD", min_length=3, max_length=3)


class OrderUpdateInput(BaseModel):
    status: Optional[str] = Field(
        default=None,
        description="One of: pending, paid, fulfilled, cancelled, refunded",
    )
    quantity: Optional[int] = Field(default=None, ge=1, le=10000)


class OrderRecord(BaseModel):
    id: int
    customer_email: EmailStr
    item_sku: str
    quantity: int
    total_amount: Decimal
    currency: str
    status: str
    created_at: str
    refunded_amount: Decimal = Decimal("0.00")

    model_config = ConfigDict(extra="allow")


async def _api_request(method: str, path: str, **kwargs: Any) -> Any:
    url = f"{API_BASE_URL}{path}"
    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
        response = await client.request(method, url, **kwargs)
        if response.status_code >= 400:
            detail = response.text
            try:
                detail = response.json().get("detail", detail)
            except ValueError:
                pass
            raise RuntimeError(
                f"Orders API error ({response.status_code}) on {method} {path}: {detail}"
            )
        if response.status_code == 204 or not response.content:
            return None
        return response.json()


@mcp.tool()
async def create_order(
    customer_email: str,
    item_sku: str,
    quantity: int,
    total_amount: str,
    currency: str = "USD",
) -> dict[str, Any]:
    """Create a new order via the Orders API."""
    payload = OrderCreateInput(
        customer_email=customer_email,
        item_sku=item_sku,
        quantity=quantity,
        total_amount=Decimal(total_amount),
        currency=currency.upper(),
    )
    data = await _api_request(
        "POST",
        "/orders",
        json=payload.model_dump(mode="json"),
    )
    return OrderRecord.model_validate(data).model_dump(mode="json")


@mcp.tool()
async def get_order(order_id: int) -> dict[str, Any]:
    """Retrieve a single order by ID, including refunded_amount."""
    data = await _api_request("GET", f"/orders/{order_id}")
    return OrderRecord.model_validate(data).model_dump(mode="json")


@mcp.tool()
async def list_orders(
    status: Optional[str] = None,
    customer_email: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
) -> list[dict[str, Any]]:
    """List orders with optional status or customer_email filters."""
    params: dict[str, Any] = {"skip": skip, "limit": limit}
    if status is not None:
        params["status"] = status
    if customer_email is not None:
        params["customer_email"] = customer_email

    rows = await _api_request("GET", "/orders", params=params)
    return [OrderRecord.model_validate(row).model_dump(mode="json") for row in rows]


@mcp.tool()
async def update_order(
    order_id: int,
    status: Optional[str] = None,
    quantity: Optional[int] = None,
) -> dict[str, Any]:
    """Update an order's status or pending quantity."""
    patch_body = OrderUpdateInput(status=status, quantity=quantity).model_dump(
        mode="json", exclude_none=True
    )
    data = await _api_request("PATCH", f"/orders/{order_id}", json=patch_body)
    return OrderRecord.model_validate(data).model_dump(mode="json")


@mcp.custom_route("/healthz", methods=["GET"])
async def healthz(_request: Request) -> JSONResponse:
    return JSONResponse({"status": "ok", "service": "orders-mcp"})


app = mcp.streamable_http_app(transport_security=transport_security)

if __name__ == "__main__":
    mcp.run(
        transport="streamable-http",
        host="0.0.0.0",
        port=int(os.getenv("PORT", "8000")),
        transport_security=transport_security,
    )
