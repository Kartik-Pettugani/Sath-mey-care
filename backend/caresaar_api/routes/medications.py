"""Medication search and enrichment routes."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request

from caresaar_api.controllers.medication_controller import MedicationController
from caresaar_api.middleware.auth import AuthenticatedActor, require_authenticated_actor
from caresaar_api.middleware.rate_limit import SlidingWindowRateLimiter
from caresaar_api.schemas.contracts import MedicationSearchRequest
from caresaar_api.schemas.medications import MedicationSearchResponse

router = APIRouter(prefix="/api/v1", tags=["medications"])

_med_rate_limiter = SlidingWindowRateLimiter(max_requests=60, window_seconds=60)


def get_medication_controller(request: Request) -> MedicationController:
    return request.app.state.medication_controller  # type: ignore[no-any-return]


@router.post("/medications/search", response_model=MedicationSearchResponse)
async def search_medications(
    body: MedicationSearchRequest,
    actor: Annotated[AuthenticatedActor, Depends(require_authenticated_actor)],
    controller: Annotated[MedicationController, Depends(get_medication_controller)],
) -> MedicationSearchResponse:
    _med_rate_limiter.check(f"meds:{actor.user_id}")
    return await controller.search(body)
