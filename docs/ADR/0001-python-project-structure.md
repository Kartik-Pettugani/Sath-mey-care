# 0001 — Python project structure

**Status:** Accepted  
**Date:** 2026-11-29

## Context

The first scaffold used an Android Java source set at `android/app/src/main/java/com/caresaar/companion` and a Node.js/TypeScript layout at `backend/src`. The project owner asked to change the entire structure from Java to Python.

## Decision

- Client code lives in the Python package `client/caresaar`, with the same layers: `app`, `core`, `data`, `domain`, `audio`, `scheduling`, `feature`, and `navigation`.
- API code lives in the Python package `backend/caresaar_api`, with `config`, `routes`, `controllers`, `middleware`, `schemas`, `services`, `repositories`, `jobs`, and `utils`.
- The HTTP framework for the API is FastAPI.
- Tests live in `client/tests` and `backend/tests`.
- The Java source tree and the Node.js/TypeScript backend layout are removed.
- Product behavior in `PRD.md` stays in force: explicit recording, Hindi and English, human confirmation before a schedule is active, local reminders, acknowledgement, and one WhatsApp caregiver. Later phases implement that behavior in these Python packages.

## Consequences

- Foundation builds a Python client shell and a FastAPI `/health` endpoint.
- There is no `com.caresaar.companion` Android application id in this tree.
- Secrets stay in backend environment variables. The client package must not contain provider credentials.
