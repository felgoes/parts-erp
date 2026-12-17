"""Publish local availability without writing into a Full offer."""

from app.integrations.mercadolivre.client import MercadoLivreClient, MercadoLivreError
from app.integrations.mercadolivre.ml_order_logistics import LOCAL_LOGISTICS


def publish_local_stock(
    client: MercadoLivreClient, item_id: str, seller_id: str, quantity: int,
) -> tuple[dict, bool]:
    item = client.get(f"/items/{item_id}")
    if not isinstance(item, dict) or str(item.get("id") or "") != item_id:
        raise MercadoLivreError("Não foi possível validar o anúncio para publicar o estoque.")
    if item.get("seller_id") and str(item["seller_id"]) != seller_id:
        raise MercadoLivreError("O anúncio pertence a outra conta.")
    shipping = item.get("shipping") or {}
    logistic = shipping.get("logistic_type")
    full = logistic == "fulfillment" or bool(item.get("inventory_id"))
    variations = item.get("variations") or []
    if variations:
        raise MercadoLivreError("Anúncio com variações: vincule o depósito e o SKU pelo painel do Mercado Livre.")
    user_product_id = str(item.get("user_product_id") or "")
    if user_product_id.startswith("ML") and user_product_id[2:].isalnum():
        stock, headers = client.get_with_headers(f"/user-products/{user_product_id}/stock")
        locations = stock.get("locations") if isinstance(stock, dict) else None
        if not isinstance(locations, list):
            raise MercadoLivreError("Não foi possível identificar o depósito do vendedor.")
        warehouses = [row for row in locations if isinstance(row, dict) and row.get("type") == "seller_warehouse"]
        full = full or any(isinstance(row, dict) and row.get("type") == "meli_facility" for row in locations)
        if len(warehouses) > 1:
            raise MercadoLivreError("Este produto usa vários depósitos. Configure a distribuição no painel.")
        if warehouses:
            warehouse = warehouses[0]
            version = headers.get("x-version")
            if not version or not warehouse.get("store_id") or not warehouse.get("network_node_id"):
                raise MercadoLivreError("O Mercado Livre não retornou versão ou depósito válido.")
            client.put(
                f"/user-products/{user_product_id}/stock/type/seller_warehouse",
                {"locations": [{
                    "store_id": warehouse["store_id"],
                    "network_node_id": warehouse["network_node_id"],
                    "quantity": quantity,
                }]},
                extra_headers={"x-version": version},
            )
            # In coexistence, the aggregate quantity of the offer is independent.
            return item, full
    if full:
        raise MercadoLivreError(
            "O estoque está em Full e é gerenciado pelo Mercado Livre. Ajuste o saldo local no painel se houver outra logística."
        )
    if logistic not in LOCAL_LOGISTICS and shipping.get("mode") != "me1":
        raise MercadoLivreError("O depósito local deste anúncio não foi confirmado. Confira no painel do Mercado Livre.")
    result = client.put(f"/items/{item_id}", {"available_quantity": quantity})
    return ({**item, **result} if isinstance(result, dict) else item), False
