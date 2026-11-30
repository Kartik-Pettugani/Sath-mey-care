"""UI presenter for the explicit foreground recording screen."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from caresaar.audio.recording.recorder import (
    ForegroundAudioRecorder,
    RecorderState,
    RecordingArtifact,
)
from caresaar.audio.upload.uploader import ConsultationUploadCoordinator
from caresaar.core.error.errors import ClientError
from caresaar.core.network.api_client import RemoteTranscript


@dataclass
class RecordingScreenState:
    consent_confirmed: bool = False
    mic_permission_granted: bool = False
    recorder_state: RecorderState = RecorderState.IDLE
    elapsed_seconds: float = 0.0
    artifact: RecordingArtifact | None = None
    error_message: str | None = None
    is_uploading: bool = False


class RecordingPresenter:
    """Coordinates foreground recording state, consent, discard, and upload."""

    def __init__(
        self,
        recorder: ForegroundAudioRecorder,
        uploader: ConsultationUploadCoordinator,
    ) -> None:
        self._recorder = recorder
        self._uploader = uploader
        self.state = RecordingScreenState(recorder_state=recorder.state)

    def start(self, *, foreground_active: bool) -> RecordingScreenState:
        self.state.error_message = None
        try:
            self._recorder.start_recording(
                foreground_active=foreground_active,
                mic_permission_granted=self.state.mic_permission_granted,
                consent_confirmed=self.state.consent_confirmed,
            )
            self.state.recorder_state = self._recorder.state
        except ClientError as exc:
            self.state.recorder_state = self._recorder.state
            self.state.error_message = exc.message
        return self.state

    def stop(self) -> RecordingScreenState:
        self.state.error_message = None
        try:
            artifact = self._recorder.stop_recording()
            self.state.artifact = artifact
            self.state.elapsed_seconds = artifact.duration_seconds
            self.state.recorder_state = self._recorder.state
        except ClientError as exc:
            self.state.recorder_state = self._recorder.state
            self.state.error_message = exc.message
        return self.state

    def discard(self) -> RecordingScreenState:
        self._recorder.discard_recording()
        self._uploader.reset()
        self.state.artifact = None
        self.state.elapsed_seconds = 0.0
        self.state.error_message = None
        self.state.recorder_state = self._recorder.state
        return self.state

    def submit_recording(
        self,
        patient_id: str,
        language_hint: str = "hi-IN",
        audio_path_override: Path | None = None,
    ) -> RemoteTranscript | None:
        target = audio_path_override or (self.state.artifact.file_path if self.state.artifact else None)
        if target is None:
            self.state.error_message = "Record or select an audio file before submitting."
            return None

        self.state.is_uploading = True
        self.state.error_message = None
        try:
            _upload_res, transcript = self._uploader.upload_and_transcribe(
                patient_id=patient_id,
                audio_path=target,
                language_hint=language_hint,
            )
            return transcript
        except ClientError as exc:
            self.state.error_message = exc.message
            return None
        finally:
            self.state.is_uploading = False
