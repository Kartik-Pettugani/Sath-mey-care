"""Accessible Hindi and English UI string catalogs following medical safety terminology."""

from __future__ import annotations

from typing import Literal

Lang = Literal["en", "hi"]

STRINGS: dict[Lang, dict[str, str]] = {
    "en": {
        "app_title": "Caresaar Care Companion",
        "app_name": "Caresaar",
        "care_routine": "Your care routine",
        "medicine_schedules": "Medicine schedules",
        "nav_onboarding": "Profile & Caregiver",
        "nav_home": "Home",
        "nav_recording": "Record Consultation",
        "nav_transcript": "Transcript",
        "nav_prescription_review": "Review Medicines",
        "nav_medicines": "My Medicines",
        "nav_reminder": "Medicine Reminder",
        "nav_caregiver": "Caregiver Alerts",
        "no_local_profile": "Sign in to see your care routine.",
        "no_approved_schedules": "No approved medicine schedules saved on this phone.",
        "local_schedule_count": "Approved schedules on this phone: {count}",
        "local_data_unavailable": "Caresaar could not open the data on this phone.",
        "retry": "Try again",
        "set_up_profile": "Set up profile",
        "sign_in": "Sign in",
        "create_account": "Create account",
        "back_to_sign_in": "Back to sign in",
        "confirm_password": "Confirm password",
        "passwords_do_not_match": "Enter the same password in both fields.",
        "confirm_account_email": "Check your email for a confirmation link, then return here and sign in.",
        "sign_up_failed": "Could not create the account. Check your email and password or try again later.",
        "sign_out": "Sign out",
        "back": "Back",
        "email_label": "Email address",
        "password_label": "Password",
        "working": "Please wait…",
        "sign_in_unavailable": "Sign-in needs a configured Caresaar server.",
        "enter_sign_in_details": "Enter your email address and password.",
        "enter_patient_name": "Enter the patient's name.",
        "sign_in_rejected": "Check your email and password and verify your account email.",
        "sign_in_again": "Your session ended. Please sign in again.",
        "profile_request_failed": "Could not finish setup. Please try again.",
        "profile_network_unavailable": "Could not reach Caresaar. Check your internet connection.",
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
        "app_name": "केयरसार",
        "care_routine": "आपकी देखभाल की दिनचर्या",
        "medicine_schedules": "दवा की समय-सारणी",
        "nav_onboarding": "प्रोफ़ाइल और देखभालकर्ता",
        "nav_home": "मुख्य स्क्रीन",
        "nav_recording": "परामर्श रिकॉर्ड करें",
        "nav_transcript": "ट्रांसक्रिप्ट",
        "nav_prescription_review": "दवाई की समीक्षा",
        "nav_medicines": "मेरी दवाइयाँ",
        "nav_reminder": "दवाई रिमाइंडर",
        "nav_caregiver": "केयरगिवर अलर्ट",
        "no_local_profile": "अपनी देखभाल की दिनचर्या देखने के लिए साइन इन करें।",
        "no_approved_schedules": "इस फ़ोन पर दवा लेने का कोई स्वीकृत समय सहेजा नहीं गया है।",
        "local_schedule_count": "इस फ़ोन पर स्वीकृत दवा अनुसूचियाँ: {count}",
        "local_data_unavailable": "केयरसार इस फ़ोन पर सहेजी गई जानकारी नहीं खोल सका।",
        "retry": "फिर से कोशिश करें",
        "set_up_profile": "प्रोफ़ाइल बनाएँ",
        "sign_in": "साइन इन करें",
        "create_account": "खाता बनाएँ",
        "back_to_sign_in": "साइन इन पर वापस जाएँ",
        "confirm_password": "पासवर्ड दोबारा डालें",
        "passwords_do_not_match": "दोनों जगह एक ही पासवर्ड डालें।",
        "confirm_account_email": "पुष्टि के लिंक के लिए अपना ईमेल देखें, फिर यहाँ लौटकर साइन इन करें।",
        "sign_up_failed": "खाता नहीं बन सका। ईमेल और पासवर्ड जाँचें या बाद में फिर कोशिश करें।",
        "sign_out": "साइन आउट करें",
        "back": "वापस",
        "email_label": "ईमेल पता",
        "password_label": "पासवर्ड",
        "working": "कृपया प्रतीक्षा करें…",
        "sign_in_unavailable": "साइन इन के लिए केयरसार सर्वर सेट करना होगा।",
        "enter_sign_in_details": "अपना ईमेल पता और पासवर्ड डालें।",
        "enter_patient_name": "मरीज़ का नाम डालें।",
        "sign_in_rejected": "अपना ईमेल और पासवर्ड जाँचें और ईमेल की पुष्टि करें।",
        "sign_in_again": "सत्र समाप्त हो गया है। फिर से साइन इन करें।",
        "profile_request_failed": "प्रोफ़ाइल सेटअप पूरा नहीं हो सका। फिर से कोशिश करें।",
        "profile_network_unavailable": "केयरसार से संपर्क नहीं हो सका। इंटरनेट कनेक्शन जाँचें।",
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
