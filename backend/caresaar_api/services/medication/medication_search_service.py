"""Medication search and enrichment orchestration service."""

from __future__ import annotations

from caresaar_api.services.medication.image_provider_adapter import (
    MedicationSearchInput,
    MedicationSearchProvider,
    ProviderSearchOutcome,
)


class MedicationSearchService:
    """Enriches extracted medication text via the configured provider without fabricating data."""

    def __init__(self, provider: MedicationSearchProvider) -> None:
        self._provider = provider

    async def search(
        self,
        name: str,
        strength: str | None = None,
        formulation: str | None = None,
    ) -> ProviderSearchOutcome:
        return await self._provider.search(
            MedicationSearchInput(
                name=name.strip(),
                strength=strength,
                formulation=formulation,
            )
        )
