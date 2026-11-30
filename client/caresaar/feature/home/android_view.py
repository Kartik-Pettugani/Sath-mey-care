"""Accessible Android home and patient setup screens."""

from __future__ import annotations

import asyncio
import os
from pathlib import Path
from sqlite3 import Error as SQLiteError
from uuid import UUID

import flet as ft

from caresaar.core.error.errors import ClientError, ErrorKind
from caresaar.core.network.api_client import CaresaarApiClient
from caresaar.core.ui.strings import get_strings
from caresaar.core.ui.theme import DEFAULT_THEME
from caresaar.data.local.database import LocalDatabase
from caresaar.feature.home.presenter import HomePresenter, HomeSummary
from caresaar.feature.medicines.presenter import MedicinesPresenter
from caresaar.feature.onboarding.presenter import PatientSetupPresenter, load_backend_origin
from caresaar.feature.prescriptionreview.android_view import (
    REVIEW_ROUTE_PREFIX,
    PrescriptionReviewView,
    SchedulesSaved,
)
from caresaar.feature.prescriptionreview.presenter import PrescriptionReviewPresenter


async def show_home(page: ft.Page, *, on_schedules_saved: SchedulesSaved | None = None) -> None:
    theme = DEFAULT_THEME
    page.theme_mode = ft.ThemeMode.LIGHT
    page.theme = ft.Theme(color_scheme_seed=theme.accent)
    page.bgcolor = theme.bg_primary
    page.padding = 0

    origin = load_backend_origin()
    directory = os.getenv("FLET_APP_STORAGE_DATA")
    api = CaresaarApiClient(origin, timeout_seconds=15) if origin and directory else None
    setup = PatientSetupPresenter(api, Path(directory)) if api and directory else None
    language = "en"
    summary: HomeSummary | None = None
    setting_up = False
    creating_account = False
    busy = False
    feedback: str | None = None
    notice: str | None = None
    review_db: LocalDatabase | None = None
    review_view: PrescriptionReviewView | None = None
    review_id: str | None = None
    review_error = False
    content = ft.Column(
        spacing=20,
        scroll=ft.ScrollMode.AUTO,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
    )
    email = ft.TextField(keyboard_type=ft.KeyboardType.EMAIL, max_length=254)
    password = ft.TextField(password=True, can_reveal_password=True, max_length=256)
    confirm_password = ft.TextField(password=True, can_reveal_password=True, max_length=256)
    name = ft.TextField(max_length=120, capitalization=ft.TextCapitalization.WORDS)

    def render() -> None:
        strings = get_strings(language)
        title = strings["app_title"]
        page.title = title
        if review_view is not None:
            content.controls = [review_view.control]
            page.update()
            return
        content.controls = [
            ft.Text(title, size=28, weight=ft.FontWeight.BOLD, color=theme.fg_primary),
            ft.OutlinedButton(
                "हिन्दी" if language == "en" else "English",
                height=theme.button_min_height_px,
                disabled=busy,
                on_click=change_language,
            ),
        ]
        signed_in = bool(setup and setup.signed_in)
        if setting_up:
            if setup is None:
                message = "local_data_unavailable" if origin else "sign_in_unavailable"
                content.controls.append(ft.Text(strings[message], size=18, color=theme.error_fg))
            else:
                account_action = "create_account" if creating_account else "sign_in"
                heading = "set_up_profile" if signed_in else account_action
                content.controls.append(ft.Text(strings[heading], size=22, weight=ft.FontWeight.BOLD))
                email.label = strings["email_label"]
                password.label = strings["password_label"]
                confirm_password.label = strings["confirm_password"]
                name.label = strings["patient_name_label"]
                for field in (email, password, confirm_password, name):
                    field.disabled = busy
                content.controls.extend([name] if signed_in else [email, password])
                if creating_account and not signed_in:
                    content.controls.append(confirm_password)
                submit_label = "save_profile" if signed_in else account_action
                content.controls.append(
                    ft.FilledButton(
                        strings["working"] if busy else strings[submit_label],
                        height=theme.button_min_height_px,
                        disabled=busy,
                        on_click=submit,
                    )
                )
                if not signed_in:
                    switch_label = "back_to_sign_in" if creating_account else "create_account"
                    content.controls.append(
                        ft.OutlinedButton(
                            strings[switch_label],
                            height=theme.button_min_height_px,
                            disabled=busy,
                            on_click=switch_account_mode,
                        )
                    )
            if notice:
                content.controls.append(
                    ft.Semantics(content=ft.Text(strings[notice], size=18), live_region=True)
                )
            if feedback:
                content.controls.append(
                    ft.Semantics(
                        content=ft.Text(strings[feedback], size=18, color=theme.error_fg),
                        live_region=True,
                    )
                )
        else:
            profile = summary.patient if summary else None
            details: list[ft.Control] = [
                ft.Text(strings["nav_home"], size=22, weight=ft.FontWeight.BOLD),
                ft.Text(profile.display_name if profile else strings["no_local_profile"], size=18),
            ]
            if summary is not None:
                schedule_count = summary.active_schedule_count
                details.append(
                    ft.Text(
                        strings["local_schedule_count"].format(count=schedule_count)
                        if schedule_count
                        else strings["no_approved_schedules"],
                        size=18,
                        color=theme.fg_muted,
                    )
                )
            content.controls.append(
                ft.Container(
                    content=ft.Column(controls=details, spacing=12),
                    padding=20,
                    bgcolor=theme.bg_card,
                    border_radius=16,
                )
            )
            if review_error:
                content.controls.append(ft.Text(strings["local_data_unavailable"], size=18))
            if not signed_in:
                content.controls.append(
                    ft.FilledButton(
                        strings["set_up_profile"],
                        height=theme.button_min_height_px,
                        on_click=open_setup,
                    )
                )
        if signed_in or setting_up:
            content.controls.append(
                ft.OutlinedButton(
                    strings["sign_out" if signed_in else "back"],
                    height=theme.button_min_height_px,
                    disabled=busy,
                    on_click=back_or_sign_out,
                )
            )
        page.update()

    async def change_language() -> None:
        nonlocal language
        if not busy:
            language = "hi" if language == "en" else "en"
            render()

    async def schedules_saved(ids: tuple[str, ...]) -> None:
        nonlocal summary
        try:
            if on_schedules_saved is not None:
                await on_schedules_saved(ids)
        finally:
            if review_db is not None:
                summary = await asyncio.to_thread(HomePresenter(review_db).load_summary)

    async def review_back() -> None:
        apply_route("/")
        await page.push_route("/")

    def apply_route(route: str) -> None:
        nonlocal review_db, review_view, review_id, review_error
        if review_view is not None and review_view.busy:
            return
        consultation_id = None
        if route.startswith(REVIEW_ROUTE_PREFIX):
            try:
                consultation_id = str(UUID(route.removeprefix(REVIEW_ROUTE_PREFIX)))
            except ValueError:
                pass
        if review_view is not None and consultation_id == review_id:
            return
        if review_db is not None:
            review_db.close()
            review_db = None
        review_view = None
        review_id = None
        review_error = False
        patient = summary.patient if summary else None
        if consultation_id and setup and setup.signed_in and api and patient:
            try:
                review_db = setup.open_local_database()
            except (OSError, SQLiteError, ClientError):
                review_error = True
            else:
                review_id = consultation_id
                review_view = PrescriptionReviewView(
                    consultation_id, patient, language,
                    PrescriptionReviewPresenter(api, review_db), MedicinesPresenter(api),
                    review_back, schedules_saved,
                )
        render()

    async def route_changed(event: ft.RouteChangeEvent) -> None:
        apply_route(event.route)

    async def open_setup() -> None:
        nonlocal setting_up
        setting_up = True
        render()

    async def switch_account_mode() -> None:
        nonlocal creating_account, feedback, notice
        if busy:
            return
        creating_account = not creating_account
        password.value = ""
        confirm_password.value = ""
        feedback = None
        notice = None
        render()

    async def submit() -> None:
        nonlocal busy, creating_account, feedback, language, notice, setting_up, summary
        if busy or setup is None:
            return
        authenticating = not setup.signed_in
        signing_up = authenticating and creating_account
        email_value = (email.value or "").strip()
        password_value = password.value or ""
        name_value = (name.value or "").strip()
        if authenticating and ("@" not in email_value or not password_value):
            feedback = "enter_sign_in_details"
            render()
            return
        if signing_up and password_value != (confirm_password.value or ""):
            feedback = "passwords_do_not_match"
            render()
            return
        if not authenticating and not name_value:
            feedback = "enter_patient_name"
            render()
            return

        password.value = ""
        confirm_password.value = ""
        busy = True
        feedback = None
        notice = None
        render()
        try:
            if signing_up:
                summary = await asyncio.to_thread(setup.sign_up, email_value, password_value)
                creating_account = False
                if not setup.signed_in:
                    notice = "confirm_account_email"
            elif authenticating:
                summary = await asyncio.to_thread(setup.sign_in, email_value, password_value)
            else:
                summary = await asyncio.to_thread(setup.set_up_profile, name_value, language)
            if summary is not None and summary.patient is not None:
                language = summary.patient.preferred_language
                setting_up = False
        except ClientError as exc:
            feedback = "sign_up_failed" if signing_up else "profile_request_failed"
            if exc.kind == ErrorKind.NETWORK_UNAVAILABLE:
                feedback = "profile_network_unavailable"
            elif exc.kind == ErrorKind.UNAUTHORIZED:
                if not signing_up:
                    feedback = "sign_in_rejected" if authenticating else "sign_in_again"
                setup.sign_out()
                summary = None
        finally:
            busy = False
            apply_route(page.route)

    async def back_or_sign_out() -> None:
        nonlocal setting_up, creating_account, feedback, notice, summary
        if busy:
            return
        if setup is not None:
            setup.sign_out()
        email.value = ""
        password.value = ""
        confirm_password.value = ""
        name.value = ""
        setting_up = False
        creating_account = False
        feedback = None
        notice = None
        summary = None
        render()

    page.add(ft.SafeArea(content, expand=True, minimum_padding=24))
    page.on_route_change = route_changed
    apply_route(page.route)
