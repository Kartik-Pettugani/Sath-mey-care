"""Accessible Hindi and English UI string catalogs following medical safety terminology."""

from __future__ import annotations

from typing import Literal

Lang = Literal["en", "hi"]

STRINGS: dict[Lang, dict[str, str]] = {
    "en": {
        "app_title": "Caresaar Care Companion",
        "nav_onboarding": "Profile & Caregiver",
        "nav_home": "Home",
        "nav_recording": "Record Consultation",
        "nav_transcript": "Transcript",
        "nav_prescription_review": "Review Medicines",
        "nav_medicines": "My Medicines",
        "nav_reminder": "Medicine Reminder",
        "nav_caregiver": "Caregiver Alerts",
        "language_label": "Preferred Language",
        "patient_name_label": "Patient Name",
        "caregiver_name_label": "Primary Family Caregiver",
        "caregiver_phone_label": "Caregiver WhatsApp (+91...)",
        "caregiver_notice": (
            "Your primary caregiver will only receive a WhatsApp alert if a scheduled reminder "
            "remains unconfirmed after retries."
        ),
        "save_profile": "Save Profile",
        "profile_saved": "Profile saved locally.",
        "consent_banner": (
            "Please inform the doctor and obtain consent before starting a recording. "
            "Recording works only while you keep this screen open."
        ),
        "start_recording": "Start Recording",
        "stop_recording": "Stop Recording",
        "discard_recording": "Discard",
        "submit_recording": "Upload & Transcribe",
        "save_transcript": "Save Corrected Transcript",
        "retry_transcription": "Retry Transcription",
        "medicine_taken": "Medicine Taken",
        "snooze": "Snooze",
        "status_pending": "Pending",
        "status_acknowledged": "Acknowledged (Reported Taken)",
        "status_snoozed": "Snoozed",
        "status_unconfirmed": "Unconfirmed",
        "backend_check": "Check Backend Connection",
        "backend_offline": "Backend unreachable. Approved local reminders still work offline.",
        "safety_disclaimer": (
            "Caresaar helps remember doctor instructions. It does not diagnose, prescribe, "
            "or replace your doctor or pharmacist."
        ),
    },
    "hi": {
        "app_title": "केयरसार साथी",
        "nav_onboarding": "प्रोफ़ाइल और देखभालकर्ता",
        "nav_home": "मुख्य स्क्रीन",
        "nav_recording": "परामर्श रिकॉर्ड करें",
        "nav_transcript": "ट्रांसक्रिप्ट",
        "nav_prescription_review": "दवाई की समीक्षा",
        "nav_medicines": "मेरी दवाइयाँ",
        "nav_reminder": "दवाई रिमाइंडर",
        "nav_caregiver": "केयरगिवर अलर्ट",
        "language_label": "पसंदीदा भाषा",
        "patient_name_label": "मरीज़ का नाम",
        "caregiver_name_label": "मुख्य देखभालकर्ता (परिवार)",
        "caregiver_phone_label": "केयरगिवर व्हाट्सएप (+91...)",
        "caregiver_notice": (
            "जब कोई तय रिमाइंडर निर्धारित समय के बाद भी कन्फर्म नहीं होता है, तभी मुख्य देखभालकर्ता "
            "को व्हाट्सएप संदेश भेजा जाता है।"
        ),
        "save_profile": "प्रोफ़ाइल सहेजें",
        "profile_saved": "प्रोफ़ाइल फ़ोन में सुरक्षित हो गई।",
        "consent_banner": (
            "रिकॉर्डिंग शुरू करने से पहले कृपया डॉक्टर और उपस्थित लोगों की सहमति लें। "
            "रिकॉर्डिंग केवल इसी स्क्रीन के खुले रहने पर चलेगी।"
        ),
        "start_recording": "रिकॉर्डिंग शुरू करें",
        "stop_recording": "रिकॉर्डिंग रोकें",
        "discard_recording": "हटाएं",
        "submit_recording": "अपलोड करें और टेक्स्ट बनाएं",
        "save_transcript": "सुधारा हुआ टेक्स्ट सहेजें",
        "retry_transcription": "फिर से प्रयास करें",
        "medicine_taken": "दवाई ले ली",
        "snooze": "बाद में याद दिलाएं",
        "status_pending": "प्रतीक्षा में",
        "status_acknowledged": "कन्फर्म (दवाई लेने की पुष्टि)",
        "status_snoozed": "स्थगित (स्नूज़)",
        "status_unconfirmed": "पुष्टि नहीं हुई",
        "backend_check": "बैकएंड कनेक्शन जांचें",
        "backend_offline": "बैकएंड उपलब्ध नहीं है। पहले से सहेजे गए रिमाइंडर ऑफ़लाइन चलते रहेंगे।",
        "safety_disclaimer": (
            "केयरसार डॉक्टर के निर्देश याद रखने में मदद करता है। यह न तो जांच करता है और न ही "
            "डॉक्टर या फ़ार्मासिस्ट की सलाह का विकल्प है।"
        ),
    },
}


def get_strings(lang: str) -> dict[str, str]:
    """Return localized string dictionary, falling back cleanly to English."""
    return STRINGS["hi"] if lang == "hi" else STRINGS["en"]
