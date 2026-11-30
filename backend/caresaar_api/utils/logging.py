"""Structured logging utilities with automatic PII and credential redaction."""

from __future__ import annotations

import json
import logging
import re
from contextvars import ContextVar
from datetime import UTC, datetime
from typing import Any

REDACTED = "[REDACTED]"

request_id_ctx: ContextVar[str] = ContextVar("request_id", default="-")

_SENSITIVE_KEY_FRAGMENTS: tuple[str, ...] = (
    "token",
    "secret",
    "api_key",
    "apikey",
    "password",
    "authorization",
    "credential",
    "service_role",
    "transcript",
    "raw_audio",
    "audio_bytes",
    "phone",
    "mobile",
)

_PHONE_RE = re.compile(r"\+[1-9]\d{6,14}\b")
_BEARER_RE = re.compile(r"(Bearer\s+)[A-Za-z0-9._\-]+", re.IGNORECASE)


def redact_text(value: str) -> str:
    """Mask phone numbers and bearer tokens inside free-form log strings."""
    masked = _BEARER_RE.sub(r"\1" + REDACTED, value)
    return _PHONE_RE.sub(REDACTED, masked)


def redact_value(key: str, value: Any) -> Any:
    """Recursively redact sensitive fields from structured log payloads."""
    lowered = key.lower()
    if any(fragment in lowered for fragment in _SENSITIVE_KEY_FRAGMENTS):
        return REDACTED
    if isinstance(value, dict):
        return {str(k): redact_value(str(k), v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [redact_value(key, item) for item in value]
    if isinstance(value, str):
        return redact_text(value)
    return value


class JsonRedactingFormatter(logging.Formatter):
    """Formats log records as single-line JSON with redacted extra fields."""

    _STANDARD_FIELDS = frozenset(logging.LogRecord("", 0, "", 0, "", (), None).__dict__.keys())

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp_utc": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "request_id": request_id_ctx.get(),
            "message": redact_text(record.getMessage()),
        }
        extras = {
            k: redact_value(k, v)
            for k, v in record.__dict__.items()
            if k not in self._STANDARD_FIELDS and not k.startswith("_")
        }
        if extras:
            payload["extra"] = extras
        return json.dumps(payload, default=str, ensure_ascii=False)


def configure_logging(level: int = logging.INFO) -> logging.Logger:
    """Configure root caresaar_api logger with JSON redacting handler."""
    logger = logging.getLogger("caresaar_api")
    logger.setLevel(level)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(JsonRedactingFormatter())
        logger.addHandler(handler)
    logger.propagate = False
    return logger
