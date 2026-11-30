"""Health check route."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends

from caresaar_api.config.settings import Settings, get_settings
from caresaar_api.schemas.health import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def get_health(
    settings: Annotated[Settings, Depends(get_settings)],
) -> HealthResponse:
    """Return service liveness and non-secret integration readiness states."""
    return HealthResponse(
        status="ok",
        service="caresaar-api",
        version="0.1.0",
        environment=settings.app_env,
        auth_mode=settings.auth_mode,
        timestamp_utc=datetime.now(UTC),
        integrations=settings.integration_readiness(),
    )
