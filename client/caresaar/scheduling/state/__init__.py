"""Scheduling state machine exports."""

from caresaar.scheduling.state.state_machine import (
    EscalationPolicy,
    is_eligible_for_unconfirmed_escalation,
    validate_transition,
)

__all__ = [
    "EscalationPolicy",
    "is_eligible_for_unconfirmed_escalation",
    "validate_transition",
]
