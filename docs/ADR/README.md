# Architecture decision records

Locked product decisions live in `AGENTS.md` and `ARCHITECTURE.md`. Do not change them in code without an ADR in this folder.

Record a new decision as `NNNN-short-title.md` with: status, context, decision, and consequences.

Accepted records:

- [0001-python-project-structure.md](0001-python-project-structure.md) — Python packages replace the Java source tree and the Node.js backend layout.
- [0002-client-ui-and-auth-foundation.md](0002-client-ui-and-auth-foundation.md) — Pure-Python SQLite/domain core, zero-dependency Tkinter Foundation shell, and Supabase JWT / dev-local auth boundary.
- [0003-android-foundation.md](0003-android-foundation.md) — Flet for Python UI and Android packaging.
