# API

Versioned HTTP contract for the Caresaar backend (`backend/caresaar_api`). The backend is the only holder of third-party credentials. Patient-specific routes require `Authorization: Bearer <token>` and authorization by patient/caregiver relationship.

## Standard Error Format

All error responses use a consistent JSON shape without leaking raw upstream secrets or stack traces:

```json
{
  "code": "validation_error",
  "message": "Human-readable safe error message",
  "diagnostic_id": "req-uuid-or-correlation-id",
  "details": {}
}
```

## Endpoints

| Method | Path | Purpose | Status |
|---|---|---|---|
| GET | `/health` | Liveness/readiness check without exposing secrets | Implemented (Phase 1) |
| POST | `/api/v1/patients` | Create patient profile owned by authenticated caller | Implemented (Phase 2) |
| POST | `/api/v1/consultations` | Create consultation metadata | Implemented (Phase 2) |
| POST | `/api/v1/consultations/:id/audio` | Upload audio securely (max 10 MB, WAV <= 60s sync limit) | Implemented (Phase 2) |
| POST | `/api/v1/consultations/:id/transcribe` | Start transcription via Google Cloud STT | Implemented (Phase 2) |
| GET | `/api/v1/consultations/:id/transcript` | Retrieve transcription result | Implemented (Phase 2) |
| PATCH | `/api/v1/consultations/:id/transcript` | Save user-corrected transcript | Implemented (Phase 2) |
| POST | `/api/v1/consultations/:id/extract` | Request structured extraction | Implemented (Phase 3) |
| GET | `/api/v1/consultations/:id/extraction` | Retrieve extracted candidate instructions | Implemented (Phase 3) |
| POST | `/api/v1/medications/search` | Search/enrich medication candidates | Implemented (Phase 4) |
| POST | `/api/v1/prescriptions/:id/confirm` | Confirm reviewed prescription/schedules | Implemented (Phase 3) |
| PATCH | `/api/v1/schedules/:id` | Auditable edit of confirmed medication schedule | Implemented (Phase 3) |
| GET | `/api/v1/patients/:id/schedule` | Retrieve cloud schedule | Implemented (Phase 5) |
| POST | `/api/v1/reminder-events` | Synchronize local reminder events/acknowledgements | Implemented (Phase 5) |
| GET | `/api/v1/patients/:id/reminder-events` | List synchronized reminder events for a patient | Implemented (Phase 5) |
| POST | `/api/v1/schedules/:id/tts` | Synthesize neutral reminder audio via Google Cloud TTS | Implemented (Phase 6) |
| POST | `/api/v1/caregivers` | Register or update primary family caregiver contact | Implemented (Phase 7) |
| GET | `/api/v1/patients/:id/caregiver` | Retrieve patient's primary caregiver contact | Implemented (Phase 7) |
| GET | `/api/v1/patients/:id/notifications` | Retrieve caregiver notification attempt statuses | Implemented (Phase 7) |
| POST | `/api/v1/caregivers/whatsapp-test` | Development-only test after authorization | Implemented (Phase 7) |
| GET/POST | `/api/v1/webhooks/whatsapp` | Meta WhatsApp webhook verification & delivery status callbacks | Implemented (Phase 7) |
