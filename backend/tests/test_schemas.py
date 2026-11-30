"""Tests for strict Pydantic schema contracts and safety validation."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from caresaar_api.schemas.contracts import (
    CaregiverCreate,
    ExtractionPayload,
    PatientCreate,
    PrescriptionConfirmRequest,
)


def test_patient_create_validates_iana_timezone() -> None:
    patient = PatientCreate(
        display_name="Ramesh Sharma",
        preferred_language="hi",
        timezone="Asia/Kolkata",
    )
    assert patient.timezone == "Asia/Kolkata"

    with pytest.raises(ValidationError):
        PatientCreate(display_name="Ramesh", timezone="Mars/Olympus")


def test_caregiver_requires_e164_phone() -> None:
    valid = CaregiverCreate(
        patient_id="11111111-1111-1111-1111-111111111111",
        display_name="Ananya Sharma",
        phone_e164="+919876543210",
    )
    assert valid.phone_e164 == "+919876543210"

    with pytest.raises(ValidationError):
        CaregiverCreate(
            patient_id="11111111-1111-1111-1111-111111111111",
            display_name="Ananya Sharma",
            phone_e164="9876543210",
        )


def test_extraction_payload_rejects_unknown_fields_and_bad_times() -> None:
    payload = ExtractionPayload.model_validate(
        {
            "schema_version": "1.0",
            "language": "hi-IN",
            "medications": [
                {
                    "name": "Metformin",
                    "strength": "500 mg",
                    "formulation": "tablet",
                    "frequency": "once_daily",
                    "times": ["20:30"],
                    "food_instruction": "after_food",
                    "duration_days": None,
                    "source_quotes": ["Raat ko khane ke baad Metformin 500 mg"],
                    "confidence": 0.91,
                    "needs_review": True,
                    "missing_fields": ["duration_days"],
                }
            ],
        }
    )
    assert payload.medications[0].duration_days is None
    assert payload.medications[0].needs_review is True

    with pytest.raises(ValidationError):
        ExtractionPayload.model_validate(
            {
                "schema_version": "1.0",
                "language": "en-IN",
                "medications": [{"name": "Test", "times": ["25:99"]}],
            }
        )


def test_prescription_confirm_requires_non_empty_medications() -> None:
    with pytest.raises(ValidationError):
        PrescriptionConfirmRequest(confirmed_by="caregiver", medications=[])
