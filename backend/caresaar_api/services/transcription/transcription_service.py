"""Transcription orchestration service."""

from __future__ import annotations

from caresaar_api.services.transcription.google_stt_adapter import (
    SpeechToTextProvider,
    TranscriptionInput,
    TranscriptionResult,
)


class TranscriptionService:
    """Coordinates audio decoding metadata and provider invocation."""

    def __init__(self, provider: SpeechToTextProvider) -> None:
        self._provider = provider

    async def transcribe_audio(
        self,
        audio_bytes: bytes,
        encoding: str,
        sample_rate_hz: int | None,
        language_codes: tuple[str, ...],
    ) -> TranscriptionResult:
        return await self._provider.transcribe(
            TranscriptionInput(
                audio_bytes=audio_bytes,
                encoding=encoding,
                sample_rate_hz=sample_rate_hz,
                language_codes=language_codes,
            )
        )
