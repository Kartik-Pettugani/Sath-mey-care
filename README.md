# Caresaar — AI Elderly Care Companion

India-first care companion that turns an explicitly recorded doctor visit into a reviewed medicine routine. The client reminds the patient with a visual card and a spoken announcement, stores acknowledgement locally in SQLite, and asks the backend to WhatsApp one family caregiver when a reminder stays unacknowledged. Cloud services handle transcription, extraction, medicine lookup, speech synthesis, and WhatsApp. Already-approved reminders run from local data without a network connection at reminder time.

## Canonical instructions

- [AGENTS.md](AGENTS.md) — locked product decisions and engineering rules
- [PRD.md](PRD.md) — requirements, acceptance criteria, and safety rules
- [ARCHITECTURE.md](ARCHITECTURE.md) — architecture, data model, APIs, and reliability
- [SKILLS.md](SKILLS.md) — implementation playbooks and phased prompts
- [RESEARCH.md](RESEARCH.md) — Indian medication intelligence APIs & data licensing research
- [docs/ADR/0001-python-project-structure.md](docs/ADR/0001-python-project-structure.md) — Python project structure decision
- [docs/ADR/0002-client-ui-and-auth-foundation.md](docs/ADR/0002-client-ui-and-auth-foundation.md) — Local SQLite core, Foundation shell, and auth decision
- [docs/API.md](docs/API.md) — versioned backend API contract
- [docs/SECURITY.md](docs/SECURITY.md) — security, privacy, and consent review checklist

## Local setup & verification

Requires Python 3.11+ (verified on Python 3.13.1). Keep backend secrets in a local `.env` copied from `.env.example` (never commit `.env` or service-account JSONs).

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e "./backend[dev]" -e "./client[dev]"
```

On Linux/macOS, use `.venv/bin/python -m pip install -e "./backend[dev]" -e "./client[dev]"` (and install `python3-tk` if launching the Tkinter desktop shell).

Run tests, linting, and type checks:

```powershell
.\.venv\Scripts\python.exe -m pytest backend/tests client/tests -v
.\.venv\Scripts\ruff.exe check backend client
.\.venv\Scripts\mypy.exe backend/caresaar_api client/caresaar
```

Run the FastAPI backend (stores runtime SQLite/private audio under `.caresaar_data/`):

```powershell
.\.venv\Scripts\python.exe -m uvicorn caresaar_api.server:app --host 127.0.0.1 --port 8000
```

Run the desktop client shell:

```powershell
.\.venv\Scripts\python.exe -m caresaar.app.shell
```

## Database migrations

Supabase PostgreSQL migrations live in [supabase/migrations/0001_initial_schema.sql](supabase/migrations/0001_initial_schema.sql) and include Row Level Security (RLS) policies scoping records to the owning patient user or linked caregiver user. Apply this SQL file in your Supabase SQL Editor before enabling `AUTH_MODE=supabase` or cloud sync.

## Known MVP boundaries & pending external verifications

- **Medication data ([RESEARCH.md](RESEARCH.md)):** ABDM Drug Registry adapter returns `not_configured` until official sandbox credentials/OpenAPI spec are obtained (`MEDICINE_SEARCH_API_KEY`); `MEDICINE_SEARCH_PROVIDER=DEMO` provides explicitly labelled development fixtures only.
- **WhatsApp Cloud API:** `WHATSAPP_ACCESS_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_TEMPLATE_NAME`, and `WHATSAPP_WEBHOOK_VERIFY_TOKEN` remain unset in `.env` until Meta WhatsApp Business Cloud API is connected; delivery confirmation relies on Meta webhook callbacks (`/api/v1/webhooks/whatsapp`).
- **Supabase JWT Auth:** `SUPABASE_JWT_SECRET` is required in `.env` before switching `AUTH_MODE=supabase` in staging/production.
- **Mobile hardware/OS delivery:** Physical Android device verification (native microphone capture, `AlarmManager`, notification/exact-alarm permissions, Doze/reboot recovery) is not covered by desktop Python runs.
