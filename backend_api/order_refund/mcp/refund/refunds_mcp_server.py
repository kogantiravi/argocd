import os
from decimal import Decimal
from typing import Any, Optional

import httpx
from mcp.server.mcpserver import MCPServer
from mcp.server.transport_security import TransportSecuritySettings
from pydantic import BaseModel, ConfigDict, Field
from starlette.requests import Request
from starlette.responses import JSONResponse

API_BASE_URL = os.getenv(
    "REFUNDS_API_BASE_URL", "http://orders-refunds-api"
).rstrip("/")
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

mcp = MCPServer("RefundsMCPServer")


class RefundCreateInput(BaseModel):
    order_id: int = Field(..., gt=0)
    amount: Decimal = Field(..., gt=0)
    reason: Optional[str] = Field(default=None, max_length=255)


class RefundUpdateInput(BaseModel):
    status: str = Field(
        ...,
        description="One of: requested, approved, processed, rejected",
    )
    reason: Optional[str] = Field(default=None, max_length=255)


class RefundRecord(BaseModel):
    id: int
    order_id: int
    amount: Decimal
    reason: Optional[str]
    status: str
    created_at: str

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
                f"Refunds API error ({response.status_code}) on {method} {path}: {detail}"
            )
        if response.status_code == 204 or not response.content:
            return None
        return response.json()


@mcp.tool()
async def create_refund(
    order_id: int,
    amount: str,
    reason: Optional[str] = None,
) -> dict[str, Any]:
    """Create a refund request for an order via the Refunds API."""
    payload = RefundCreateInput(
        order_id=order_id,
        amount=Decimal(amount),
        reason=reason,
    )
    data = await _api_request(
        "POST",
        "/refunds",
        json=payload.model_dump(mode="json"),
    )
    return RefundRecord.model_validate(data).model_dump(mode="json")


@mcp.tool()
async def get_refund(refund_id: int) -> dict[str, Any]:
    """Get details for a single refund by ID."""
    data = await _api_request("GET", f"/refunds/{refund_id}")
    return RefundRecord.model_validate(data).model_dump(mode="json")


@mcp.tool()
async def list_refunds(
    order_id: Optional[int] = None,
    status: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
) -> list[dict[str, Any]]:
    """List refunds with optional order_id or status filters."""
    params: dict[str, Any] = {"skip": skip, "limit": limit}
    if order_id is not None:
        params["order_id"] = order_id
    if status is not None:
        params["status"] = status

    rows = await _api_request("GET", "/refunds", params=params)
    return [RefundRecord.model_validate(row).model_dump(mode="json") for row in rows]


@mcp.tool()
async def update_refund(
    refund_id: int,
    status: str,
    reason: Optional[str] = None,
) -> dict[str, Any]:
    """Update a refund's status (requested, approved, processed, rejected) or reason."""
    patch_body = RefundUpdateInput(status=status, reason=reason).model_dump(
        mode="json", exclude_none=True
    )
    data = await _api_request("PATCH", f"/refunds/{refund_id}", json=patch_body)
    return RefundRecord.model_validate(data).model_dump(mode="json")


@mcp.tool()
async def get_order_refund_summary(order_id: int) -> dict[str, Any]:
    """Fetch order totals and all refunds associated with an order_id."""
    order = await _api_request("GET", f"/orders/{order_id}")
    refunds = await _api_request("GET", "/refunds", params={"order_id": order_id})
    return {
        "order": order,
        "refunds": [RefundRecord.model_validate(r).model_dump(mode="json") for r in refunds],
    }


@mcp.custom_route("/healthz", methods=["GET"])
async def healthz(_request: Request) -> JSONResponse:
    return JSONResponse({"status": "ok", "service": "refunds-mcp"})


app = mcp.streamable_http_app(transport_security=transport_security)

if __name__ == "__main__":
    mcp.run(
        transport="streamable-http",
        host="0.0.0.0",
        port=int(os.getenv("PORT", "8000")),
        transport_security=transport_security,
    )
