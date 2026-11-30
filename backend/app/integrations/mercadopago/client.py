from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any
from urllib.parse import urlencode

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import decrypt_secret, encrypt_secret
from app.models import MercadoPagoAccount, MercadoPagoConfig


class MercadoPagoError(Exception):
    pass


class MercadoPagoClient:
    api_url = "https://api.mercadopago.com"
    auth_url = "https://auth.mercadopago.com.br/authorization"

    def __init__(self, db: Session, account: MercadoPagoAccount | None = None):
        self.db = db
        self.account = account or db.scalar(
            select(MercadoPagoAccount).where(MercadoPagoAccount.active.is_(True)).limit(1)
        )
        self.config = db.scalar(select(MercadoPagoConfig).limit(1))

    @property
    def client_id(self) -> str:
        return self.config.client_id.strip() if self.config else ""

    @property
    def client_secret(self) -> str | None:
        if not self.config or not self.config.encrypted_client_secret:
            return None
        return decrypt_secret(self.config.encrypted_client_secret)

    @property
    def redirect_uri(self) -> str:
        return (self.config.redirect_uri if self.config else None) or ""

    def authorization_url(self, state: str) -> str:
        if not self.client_id or not self.client_secret or not self.redirect_uri:
            raise MercadoPagoError("Credenciais e URL de retorno do Mercado Pago não configuradas")
        query = urlencode({
            "response_type": "code",
            "client_id": self.client_id,
            "redirect_uri": self.redirect_uri,
            "state": state,
            "scope": "read offline_access",
            "platform_id": "mp",
        })
        return f"{self.auth_url}?{query}"

    def exchange_code(self, code: str) -> dict[str, Any]:
        return self._token_request({
            "grant_type": "authorization_code",
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "code": code,
            "redirect_uri": self.redirect_uri,
        })

    def refresh_access_token(self) -> str:
        if not self.account or not self.account.encrypted_refresh_token:
            raise MercadoPagoError("A conta Mercado Pago precisa ser reconectada")
        response = self._token_request({
            "grant_type": "refresh_token",
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "refresh_token": decrypt_secret(self.account.encrypted_refresh_token),
        })
        self.account.encrypted_access_token = encrypt_secret(str(response["access_token"]))
        if response.get("refresh_token"):
            self.account.encrypted_refresh_token = encrypt_secret(str(response["refresh_token"]))
        self.account.token_expires_at = datetime.now(UTC) + timedelta(
            seconds=int(response.get("expires_in", 15552000)) - 120
        )
        self.db.add(self.account)
        self.db.commit()
        return str(response["access_token"])

    def access_token(self) -> str:
        if not self.account or not self.account.active:
            raise MercadoPagoError("Conta Mercado Pago não conectada")
        if not self.account.encrypted_access_token:
            raise MercadoPagoError("Conta Mercado Pago precisa ser reconectada")
        expires = self.account.token_expires_at
        if expires is None or expires <= datetime.now(UTC) + timedelta(minutes=5):
            return self.refresh_access_token()
        return decrypt_secret(self.account.encrypted_access_token)

    def get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        try:
            response = httpx.get(
                f"{self.api_url}{path}",
                params=params,
                headers={"Authorization": f"Bearer {self.access_token()}"},
                timeout=25,
            )
            response.raise_for_status()
            data = response.json()
        except (httpx.HTTPError, ValueError, MercadoPagoError) as exc:
            raise MercadoPagoError("Não foi possível consultar a conta Mercado Pago") from exc
        if not isinstance(data, dict):
            raise MercadoPagoError("Resposta inválida do Mercado Pago")
        return data

    def post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        try:
            response = httpx.post(
                f"{self.api_url}{path}",
                json=payload,
                headers={"Authorization": f"Bearer {self.access_token()}"},
                timeout=25,
            )
            response.raise_for_status()
            data = response.json()
        except (httpx.HTTPError, ValueError, MercadoPagoError) as exc:
            raise MercadoPagoError("Não foi possível solicitar o relatório do Mercado Pago") from exc
        if not isinstance(data, dict):
            raise MercadoPagoError("Resposta inválida do Mercado Pago")
        return data

    def download(self, path: str) -> str:
        try:
            response = httpx.get(
                f"{self.api_url}{path}",
                headers={"Authorization": f"Bearer {self.access_token()}"},
                timeout=45,
                follow_redirects=True,
            )
            response.raise_for_status()
            return response.content.decode("utf-8-sig")
        except (httpx.HTTPError, UnicodeDecodeError, MercadoPagoError) as exc:
            raise MercadoPagoError("Não foi possível baixar o relatório do Mercado Pago") from exc

    def _token_request(self, payload: dict[str, Any]) -> dict[str, Any]:
        if not self.client_id or not self.client_secret:
            raise MercadoPagoError("Credenciais do Mercado Pago não configuradas")
        try:
            response = httpx.post(
                f"{self.api_url}/oauth/token",
                json=payload,
                headers={"Content-Type": "application/json"},
                timeout=25,
            )
            response.raise_for_status()
            data = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise MercadoPagoError("Autorização do Mercado Pago não concluída") from exc
        if not isinstance(data, dict) or not data.get("access_token"):
            raise MercadoPagoError("Resposta inválida na autorização do Mercado Pago")
        return data
