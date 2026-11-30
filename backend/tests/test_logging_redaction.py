"""Tests for log redaction of secrets, transcripts, and phone numbers."""

from __future__ import annotations

import json
import logging

from caresaar_api.utils.logging import REDACTED, JsonRedactingFormatter, redact_text, redact_value


def test_redact_text_masks_phones_and_bearer_tokens() -> None:
    raw = "Sending alert to +919876543210 with Bearer abc.def.ghi"
    sanitized = redact_text(raw)
    assert "+919876543210" not in sanitized
    assert "abc.def.ghi" not in sanitized
    assert REDACTED in sanitized


def test_redact_value_masks_sensitive_keys() -> None:
    payload = {
        "patient_id": "p-123",
        "transcript_text": "patient medical conversation",
        "whatsapp_access_token": "tok-secret",
        "nested": {"phone_e164": "+919811112222"},
    }
    redacted = redact_value("extra", payload)
    assert redacted["patient_id"] == "p-123"
    assert redacted["transcript_text"] == REDACTED
    assert redacted["whatsapp_access_token"] == REDACTED
    assert redacted["nested"]["phone_e164"] == REDACTED


def test_json_formatter_outputs_safe_json() -> None:
    formatter = JsonRedactingFormatter()
    record = logging.LogRecord(
        name="caresaar_api.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="Called endpoint for +919800001111",
        args=(),
        exc_info=None,
    )
    record.api_key = "secret-key"
    rendered = formatter.format(record)
    parsed = json.loads(rendered)
    assert "+919800001111" not in rendered
    assert "secret-key" not in rendered
    assert parsed["extra"]["api_key"] == REDACTED
