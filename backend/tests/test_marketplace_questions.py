import asyncio
from contextlib import nullcontext

import pytest
from fastapi import HTTPException
from sqlalchemy import select

from app.api.routes.push import list_preferences, notification_history
from app.api.routes.webhooks import _validate_mercadolivre_notification
from app.integrations.mercadolivre import ml_questions
from app.models import MarketplaceAccount, PushDevice, PushNotification, PushPreference, User
from app.services import push_notifications
from app.workers import settings

RESOURCE = "/questions/123"
PENDING = {"id": 123, "seller_id": 77, "status": "UNANSWERED", "item_id": "MLB456"}


@pytest.mark.parametrize("resource", ["/orders/123", "/questions/123?api_version=4", "/questions/123/extra"])
def test_questions_webhook_requires_an_exact_resource(resource):
    with pytest.raises(HTTPException, match="Recurso de notificação inválido"):
        _validate_mercadolivre_notification("questions", resource, "77")


def test_webhook_and_poll_alert_once_and_respect_the_opt_in(db, monkeypatch):
    account = MarketplaceAccount(seller_id="77", encrypted_access_token="mock", active=True)
    owner = User(email="owner@example.test", full_name="Principal", password_hash="mock")
    other = User(email="other@example.test", full_name="Outra conta", password_hash="mock")
    db.add_all([account, owner, other])
    db.flush()
    db.add_all([
        PushDevice(user_id=owner.id, token="qa-owner", platform="android"),
        PushDevice(user_id=other.id, token="qa-other", platform="android"),
    ])
    db.commit()
    monkeypatch.setattr(settings, "SessionLocal", lambda: nullcontext(db))
    status = "UNANSWERED"
    seller_id = 77

    def get(self, path):
        question = {**PENDING, "status": status, "seller_id": seller_id}
        if path.startswith("/questions/search?"):
            assert "status=UNANSWERED" in path
            return {"total": 1, "questions": [question]}
        assert path == f"{RESOURCE}?api_version=4"
        return question

    monkeypatch.setattr(ml_questions.MercadoLivreClient, "get", get)

    def webhook():
        asyncio.run(settings.process_mercadolivre_notification({}, "questions", RESOURCE, "77"))

    _validate_mercadolivre_notification("questions", RESOURCE, "77")
    assert not next(p for p in list_preferences(db, owner) if p.category == ml_questions.CATEGORY).enabled
    webhook()
    assert db.scalars(select(PushNotification)).first() is None

    db.add(PushPreference(user_id=owner.id, category=ml_questions.CATEGORY, enabled=True))
    db.commit()
    seller_id = 78
    webhook()
    assert db.scalars(select(PushNotification)).first() is None
    seller_id = 77
    assert ml_questions.sync_pending(db, account) == 1
    webhook()

    notice = db.scalars(select(PushNotification)).one()
    assert len(notification_history(50, db, owner)) == 1
    assert notification_history(50, db, other) == []
    sent = []
    monkeypatch.setattr(push_notifications, "_firebase_credentials", lambda: {"stub": True})
    monkeypatch.setattr(push_notifications, "_deliver", lambda credentials, devices, *args: sent.extend(devices))
    push_notifications.deliver_pending_notifications(db)
    assert [device.user_id for device in sent] == [owner.id]
    assert notice.status == "sent"

    notice.status = "pending"
    db.commit()
    status = "ANSWERED"
    push_notifications.deliver_pending_notifications(db)
    assert notice.status == "skipped"
    assert len(sent) == 1
