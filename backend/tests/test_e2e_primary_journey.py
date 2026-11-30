"""End-to-end tests exercising the full primary Caresaar journey across client and backend."""

from __future__ import annotations

import base64
import struct
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx
from caresaar.audio.playback.player import OfflineReminderAudioManager, PlaybackSource
from caresaar.audio.recording.recorder import ForegroundAudioRecorder
from caresaar.audio.upload.uploader import ConsultationUploadCoordinator
from caresaar.core.network.api_client import CaresaarApiClient
from caresaar.data.local.database import LocalDatabase
from caresaar.domain.model.models import PatientProfile, ReminderStatus
from caresaar.feature.caregiver.presenter import CaregiverPresenter
from caresaar.feature.medicines.presenter import MedicinesPresenter
from caresaar.feature.prescriptionreview.presenter import (
    CandidateDecision,
    PrescriptionReviewPresenter,
)
from caresaar.feature.recording.presenter import RecordingPresenter
from caresaar.feature.reminders.presenter import ReminderExperiencePresenter
from caresaar.feature.transcript.presenter import TranscriptPresenter
from caresaar.scheduling.alarm.scheduler import InMemoryAlarmBackend, LocalAlarmCoordinator
from caresaar.scheduling.worker.sync_worker import ReminderSyncWorker
from fastapi.testclient import TestClient

from caresaar_api.app import create_app
from caresaar_api.config.settings import Settings
from caresaar_api.repositories.consultation_repo import BackendStateRepository
from caresaar_api.services.extraction.llm_adapter import ExtractionInput, RawExtractionResult
from caresaar_api.services.notifications.whatsapp_adapter import WhatsAppCloudAdapter
from caresaar_api.services.speech.google_tts_adapter import GoogleTtsAdapter
from caresaar_api.services.storage.audio_storage import PrivateAudioStorage
from caresaar_api.services.transcription.google_stt_adapter import GoogleSttAdapter


class _FakeMic:
    def start(self, sample_rate_hz: int, channels: int) -> None:
        pass

    def read_pcm_frames(self) -> bytes:
        return struct.pack("<" + "h" * 1600, *([50] * 1600))

    def stop_and_release(self) -> None:
        pass


class _FakePlayback:
    def __init__(self) -> None:
        self.played: list[Path] = []

    def play_file(self, path: Path) -> None:
        self.played.append(path)

    def speak_system_tts(self, text: str, language: str) -> bool:
        return False

    def stop_and_release(self) -> None:
        pass


class _E2ELlm:
    async def extract(self, data: ExtractionInput) -> RawExtractionResult:
        return RawExtractionResult(
            raw_payload={
                "schema_version": "1.0",
                "language": "hi-IN",
                "medications": [
                    {
                        "name": "Metformin",
                        "strength": "500 mg",
                        "formulation": "tablet",
                        "dose_instruction": "1 tablet",
                        "frequency": "once_daily",
                        "times": ["20:30"],
                        "food_instruction": "after_food",
                        "duration_days": None,
                        "source_quotes": ["Metformin 500 mg tablet raat ko khane ke baad"],
                        "confidence": 0.93,
                        "needs_review": True,
                        "missing_fields": ["duration_days"],
                    }
                ],
                "appointments": [],
                "tests": [],
                "lifestyle_instructions": [],
                "global_warnings": [],
            },
            provider_name="gemini",
            model_name="gemini-2.5-flash",
        )


class _TestClientBridgeTransport(httpx.BaseTransport):
    """Bridges synchronous client `CaresaarApiClient` directly to FastAPI `TestClient`."""

    def __init__(self, test_client: TestClient) -> None:
        self._tc = test_client

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        body_bytes = request.read()
        resp = self._tc.request(
            method=request.method,
            url=str(request.url.raw_path.decode("ascii")),
            headers=dict(request.headers),
            content=body_bytes,
        )
        return httpx.Response(
            status_code=resp.status_code,
            headers=resp.headers,
            content=resp.content,
        )


