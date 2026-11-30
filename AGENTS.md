# AGENTS.md — Repository Instructions for Codex and AI Coding Agents

These instructions apply to the entire repository. Read this file before planning, editing, or executing code. More specific `AGENTS.md` files in subdirectories may add constraints, but must not weaken the safety, privacy, or product rules below.

## 1. Product mission

Build an India-first AI Elderly Care Companion in Python. The product helps an elderly person and their family turn an explicitly recorded doctor-patient conversation into a reviewed care routine. It transcribes Hindi and English speech, extracts structured medical instructions, retrieves matching medication information and imagery, schedules reminders locally on the phone, announces reminders by voice, displays the relevant medicine card, records patient acknowledgement, and notifies a registered family caregiver through WhatsApp when a configured reminder remains unacknowledged.

The product supports care coordination and remembering instructions. It is not a diagnostic system, prescriber, emergency-response service, or replacement for a doctor or pharmacist.

## 2. Locked product decisions

Do not silently change these decisions. Propose an Architecture Decision Record (ADR) before changing one.

- **Primary client:** Python package `client/caresaar`. See `docs/ADR/0001-python-project-structure.md`.
- **Client UI:** Python modules under `client/caresaar/feature` and `client/caresaar/core/ui`.
- **Local persistence:** Python local database module in `client/caresaar/data/local`.
- **Background scheduling:** Python modules in `client/caresaar/scheduling`. Do not build the product around a permanently running AI process.
- **Conversation capture:** The user explicitly starts and stops a recording. No hidden, always-on, or passive microphone capture.
- **Languages:** Hindi and English. Mixed Hindi-English speech should be tested, but do not promise perfect code-switching recognition.
- **Speech recognition:** Google Cloud Speech-to-Text (STT), called through the backend.
- **AI extraction:** Configurable LLM provider behind a backend service interface. Never expose the LLM key in the client.
- **Speech output:** Google Cloud Text-to-Speech (TTS), with generated audio cached locally when possible. Android system TTS may be used as a documented fallback.
- **Backend:** Python + FastAPI in `backend/caresaar_api`.
- **Cloud data:** Supabase PostgreSQL. Local data is the execution source for already-approved reminders.
- **Medication enrichment:** Server-side search/retrieval for medication details and matching product/packaging images. Do not identify a medicine from an image alone.
- **Caregiver interaction:** WhatsApp notifications to one primary family caregiver for the MVP, through the Meta WhatsApp Business Platform / Cloud API.
- **Reminder confirmation:** Patient taps a clear on-screen acknowledgement button. Voice acknowledgement and automatic consumption detection are out of MVP scope.
- **Reminder output:** Phone notification, visual medicine information, and spoken announcement. Alexa is a future/premium integration, not part of the MVP.
- **Architecture style:** Hybrid. Cloud services handle transcription, LLM extraction, enrichment, TTS generation, and WhatsApp delivery. The phone stores approved schedules locally and executes reminders without requiring a network connection at reminder time.

## 3. MVP outcome: one complete vertical slice

The primary acceptance journey is:

1. A patient or caregiver creates/opens a patient profile and configures one caregiver contact.
2. The user explicitly starts and stops a consultation recording in the foreground.
3. The app securely uploads the recording to the backend.
4. Google STT returns a transcript in Hindi or English.
5. The user can inspect and correct the transcript.
6. The backend sends the transcript to the configured LLM and validates structured extraction output.
7. Extracted medicines, instructions, confidence, and source quotations are shown for review.
8. The app enriches medicines with verified details and matching image candidates where available.
9. The patient or caregiver edits and confirms each medicine and schedule. No unconfirmed schedule is activated.
10. Approved schedules are saved in the local database and synchronized with the backend.
11. The client schedules local reminders. A reminder can fire while the app is in the background or closed, subject to OS permissions and device restrictions.
12. The reminder shows the correct medicine details and image, speaks the instruction, and offers **Medicine Taken** and **Snooze** actions.
13. Acknowledgement is persisted locally immediately and synchronized when online.
14. An unacknowledged reminder follows a configurable retry/grace-period policy. The backend sends a WhatsApp template notification to the caregiver when escalation criteria are met.

Do not claim the journey is complete when only UI screens or mocked API responses exist. The real integration status must be visible.

## 4. Required engineering principles

### 4.1 Build in vertical slices

- Inspect the repository and existing code before editing.
- Use `/plan` for broad or multi-file work.
- Implement one testable phase at a time.
- Compile/build after each major phase, not only at the end.
- Prefer small, reviewable changes over large rewrites.
- Do not replace a working implementation or restructure the architecture without explaining why and getting approval when the change is material.
- Before adding a dependency, explain why the standard library or an existing dependency is insufficient.

