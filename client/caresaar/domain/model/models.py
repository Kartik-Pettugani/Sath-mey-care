"""Pure-Python domain models for the offline-first Caresaar client."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, datetime
from enum import Enum

from caresaar.core.time.clock import DEFAULT_TIMEZONE, ensure_iana_timezone, utc_now

E164_RE = re.compile(r"^\+[1-9][0-9]{6,14}$")


class ReminderStatus(str, Enum):
    PENDING = "PENDING"
    ACKNOWLEDGED = "ACKNOWLEDGED"
    SNOOZED = "SNOOZED"
    UNCONFIRMED = "UNCONFIRMED"
    CANCELLED = "CANCELLED"


class OutboxStatus(str, Enum):
    PENDING = "PENDING"
    IN_FLIGHT = "IN_FLIGHT"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


@dataclass(frozen=True)
class PatientProfile:
    id: str
    display_name: str
    preferred_language: str = "en"
    timezone: str = DEFAULT_TIMEZONE
    updated_at_utc: datetime = field(default_factory=utc_now)

    def __post_init__(self) -> None:
        if not self.display_name.strip():
            raise ValueError("Patient display_name must not be empty.")
        if self.preferred_language not in ("en", "hi"):
            raise ValueError("preferred_language must be 'en' or 'hi'.")
        ensure_iana_timezone(self.timezone)


@dataclass(frozen=True)
class CaregiverContact:
    id: str
    patient_id: str
    display_name: str
    phone_e164: str
    is_primary: bool = True
    whatsapp_opt_in_at_utc: datetime | None = None
    updated_at_utc: datetime = field(default_factory=utc_now)

    def __post_init__(self) -> None:
        if not self.display_name.strip():
            raise ValueError("Caregiver display_name must not be empty.")
        if not E164_RE.match(self.phone_e164):
            raise ValueError("Caregiver phone must use E.164 format (e.g. +919876543210).")


@dataclass(frozen=True)
class ConfirmedMedication:
    id: str
    patient_id: str
    prescription_id: str
    name: str
    brand_name: str | None = None
    generic_name: str | None = None
    strength: str | None = None
    formulation: str | None = None
    dose_instruction: str | None = None
    image_path: str | None = None
    image_url: str | None = None
    image_source: str | None = None
    image_match_status: str = "UNAVAILABLE"
    source_quote: str = ""
    confirmed_at_utc: datetime = field(default_factory=utc_now)


@dataclass(frozen=True)
class MedicationSchedule:
    id: str
    medication_id: str
    patient_id: str
    frequency: str
    local_times: tuple[str, ...]
    food_instruction: str | None = None
    start_date: date | None = None
    end_date: date | None = None
    timezone: str = DEFAULT_TIMEZONE
    is_active: bool = True
    schedule_version: int = 1
    confirmed_at_utc: datetime = field(default_factory=utc_now)


@dataclass(frozen=True)
class ReminderEvent:
    id: str
    patient_id: str
    schedule_id: str
    scheduled_at_utc: datetime
    scheduled_local_time: str
    status: ReminderStatus = ReminderStatus.PENDING
    acknowledged_at_utc: datetime | None = None
    snoozed_until_utc: datetime | None = None
    unconfirmed_at_utc: datetime | None = None
    idempotency_key: str = ""
    updated_at_utc: datetime = field(default_factory=utc_now)


@dataclass(frozen=True)
class OutboxOperation:
    id: str
    operation_id: str
    operation_type: str
    payload_json: str
    payload_version: int = 1
    status: OutboxStatus = OutboxStatus.PENDING
    retry_count: int = 0
    last_error: str | None = None
    created_at_utc: datetime = field(default_factory=utc_now)
    updated_at_utc: datetime = field(default_factory=utc_now)
