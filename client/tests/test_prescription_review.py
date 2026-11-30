"""Tests for client PrescriptionReviewPresenter blocking unconfirmed or incomplete schedules."""

from __future__ import annotations

import httpx

from caresaar.core.network.api_client import CaresaarApiClient, RemoteExtractionResponse
from caresaar.data.local.database import LocalDatabase
from caresaar.domain.model.models import PatientProfile
from caresaar.feature.prescriptionreview.presenter import (
    CandidateDecision,
    PrescriptionReviewPresenter,
)


def _sample_extraction() -> RemoteExtractionResponse:
    return RemoteExtractionResponse.model_validate(
        {
            "consultation_id": "c-1",
            "prescription_id": "rx-1",
            "patient_id": "pat-1",
            "prescription_status": "NEEDS_REVIEW",
            "provider_name": "gemini",
            "model_name": "gemini-2.5-flash",
            "schema_version": "1.0",
            "payload": {
                "schema_version": "1.0",
                "language": "hi-IN",
                "medications": [],
                "appointments": [],
                "tests": [],
                "lifestyle_instructions": [],
                "global_warnings": [],
            },
            "medications": [
                {
                    "id": "med-1",
                    "name": "Dolo",
                    "strength": "650 mg",
                    "formulation": "tablet",
                    "dose_instruction": "1 tablet if fever",
                    "frequency": None,
                    "times": [],
                    "food_instruction": "after_food",
                    "duration_days": None,
                    "source_quotes": ["Bukhar aane par Dolo 650 mg"],
                    "confidence": 0.88,
                    "needs_review": True,
                    "missing_fields": ["frequency", "times"],
                    "review_status": "NEEDS_REVIEW",
                }
            ],
            "updated_at": "2026-11-30T00:00:00Z",
        }
    )


def test_review_presenter_blocks_incomplete_or_unaccepted_confirmation() -> None:
    confirm_called = False

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal confirm_called
        if request.url.path == "/api/v1/prescriptions/rx-1/confirm":
            confirm_called = True
            return httpx.Response(
                200,
                json={
                    "prescription_id": "rx-1",
                    "patient_id": "pat-1",
                    "status": "CONFIRMED",
                    "confirmed_by": "Ananya",
                    "confirmed_at": "2026-11-30T00:05:00Z",
                    "schedules": [
                        {
                            "id": "sched-1",
                            "medication_id": "med-1",
                            "name": "Dolo",
                            "strength": "650 mg",
                            "formulation": "tablet",
                            "dose_instruction": "1 tablet",
                            "frequency": "twice_daily",
                            "local_times": ["09:00", "21:00"],
                            "food_instruction": "after_food",
                            "timezone": "Asia/Kolkata",
                            "is_active": True,
                            "schedule_version": 1,
                            "confirmed_at": "2026-11-30T00:05:00Z",
                        }
                    ],
                },
            )
        return httpx.Response(404)

    db = LocalDatabase(":memory:")
    try:
        db.upsert_patient(PatientProfile(id="pat-1", display_name="Ramesh"))
        presenter = PrescriptionReviewPresenter(
            api=CaresaarApiClient(transport=httpx.MockTransport(handler)),
            db=db,
        )
        presenter.load_from_extraction(_sample_extraction())

        # Cannot confirm when nothing accepted
        assert presenter.confirm_and_activate(confirmed_by="Ananya") is None
        assert not confirm_called

        # Accept without filling missing frequency/times -> still blocked
        presenter.edit_candidate("med-1", decision=CandidateDecision.ACCEPTED)
        assert presenter.confirm_and_activate(confirmed_by="Ananya") is None
        assert not confirm_called

        # Fill missing fields -> confirms and saves to local SQLite
        presenter.edit_candidate(
            "med-1",
            frequency="twice_daily",
            local_times=["09:00", "21:00"],
        )
        res = presenter.confirm_and_activate(confirmed_by="Ananya")
        assert res is not None
        assert confirm_called is True
        assert presenter.state.is_confirmed is True
    finally:
        db.close()
