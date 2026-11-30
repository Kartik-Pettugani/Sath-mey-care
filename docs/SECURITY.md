# Security, privacy, and consent

Checklist from SK-13. Items checked below reflect verified implementation and automated checks; deployment/device items remain explicitly unchecked until verified on target environments.

- [x] Recording is explicit, foreground, visible, and stoppable (`ForegroundAudioRecorder` blocks background starts and releases capture on stop/discard/error).
- [x] Consent reminder exists for conversation participants (`RecordingPresenter` and localized `consent_banner` enforce consent confirmation).
- [x] Raw audio stored privately and retention/deletion is documented (`PrivateAudioStorage` sets 24h `retention_delete_at` and supports deletion; `purge_expired_recordings` in `backend/caresaar_api/jobs/retention.py` is implemented and tested, with scheduled background execution pending production deployment).
- [ ] HTTPS used for network traffic (CORS and production auth guards enforced; TLS termination verified when deployed behind HTTPS host).
- [x] External credentials are backend-only (verified by `test_no_secrets_committed_in_source_or_env_example` and `Settings` `repr=False`).
- [x] `.env` and service-account files are gitignored (`.gitignore` covers `.env`, `.env.*`, `*credentials*.json`, `*service-account*.json`, audio files).
- [ ] Supabase RLS enabled and tested (RLS policies defined in `supabase/migrations/0001_initial_schema.sql`; live execution against Supabase PostgreSQL pending migration apply & user-JWT RLS test).
- [x] Patient/caregiver relationship authorization is enforced (`BackendStateRepository.assert_patient_access` verified by `test_all_patient_routes_reject_unauthenticated_and_cross_patient_access`).
- [x] Upload file size/type/duration limits exist (`validate_uploaded_audio` enforces 10 MB, MIME/extension allowlist, and 60s WAV sync limit).
- [x] Logs redact transcripts, audio, phone numbers, and secrets (`JsonRedactingFormatter` verified by `test_logging_redaction.py`).
- [x] Error messages do not leak provider payloads or secrets (`register_exception_handlers` verified by `test_health.py`).
- [x] Audit trail exists for prescription confirmation and schedule edits (`audit_events` table verified by `test_extraction_and_review.py`).
- [x] No sensitive test data is used without authorization (all unit/integration tests use synthetic data).

Acknowledgement means the patient tapped **Medicine Taken**. It is not proof that a dose was swallowed. An unacknowledged reminder is **unconfirmed**, not a confirmed missed dose.
