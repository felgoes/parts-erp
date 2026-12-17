from sqlalchemy import select

from app.models import FullShipment, FullShipmentItem, MarketplaceAccount, Product, StockMovement
from app.services.full_shipment_stock import change_remessa_stock


def test_full_remessa_separates_once_and_returns_only_confirmed_units(db):
    account = MarketplaceAccount(seller_id="77", encrypted_access_token="mock")
    product = Product(sku="QA-FULL", name="Peça QA", current_stock=8)
    db.add_all([account, product])
    db.flush()
    shipment = FullShipment(account_id=account.id, display_id="QA-REMESSA")
    shipment.items.append(FullShipmentItem(sku=product.sku, declared_quantity=6))
    db.add(shipment)
    db.commit()
    item = shipment.items[0]

    for _ in range(2):
        change_remessa_stock(db, shipment, item.id, "separate", 6, None)
        db.commit()
    assert product.current_stock == 2
    assert item.separated_quantity == 6
    shipment.status = "cancelled"
    db.commit()
    assert product.current_stock == 2
    change_remessa_stock(db, shipment, item.id, "return", 1, None)
    db.commit()
    assert product.current_stock == 3
    assert item.returned_quantity == 1
    assert len(list(db.scalars(select(StockMovement)))) == 2


def test_full_inventory_polling_preserves_known_ids_during_discovery_failure(db, monkeypatch):
    from contextlib import nullcontext
    from app.integrations.mercadolivre import full_sync
    from app.integrations.mercadolivre.client import MercadoLivreError
    from app.models import FullInventory

    account = MarketplaceAccount(seller_id="77", encrypted_access_token="mock")
    db.add(account)
    db.flush()
    inventory = FullInventory(
        account_id=account.id, inventory_id="QA", available_quantity=5,
        links=[{"item_id": "MLB1", "sku": "QA"}],
    )
    db.add(inventory)
    db.commit()

    def discovery(*_args):
        raise MercadoLivreError("Catálogo temporariamente indisponível", status_code=503)

    def get(self, path):
        if path.startswith("/inventories/"):
            return {"available_quantity": 4, "total": 5, "not_available_quantity": 1}
        raise MercadoLivreError("Histórico temporariamente indisponível", status_code=429, retry_after="90")

    monkeypatch.setattr(full_sync, "SessionLocal", lambda: nullcontext(db))
    monkeypatch.setattr(full_sync, "iter_seller_inventory_links", discovery)
    monkeypatch.setattr(full_sync.MercadoLivreClient, "get", get)
    result = full_sync.sync_full_account(account.id)
    assert result == {"inventories": 1, "operations": 0, "errors": 2}
    assert inventory.available_quantity == 4
    assert inventory.links == [{"item_id": "MLB1", "sku": "QA"}]
    assert inventory.operations_retry_at is not None
    assert inventory.operations_sync_status == "error"
