"""Health check response schema."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Liveness and readiness response without exposing any secrets."""

    status: Literal["ok"] = "ok"
    service: str = "caresaar-api"
    version: str = "0.1.0"
    environment: str
    auth_mode: str
    timestamp_utc: datetime
    integrations: dict[str, str]
