"""Tests for email confirmation redirect configuration and the public landing page."""

from base64 import b64encode
from hashlib import sha256

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from caresaar_api.config.settings import Settings
from caresaar_api.routes.account import router


@pytest.mark.parametrize(
    "redirect_url",
    [
        "http://example.test/confirmed",
        "https:///confirmed",
        "https://user@example.test/confirmed",
        "https://example.test/confirmed?next=elsewhere",
        "https://example.test/confirmed#fragment",
    ],
)
def test_sign_up_redirect_requires_a_plain_https_url(redirect_url: str) -> None:
    with pytest.raises(ValueError, match="SUPABASE_AUTH_REDIRECT_URL"):
        Settings(supabase_auth_redirect_url=redirect_url)


def test_confirmation_landing_is_public_and_does_not_reflect_callback_parameters() -> None:
    app = FastAPI()
    app.include_router(router)
    with TestClient(app) as client:
        result = client.get("/api/v1/auth/confirmed?error_description=synthetic-callback-value")

    assert result.status_code == 200
    assert result.headers["content-type"].startswith("text/html")
    assert result.headers["cache-control"] == "no-store"
    assert result.headers["referrer-policy"] == "no-referrer"
    assert "Return to the Caresaar app" in result.text
    assert "synthetic-callback-value" not in result.text
    script = result.text.split("<script>", 1)[1].split("</script>", 1)[0]
    script_hash = b64encode(sha256(script.encode()).digest()).decode("ascii")
    assert f"script-src 'sha256-{script_hash}'" in result.headers["content-security-policy"]
