"""Import only Full identifiers; never update listings, prices or stock."""
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, select
from sqlalchemy.orm import aliased
from sqlalchemy.orm import Session

from app.integrations.mercadolivre.client import MercadoLivreClient
from app.models import FullInventory, MarketplaceAccount, Product, ProductMarketplaceListing
from app.models.product_full_code import ProductFullCode


def product_full_stock(db: Session, product_id: str) -> list[dict]:
    other = aliased(ProductFullCode)
    inventories = db.scalars(
        select(FullInventory)
        .join(ProductFullCode, (ProductFullCode.account_id == FullInventory.account_id)
              & (ProductFullCode.code == FullInventory.inventory_id))
        .join(MarketplaceAccount, MarketplaceAccount.id == FullInventory.account_id)
        .where(
            ProductFullCode.product_id == product_id, MarketplaceAccount.active.is_(True),
            ~select(other.id).where(
                other.account_id == FullInventory.account_id, other.code == FullInventory.inventory_id,
                other.product_id != product_id,
            ).exists(),
        )
        .order_by(FullInventory.inventory_id)
    ).unique()
    result = []
    cutoff = datetime.now(UTC) - timedelta(hours=1)
    for inventory in inventories:
        read_at = inventory.synced_at
        if read_at and read_at.tzinfo is None:
            read_at = read_at.replace(tzinfo=UTC)
        result.append({
            "inventory_id": inventory.inventory_id,
            "available_quantity": inventory.available_quantity,
            "synced_at": read_at,
            "stale": not read_at or read_at < cutoff or inventory.sync_status != "ok",
        })
    return result


def store_inventory_codes(db: Session, account_id: str, code: str, links: list[dict]) -> int:
    # Each inventory snapshot replaces its links, including an unresolved/changed SKU.
    db.execute(delete(ProductFullCode).where(
        ProductFullCode.account_id == account_id, ProductFullCode.code == code,
    ))
    linked = set()
    for link in links:
        sku = str(link.get("sku") or "").strip()
        product_ids = set(db.scalars(select(Product.id).where(Product.sku == sku))) if sku else set()
        # An item-level listing cannot identify a variation without its own seller SKU.
        if not link.get("variation_id"):
            product_ids.update(db.scalars(select(ProductMarketplaceListing.product_id).where(
                ProductMarketplaceListing.provider == "mercadolivre",
                ProductMarketplaceListing.external_item_id == str(link.get("item_id") or ""),
            )))
        for product_id in product_ids - linked:
            db.add(ProductFullCode(
                account_id=account_id, product_id=product_id, code=code,
                item_id=str(link.get("item_id") or ""),
                variation_id=link.get("variation_id"), synced_at=datetime.now(UTC),
            ))
            linked.add(product_id)
    db.flush()
    return len(linked)


def sync_full_codes(db: Session, account: MarketplaceAccount) -> dict:
    from app.integrations.mercadolivre.full_sync import iter_seller_inventory_links

    inventories: dict[str, list[dict]] = {}
    client = MercadoLivreClient(db, account)
    for code, link in iter_seller_inventory_links(client, account.seller_id, strict=True):
        inventories.setdefault(code, []).append(link)
    db.execute(delete(ProductFullCode).where(ProductFullCode.account_id == account.id))
    counts = {"codes": 0, "links": 0, "unmatched": 0, "ambiguous": 0}
    for code, links in inventories.items():
        matches = store_inventory_codes(db, account.id, code, links)
        counts["codes"] += 1
        counts["links"] += matches
        counts["unmatched"] += int(matches == 0)
        counts["ambiguous"] += int(matches > 1)
    db.commit()
    return counts


def lookup_full_code(db: Session, code: str) -> dict:
    products = db.scalars(select(Product).join(ProductFullCode).join(
        MarketplaceAccount, MarketplaceAccount.id == ProductFullCode.account_id,
    ).where(
        ProductFullCode.code == code, MarketplaceAccount.active.is_(True),
        MarketplaceAccount.provider == "mercadolivre",
    ).order_by(Product.name)).unique().all()
    return {
        "status": "found" if len(products) == 1 else "ambiguous" if products else "not_found",
        "products": [{"id": p.id, "name": p.name, "sku": p.sku, "active": p.active,
                      "image": next((i.get("url") for i in p.images or [] if i.get("url")), None)}
                     for p in products],
    }
