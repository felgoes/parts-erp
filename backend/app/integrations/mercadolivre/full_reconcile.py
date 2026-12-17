"""Audit and, when explicitly requested, recover paid Full orders."""

from collections import defaultdict
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from urllib.parse import urlencode
from zoneinfo import ZoneInfo

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.integrations.mercadolivre.client import MercadoLivreClient, MercadoLivreError
from app.integrations.mercadolivre.ml_order_logistics import line_origins
from app.integrations.mercadolivre.ml_orders import sync_order
from app.integrations.mercadolivre.ml_support import extract_sku, is_cancelled, is_paid, order_shipment_ids
from app.models import (
    FullInventory, FullOperation, InvoiceSource, InvoiceStatus, MarketplaceAccount,
    MarketplaceOrder, Product, ProductMarketplaceListing, SalesInvoice,
)
from app.models.product_full_code import ProductFullCode

LOCAL_TZ = ZoneInfo("America/Sao_Paulo")


def _item_ids(db: Session, account: MarketplaceAccount, product: Product) -> set[str]:
    ids = set(db.scalars(select(ProductMarketplaceListing.external_item_id).where(
        ProductMarketplaceListing.product_id == product.id,
        ProductMarketplaceListing.provider == "mercadolivre",
        ProductMarketplaceListing.external_item_id.is_not(None),
    )))
    ids.update(db.scalars(select(ProductFullCode.item_id).where(
        ProductFullCode.account_id == account.id, ProductFullCode.product_id == product.id,
    )))
    return {value for value in ids if value}


def _order_search(client: MercadoLivreClient, seller_id: str, items: set[str], start: date, end: date):
    for item_id in sorted(items):
        window = start
        while window <= end:
            boundary = min(window + timedelta(days=30), end + timedelta(days=1))
            offset = 0
            start_time = datetime.combine(window, time.min, LOCAL_TZ)
            end_time = datetime.combine(boundary, time.min, LOCAL_TZ)
            while True:
                query = urlencode({
                    "seller": seller_id, "item": item_id, "limit": 50, "offset": offset,
                    "order.date_created.from": start_time.isoformat(timespec="milliseconds"),
                    "order.date_created.to": end_time.isoformat(timespec="milliseconds"),
                })
                body = client.get("/orders/search?" + query)
                if not isinstance(body, dict) or not isinstance(body.get("results"), list):
                    raise MercadoLivreError("Busca de pedidos retornou uma página inválida.")
                page = body["results"]
                for item in page:
                    if item.get("id"):
                        yield str(item["id"])
                offset += len(page)
                if offset >= int(body["paging"]["total"]):
                    break
                if not page:
                    raise MercadoLivreError("A busca de pedidos retornou uma página incompleta.")
            window = boundary


def _qty_value(lines: list[dict]) -> tuple[Decimal, Decimal]:
    quantity = sum((Decimal(str(line["quantity"])) for line in lines), Decimal(0))
    value = sum((
        Decimal(str(line["unit_price"])) * Decimal(str(line["quantity"])) for line in lines
    ), Decimal(0))
    return quantity, value


def _known_orders(
    db: Session, account: MarketplaceAccount, start: date, end: date, relevant,
) -> dict[str, MarketplaceOrder]:
    return {
        record.external_order_id: record for record in db.scalars(select(MarketplaceOrder).where(
            MarketplaceOrder.provider == "mercadolivre",
            MarketplaceOrder.seller_id == account.seller_id,
            MarketplaceOrder.created_at >= datetime.combine(start, time.min, LOCAL_TZ).astimezone(ZoneInfo("UTC")),
            MarketplaceOrder.created_at < datetime.combine(
                end + timedelta(days=1), time.min, LOCAL_TZ
            ).astimezone(ZoneInfo("UTC")),
        )) if any(relevant(line) for line in (record.payload or {}).get("order_items", []))
    }


def _shipment_references(db: Session, account: MarketplaceAccount, codes: set[str], start: date, end: date):
    operations = db.scalars(select(FullOperation).where(
        FullOperation.account_id == account.id, FullOperation.inventory_id.in_(codes),
        FullOperation.operation_type.in_(("SALE_CONFIRMATION", "SALE_CANCELATION")),
        FullOperation.date_created >= datetime.combine(start, time.min, LOCAL_TZ).astimezone(ZoneInfo("UTC")),
        FullOperation.date_created < datetime.combine(
            end + timedelta(days=1), time.min, LOCAL_TZ
        ).astimezone(ZoneInfo("UTC")),
    ))
    for operation in operations:
        refs = operation.external_references or []
        if isinstance(refs, dict):
            refs = [refs]
        for ref in refs:
            shipment_id = str(ref.get("shipment_id") or "") if isinstance(ref, dict) else ""
            if shipment_id.isdigit():
                yield shipment_id


