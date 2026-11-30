"""Medication enrichment and search API response schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel

from caresaar_api.schemas.contracts import ImageMatchStatus


class MedicationSearchCandidateResponse(BaseModel):
    name: str
    brand_name: str | None = None
    generic_name: str | None = None
    strength: str | None = None
    formulation: str | None = None
    source_id: str
    source: str
    source_url: str | None = None
    retrieved_at_utc: datetime
    raw_payload_hash: str
    image_url: str | None = None
    match_status: ImageMatchStatus


class MedicationSearchResponse(BaseModel):
    provider_status: str
    is_demo: bool
    warnings: list[str]
    candidates: list[MedicationSearchCandidateResponse]
