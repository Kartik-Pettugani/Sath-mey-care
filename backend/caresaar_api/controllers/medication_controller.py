"""Controller for medication enrichment search."""

from __future__ import annotations

import logging

from caresaar_api.schemas.contracts import MedicationSearchRequest
from caresaar_api.schemas.medications import (
    MedicationSearchCandidateResponse,
    MedicationSearchResponse,
)
from caresaar_api.services.medication.medication_search_service import MedicationSearchService

logger = logging.getLogger("caresaar_api.medications")


class MedicationController:
    """Handles text-attribute medication lookups without fabricating clinical claims."""

    def __init__(self, search_service: MedicationSearchService) -> None:
        self._search = search_service

    async def search(self, body: MedicationSearchRequest) -> MedicationSearchResponse:
        outcome = await self._search.search(
            name=body.name,
            strength=body.strength,
            formulation=body.formulation,
        )
        logger.info(
            "Medication search completed",
            extra={
                "provider_status": outcome.provider_status,
                "candidate_count": len(outcome.candidates),
                "is_demo": outcome.is_demo,
            },
        )
        return MedicationSearchResponse(
            provider_status=outcome.provider_status,
            is_demo=outcome.is_demo,
            warnings=outcome.warnings,
            candidates=[
                MedicationSearchCandidateResponse(
                    name=c.name,
                    brand_name=c.brand_name,
                    generic_name=c.generic_name,
                    strength=c.strength,
                    formulation=c.formulation,
                    source_id=c.source_id,
                    source=c.source,
                    source_url=c.source_url,
                    retrieved_at_utc=c.retrieved_at_utc,
                    raw_payload_hash=c.raw_payload_hash,
                    image_url=c.image_url,
                    match_status=c.match_status,
                )
                for c in outcome.candidates
            ],
        )
