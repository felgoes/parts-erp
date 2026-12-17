"""Resolve stock origin from the order's forward shipments."""

from collections import defaultdict
from typing import Any

import httpx

from app.integrations.mercadolivre.client import MercadoLivreClient, MercadoLivreError
from app.integrations.mercadolivre.ml_support import PRINTABLE_LOGISTICS
from app.models import MarketplaceOrder

LOCAL_LOGISTICS = PRINTABLE_LOGISTICS | {"custom", "me1", "pickup", "default"}
LOGISTICS_KEY = "_erp_order_shipment_logistics"
REPLAY_KEY = "_erp_historical_replay"


def shipment_logistic(shipment: object, shipment_id: str, seller_id: str) -> str | None:
    if not isinstance(shipment, dict):
        return None
    if shipment.get("id") and str(shipment["id"]) != shipment_id:
        return None
    sender = shipment.get("sender_id") or shipment.get("seller_id")
    if sender and str(sender) != seller_id:
        return None
    logistic = shipment.get("logistic")
    kind = logistic.get("type") if isinstance(logistic, dict) else None
    return str(kind or shipment.get("logistic_type") or "").lower() or None


def line_origins(
    client: MercadoLivreClient, record: MarketplaceOrder, order: dict[str, Any],
    shipment_ids: list[str], first_shipment: dict[str, Any] | None,
) -> list[str] | None:
    """A mixed order requires an unambiguous item, variation and quantity match."""
    lines = order.get("order_items") or []
    known = (record.payload or {}).get(LOGISTICS_KEY) or {}
    logistics = {}
    for index, shipment_id in enumerate(shipment_ids):
        shipment = first_shipment
        if index:
            try:
                shipment = client.get(
                    f"/shipments/{shipment_id}", extra_headers={"x-format-new": "true"}
                )
            except (MercadoLivreError, httpx.RequestError):
                shipment = None
        logistics[shipment_id] = (
            shipment_logistic(shipment, shipment_id, record.seller_id) or known.get(shipment_id)
        )
    record.payload = {**(record.payload or {}), LOGISTICS_KEY: logistics}
    origins = {
        shipment_id: "full" if kind == "fulfillment" else "local" if kind in LOCAL_LOGISTICS else None
        for shipment_id, kind in logistics.items()
    }
    kinds = set(origins.values())
    if not kinds or None in kinds:
        return None
    if len(kinds) == 1:
        return [next(iter(kinds))] * len(lines)

    shipped = defaultdict(lambda: defaultdict(int))
    for shipment_id, origin in origins.items():
        try:
            items = client.get(f"/shipments/{shipment_id}/items", extra_headers={"x-format-new": "true"})
        except (MercadoLivreError, httpx.RequestError):
            return None
        if not isinstance(items, list):
            return None
        for item in items:
            if str(item.get("order_id")) != record.external_order_id or not item.get("item_id"):
                continue
            sender = item.get("sender_id") or item.get("seller_id")
            if sender and str(sender) != record.seller_id:
                return None
            key = (str(item["item_id"]), str(item.get("variation_id") or ""))
            shipped[key][origin] += int(item.get("quantity") or 0)

    by_line = []
    expected = defaultdict(int)
    for line in lines:
        item = line.get("item") or {}
        key = (str(item.get("id") or ""), str(item.get("variation_id") or line.get("variation_id") or ""))
        expected[key] += int(line["quantity"])
        if len(shipped[key]) != 1:
            return None
        by_line.append(next(iter(shipped[key])))
    if any(sum(counts.values()) != expected[key] for key, counts in shipped.items()):
        return None
    return by_line


def uses_full(record: MarketplaceOrder) -> bool:
    logistics = (record.payload or {}).get(LOGISTICS_KEY) or {}
    return "fulfillment" in logistics.values()
