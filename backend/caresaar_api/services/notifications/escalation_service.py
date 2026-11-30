"""Idempotent caregiver escalation orchestration service."""

from __future__ import annotations

import logging

from caresaar_api.repositories.consultation_repo import (
    BackendStateRepository,
    NotificationAttemptRecord,
)
from caresaar_api.schemas.contracts import EscalationStatus, ReminderStatus
from caresaar_api.services.notifications.whatsapp_adapter import (
    CaregiverAlertInput,
    CaregiverNotificationProvider,
)

logger = logging.getLogger("caresaar_api.escalation")


class EscalationService:
    """Dispatches WhatsApp alerts strictly for eligible UNCONFIRMED reminders with idempotency."""

    def __init__(
        self,
        repo: BackendStateRepository,
        provider: CaregiverNotificationProvider,
    ) -> None:
        self._repo = repo
        self._provider = provider

    async def process_unconfirmed_event(
        self,
        event_id: str,
    ) -> NotificationAttemptRecord | None:
        event = self._repo.get_reminder_event_by_id(event_id)
        if event.status != ReminderStatus.UNCONFIRMED:
            return None
        if event.escalation_status != EscalationStatus.ELIGIBLE:
            return None

        idemp_key = f"wa_escalate:{event.id}"
        existing = self._repo.get_notification_attempt_by_key(idemp_key)
        if existing is not None:
            return existing

        caregiver = self._repo.get_primary_caregiver_internal(event.patient_id)
        if caregiver is None:
            logger.info(
                "No primary caregiver configured for escalation",
                extra={"patient_id": event.patient_id, "event_id": event.id},
            )
            return None

        task_label = self._repo.get_schedule_display_label(event.schedule_id)
        submission = await self._provider.send_template(
            CaregiverAlertInput(
                recipient_phone_e164=caregiver.phone_e164,
                task_label=task_label,
                scheduled_time_label=event.scheduled_local_time,
                idempotency_key=idemp_key,
            )
        )

        attempt = self._repo.record_notification_attempt(
            reminder_event_id=event.id,
            channel="whatsapp",
            provider_message_id=submission.provider_message_id,
            request_status=submission.request_status,
            error_code=submission.error_code,
            idempotency_key=idemp_key,
        )
        next_esc = (
            EscalationStatus.SUBMITTED
            if submission.accepted
            else EscalationStatus.FAILED
        )
        self._repo.update_event_escalation_status(event.id, next_esc)
        logger.info(
            "Processed caregiver WhatsApp escalation",
            extra={
                "event_id": event.id,
                "request_status": submission.request_status,
                "error_code": submission.error_code,
            },
        )
        return attempt

    async def send_dev_test_message(
        self,
        *,
        phone_e164: str,
        task_label: str,
        scheduled_time_label: str,
        idempotency_key: str,
    ) -> tuple[bool, str | None, str | None, str | None]:
        sub = await self._provider.send_template(
            CaregiverAlertInput(
                recipient_phone_e164=phone_e164,
                task_label=task_label,
                scheduled_time_label=scheduled_time_label,
                idempotency_key=idempotency_key,
            )
        )
        return sub.accepted, sub.provider_message_id, sub.error_code, sub.error_message
