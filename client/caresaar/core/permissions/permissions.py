"""Explicit permission state models and honest user explanations."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class PermissionKind(str, Enum):
    MICROPHONE = "microphone"
    NOTIFICATIONS = "notifications"
    EXACT_ALARMS = "exact_alarms"


class PermissionStatus(str, Enum):
    GRANTED = "granted"
    DENIED = "denied"
    UNAVAILABLE = "unavailable"


@dataclass(frozen=True)
class PermissionCheckResult:
    kind: PermissionKind
    status: PermissionStatus
    explanation: str


def explain_permission_requirement(kind: PermissionKind, language: str = "en") -> str:
    """Explain why a permission is needed without promising guaranteed 24/7 execution."""
    if language == "hi":
        messages = {
            PermissionKind.MICROPHONE: (
                "डॉक्टर से बातचीत रिकॉर्ड करने के लिए माइक्रोफ़ोन की अनुमति आवश्यक है। "
                "रिकॉर्डिंग केवल आपके शुरू करने पर ही चलेगी।"
            ),
            PermissionKind.NOTIFICATIONS: (
                "दवाई के समय स्क्रीन पर रिमाइंडर दिखाने के लिए नोटिफ़िकेशन अनुमति आवश्यक है।"
            ),
            PermissionKind.EXACT_ALARMS: (
                "सही समय पर याद दिलाने के लिए सटीक अलार्म अनुमति सहायक है; "
                "इसके बिना फ़ोन की बैटरी सेटिंग समय को आगे-पीछे कर सकती है।"
            ),
        }
        return messages[kind]

    messages = {
        PermissionKind.MICROPHONE: (
            "Microphone access is needed only while you explicitly record a consultation."
        ),
        PermissionKind.NOTIFICATIONS: (
            "Notification permission is required to show medicine reminders when the app is closed."
        ),
        PermissionKind.EXACT_ALARMS: (
            "Exact-alarm permission helps deliver reminders on time. Without it, device battery "
            "optimization may delay reminders."
        ),
    }
    return messages[kind]
