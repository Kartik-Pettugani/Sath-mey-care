"""Accessible visual theme constants tailored for elderly readability."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class AccessibleTheme:
    """High-contrast, large-target UI constants."""

    bg_primary: str = "#F8FAFC"
    bg_card: str = "#FFFFFF"
    bg_sidebar: str = "#E2E8F0"
    fg_primary: str = "#0F172A"
    fg_muted: str = "#334155"
    accent: str = "#0F766E"
    accent_fg: str = "#FFFFFF"
    warning_bg: str = "#FEF3C7"
    warning_fg: str = "#92400E"
    error_bg: str = "#FEE2E2"
    error_fg: str = "#991B1B"
    success_bg: str = "#DCFCE7"
    success_fg: str = "#166534"

    font_family: str = "Segoe UI"
    font_size_title: int = 22
    font_size_heading: int = 18
    font_size_body: int = 15
    font_size_button: int = 15
    button_min_height_px: int = 48


DEFAULT_THEME = AccessibleTheme()
