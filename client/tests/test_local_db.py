"""Tests for SQLite local persistence and transactional acknowledgement outbox."""

from __future__ import annotations

from datetime import UTC, date, datetime
from pathlib import Path

import pytest

from caresaar.core.time.clock import wall_clock_to_utc
from caresaar.data.local.database import LocalDatabase
from caresaar.domain.model.models import (
    CaregiverContact,
    ConfirmedMedication,
    MedicationSchedule,
    PatientProfile,
    ReminderEvent,
    ReminderStatus,
)


def test_patient_and_caregiver_persist_to_disk(tmp_path: Path) -> None:
    db_file = tmp_path / "caresaar.db"
    db = LocalDatabase(db_file)
    try:
        patient = PatientProfile(
            id="pat-1",
            display_name="Ramesh Sharma",
            preferred_language="hi",
            timezone="Asia/Kolkata",
        )
        db.upsert_patient(patient)
        cg = CaregiverContact(
            id="cg-1",
            patient_id="pat-1",
            display_name="Ananya Sharma",
            phone_e164="+919876543210",
        )
        db.upsert_caregiver(cg)
    finally:
        db.close()

    reopened = LocalDatabase(db_file)
    try:
        loaded_patient = reopened.get_primary_patient()
        assert loaded_patient is not None
        assert loaded_patient.display_name == "Ramesh Sharma"
        assert loaded_patient.preferred_language == "hi"
        loaded_cg = reopened.get_primary_caregiver("pat-1")
        assert loaded_cg is not None
        assert loaded_cg.phone_e164 == "+919876543210"
    finally:
        reopened.close()


def test_acknowledge_writes_event_and_outbox_atomically_and_is_idempotent() -> None:
    db = LocalDatabase(":memory:")
    try:
        db.upsert_patient(PatientProfile(id="pat-1", display_name="Ramesh"))
        med = ConfirmedMedication(
            id="med-1",
            patient_id="pat-1",
            prescription_id="rx-1",
            name="Metformin",
            strength="500 mg",
            formulation="tablet",
            source_quote="take once at night",
        )
        sched = MedicationSchedule(
            id="sched-1",
            medication_id="med-1",
            patient_id="pat-1",
            frequency="once_daily",
            local_times=("20:30",),
            timezone="Asia/Kolkata",
        )
        db.save_confirmed_medication_and_schedule(med, sched)

        due_utc = wall_clock_to_utc(date(2026, 11, 29), "20:30", "Asia/Kolkata")
        event = ReminderEvent(
            id="evt-1",
            patient_id="pat-1",
            schedule_id="sched-1",
            scheduled_at_utc=due_utc,
            scheduled_local_time="2026-11-29T20:30+05:30",
            idempotency_key="sched-1:2026-11-29T20:30",
        )
        db.upsert_reminder_event(event)
        db.upsert_reminder_event(event)  # duplicate insert ignored via idempotency_key

        ack_1 = db.acknowledge_reminder_atomic("evt-1", datetime(2026, 11, 29, 15, 5, tzinfo=UTC))
        ack_2 = db.acknowledge_reminder_atomic("evt-1", datetime(2026, 11, 29, 15, 6, tzinfo=UTC))

        assert ack_1.status == ReminderStatus.ACKNOWLEDGED
        assert ack_2.acknowledged_at_utc == ack_1.acknowledged_at_utc

        pending_ops = db.list_pending_outbox()
        assert len(pending_ops) == 1
        assert pending_ops[0].operation_id == "ack:evt-1"
    finally:
        db.close()


def test_patient_and_caregiver_validation() -> None:
    with pytest.raises(ValueError):
        PatientProfile(id="p", display_name="   ")
    with pytest.raises(ValueError):
        CaregiverContact(id="c", patient_id="p", display_name="Caregiver", phone_e164="9876543210")
