"""Audio retention cleanup job for expired consultation recordings."""

from __future__ import annotations

from datetime import UTC, datetime

from caresaar_api.repositories.consultation_repo import BackendStateRepository
from caresaar_api.services.storage.audio_storage import PrivateAudioStorage


def purge_expired_recordings(
    repo: BackendStateRepository,
    storage: PrivateAudioStorage,
    now_utc: datetime | None = None,
) -> int:
    """Delete expired private consultation audio files past retention_delete_at."""
    cutoff = now_utc or datetime.now(UTC)
    expired = repo.list_expired_audio_consultations(cutoff)
    deleted = 0
    for consultation_id, storage_key in expired:
        storage.delete_audio(storage_key)
        repo.clear_consultation_audio_key(consultation_id)
        deleted += 1
    return deleted
