"""Read pending Mercado Livre questions and enqueue one alert per question."""

import re
from typing import Any
from urllib.parse import urlencode

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.integrations.mercadolivre.client import MercadoLivreClient, MercadoLivreError
from app.models import MarketplaceAccount, PushNotification, PushPreference, User

CATEGORY = "marketplace_questions"
QUESTION_ID = re.compile(r"[0-9]{1,24}")
QUESTION_RESOURCE = re.compile(r"/questions/([0-9]{1,24})")
ITEM_ID = re.compile(r"MLB[0-9]{1,24}")


def subscribers():
    return (
        select(PushPreference.user_id)
        .join(User, User.id == PushPreference.user_id)
        .where(PushPreference.category == CATEGORY, PushPreference.enabled.is_(True), User.active.is_(True))
    )


def accounts():
    return select(MarketplaceAccount).where(
        MarketplaceAccount.provider == "mercadolivre", MarketplaceAccount.active.is_(True)
    )


def _is_pending(question: Any, seller_id: str, question_id: str) -> bool:
    return (
        isinstance(question, dict)
        and str(question.get("id")) == question_id
        and str(question.get("seller_id")) == seller_id
        and str(question.get("status")).upper() == "UNANSWERED"
        and not question.get("hold")
        and not question.get("deleted_from_listing")
    )


def _get_question(client: MercadoLivreClient, question_id: str) -> Any:
    try:
        return client.get(f"/questions/{question_id}?api_version=4")
    except MercadoLivreError as exc:
        if exc.status_code == 404:
            return None
        raise


def _enqueue(db: Session, account: MarketplaceAccount, question: Any, question_id: str) -> bool:
    if not _is_pending(question, account.seller_id, question_id):
        return False
    dedupe_key = f"mercadolivre-question:{account.id}:{question_id}"
    if db.scalar(select(PushNotification.id).where(PushNotification.dedupe_key == dedupe_key)):
        return False
    item_id = str(question.get("item_id") or "")
    body = "Há uma pergunta sem resposta no Mercado Livre."
    if ITEM_ID.fullmatch(item_id):
        body = f"Há uma pergunta sem resposta no anúncio {item_id}."
    notification = PushNotification(
        dedupe_key=dedupe_key,
        category=CATEGORY,
        title="Pergunta pendente no Mercado Livre",
        body=body,
        data={
            "type": CATEGORY,
            "route": "/notifications",
            "account_id": account.id,
            "question_id": question_id,
        },
    )
    try:
        with db.begin_nested():
            db.add(notification)
            db.flush()
    except IntegrityError:
        return False
    db.commit()
    return True


def process_notification(db: Session, seller_id: str, resource: str) -> bool:
    match = QUESTION_RESOURCE.fullmatch(resource)
    if not match or db.scalar(subscribers().limit(1)) is None:
        return False
    account = db.scalar(accounts().where(MarketplaceAccount.seller_id == seller_id))
    if account is None:
        return False
    question_id = match[1]
    return _enqueue(db, account, _get_question(MercadoLivreClient(db, account), question_id), question_id)


def sync_pending(db: Session, account: MarketplaceAccount) -> int:
    client = MercadoLivreClient(db, account)
    seen: set[str] = set()
    offset = 0
    enqueued = 0
    while True:
        query = urlencode({
            "seller_id": account.seller_id, "status": "UNANSWERED", "api_version": 4,
            "offset": offset, "limit": 50,
        })
        page = client.get(f"/questions/search?{query}")
        if not isinstance(page, dict) or not isinstance(page.get("questions"), list):
            raise MercadoLivreError("Resposta inválida ao consultar perguntas do Mercado Livre")
        questions = page["questions"]
        if not questions:
            return enqueued
        fresh_ids = set()
        for question in questions:
            question_id = str(question.get("id")) if isinstance(question, dict) else ""
            if QUESTION_ID.fullmatch(question_id) and question_id not in seen:
                fresh_ids.add(question_id)
                seen.add(question_id)
                enqueued += int(_enqueue(db, account, question, question_id))
        offset += len(questions)
        if not fresh_ids or offset >= int(page["total"]):
            return enqueued


def still_pending(db: Session, notification: PushNotification) -> bool:
    account = db.scalar(accounts().where(MarketplaceAccount.id == notification.data.get("account_id")))
    question_id = str(notification.data.get("question_id") or "")
    if account is None or not QUESTION_ID.fullmatch(question_id):
        return False
    question = _get_question(MercadoLivreClient(db, account), question_id)
    return _is_pending(question, account.seller_id, question_id)
