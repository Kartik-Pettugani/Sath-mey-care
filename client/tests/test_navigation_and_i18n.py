"""Tests for client navigation router, permissions, and bilingual strings."""

from __future__ import annotations

from caresaar.core.permissions.permissions import (
    PermissionKind,
    explain_permission_requirement,
)
from caresaar.core.ui.strings import get_strings
from caresaar.navigation.routes import ORDERED_ROUTES, Route, Router


def test_router_navigation_and_back_stack() -> None:
    router = Router()
    assert router.current == Route.HOME
    assert not router.can_go_back()

    router.navigate(Route.RECORDING)
    router.navigate(Route.TRANSCRIPT)
    assert router.current == Route.TRANSCRIPT
    assert router.can_go_back()

    assert router.go_back() == Route.RECORDING
    assert router.go_back() == Route.HOME
    assert len(ORDERED_ROUTES) == 8


def test_hindi_and_english_strings_and_permissions() -> None:
    en = get_strings("en")
    hi = get_strings("hi")
    assert en["medicine_taken"] == "Medicine Taken"
    assert hi["medicine_taken"] == "दवाई ले ली"
    assert set(en.keys()) == set(hi.keys())

    for kind in PermissionKind:
        assert explain_permission_requirement(kind, "en")
        assert explain_permission_requirement(kind, "hi")
