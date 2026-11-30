"""Home dashboard summary presenter reading offline SQLite state."""

from __future__ import annotations

from dataclasses import dataclass

from caresaar.data.local.database import LocalDatabase
from caresaar.domain.model.models import PatientProfile, ReminderEvent


@dataclass(frozen=True)
class HomeSummary:
    patient: PatientProfile | None
    active_schedule_count: int
    upcoming_events: list[ReminderEvent]
    pending_outbox_count: int


class HomePresenter:
    """Computes offline-safe home summary without blocking on network requests."""

    def __init__(self, db: LocalDatabase) -> None:
        self._db = db

    def load_summary(self) -> HomeSummary:
        patient = self._db.get_primary_patient()
        if patient is None:
            return HomeSummary(
                patient=None,
                active_schedule_count=0,
                upcoming_events=[],
                pending_outbox_count=len(self._db.list_pending_outbox()),
            )
        return HomeSummary(
            patient=patient,
            active_schedule_count=len(self._db.list_active_schedules(patient.id)),
            upcoming_events=self._db.list_upcoming_events(patient.id),
            pending_outbox_count=len(self._db.list_pending_outbox()),
        )