def test_full_end_to_end_journey_ack_and_unconfirmed_escalation(tmp_path: Path) -> None:
    wa_requests: list[bytes] = []

    def stt_handler(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "results": [
                    {
                        "languageCode": "hi-IN",
                        "alternatives": [
                            {"transcript": "Metformin 500 mg raat ko khane ke baad."}
                        ],
                    }
                ]
            },
        )

    def tts_handler(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={"audioContent": base64.b64encode(b"ID3-MP3-CLIP").decode("ascii")},
        )

    def wa_handler(req: httpx.Request) -> httpx.Response:
        wa_requests.append(req.content)
        return httpx.Response(200, json={"messages": [{"id": "wamid.E2E1"}]})

    settings = Settings(
        app_env="development",
        auth_mode="dev_local",
        google_cloud_project_id="synthetic-gcp-project",
        medicine_search_provider="DEMO",
        whatsapp_access_token="tok",
        whatsapp_phone_number_id="12345",
        whatsapp_template_name="care_unconfirmed",
    )
    app = create_app(
        settings=settings,
        repo=BackendStateRepository(tmp_path / "backend.db"),
        audio_storage=PrivateAudioStorage(tmp_path / "audio"),
        stt_provider=GoogleSttAdapter(
            settings, transport=httpx.MockTransport(stt_handler), access_token_override="t"
        ),
        llm_provider=_E2ELlm(),
        tts_provider=GoogleTtsAdapter(
            settings, transport=httpx.MockTransport(tts_handler), access_token_override="t"
        ),
        whatsapp_provider=WhatsAppCloudAdapter(
            settings, transport=httpx.MockTransport(wa_handler)
        ),
    )

    tc = TestClient(app)
    api = CaresaarApiClient(
        base_url="http://testserver",
        bearer_token="dev:e2e-user-1",
        transport=_TestClientBridgeTransport(tc),
    )
    db = LocalDatabase(tmp_path / "client.db")

    try:
        # 1. Create patient + primary caregiver
        remote_patient = api.create_patient("Ramesh Sharma", "hi", "Asia/Kolkata")
        db.upsert_patient(
            PatientProfile(
                id=remote_patient.id,
                display_name=remote_patient.display_name,
                preferred_language="hi",
                timezone="Asia/Kolkata",
            )
        )
        cg_presenter = CaregiverPresenter(db, api)
        cg_state = cg_presenter.save_primary_caregiver(
            patient_id=remote_patient.id,
            display_name="Ananya Sharma",
            phone_e164="+919876543210",
        )
        assert cg_state.error_message is None

        # 2. Explicit foreground recording + upload + STT
        recorder = ForegroundAudioRecorder(tmp_path / "rec", capture_source=_FakeMic())
        uploader = ConsultationUploadCoordinator(api)
        rec_presenter = RecordingPresenter(recorder, uploader)
        rec_presenter.state.mic_permission_granted = True
        rec_presenter.state.consent_confirmed = True
        rec_presenter.start(foreground_active=True)
        recorder.capture_step()
        rec_presenter.stop()
        transcript = rec_presenter.submit_recording(remote_patient.id, "hi-IN")
        assert transcript is not None

        # 3. Edit transcript before extraction
        tr_presenter = TranscriptPresenter(api)
        tr_presenter.apply_remote_transcript(transcript)
        edited = tr_presenter.save_edited_transcript(
            transcript.consultation_id,
            "Metformin 500 mg tablet raat ko khane ke baad leni hai.",
        )
        assert edited.edited_by_user is True

        # 4. Extract + enrich + human review & confirm
        rev_presenter = PrescriptionReviewPresenter(api, db)
        rev_state = rev_presenter.run_extraction(transcript.consultation_id)
        assert len(rev_state.candidates) == 1
        assert rev_state.candidates[0].needs_review is True

        med_presenter = MedicinesPresenter(api)
        med_search = med_presenter.search("Metformin", "500 mg", "tablet")
        assert med_search.is_demo is True
        assert len(med_search.candidates) == 1

        cand_id = rev_state.candidates[0].id
        rev_presenter.edit_candidate(cand_id, decision=CandidateDecision.ACCEPTED)
        confirm_res = rev_presenter.confirm_and_activate(confirmed_by="Ananya Sharma")
        assert confirm_res is not None
        sched_id = confirm_res.schedules[0].id

        # 5. Schedule 2 days of local alarms + prefetch offline TTS
        alarms = LocalAlarmCoordinator(db, InMemoryAlarmBackend())
        start_utc = datetime(2026, 11, 30, 12, 0, tzinfo=UTC)
        events = alarms.schedule_for_patient(remote_patient.id, from_utc=start_utc, horizon_days=2)
        assert len(events) == 2

        playback = _FakePlayback()
        audio_mgr = OfflineReminderAudioManager(db, tmp_path / "tts", playback_backend=playback)
        cached_file = audio_mgr.prefetch_schedule_audio(
            api,
            schedule_id=sched_id,
            local_time="20:30",
            language="hi-IN",
        )
        assert cached_file is not None

        # 6. Fire Day 1 reminder offline -> play cached TTS -> tap Medicine Taken -> sync
        rem_presenter = ReminderExperiencePresenter(db, audio_mgr)
        card = rem_presenter.open_due_reminder(events[0].id, language="hi", autoplay=True)
        assert card is not None
        assert card.playback.source == PlaybackSource.CACHED_CLOUD_TTS
        acked = rem_presenter.mark_medicine_taken(events[0].id, at_utc=events[0].scheduled_at_utc)
        assert acked.status == ReminderStatus.ACKNOWLEDGED

        worker = ReminderSyncWorker(db, api)
        sync1 = worker.sync_pending()
        assert sync1.synced == 1
        assert len(wa_requests) == 0

        # 7. Day 2 stays unacknowledged past grace -> UNCONFIRMED -> sync triggers 1 WhatsApp alert
        overdue = worker.evaluate_overdue_events(
            remote_patient.id,
            now_utc=events[1].scheduled_at_utc + timedelta(minutes=60),
        )
        assert len(overdue) == 1
        assert overdue[0].status == ReminderStatus.UNCONFIRMED

        sync2 = worker.sync_pending()
        assert sync2.synced == 1
        assert len(wa_requests) == 1

        notifs = cg_presenter.refresh_notifications(remote_patient.id).attempts
        assert len(notifs) == 1
        assert notifs[0].request_status == "ACCEPTED"
        assert notifs[0].delivery_status is None
    finally:
        db.close()
