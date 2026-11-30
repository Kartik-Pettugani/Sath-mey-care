"""Tests for CaregiverPresenter validation and honest notification status labels."""

from __future__ import annotations

from datetime import UTC, datetime

import httpx

from caresaar.core.network.api_client import CaresaarApiClient, RemoteNotificationAttempt
from caresaar.data.local.database import LocalDatabase
from caresaar.domain.model.models import PatientProfile
from caresaar.feature.caregiver.presenter import (
    CaregiverPresenter,
    format_honest_notification_status,
)


def test_caregiver_presenter_and_honest_status() -> None:
    def handler(req: httpx.Request) -> httpx.Response:
        if req.url.path == "/api/v1/caregivers":
            return httpx.Response(
                201,
                json={
                    "id": "cg-1",
                    "patient_id": "pat-1",
                    "display_name": "Ananya",
                    "phone_e164": "+919876543210",
                    "is_primary": True,
                    "whatsapp_opt_in_at": "2026-11-30T00:00:00Z",
                    "created_at": "2026-11-30T00:00:00Z",
                },
            )
        return httpx.Response(404)

    db = LocalDatabase(":memory:")
    try:
        db.upsert_patient(PatientProfile(id="pat-1", display_name="Ramesh"))
        presenter = CaregiverPresenter(db, CaresaarApiClient(transport=httpx.MockTransport(handler)))

        bad = presenter.save_primary_caregiver(
            patient_id="pat-1",
            display_name="Ananya",
            phone_e164="9876543210",
        )
        assert bad.error_message is not None

        ok = presenter.save_primary_caregiver(
            patient_id="pat-1",
            display_name="Ananya",
            phone_e164="+919876543210",
        )
        assert ok.error_message is None
        assert ok.caregiver is not None

        accepted_only = RemoteNotificationAttempt(
            id="n-1",
            reminder_event_id="e-1",
            channel="whatsapp",
            provider_message_id="wamid.1",
            request_status="ACCEPTED",
            delivery_status=None,
            attempted_at=datetime(2026, 11, 30, 0, 0, tzinfo=UTC),
        )
        assert "pending webhook" in format_honest_notification_status(accepted_only).lower()

        delivered = accepted_only.model_copy(update={"delivery_status": "delivered"})
        assert format_honest_notification_status(delivered) == "Provider status: delivered"
    finally:
        db.close()
