"""Stock actions for a seller's remessa to a Full center."""

from datetime import UTC, datetime
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models import FullInventory, FullShipment, FullShipmentEvent, FullShipmentItem, MovementType, Product
from app.services.stock import move_stock


def change_remessa_stock(
    db: Session, shipment: FullShipment, item_id: str, action: str, quantity: int, user_id: str,
) -> tuple[FullShipmentItem, Product]:
    # SQLite and PostgreSQL both serialize remessa operations before balance checks.
    db.execute(update(FullShipment).where(FullShipment.id == shipment.id).values(
        status=FullShipment.status,
    ))
    db.refresh(shipment, ["status", "physically_received_at", "items", "events"])
    item = next((row for row in shipment.items if row.id == item_id), None)
    if item is None:
        raise HTTPException(404, "Item não encontrado neste envio.")

    product = db.scalar(select(Product).where(Product.sku == item.sku)) if item.sku else None
    if product is None or (item.stock_product_id and item.stock_product_id != product.id):
        raise HTTPException(409, "Vincule o item a um SKU local antes de mudar seu estoque.")
    if item.inventory_id:
        inventory = db.scalar(select(FullInventory).where(
            FullInventory.account_id == shipment.account_id, FullInventory.inventory_id == item.inventory_id,
        ))
        if inventory:
            skus = {link.get("sku") for link in inventory.links or [] if link.get("sku")}
            if skus and skus != {product.sku}:
                raise HTTPException(409, "O inventário Full está vinculado a outro SKU. Revise o envio.")

    previous = item.separated_quantity if action == "separate" else item.returned_quantity
    if quantity == previous:
        return item, product
    if quantity < previous:
        raise HTTPException(409, "Informe a quantidade acumulada. Use o retorno para devolver unidades ao depósito.")

    if action == "separate":
        if shipment.status != "pending" or shipment.physically_received_at:
            raise HTTPException(409, "A separação só pode ser registrada antes da expedição.")
        if any(event.stage in {"in_transit", "received", "processing", "completed"} for event in shipment.events):
            raise HTTPException(409, "Este envio já tem registro de expedição ou recebimento.")
        if item.declared_quantity is None or quantity > item.declared_quantity:
            raise HTTPException(409, "A quantidade separada não pode superar a quantidade declarada.")
        delta = -(quantity - previous)
        stage, label = "stock_separated", "Separação para o Full"
    else:
        if quantity > item.separated_quantity:
            raise HTTPException(409, "Só é possível repor unidades previamente separadas neste envio.")
        delta = quantity - previous
        stage, label = "stock_returned", "Retorno físico de remessa Full"

    move_stock(
        db, product_id=product.id, quantity=Decimal(delta), movement_type=MovementType.adjustment,
        reason=f"{label} · envio {shipment.display_id}", reference=shipment.id,
        idempotency_key=f"full-remessa:{item.id}:{action}:{quantity}",
    )
    item.stock_product_id = product.id
    if action == "separate":
        item.separated_quantity = quantity
    else:
        item.returned_quantity = quantity
    now = datetime.now(UTC)
    db.add(FullShipmentEvent(
        shipment_id=shipment.id, stage=stage, source="manual", operational_at=now,
        recorded_by_id=user_id, note=f"{product.sku} · {abs(delta)} unidade(s) · total {quantity}",
    ))
    shipment.updated_at = now
    return item, product