### 4.2 No fake success

- Never return a successful response when an external API call failed.
- Never use fabricated transcription, LLM extraction, medicine lookup, TTS, or WhatsApp delivery as if it were real.
- Demo fixtures are allowed only when explicitly labelled `DEMO`, isolated from production paths, and selectable through a development configuration.
- Show honest states: `pending`, `processing`, `succeeded`, `failed`, `unavailable`, and `needs_review` where appropriate.
- WhatsApp API acceptance is not necessarily proof that a message was delivered/read. Store and display the precise status known from the API/webhook.

### 4.3 Medical safety

- The LLM must not diagnose, prescribe, change a prescription, invent a dose, infer a duration, or silently resolve ambiguous instructions.
- Preserve the original transcript and a source quotation for each extracted medical instruction.
- Missing or ambiguous name, strength, dosage, form, frequency, time, food instruction, or duration must remain missing/uncertain and be presented for human review.
- Patient/caregiver confirmation is mandatory before a medication schedule becomes active.
- Editing a confirmed schedule must create an auditable change; do not silently overwrite the source prescription.
- Do not recommend whether to take an extra dose, skip, double, stop, or alter medication. Refer the user to their clinician/pharmacist for such questions.
- A reminder that was not acknowledged is **unconfirmed**, not proof that medication was not taken.
- Medication images are illustrative aids, not evidence of identity. Match by text attributes such as name, strength, and dosage form; show source and confidence. If uncertain, show no image or label it as an unverified candidate.
- Do not present general web information as personalized medical instructions.

### 4.4 Consent, privacy, and security

- Recording must be manually initiated and clearly indicated. Provide a clear stop control. The user must obtain appropriate consent from other conversation participants.
- Do not record in the background or start recording from an alarm/notification.
- Do not log raw audio, full transcripts, access tokens, phone numbers, or sensitive health information unnecessarily.
- Keep secrets in backend environment variables or a proper secret manager. Never put Google service-account credentials, LLM keys, or WhatsApp tokens in the client, source control, build output, or client-visible configuration.
- Use HTTPS for network traffic and restrict upload types, sizes, and durations.
- Apply authentication and authorization so a patient/caregiver can access only the records they are permitted to see.
- Enable and test Supabase Row Level Security (RLS). A Supabase service-role key is backend-only.
- Minimize collected data. Define recording/transcript retention and deletion behavior. Do not retain recordings indefinitely by default.
- Use synthetic or consented test data during development and demonstrations.

### 4.5 Reminder reliability

- Do not promise unrestricted 24/7 execution. Operating-system permissions, notification settings, battery management, and device behavior affect delivery.
- Use the `client/caresaar/scheduling` package. Check relevant permissions and handle denial gracefully.
- Persist schedule data before scheduling alarms. Make scheduling idempotent and prevent duplicate alarms.
- Handle timezone changes, daylight-saving changes where applicable, device reboot, app update, schedule edits, cancellation, and disabled notifications.
- Re-schedule upcoming reminders after reboot/app update when permitted.
- The scheduled reminder must not require a live backend request to show the previously approved information or play cached audio.
- Avoid doing network requests or lengthy processing in a broadcast receiver. Hand off deferrable work to WorkManager.
- Explain the notification and exact-alarm permission requirements to the user rather than silently failing.

### 4.6 Data and API contracts

- Use typed models and schema validation at every external boundary.
- Keep a single documented source of truth for API request/response contracts.
- Store timestamps in UTC; retain the patient's IANA timezone (for example, `Asia/Kolkata`) and local wall-clock schedule information where needed.
- Use stable IDs (UUIDs or equivalent) and idempotency keys for retryable operations.
- Synchronize local acknowledgement events using an outbox/retry pattern so offline acknowledgements are not lost.
- Treat the local database as the immediate source for local reminder execution; treat Supabase as the cloud record/synchronization layer. Define conflict handling rather than blindly overwriting newer local state.

## 5. Recommended repository structure

Adapt to an existing repository if one already exists; do not duplicate a project that is already present.

```text
/
├── AGENTS.md
├── PRD.md
├── ARCHITECTURE.md
├── SKILLS.md
├── README.md
├── client/
│   ├── caresaar/
│   └── tests/
├── backend/
│   ├── caresaar_api/
│   │   ├── routes/
│   │   ├── controllers/
│   │   ├── services/
│   │   ├── repositories/
│   │   ├── middleware/
│   │   ├── schemas/
│   │   └── config/
│   └── tests/
├── supabase/
│   └── migrations/
├── docs/
│   ├── API.md
│   ├── SECURITY.md
│   └── ADR/
└── .env.example
```

Suggested client layers:

