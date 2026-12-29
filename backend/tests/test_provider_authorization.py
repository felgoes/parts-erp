import asyncio
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest
from fastapi import HTTPException, Response
from jwt import InvalidTokenError
from starlette.requests import Request

from app.api.routes import integrations_mercadolivre as ml, settings as drive_routes
from app.core import request_security
from app.core.security import encrypt_secret
from app.integrations.mercadolivre.client import MercadoLivreClient, MercadoLivreError
from app.models import ErpSettings, MarketplaceConfig, User, UserRole
from app.models.oauth_attempt import OAuthAttempt
from app.services import google_drive_backup, oauth_attempts
from app.services.document_access import document_response


def user(db):
    row = User(
        email="authorization@example.invalid",
        full_name="QA",
        password_hash="qa-password-hash",
        role=UserRole.admin,
    )
    db.add(row)
    db.commit()
    return row


def request(provider, state):
    return Request(
        {
            "type": "http",
            "method": "GET",
            "path": "/",
            "headers": [(b"cookie", f"erp_oauth_{provider}={state}".encode())],
        }
    )


@pytest.mark.parametrize("provider", ["ml", "mp", "drive", "shopee"])
def test_authorization_is_bound_to_provider_browser_and_single_use(db, provider):
    owner = user(db)
    response = Response()
    state = oauth_attempts.begin(db, owner, provider, response)
    assert "HttpOnly" in response.headers["set-cookie"]
    assert "Max-Age=600" in response.headers["set-cookie"]
    assert db.get(OAuthAttempt, sha256(state.encode()).hexdigest())
    with pytest.raises(InvalidTokenError):
        oauth_attempts.consume(db, provider, state, request(provider, "different"))
    with pytest.raises(InvalidTokenError):
        oauth_attempts.consume(db, "different", state, request("different", state))
    assert oauth_attempts.consume(db, provider, state, request(provider, state)).id == owner.id
    with pytest.raises(InvalidTokenError):
        oauth_attempts.consume(db, provider, state, request(provider, state))


@pytest.mark.parametrize("change", ["expired", "inactive", "permission", "password"])
def test_pending_authorization_respects_current_account(db, change):
    owner = user(db)
    state = oauth_attempts.begin(db, owner, "drive", Response())
    row = db.get(OAuthAttempt, sha256(state.encode()).hexdigest())
    if change == "expired":
        row.expires_at = datetime.now(UTC) - timedelta(seconds=1)
    if change == "inactive":
        owner.active = False
    if change == "permission":
        owner.role = UserRole.operator
    if change == "password":
        owner.password_hash = "changed-password-hash"
    db.commit()
    with pytest.raises(InvalidTokenError):
        oauth_attempts.consume(db, "drive", state, request("drive", state))


def test_drive_callback_consumes_attempt_and_requests_backup(db, monkeypatch):
    owner = user(db)
    row = ErpSettings(
        id="global", drive_client_id="qa-client", encrypted_drive_client_secret=encrypt_secret("qa")
    )
    db.add(row)
    db.commit()
    state = oauth_attempts.begin(db, owner, "drive", Response())
    calls = []

    def exchange(current, code):
        calls.append(code)
        current.backup_requested_at = datetime.now(UTC)

    monkeypatch.setattr(drive_routes, "exchange_code", exchange)
    result = drive_routes.google_drive_callback(request("drive", state), "qa-code", None, state, db)
    assert "drive_connected=true" in result.headers["location"]
    assert row.backup_requested_at and calls == ["qa-code"]
    result = drive_routes.google_drive_callback(request("drive", state), "qa-code", None, state, db)
    assert "drive_error=oauth" in result.headers["location"] and calls == ["qa-code"]
    url = google_drive_backup.authorization_url(row, "opaque-state")
    assert parse_qs(urlsplit(url).query)["state"] == ["opaque-state"]


def test_ml_connection_returns_cookie_and_callback_rejects_other_browser(db, monkeypatch):
    owner = user(db)
    db.add(MarketplaceConfig(client_id="qa-client", encrypted_client_secret=encrypt_secret("qa")))
    db.commit()
    response = Response()
    url = ml.connect(response, db, owner)["authorization_url"]
    state = parse_qs(urlsplit(url).query)["state"][0]

    def unexpected(*args):
        pytest.fail("Code exchange must not run")

    monkeypatch.setattr(MercadoLivreClient, "exchange_code", unexpected)
    result = asyncio.run(ml.callback(request("ml", "different"), "qa-code", state, db))
    assert "error=oauth" in result.headers["location"]


