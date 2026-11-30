"""Typed navigation routes across all eight Caresaar screens."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Route(str, Enum):
    ONBOARDING = "onboarding"
    HOME = "home"
    RECORDING = "recording"
    TRANSCRIPT = "transcript"
    PRESCRIPTION_REVIEW = "prescription_review"
    MEDICINES = "medicines"
    REMINDER = "reminder"
    CAREGIVER = "caregiver"


ORDERED_ROUTES: tuple[Route, ...] = (
    Route.ONBOARDING,
    Route.HOME,
    Route.RECORDING,
    Route.TRANSCRIPT,
    Route.PRESCRIPTION_REVIEW,
    Route.MEDICINES,
    Route.REMINDER,
    Route.CAREGIVER,
)


@dataclass
class Router:
    """Simple deterministic screen navigation stack."""

    current: Route = Route.HOME
    _history: list[Route] | None = None

    def __post_init__(self) -> None:
        if self._history is None:
            self._history = []

    def navigate(self, target: Route) -> Route:
        if self._history is not None and target != self.current:
            self._history.append(self.current)
        self.current = target
        return self.current

    def go_back(self) -> Route:
        if self._history:
            self.current = self._history.pop()
        return self.current

    def can_go_back(self) -> bool:
        return bool(self._history)
