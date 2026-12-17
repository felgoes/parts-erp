import asyncio
import logging
from typing import Any

import httpx

from app.db.session import SessionLocal
from app.integrations.mercadolivre import ml_questions
from app.integrations.mercadolivre.client import MercadoLivreError

logger = logging.getLogger(__name__)


def _sync_mercadolivre_questions() -> int:
    with SessionLocal() as db:
        if db.scalar(ml_questions.subscribers().limit(1)) is None:
            return 0
        count = 0
        for account in list(db.scalars(ml_questions.accounts())):
            try:
                count += ml_questions.sync_pending(db, account)
            except (MercadoLivreError, httpx.RequestError) as exc:
                logger.warning(
                    "Não foi possível consultar perguntas do Mercado Livre (HTTP %s)",
                    getattr(exc, "status_code", None),
                )
        return count


async def sync_mercadolivre_questions(ctx: dict[str, Any]) -> int:
    return await asyncio.to_thread(_sync_mercadolivre_questions)
