"""Audio upload validation enforcing MIME type, size, and Google STT sync duration limits."""

from __future__ import annotations

import io
import wave
from dataclasses import dataclass
from pathlib import Path

from fastapi import HTTPException, status

MAX_SYNC_AUDIO_BYTES = 10 * 1024 * 1024  # 10 MB Google Cloud STT synchronous limit
MAX_SYNC_DURATION_SECONDS = 60.0

ALLOWED_AUDIO_CONTENT_TYPES: dict[str, str] = {
    "audio/wav": "LINEAR16",
    "audio/x-wav": "LINEAR16",
    "audio/wave": "LINEAR16",
    "audio/vnd.wave": "LINEAR16",
    "audio/flac": "FLAC",
    "audio/x-flac": "FLAC",
    "audio/mpeg": "MP3",
    "audio/mp3": "MP3",
    "audio/ogg": "OGG_OPUS",
    "audio/webm": "WEBM_OPUS",
}

ALLOWED_EXTENSIONS: dict[str, str] = {
    ".wav": "LINEAR16",
    ".flac": "FLAC",
    ".mp3": "MP3",
    ".ogg": "OGG_OPUS",
    ".webm": "WEBM_OPUS",
}


@dataclass(frozen=True)
class ValidatedAudioMetadata:
    filename: str
    content_type: str
    encoding: str
    size_bytes: int
    sample_rate_hz: int | None
    duration_seconds: float | None


def validate_uploaded_audio(
    filename: str | None,
    content_type: str | None,
    payload: bytes,
) -> ValidatedAudioMetadata:
    """Validate audio size, MIME/extension, and WAV header metadata for sync STT."""
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded audio file is empty.",
        )

    if len(payload) > MAX_SYNC_AUDIO_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail="Audio exceeds the 10 MB synchronous transcription limit.",
        )

    normalized_mime = (content_type or "").split(";")[0].strip().lower()
    ext = Path(filename or "").suffix.lower()

    encoding = ALLOWED_AUDIO_CONTENT_TYPES.get(normalized_mime) or ALLOWED_EXTENSIONS.get(ext)
    if encoding is None:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Unsupported audio format. Accepted formats: WAV, FLAC, MP3, OGG, WEBM.",
        )

    sample_rate_hz: int | None = None
    duration_seconds: float | None = None

    if encoding == "LINEAR16":
        try:
            with wave.open(io.BytesIO(payload), "rb") as wf:
                channels = wf.getnchannels()
                sample_width = wf.getsampwidth()
                sample_rate_hz = wf.getframerate()
                frames = wf.getnframes()
        except wave.Error as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Malformed WAV audio header.",
            ) from exc

        if channels not in (1, 2) or sample_width != 2 or sample_rate_hz < 8000:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="WAV audio must be 16-bit PCM with sample rate >= 8000 Hz.",
            )

        duration_seconds = frames / float(sample_rate_hz)
        if duration_seconds <= 0.0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="WAV audio contains zero frames.",
            )
        if duration_seconds > MAX_SYNC_DURATION_SECONDS:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Audio exceeds the 60-second synchronous transcription limit.",
            )

    return ValidatedAudioMetadata(
        filename=Path(filename or "recording.wav").name,
        content_type=normalized_mime or "application/octet-stream",
        encoding=encoding,
        size_bytes=len(payload),
        sample_rate_hz=sample_rate_hz,
        duration_seconds=duration_seconds,
    )