def audit_full_sales(
    db: Session, account: MarketplaceAccount, sku: str, start: date, end: date, *, apply: bool = False,
) -> dict:
    product = db.scalar(select(Product).where(Product.sku == sku))
    if product is None:
        raise MercadoLivreError("SKU local não encontrado.")
    item_ids = _item_ids(db, account, product)
    if not item_ids:
        raise MercadoLivreError("SKU sem anúncio associado.")
    codes = set(db.scalars(select(ProductFullCode.code).where(
        ProductFullCode.account_id == account.id, ProductFullCode.product_id == product.id,
    )))
    client = MercadoLivreClient(db, account)

    def relevant(line):
        item = line.get("item") or {}
        line_sku = extract_sku(line)
        return line_sku == sku or (not line_sku and str(item.get("id")) in item_ids and not item.get("variation_id"))

    local = _known_orders(db, account, start, end, relevant)
    inventories = list(db.scalars(select(FullInventory).where(
        FullInventory.account_id == account.id, FullInventory.inventory_id.in_(codes),
    )))
    partial = []
    if not inventories or any(
        i.operations_sync_status != "ok" or not i.operations_coverage_start or not i.operations_coverage_end
        or i.operations_coverage_start > start or i.operations_coverage_end < end
        for i in inventories
    ):
        partial.append("Histórico de movimentações Full com cobertura parcial.")
    candidates = set(local)
    try:
        candidates.update(_order_search(client, account.seller_id, item_ids, start, end))
    except (MercadoLivreError, httpx.RequestError, KeyError, ValueError):
        partial.append("Busca de pedidos do Mercado Livre incompleta.")

    known_shipments = {record.shipment_id for record in local.values() if record.shipment_id}
    for shipment_id in set(_shipment_references(db, account, codes, start, end)) - known_shipments:
        try:
            linked = client.get(f"/shipments/{shipment_id}/orders", extra_headers={"x-new-domain": "true"})
            rows = linked if isinstance(linked, list) else linked["results"]
            candidates.update(
                str(row["order_id"]) for row in rows
                if str(row.get("seller_id")) == account.seller_id and row.get("order_id")
            )
        except (MercadoLivreError, httpx.RequestError, KeyError, ValueError):
            if "Há referências de envios Full sem pedido confirmado." not in partial:
                partial.append("Há referências de envios Full sem pedido confirmado.")

    counts = defaultdict(lambda: {"pedidos": 0, "unidades": Decimal(0), "valor": Decimal(0)})
    recoverable = []
    for order_id in sorted(candidates):
        try:
            order = client.get(f"/orders/{order_id}")
            if str(order["seller"]["id"]) != account.seller_id:
                continue
            business_day = datetime.fromisoformat(order["date_created"]).astimezone(LOCAL_TZ).date()
            if not start <= business_day <= end:
                continue
            lines = [line for line in order.get("order_items", []) if relevant(line)]
            if not lines:
                continue
            quantity, value = _qty_value(lines)
            ids = order_shipment_ids(client, order_id, order)
            shipment = client.get(f"/shipments/{ids[0]}", extra_headers={"x-format-new": "true"}) if ids else None
            temporary = MarketplaceOrder(external_order_id=order_id, seller_id=account.seller_id, payload={})
            origins = line_origins(client, temporary, order, ids, shipment)
        except (MercadoLivreError, httpx.RequestError, KeyError, ValueError):
            counts["consulta_pendente"]["pedidos"] += 1
            continue
        record = local.get(order_id) or db.scalar(select(MarketplaceOrder).where(
            MarketplaceOrder.provider == "mercadolivre", MarketplaceOrder.seller_id == account.seller_id,
            MarketplaceOrder.external_order_id == order_id,
        ))
        invoice = db.scalar(select(SalesInvoice).where(
            SalesInvoice.source == InvoiceSource.mercadolivre, SalesInvoice.marketplace_order_id == order_id,
        ))
        if is_cancelled(order):
            category = "cancelado" if invoice and invoice.status == InvoiceStatus.cancelled else "cancelamento_pendente"
        elif not is_paid(order):
            category = "pagamento_pendente"
        elif not origins:
            category = "logistica_pendente"
        elif invoice is None:
            category = "incompleto" if record else "ausente"
        elif invoice.status == InvoiceStatus.draft:
            category = "incompleto"
        elif (invoice.status != InvoiceStatus.confirmed or
              quantity != sum(line.quantity for line in invoice.items if line.product_id == product.id) or
              value != sum(line.total for line in invoice.items if line.product_id == product.id)):
            category = "divergente"
        elif not record or record.invoice_id != invoice.id:
            category = "vinculo_pendente"
        else:
            category = "conciliado_full" if "full" in origins else "conciliado_local"
        if category in {"ausente", "incompleto", "vinculo_pendente"} and set(origins or []) == {"full"}:
            recoverable.append(order_id)
        totals = counts[category]
        totals["pedidos"] += 1
        totals["unidades"] += quantity
        totals["valor"] += value

    recovered = 0
    if apply:
        for order_id in recoverable:
            record = sync_order(db, account.seller_id, f"/orders/{order_id}", historical=True)
            recovered += int(bool(record.invoice_id) and record.sync_status == "synced")
    return {
        "sku": sku, "inicio": str(start), "fim": str(end), "cobertura_parcial": partial,
        "classes": dict(counts), "recuperaveis_full": len(recoverable),
        "recuperados": recovered, "modo": "aplicação" if apply else "prévia",
    }
