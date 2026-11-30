"""Offline TTS audio cache, playback coordinator, and documented fallback."""

from __future__ import annotations

import base64
import logging
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Protocol

from caresaar.core.error.errors import ClientError
from caresaar.core.network.api_client import CaresaarApiClient
from caresaar.data.local.database import LocalDatabase

logger = logging.getLogger("caresaar.audio.playback")


class PlaybackSource(str, Enum):
    CACHED_CLOUD_TTS = "cached_cloud_tts"
    SYSTEM_TTS_FALLBACK = "system_tts_fallback"
    UNAVAILABLE = "unavailable"


@dataclass(frozen=True)
class PlaybackOutcome:
    played: bool
    source: PlaybackSource
    detail: str


class AudioPlaybackBackend(Protocol):
    def play_file(self, path: Path) -> None: ...
    def speak_system_tts(self, text: str, language: str) -> bool: ...
    def stop_and_release(self) -> None: ...


class OfflineReminderAudioManager:
    """Downloads/caches Google TTS clips ahead of time and plays offline at due time."""

    def __init__(
        self,
        db: LocalDatabase,
        cache_dir: Path,
        playback_backend: AudioPlaybackBackend | None = None,
    ) -> None:
        self._db = db
        self._cache_dir = cache_dir
        self._cache_dir.mkdir(parents=True, exist_ok=True)
        self._backend = playback_backend

    @staticmethod
    def cache_key(schedule_id: str, schedule_version: int, local_time: str, language: str) -> str:
        lang = "hi-IN" if language.startswith("hi") else "en-IN"
        return f"tts:{schedule_id}:v{schedule_version}:{local_time}:{lang}"

    def prefetch_schedule_audio(
        self,
        api: CaresaarApiClient,
        *,
        schedule_id: str,
        local_time: str,
        language: str,
    ) -> Path | None:
        """Fetch and cache TTS audio when online; returns local path if available."""
        try:
            tts = api.synthesize_schedule_tts(
                schedule_id=schedule_id,
                local_time=local_time,
                language=language,
            )
        except ClientError:
            return None

        if not tts.available or not tts.audio_base64:
            return None

        ext = ".mp3" if tts.audio_encoding.upper() == "MP3" else ".wav"
        target = self._cache_dir / f"{schedule_id}_v{tts.schedule_version}_{tts.phrase_hash}{ext}"
        target.write_bytes(base64.b64decode(tts.audio_base64))
        key = self.cache_key(schedule_id, tts.schedule_version, local_time, tts.language_code)
        self._db.save_cached_media(
            cache_key=key,
            media_type="tts_audio",
            phrase_hash=tts.phrase_hash,
            local_path=str(target),
            schedule_version=tts.schedule_version,
        )
        return target

    def play_reminder_offline(
        self,
        *,
        schedule_id: str,
        schedule_version: int,
        local_time: str,
        language: str,
        fallback_text: str,
    ) -> PlaybackOutcome:
        """Play cached Cloud TTS audio without network; fall back cleanly to system TTS or visual-only."""
        key = self.cache_key(schedule_id, schedule_version, local_time, language)
        cached_path_str = self._db.get_cached_media_path(key)
        cached_path = Path(cached_path_str) if cached_path_str else None

        if cached_path is not None and cached_path.is_file() and self._backend is not None:
            try:
                self._backend.play_file(cached_path)
                return PlaybackOutcome(
                    played=True,
                    source=PlaybackSource.CACHED_CLOUD_TTS,
                    detail="Playing cached Google Cloud TTS reminder audio.",
                )
            except (OSError, RuntimeError) as exc:
                logger.warning("Cached audio playback error: %s", type(exc).__name__)
                self.release()

        if self._backend is not None:
            try:
                if self._backend.speak_system_tts(fallback_text, language):
                    return PlaybackOutcome(
                        played=True,
                        source=PlaybackSource.SYSTEM_TTS_FALLBACK,
                        detail="Cached Cloud TTS unavailable; played via system TTS fallback.",
                    )
            except (OSError, RuntimeError) as exc:
                logger.warning("System TTS fallback error: %s", type(exc).__name__)
                self.release()

        return PlaybackOutcome(
            played=False,
            source=PlaybackSource.UNAVAILABLE,
            detail="Voice announcement unavailable; showing visual reminder details.",
        )

    def release(self) -> None:
        if self._backend is not None:
            try:
                self._backend.stop_and_release()
            except (OSError, RuntimeError) as exc:
                logger.warning("Audio player release warning: %s", type(exc).__name__)
