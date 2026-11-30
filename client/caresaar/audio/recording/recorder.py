"""Foreground-only consultation audio recorder with explicit consent and safe cleanup."""

from __future__ import annotations

import logging
import wave
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Protocol
from uuid import uuid4

from caresaar.core.error.errors import ClientError, ErrorKind
from caresaar.core.time.clock import utc_now

logger = logging.getLogger("caresaar.audio.recording")


class RecorderState(str, Enum):
    IDLE = "IDLE"
    RECORDING = "RECORDING"
    STOPPED = "STOPPED"
    DISCARDED = "DISCARDED"
    PERMISSION_DENIED = "PERMISSION_DENIED"
    ERROR = "ERROR"


@dataclass(frozen=True)
class RecordingArtifact:
    file_path: Path
    duration_seconds: float
    size_bytes: int
    mime_type: str
    recorded_at_utc: datetime


class AudioCaptureSource(Protocol):
    """Hardware or test capture stream yielding 16-bit PCM chunks."""

    def start(self, sample_rate_hz: int, channels: int) -> None: ...
    def read_pcm_frames(self) -> bytes: ...
    def stop_and_release(self) -> None: ...


class ForegroundAudioRecorder:
    """Explicit foreground audio capture manager enforcing consent and resource release."""

    def __init__(
        self,
        storage_dir: Path,
        capture_source: AudioCaptureSource | None = None,
        sample_rate_hz: int = 16000,
        channels: int = 1,
        now_fn: Callable[[], float] | None = None,
    ) -> None:
        self._storage_dir = storage_dir
        self._storage_dir.mkdir(parents=True, exist_ok=True)
        self._capture = capture_source
        self._sample_rate_hz = sample_rate_hz
        self._channels = channels
        self._now_fn = now_fn or (lambda: utc_now().timestamp())

        self.state: RecorderState = RecorderState.IDLE
        self._active_file: Path | None = None
        self._started_ts: float | None = None
        self._chunks: list[bytes] = []
        self.last_artifact: RecordingArtifact | None = None

    def elapsed_seconds(self) -> float:
        if self.state != RecorderState.RECORDING or self._started_ts is None:
            return 0.0
        return max(0.0, self._now_fn() - self._started_ts)

    def start_recording(
        self,
        *,
        foreground_active: bool,
        mic_permission_granted: bool,
        consent_confirmed: bool,
    ) -> None:
        if not foreground_active:
            raise ClientError(
                kind=ErrorKind.PERMISSION_DENIED,
                message="Recording can only be started while the recording screen is open in foreground.",
            )
        if not mic_permission_granted:
            self.state = RecorderState.PERMISSION_DENIED
            raise ClientError(
                kind=ErrorKind.PERMISSION_DENIED,
                message="Microphone permission is required to record a consultation.",
            )
        if not consent_confirmed:
            raise ClientError(
                kind=ErrorKind.VALIDATION,
                message="Confirm that conversation participants consented before recording.",
            )
        if self.state == RecorderState.RECORDING:
            return
        if self._capture is None:
            self.state = RecorderState.ERROR
            raise ClientError(
                kind=ErrorKind.UNAVAILABLE,
                message="No microphone capture device is configured on this client.",
            )

        self._chunks = []
        self._active_file = self._storage_dir / f"consult_{uuid4().hex}.wav"
        try:
            self._capture.start(self._sample_rate_hz, self._channels)
        except Exception as exc:
            self.state = RecorderState.ERROR
            self._release_capture_safely()
            raise ClientError(
                kind=ErrorKind.UNAVAILABLE,
                message="Could not initialize microphone recorder.",
            ) from exc

        self._started_ts = self._now_fn()
        self.state = RecorderState.RECORDING

    def capture_step(self) -> None:
        """Pull buffered PCM audio while foreground recording is active."""
        if self.state != RecorderState.RECORDING or self._capture is None:
            return
        try:
            chunk = self._capture.read_pcm_frames()
            if chunk:
                self._chunks.append(chunk)
        except Exception as exc:
            self._abort_on_error()
            raise ClientError(
                kind=ErrorKind.UNAVAILABLE,
                message="Recording was interrupted before completion.",
            ) from exc

    def stop_recording(self) -> RecordingArtifact:
        if self.state != RecorderState.RECORDING or self._active_file is None:
            raise ClientError(
                kind=ErrorKind.VALIDATION,
                message="No active recording to stop.",
            )
        try:
            if self._capture is not None:
                tail = self._capture.read_pcm_frames()
                if tail:
                    self._chunks.append(tail)
        finally:
            self._release_capture_safely()

        pcm_bytes = b"".join(self._chunks)
        if not pcm_bytes:
            self.state = RecorderState.ERROR
            raise ClientError(
                kind=ErrorKind.VALIDATION,
                message="Recorded audio is empty.",
            )

        with wave.open(str(self._active_file), "wb") as wf:
            wf.setnchannels(self._channels)
            wf.setsampwidth(2)
            wf.setframerate(self._sample_rate_hz)
            wf.writeframes(pcm_bytes)

        frames = len(pcm_bytes) // (2 * self._channels)
        duration = frames / float(self._sample_rate_hz)
        artifact = RecordingArtifact(
            file_path=self._active_file,
            duration_seconds=duration,
            size_bytes=self._active_file.stat().st_size,
            mime_type="audio/wav",
            recorded_at_utc=utc_now(),
        )
        self.last_artifact = artifact
        self.state = RecorderState.STOPPED
        return artifact

    def discard_recording(self) -> None:
        """Stop if active, release hardware, and delete local private recording."""
        try:
            if self.state == RecorderState.RECORDING:
                self._release_capture_safely()
        finally:
            target = self._active_file or (self.last_artifact.file_path if self.last_artifact else None)
            if target is not None and target.exists():
                target.unlink()
            self._active_file = None
            self.last_artifact = None
            self._chunks = []
            self.state = RecorderState.DISCARDED

    def _abort_on_error(self) -> None:
        self._release_capture_safely()
        if self._active_file and self._active_file.exists():
            self._active_file.unlink()
        self._active_file = None
        self._chunks = []
        self.state = RecorderState.ERROR

    def _release_capture_safely(self) -> None:
        if self._capture is not None:
            try:
                self._capture.stop_and_release()
            except (OSError, RuntimeError) as exc:
                logger.warning("Capture release warning: %s", type(exc).__name__)
