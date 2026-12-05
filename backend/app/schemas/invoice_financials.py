from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import Field
from app.schemas.base import UtcModel


class InvoiceFinancialsOut(UtcModel):
    gross: Decimal
    marketplace_fee: Decimal | None = None
    seller_shipping: Decimal | None = None
    deductions: Decimal | None = None
    net: Decimal | None = None
    buyer_paid: Decimal | None = None
    product_discount: Decimal | None = None
    refund_amount: Decimal | None = None
    released_amount: Decimal | None = None
    release_date: datetime | None = None
    release_status: Literal["released", "pending", "unknown", "manual"] = "unknown"
    status: Literal["complete", "pending", "cancelled", "manual"] = "pending"
    issues: list[str] = Field(default_factory=list)
    synced_at: datetime | None = None
