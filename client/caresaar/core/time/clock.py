"""UTC and IANA timezone wall-clock helpers."""

from __future__ import annotations

from datetime import UTC, date, datetime, time
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

DEFAULT_TIMEZONE = "Asia/Kolkata"


def utc_now() -> datetime:
    """Return current timezone-aware UTC datetime."""
    return datetime.now(UTC)


def ensure_iana_timezone(tz_name: str) -> ZoneInfo:
    """Validate and return a ZoneInfo object for an IANA timezone string."""
    try:
        return ZoneInfo(tz_name.strip())
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise ValueError(f"Unsupported timezone: {tz_name}") from exc


def wall_clock_to_utc(local_day: date, hh_mm: str, tz_name: str = DEFAULT_TIMEZONE) -> datetime:
    """Convert a local wall-clock HH:MM date/time in the patient's timezone to UTC."""
    parts = hh_mm.split(":")
    if len(parts) != 2:
        raise ValueError(f"Invalid HH:MM time: {hh_mm}")
    hour, minute = int(parts[0]), int(parts[1])
    tz = ensure_iana_timezone(tz_name)
    local_dt = datetime.combine(local_day, time(hour=hour, minute=minute), tzinfo=tz)
    return local_dt.astimezone(UTC)
