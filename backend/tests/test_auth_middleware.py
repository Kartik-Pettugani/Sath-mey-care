"""Tests for backend authentication middleware (Supabase HS256 JWT and dev_local)."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import time
from typing import Annotated

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from caresaar_api.config.settings import Settings, get_settings, load_settings
from caresaar_api.middleware.auth import AuthenticatedActor, require_authenticated_actor


def _make_hs256_jwt(payload: dict[str, object], secret: str) -> str:
    def b64(data: bytes) -> str:
        return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")

    header_seg = b64(json.dumps({"alg": "HS256", "typ": "JWT"}).encode("utf-8"))
    payload_seg = b64(json.dumps(payload).encode("utf-8"))
    sig = hmac.new(
        secret.encode("utf-8"),
        f"{header_seg}.{payload_seg}".encode("ascii"),
        hashlib.sha256,
    ).digest()
    return f"{header_seg}.{payload_seg}.{b64(sig)}"


def _build_protected_app(settings: Settings) -> TestClient:
    app = FastAPI()
    app.dependency_overrides[get_settings] = lambda: settings

    @app.get("/protected")
    async def protected(
        actor: Annotated[AuthenticatedActor, Depends(require_authenticated_actor)],
    ) -> dict[str, str]:
        return {"user_id": actor.user_id, "auth_mode": actor.auth_mode}

    return TestClient(app)


def test_supabase_jwt_valid_and_invalid() -> None:
    secret = "test-jwt-secret-value"
    client = _build_protected_app(
        Settings(app_env="staging", auth_mode="supabase", supabase_jwt_secret=secret)
    )
    valid_token = _make_hs256_jwt({"sub": "user-123", "exp": int(time.time()) + 300}, secret)

    ok = client.get("/protected", headers={"Authorization": f"Bearer {valid_token}"})
    assert ok.status_code == 200
    assert ok.json() == {"user_id": "user-123", "auth_mode": "supabase"}

    bad = client.get("/protected", headers={"Authorization": "Bearer invalid.jwt.sig"})
    assert bad.status_code == 401

    expired = _make_hs256_jwt({"sub": "user-123", "exp": int(time.time()) - 10}, secret)
    exp_resp = client.get("/protected", headers={"Authorization": f"Bearer {expired}"})
    assert exp_resp.status_code == 401


def test_dev_local_rejected_in_production() -> None:
    with pytest.raises(ValueError):
        old_env = os.environ.get("APP_ENV")
        old_auth = os.environ.get("AUTH_MODE")
        try:
            os.environ["APP_ENV"] = "production"
            os.environ["AUTH_MODE"] = "dev_local"
            load_settings()
        finally:
            if old_env is None:
                os.environ.pop("APP_ENV", None)
            else:
                os.environ["APP_ENV"] = old_env
            if old_auth is None:
                os.environ.pop("AUTH_MODE", None)
            else:
                os.environ["AUTH_MODE"] = old_auth