```text
client/caresaar/
├── core/            # permissions, networking, errors, common utilities
├── data/            # local database, DTOs, repositories, sync/outbox
├── domain/          # use cases and domain models
├── scheduling/      # alarms, receivers, boot recovery, reminder delivery
├── audio/           # recording, upload state, playback, TTS cache
├── feature/
│   ├── home/
│   ├── recording/
│   ├── transcript/
│   ├── prescriptionreview/
│   ├── medicines/
│   ├── reminders/
│   └── caregiver/
└── navigation/
```

## 6. Coding standards

### Client/Python

- Use type hints. Keep UI modules focused on rendering and user interaction; business rules belong in domain/use-case/repository layers.
- Request permissions at the point of need and explain why they are needed.
- Release recorder and player resources reliably.
- Use accessible text sizes, large touch targets, clear contrast, and content descriptions.
- Durable schedule and reminder data must be in the local database, not only in memory.
- Use stable reminder IDs so retries do not create duplicate notifications.

### Backend/Python

- Use type hints on public functions. Run a type checker in Foundation and after.
- Validate request bodies, query parameters, file metadata, and external service responses.
- Keep route/controller code thin; integrations belong in service adapters.
- Set timeouts and bounded retries for external services. Do not retry non-idempotent operations without an idempotency strategy.
- Return consistent error objects with safe user-facing messages and server-side diagnostic IDs.
- Use structured logs with sensitive fields redacted.
- Add rate limits and upload-size/type limits to public endpoints.

### Database

- Use migrations; do not rely on manual dashboard-only schema changes.
- Add foreign keys, uniqueness constraints, indexes, timestamps, and appropriate delete behavior.
- Scope all patient data by patient ID and authorized user relationship.
- Test RLS policies with both permitted and forbidden users.
- Preserve an audit trail for prescription confirmation and schedule edits.

## 7. Required environment variables

Maintain `.env.example` with names and descriptions only. Never include real values.

Expected backend configuration may include:

```dotenv
NODE_ENV=development
PORT=3000
PUBLIC_APP_ORIGIN=
SUPABASE_URL=
SUPABASE_ANON_KEY=
SUPABASE_SERVICE_ROLE_KEY=
GOOGLE_CLOUD_PROJECT_ID=
GOOGLE_APPLICATION_CREDENTIALS=
GOOGLE_STT_LANGUAGE_CODES=hi-IN,en-IN
GOOGLE_TTS_LANGUAGE_CODE=
LLM_PROVIDER=
LLM_API_KEY=
LLM_MODEL=
WHATSAPP_ACCESS_TOKEN=
WHATSAPP_PHONE_NUMBER_ID=
WHATSAPP_API_VERSION=
WHATSAPP_TEMPLATE_NAME=
WHATSAPP_TEMPLATE_LANGUAGE=en
MEDICINE_SEARCH_PROVIDER=
MEDICINE_SEARCH_API_KEY=
AUDIO_STORAGE_BUCKET=
```

Only include variables actually used by the implementation. Document their purpose, required status, and how to obtain them. The client must not receive backend service credentials.

## 8. Tests required for every relevant change

- Unit tests for extraction schema validation and schedule calculations.
- Backend integration tests with external services mocked at the adapter boundary; keep separate, opt-in tests for real credentials.
- Client unit tests for reminder state transitions, recurrence, timezone, snooze, and duplicate prevention.
- Instrumentation/manual tests on a physical device for recording, notification permission, exact alarms, background delivery, reboot recovery, audio playback, and acknowledgement.
- Security tests for authorization, RLS, upload validation, and secret exposure.
- End-to-end test for the complete primary journey.

Never say a test passed unless it was actually run. Report commands and results accurately.

## 9. Definition of done

A task is done only when:

1. Requirements and affected files are understood.
2. Implementation is complete and follows this file and `ARCHITECTURE.md`.
3. Validation/build/tests were run and results are reported.
4. Error, permission-denied, loading, and unavailable states are handled.
5. No secrets, patient data, fake success paths, or unsafe medical inference were introduced.
6. Relevant documentation and `.env.example` are updated.
7. The agent summarizes what changed, what was tested, what needs credentials/device verification, and any known limitations.

## 10. When requirements conflict

Priority order:

1. User safety, consent, privacy, and applicable platform policies.
2. The locked product decisions in this file.
3. `PRD.md` acceptance criteria.
4. `ARCHITECTURE.md` design decisions.
5. `SKILLS.md` implementation playbooks.
6. Convenience or implementation preference.

If a requirement is ambiguous, inspect the existing code and docs first. Ask one focused question only when an essential choice cannot reasonably be made. Otherwise choose the lowest-risk implementation, document the assumption, and continue.
