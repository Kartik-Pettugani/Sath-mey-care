"""Client runtime configuration. Never stores third-party API secrets."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ClientConfig:
    backend_base_url: str = "http://127.0.0.1:8000"
    local_db_path: Path = Path.home() / ".caresaar" / "caresaar_local.db"
    default_language: str = "en"


def load_client_config() -> ClientConfig:
    """Load non-secret client configuration from environment or safe local defaults."""
    base_url = os.getenv("CARESAAR_API_BASE_URL", "http://127.0.0.1:8000").strip()
    raw_db = os.getenv("CARESAAR_LOCAL_DB_PATH", "").strip()
    db_path = Path(raw_db) if raw_db else ClientConfig.local_db_path
    lang = os.getenv("CARESAAR_LANGUAGE", "en").strip().lower()
    if lang not in ("en", "hi"):
        lang = "en"
    return ClientConfig(backend_base_url=base_url, local_db_path=db_path, default_language=lang)
