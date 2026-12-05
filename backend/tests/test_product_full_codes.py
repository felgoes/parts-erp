from decimal import Decimal

import pytest
from sqlalchemy import select

from app.models import MarketplaceAccount, Product, ProductMarketplaceListing
from app.models.product_full_code import ProductFullCode
from app.services.product_full_codes import lookup_full_code, store_inventory_codes, sync_full_codes
from app.integrations.mercadolivre import full_sync
from app.integrations.mercadolivre.client import MercadoLivreError
from app.schemas.products import ProductDetailOut


def setup(db):
    account = MarketplaceAccount(provider="mercadolivre", seller_id="QA-SELLER", active=True, encrypted_access_token="qa", encrypted_refresh_token="qa")
    product = Product(sku="QA-SENSOR", name="Sensor QA", current_stock=Decimal("7"))
    db.add_all([account, product]); db.flush()
    db.add(ProductMarketplaceListing(product_id=product.id, provider="mercadolivre", external_item_id="MLBQA1")); db.flush()
    return account, product


def test_import_remote_code_preserves_stock_and_leading_zeros(db, monkeypatch):
    account, product = setup(db)
    class Client:
        def __init__(self, *args): pass
        def get(self, path):
            if "/items/search?" in path: return {"results": ["MLBQA1"]}
            return {"inventory_id": "001FULL", "seller_custom_field": product.sku}
    monkeypatch.setattr("app.services.product_full_codes.MercadoLivreClient", Client)
    result = sync_full_codes(db, account)
    assert result == {"codes": 1, "links": 1, "unmatched": 0, "ambiguous": 0}
    assert product.current_stock == Decimal("7")
    match = lookup_full_code(db, "001FULL")
    assert match["status"] == "found"
    assert match["products"][0]["id"] == product.id
    assert lookup_full_code(db, "1FULL")["status"] == "not_found"
    db.expire(product)
    assert ProductDetailOut.model_validate(product).full_codes[0].code == "001FULL"
    sync_full_codes(db, account)
    assert len(db.scalars(select(ProductFullCode)).all()) == 1


def test_variations_need_sku_and_changed_links_remove_old_product(db):
    account, product = setup(db)
    assert store_inventory_codes(db, account.id, "V-FULL", [{"item_id": "MLBQA1", "variation_id": "V1"}]) == 0
    assert store_inventory_codes(db, account.id, "V-FULL", [{"item_id": "MLBQA1", "variation_id": "V1", "sku": product.sku}]) == 1
    assert lookup_full_code(db, "V-FULL")["status"] == "found"
    store_inventory_codes(db, account.id, "V-FULL", [{"item_id": "MLBQA1", "variation_id": "V1", "sku": "OTHER"}])
    assert lookup_full_code(db, "V-FULL")["status"] == "not_found"


def test_conflicting_sku_and_listing_is_explicitly_ambiguous(db):
    account, product = setup(db)
    other = Product(sku="QA-OTHER", name="Outra peça QA"); db.add(other); db.flush()
    store_inventory_codes(db, account.id, "FULL-QA", [{"item_id": "MLBQA1", "sku": other.sku}])
    assert lookup_full_code(db, "FULL-QA")["status"] == "ambiguous"
    account.active = False; db.flush()
    assert lookup_full_code(db, "FULL-QA")["status"] == "not_found"


def test_failed_remote_scan_keeps_last_confirmed_codes(db, monkeypatch):
    account, product = setup(db)
    store_inventory_codes(db, account.id, "OLD", [{"item_id": "MLBQA1"}]); db.commit()
    class Client:
        def __init__(self, *args): pass
        def get(self, path): raise MercadoLivreError("Indisponível")
    monkeypatch.setattr("app.services.product_full_codes.MercadoLivreClient", Client)
    with pytest.raises(MercadoLivreError): sync_full_codes(db, account)
    assert lookup_full_code(db, "OLD")["status"] == "found"


def test_scroll_reuses_token_until_final_page():
    class Client:
        def __init__(self): self.pages = 0
        def get(self, path):
            if "/items/search?" in path:
                assert "offset=" not in path
                self.pages += 1
                if self.pages > 1: assert "scroll_id=SAME" in path
                start = (self.pages - 1) * 50
                return {"results": [f"MLB{i}" for i in range(start, min(start + 50, 101))], "scroll_id": "SAME"}
            return {"inventory_id": path.rsplit("/", 1)[-1], "seller_custom_field": "QA"}
    assert len(list(full_sync.iter_seller_inventory_links(Client(), "QA", strict=True))) == 101
