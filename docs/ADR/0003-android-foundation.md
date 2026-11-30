# 0003 — Android foundation

**Status:** Accepted for the Android foundation

## Context

Caresaar needs an installable Android client. The existing Python domain and SQLite packages are independent of the Tkinter desktop shell. Python's standard library has no Android UI or APK packager.

## Decision

Use Flet to render the Android UI from Python and package the existing `client/caresaar` code with an embedded Python runtime. Keep the Android entry point in `client/main.py` and the screen in `client/caresaar/feature/home`. The home screen reads from `LocalDatabase` through `HomePresenter` using Android app-private storage. The first APK targets ARM64 phones and uses the application ID `org.caresaar.companion`.

## Consequences

- Building the APK requires Flet's Flutter, Java, and Android SDK toolchain.
- The Android package includes the existing SQLite domain code and Hindi/English string catalog.
- Microphone capture, Android notification and alarm delivery, background sync, and audio playback still need platform integrations and physical-device tests.
