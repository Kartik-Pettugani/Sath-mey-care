"""Tests for the typed client HTTP API wrapper."""

from __future__ import annotations

import httpx
import pytest

from caresaar.app.shell import FoundationAppController
from caresaar.core.error.errors import ClientError, ErrorKind
from caresaar.core.network.api_client import CaresaarApiClient
from caresaar.data.local.database import LocalDatabase
from caresaar.navigation.routes import Router


def test_api_client_health_check_parses_response() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "status": "ok",
                "service": "caresaar-api",
                "version": "0.1.0",
                "environment": "development",
                "auth_mode": "dev_local",
                "timestamp_utc": "2026-11-29T12:00:00Z",
                "integrations": {"supabase": "unconfigured"},
            },
        )

    client = CaresaarApiClient(transport=httpx.MockTransport(handler))
    health = client.health_check()
    assert health.status == "ok"
    assert health.integrations["supabase"] == "unconfigured"


def test_api_client_handles_network_error_honestly() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused")

    client = CaresaarApiClient(transport=httpx.MockTransport(handler))
    with pytest.raises(ClientError) as exc_info:
        client.health_check()
    assert exc_info.value.kind == ErrorKind.NETWORK_UNAVAILABLE


def test_foundation_controller_saves_profile_and_checks_health() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "status": "ok",
                "service": "caresaar-api",
                "version": "0.1.0",
                "environment": "development",
                "auth_mode": "dev_local",
                "timestamp_utc": "2026-11-29T12:00:00Z",
                "integrations": {},
            },
        )

    db = LocalDatabase(":memory:")
    try:
        ctrl = FoundationAppController(
            db=db,
            api=CaresaarApiClient(transport=httpx.MockTransport(handler)),
            router=Router(),
        )
        saved = ctrl.save_profile_and_caregiver("Ramesh", "hi", "Ananya", "+919876543210")
        assert saved.preferred_language == "hi"
        ok, msg = ctrl.check_backend_health()
        assert ok is True
        assert "Backend ok" in msg
    finally:
        db.close()
