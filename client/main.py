"""Flet entry point for the Caresaar Android app."""

import flet as ft

from caresaar.feature.home.android_view import show_home

if __name__ == "__main__":
    ft.run(show_home)
