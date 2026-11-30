"""Caregiver settings and honest WhatsApp escalation status presenter."""

from __future__ import annotations

from dataclasses import dataclass, field
from uuid import uuid4

from caresaar.core.error.errors import ClientError
from caresaar.core.network.api_client import CaresaarApiClient, RemoteNotificationAttempt
from caresaar.data.local.database import LocalDatabase
from caresaar.domain.model.models import CaregiverContact


def format_honest_notification_status(attempt: RemoteNotificationAttempt) -> str:
    """Distinguish API submission acceptance from provider-confirmed delivery."""
    if attempt.delivery_status:
        return f"Provider status: {attempt.delivery_status}"
    if attempt.request_status == "ACCEPTED":
        return "Alert submitted (API accepted — delivery confirmation pending webhook)"
    return f"Alert failed ({attempt.error_code or 'unknown_error'})"


@dataclass
class CaregiverSettingsState:
    caregiver: CaregiverContact | None = None
    attempts: list[RemoteNotificationAttempt] = field(default_factory=list)
    status_message: str | None = None
    error_message: str | None = None


class CaregiverPresenter:
    """Manages primary family caregiver setup and displays escalation statuses."""

    def __init__(self, db: LocalDatabase, api: CaresaarApiClient) -> None:
        self._db = db
        self._api = api
        self.state = CaregiverSettingsState()

    def save_primary_caregiver(
        self,
        *,
        patient_id: str,
        display_name: str,
        phone_e164: str,
        sync_to_backend: bool = True,
    ) -> CaregiverSettingsState:
        self.state.error_message = None
        self.state.status_message = None
        try:
            contact = CaregiverContact(
                id=str(uuid4()),
                patient_id=patient_id,
                display_name=display_name,
                phone_e164=phone_e164,
                is_primary=True,
            )
        except ValueError as exc:
            self.state.error_message = str(exc)
            return self.state

        self._db.upsert_caregiver(contact)
        self.state.caregiver = contact
        if sync_to_backend:
            try:
                self._api.register_caregiver(
                    patient_id=patient_id,
                    display_name=display_name,
                    phone_e164=phone_e164,
                    is_primary=True,
                )
                self.state.status_message = "Primary caregiver saved locally and synced."
            except ClientError as exc:
                self.state.status_message = (
                    f"Saved locally; backend sync deferred ({exc.message})."
                )
        else:
            self.state.status_message = "Primary caregiver saved locally."
        return self.state

    def refresh_notifications(self, patient_id: str) -> CaregiverSettingsState:
        self.state.error_message = None
        try:
            self.state.attempts = self._api.list_notifications(patient_id)
        except ClientError as exc:
            self.state.error_message = exc.message
        return self.state
