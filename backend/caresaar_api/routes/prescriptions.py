"""Extraction and prescription confirmation routes."""

from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request

from caresaar_api.controllers.prescription_controller import (
    PrescriptionController,
    ScheduleEditRequest,
)
from caresaar_api.middleware.auth import AuthenticatedActor, require_authenticated_actor
from caresaar_api.middleware.rate_limit import SlidingWindowRateLimiter
from caresaar_api.schemas.contracts import PrescriptionConfirmRequest
from caresaar_api.schemas.prescriptions import (
    ActiveScheduleSummary,
    ExtractionResponse,
    PrescriptionConfirmResponse,
)

router = APIRouter(prefix="/api/v1", tags=["prescriptions"])

_extract_rate_limiter = SlidingWindowRateLimiter(max_requests=30, window_seconds=60)


def get_prescription_controller(request: Request) -> PrescriptionController:
    return request.app.state.prescription_controller  # type: ignore[no-any-return]


@router.post(
    "/consultations/{consultation_id}/extract",
    response_model=ExtractionResponse,
)
async def extract_consultation_instructions(
    consultation_id: UUID,
    actor: Annotated[AuthenticatedActor, Depends(require_authenticated_actor)],
    controller: Annotated[PrescriptionController, Depends(get_prescription_controller)],
) -> ExtractionResponse:
    _extract_rate_limiter.check(f"extract:{actor.user_id}")
    return await controller.extract_consultation(str(consultation_id), actor)


@router.get(
    "/consultations/{consultation_id}/extraction",
    response_model=ExtractionResponse,
)
async def get_consultation_extraction(
    consultation_id: UUID,
    actor: Annotated[AuthenticatedActor, Depends(require_authenticated_actor)],
    controller: Annotated[PrescriptionController, Depends(get_prescription_controller)],
) -> ExtractionResponse:
    return controller.get_extraction(str(consultation_id), actor)


@router.post(
    "/prescriptions/{prescription_id}/confirm",
    response_model=PrescriptionConfirmResponse,
)
async def confirm_prescription(
    prescription_id: UUID,
    body: PrescriptionConfirmRequest,
    actor: Annotated[AuthenticatedActor, Depends(require_authenticated_actor)],
    controller: Annotated[PrescriptionController, Depends(get_prescription_controller)],
) -> PrescriptionConfirmResponse:
    return controller.confirm_prescription(str(prescription_id), body, actor)


@router.patch(
    "/schedules/{schedule_id}",
    response_model=ActiveScheduleSummary,
)
async def edit_confirmed_schedule(
    schedule_id: UUID,
    body: ScheduleEditRequest,
    actor: Annotated[AuthenticatedActor, Depends(require_authenticated_actor)],
    controller: Annotated[PrescriptionController, Depends(get_prescription_controller)],
) -> ActiveScheduleSummary:
    return controller.edit_schedule(str(schedule_id), body, actor)