@pytest.mark.parametrize(
    "target",
    [
        "https://example.invalid/doc",
        "//example.invalid/doc",
        "http://api.mercadolibre.com/doc",
        "https://api.mercadolibre.com@localhost/doc",
    ],
)
def test_document_download_rejects_unexpected_destination(db, target, monkeypatch):
    monkeypatch.setattr(httpx, "get", lambda *a, **kw: pytest.fail("No request expected"))
    with pytest.raises(MercadoLivreError):
        MercadoLivreClient(db).download(target)


def test_document_download_credentials_only_go_to_api(db, monkeypatch):
    client = MercadoLivreClient(db)
    monkeypatch.setattr(client, "access_token", lambda: "qa-access")
    calls = []

    def get(url, **kwargs):
        calls.append(kwargs)
        return httpx.Response(200, content=b"document", request=httpx.Request("GET", url))

    monkeypatch.setattr(httpx, "get", get)
    assert client.download("/documents/1") == b"document"
    assert calls[-1]["headers"] == {"Authorization": "Bearer qa-access"}
    client.download("https://http2.mlstatic.com/document.pdf")
    assert calls[-1]["headers"] == {} and not calls[-1]["follow_redirects"]
    with pytest.raises(MercadoLivreError):
        client._api_path("//example.invalid/path")


def test_document_storage_and_response_headers(tmp_path, monkeypatch):
    from app.core.config import get_settings

    root = tmp_path / "documents"
    root.mkdir()
    path = root / "nota.pdf"
    path.write_bytes(b"%PDF")
    monkeypatch.setattr(get_settings(), "documents_dir", str(root))
    response = document_response(str(path), "nota.pdf", "application/pdf", inline=True)
    assert response.headers["cache-control"] == "private, no-store"
    assert response.headers["referrer-policy"] == "no-referrer"
    outside = tmp_path / "outside.pdf"
    outside.write_bytes(b"private")
    link = root / "linked.pdf"
    link.symlink_to(outside)
    for forbidden in (outside, link):
        with pytest.raises(HTTPException):
            document_response(str(forbidden), "doc.pdf", "application/pdf")


def test_json_limit_stops_reading_before_end_of_stream():
    reads = 0

    async def receive():
        nonlocal reads
        reads += 1
        assert reads <= 2
        return {"type": "http.request", "body": b"x" * 8, "more_body": True}

    req = Request({"type": "http", "headers": []}, receive)
    with pytest.raises(HTTPException) as error:
        asyncio.run(request_security.read_json_object(req, 10))
    assert error.value.status_code == 413 and reads == 2


def test_production_disables_api_schema(monkeypatch):
    import importlib
    from fastapi.testclient import TestClient
    from app import main
    from app.core.config import get_settings

    try:
        with monkeypatch.context() as patch:
            patch.setattr(get_settings(), "app_env", "production")
            module = importlib.reload(main)
            with TestClient(module.app) as client:
                for path in ("/docs", "/redoc", "/openapi.json"):
                    assert client.get(path).status_code == 404
    finally:
        importlib.reload(main)


def test_document_browser_link_follows_current_reader_permissions(db, monkeypatch, tmp_path):
    from app.api.routes import invoices
    from app.core.config import get_settings
    from app.models import InvoiceDocument

    owner = user(db)
    root = tmp_path / "documents"
    root.mkdir()
    document = root / "nota.pdf"
    document.write_bytes(b"%PDF")
    monkeypatch.setattr(get_settings(), "documents_dir", str(root))
    row = InvoiceDocument(
        invoice_id="qa-invoice",
        external_id="qa-document",
        document_type="pdf",
        filename="nota.pdf",
        storage_path=str(document),
        sha256="qa",
    )
    db.add(row)
    db.commit()
    url = invoices.create_document_browser_url("qa-invoice", row.id, db, owner)["url"]
    token = url.rsplit("/", 1)[-1]
    assert (
        invoices.open_document_in_browser(token, db).headers["cache-control"] == "private, no-store"
    )
    owner.active = False
    db.commit()
    with pytest.raises(HTTPException) as error:
        invoices.open_document_in_browser(token, db)
    assert error.value.status_code == 401
