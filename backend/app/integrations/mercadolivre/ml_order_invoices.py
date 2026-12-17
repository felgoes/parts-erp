"""Materialize the ERP invoice and its local stock effects."""

from collections import defaultdict
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.text import normalize_customer_name
from app.integrations.mercadolivre.client import MercadoLivreError
from app.integrations.mercadolivre.ml_support import extract_sku, is_cancelled, is_paid
from app.models import (
    Customer, InvoiceSource, InvoiceStatus, MarketplaceOrder, Product,
    ProductMarketplaceListing, SalesInvoice,
)
from app.models.product_full_code import ProductFullCode
from app.schemas.common import InvoiceCreate, InvoiceItemCreate
from app.services.after_sale import link_pending_after_sale_cases
from app.services.sales import cancel_invoice, confirm_invoice, create_invoice


def _product_for_line(db: Session, line: dict[str, Any], account_id: str) -> Product | None:
    item = line.get("item") or {}
    sku = extract_sku(line)
    product = db.scalar(select(Product).where(Product.sku == sku)) if sku else None
    if not item.get("id"):
        return product
    variation_id = item.get("variation_id") or line.get("variation_id")
    if variation_id:
        query = select(ProductFullCode.product_id).where(
            ProductFullCode.account_id == account_id,
            ProductFullCode.item_id == str(item["id"]),
            ProductFullCode.variation_id == str(variation_id),
        )
    else:
        query = select(ProductMarketplaceListing.product_id).where(
            ProductMarketplaceListing.provider == "mercadolivre",
            ProductMarketplaceListing.external_item_id == str(item["id"]),
        )
    matches = set(db.scalars(query))
    if len(matches) > 1 or (product and matches and product.id not in matches):
        raise MercadoLivreError(f"Vínculo de produto divergente para o anúncio {item['id']}.")
    if product or not matches:
        return product
    return db.get(Product, next(iter(matches)))


def _build(
    db: Session, record: MarketplaceOrder, order: dict[str, Any], account_id: str,
    origins: list[str] | None,
) -> SalesInvoice:
    cancelled = is_cancelled(order)
    inputs = []
    restore_inactive = []
    missing = []
    for index, line in enumerate(order.get("order_items") or [], start=1):
        product = _product_for_line(db, line, account_id)
        item = line.get("item") or {}
        if product is None:
            if not cancelled:
                missing.append(extract_sku(line) or str(item.get("id") or "sem SKU"))
                continue
            item_id = str(item.get("id") or f"{record.external_order_id}-{index}")
            sku = f"ML-NAO-CONCILIADO-{item_id}"[:80]
            product = db.scalar(select(Product).where(Product.sku == sku))
            if product is None:
                product = Product(
                    sku=sku, name=str(item.get("title") or "Item cancelado sem SKU conciliado")[:200],
                    description=f"Pedido Mercado Livre #{record.external_order_id}; conciliação pendente.",
                    sale_price=Decimal(str(line.get("unit_price", 0))),
                )
                db.add(product)
                db.flush()
                restore_inactive.append(product)
        if not product.active:
            product.active = True
            restore_inactive.append(product)
        inputs.append(InvoiceItemCreate(
            product_id=product.id,
            quantity=Decimal(str(line.get("quantity", 1))),
            unit_price=Decimal(str(line.get("unit_price", 0))),
        ))
    if missing:
        raise MercadoLivreError("SKUs não conciliados: " + ", ".join(missing))
    if not inputs:
        raise MercadoLivreError("Pedido sem linhas conciliáveis.")

    buyer = order.get("buyer") or {}
    buyer_id = str(buyer.get("id") or "")
    customer = db.scalar(
        select(Customer).where(Customer.marketplace_buyer_id == buyer_id)
    ) if buyer_id else None
    if not customer:
        name = " ".join(part for part in [buyer.get("first_name"), buyer.get("last_name")] if part)
        customer = Customer(
            name=normalize_customer_name(name or f"Cliente Mercado Livre {buyer_id}".strip()),
            marketplace_buyer_id=buyer_id or None,
        )
        db.add(customer)
        db.flush()
    invoice = create_invoice(
        db, InvoiceCreate(
            customer_id=customer.id, items=inputs, shipping=Decimal("0"),
            notes=f"Pedido Mercado Livre #{record.external_order_id}",
        ), source=InvoiceSource.mercadolivre, marketplace_order_id=record.external_order_id,
    )
    if origins:
        for item, origin in zip(invoice.items, origins, strict=True):
            item.stock_origin = origin
    for product in restore_inactive:
        product.active = False
    return invoice


def _assign_legacy_origins(
    db: Session, invoice: SalesInvoice, order: dict[str, Any], account_id: str,
    origins: list[str],
) -> None:
    origin_by_product = defaultdict(set)
    for line, origin in zip(order.get("order_items") or [], origins, strict=True):
        product = _product_for_line(db, line, account_id)
        if product:
            origin_by_product[product.id].add(origin)
    for item in invoice.items:
        if item.stock_origin is None and len(origin_by_product[item.product_id]) == 1:
            item.stock_origin = next(iter(origin_by_product[item.product_id]))


def sync_order_invoice(
    db: Session, record: MarketplaceOrder, order: dict[str, Any], account_id: str,
    origins: list[str] | None, *, import_orders: bool, automatic_stock: bool,
) -> SalesInvoice | None:
    cancelled = is_cancelled(order)
    invoice = db.get(SalesInvoice, record.invoice_id) if record.invoice_id else None
    if invoice is None:
        invoice = db.scalar(select(SalesInvoice).where(
            SalesInvoice.marketplace_order_id == record.external_order_id,
            SalesInvoice.source == InvoiceSource.mercadolivre,
        ))
    if invoice is None and import_orders and (is_paid(order) or cancelled):
        if not cancelled and not origins:
            raise MercadoLivreError("Aguardando a identificação da logística do pedido.")
        invoice = _build(db, record, order, account_id, origins)
    if invoice is None:
        return None
    if origins and invoice.status != InvoiceStatus.cancelled and any(item.stock_origin is None for item in invoice.items):
        _assign_legacy_origins(db, invoice, order, account_id, origins)
    if cancelled:
        cancel_invoice(db, invoice)
    elif invoice.status == InvoiceStatus.draft and is_paid(order) and import_orders:
        if all(item.stock_origin == "full" for item in invoice.items) or automatic_stock:
            confirm_invoice(db, invoice)
    record.invoice_id = invoice.id
    link_pending_after_sale_cases(db, record, invoice)
    return invoice
