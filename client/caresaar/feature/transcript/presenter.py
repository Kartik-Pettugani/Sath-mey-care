"""UI presenter for transcript inspection, editing, and honest error/retry states."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from caresaar.core.error.errors import ClientError
from caresaar.core.network.api_client import CaresaarApiClient, RemoteTranscript


class TranscriptUiStatus(str, Enum):
    IDLE = "IDLE"
    LOADING = "LOADING"
    SUCCEEDED = "SUCCEEDED"
    EMPTY = "EMPTY"
    FAILED = "FAILED"
    UNAVAILABLE = "UNAVAILABLE"


@dataclass
class TranscriptScreenState:
    consultation_id: str | None = None
    status: TranscriptUiStatus = TranscriptUiStatus.IDLE
    transcript_text: str = ""
    detected_language: str | None = None
    edited_by_user: bool = False
    error_message: str | None = None


class TranscriptPresenter:
    """Loads, edits, and retries consultation transcripts before LLM extraction."""

    def __init__(self, api: CaresaarApiClient) -> None:
        self._api = api
        self.state = TranscriptScreenState()

    def apply_remote_transcript(self, remote: RemoteTranscript) -> TranscriptScreenState:
        self.state.consultation_id = remote.consultation_id
        self.state.detected_language = remote.detected_language
        self.state.edited_by_user = remote.edited_by_user
        self.state.error_message = remote.error_message

        if remote.transcription_status == "SUCCEEDED":
            text = (remote.transcript_text or "").strip()
            self.state.transcript_text = text
            self.state.status = TranscriptUiStatus.SUCCEEDED if text else TranscriptUiStatus.EMPTY
        elif remote.transcription_status == "UNAVAILABLE":
            self.state.status = TranscriptUiStatus.UNAVAILABLE
        elif remote.transcription_status == "FAILED":
            self.state.status = TranscriptUiStatus.FAILED
        else:
            self.state.status = TranscriptUiStatus.LOADING
        return self.state

    def refresh(self, consultation_id: str) -> TranscriptScreenState:
        self.state.status = TranscriptUiStatus.LOADING
        self.state.error_message = None
        try:
            remote = self._api.get_transcript(consultation_id)
            return self.apply_remote_transcript(remote)
        except ClientError as exc:
            self.state.status = (
                TranscriptUiStatus.UNAVAILABLE
                if exc.kind.value in ("network_unavailable", "unavailable")
                else TranscriptUiStatus.FAILED
            )
            self.state.error_message = exc.message
            return self.state

    def retry_transcription(self, consultation_id: str) -> TranscriptScreenState:
        self.state.status = TranscriptUiStatus.LOADING
        self.state.error_message = None
        try:
            remote = self._api.transcribe_consultation(consultation_id)
            return self.apply_remote_transcript(remote)
        except ClientError as exc:
            self.state.status = (
                TranscriptUiStatus.UNAVAILABLE
                if exc.kind.value in ("network_unavailable", "unavailable")
                else TranscriptUiStatus.FAILED
            )
            self.state.error_message = exc.message
            return self.state

    def save_edited_transcript(self, consultation_id: str, edited_text: str) -> TranscriptScreenState:
        cleaned = edited_text.strip()
        if not cleaned:
            self.state.error_message = "Transcript cannot be empty."
            return self.state
        try:
            remote = self._api.update_transcript(consultation_id, cleaned)
            return self.apply_remote_transcript(remote)
        except ClientError as exc:
            self.state.error_message = exc.message
            return self.state
