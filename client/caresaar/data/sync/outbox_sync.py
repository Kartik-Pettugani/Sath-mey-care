"""Transactional outbox synchronization and retry worker."""

from __future__ import annotations

import json
from dataclasses import dataclass

from caresaar.core.error.errors import ClientError
from caresaar.core.network.api_client import CaresaarApiClient
from caresaar.data.local.database import LocalDatabase


@dataclass(frozen=True)
class SyncBatchOutcome:
    attempted: int
    synced: int
    failed: int


def flush_outbox(db: LocalDatabase, api: CaresaarApiClient) -> SyncBatchOutcome:
    """Drain pending local reminder outbox events idempotently when online."""
    pending = db.list_pending_outbox()
    if not pending:
        return SyncBatchOutcome(attempted=0, synced=0, failed=0)

    event_ops = [op for op in pending if op.operation_type == "reminder_event_sync"]
    if not event_ops:
        return SyncBatchOutcome(attempted=0, synced=0, failed=0)

    events_payload = [json.loads(op.payload_json) for op in event_ops]
    try:
        api.sync_reminder_events(events_payload)
    except ClientError as exc:
        for op in event_ops:
            db.mark_outbox_retry(op.operation_id, exc.message)
        return SyncBatchOutcome(attempted=len(event_ops), synced=0, failed=len(event_ops))

    for op in event_ops:
        db.mark_outbox_completed(op.operation_id)
    return SyncBatchOutcome(attempted=len(event_ops), synced=len(event_ops), failed=0)
