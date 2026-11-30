# 0002 — Python Client UI Shell, Local Store, and Auth Foundation

**Status:** Accepted (Phase 1 baseline)  
**Date:** 2026-11-29

## Context

`0001-python-project-structure.md` replaced the Java Android and Node.js backend layouts with `client/caresaar` and `backend/caresaar_api`, while `PRD.md` and `ARCHITECTURE.md` still refer to Android `Room`, `AlarmManager`, and `WorkManager`, and `docs/API.md` has not yet pinned an authentication mechanism.

## Decision

1. **Pure-Python offline core (`client/caresaar`):** Keep `domain`, `data/local` (Python stdlib `sqlite3`), `data/sync` (transactional outbox), and `scheduling/state` independent of any GUI toolkit so business rules, medical safety checks, and offline persistence run and pass tests on any Python 3.11+ environment.
2. **Zero-dependency Foundation UI shell:** Start `client/caresaar/feature` and `client/caresaar/core/ui` with typed view-state presenters and a stdlib `tkinter` accessible shell for local verification on Windows without adding heavy mobile build toolchains prematurely. Mobile packaging (e.g., Flet/Flutter or platform bridges for Android notifications, `MediaRecorder`, and `AlarmManager`) can bind to these view-models and platform interfaces without rewriting domain or persistence layers.
3. **Authentication boundary (`backend/caresaar_api/middleware/auth.py`):** Support Supabase Auth JWT validation (`AUTH_MODE=supabase`) as the production/staging mechanism alongside an explicit `AUTH_MODE=dev_local` development guard (rejected if `APP_ENV=production`) so endpoints can enforce patient/caregiver scoping from Phase 1 onward.

## Consequences

- Phase 1 builds and passes unit/integration tests with zero third-party credentials or unverified mocks.
- Physical Android device verification (microphone hardware, `AlarmManager`, `BOOT_COMPLETED`, battery optimization) remains explicitly required before claiming Android field readiness.
