"""Shared error and status schemas across all backend endpoints."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class ErrorResponse(BaseModel):
    """Consistent, safe API error payload without raw provider errors or secrets."""

    code: str = Field(..., min_length=1)
    message: str = Field(..., min_length=1)
    diagnostic_id: str = Field(..., min_length=1)
    details: dict[str, Any] = Field(default_factory=dict)
