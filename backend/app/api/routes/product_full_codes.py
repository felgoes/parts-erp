from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_permission
from app.core.permissions import Permission
from app.db.session import get_db
from app.models import MarketplaceAccount, User
from app.services.product_full_codes import lookup_full_code, sync_full_codes

router = APIRouter(prefix="/products/full-codes", tags=["Produtos"])


@router.get("/lookup")
def lookup(
    code: str = Query(min_length=1, max_length=100),
    db: Session = Depends(get_db),
    _: User = Depends(require_permission(Permission.PRODUCT_READ)),
):
    return lookup_full_code(db, code)


@router.post("/sync")
def sync(
    db: Session = Depends(get_db),
    _: User = Depends(require_permission(Permission.PRODUCT_MANAGE)),
):
    accounts = db.scalars(select(MarketplaceAccount).where(
        MarketplaceAccount.provider == "mercadolivre", MarketplaceAccount.active.is_(True),
    )).all()
    if not accounts:
        raise HTTPException(409, "Conecte sua conta Mercado Livre para importar os códigos Full.")
    total = {"codes": 0, "links": 0, "unmatched": 0, "ambiguous": 0}
    try:
        for account in accounts:
            result = sync_full_codes(db, account)
            for key in total:
                total[key] += result[key]
        return total
    except Exception as exc:
        db.rollback()
        raise HTTPException(502, "Não foi possível atualizar os códigos Full. Tente novamente.") from exc
