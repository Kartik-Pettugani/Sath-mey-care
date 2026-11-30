"""Optional Supabase PostgREST synchronization client using backend-only secret key."""

from __future__ import annotations

import logging
from typing import Any

import httpx

from caresaar_api.config.settings import Settings

logger = logging.getLogger("caresaar_api.supabase")


class SupabaseCloudSyncAdapter:
    """Thin REST adapter mirroring confirmed records & reminder events to Supabase when configured."""

    def __init__(
        self,
        settings: Settings,
        transport: httpx.AsyncBaseTransport | None = None,
        timeout_seconds: float = 10.0,
    ) -> None:
        self._settings = settings
        self._transport = transport
        self._timeout = timeout_seconds

    def is_configured(self) -> bool:
        return bool(self._settings.supabase_url and self._settings.supabase_service_role_key)

    def _headers(self) -> dict[str, str]:
        key = self._settings.supabase_service_role_key
        return {
            "apikey": key,
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "Prefer": "resolution=merge-duplicates,return=minimal",
        }

    async def upsert_rows(self, table: str, rows: list[dict[str, Any]], on_conflict: str = "id") -> bool:
        if not self.is_configured() or not rows:
            return False
        base = self._settings.supabase_url.rstrip("/")
        url = f"{base}/rest/v1/{table}?on_conflict={on_conflict}"
        try:
            async with httpx.AsyncClient(
                timeout=self._timeout,
                transport=self._transport,
            ) as client:
                response = await client.post(url, headers=self._headers(), json=rows)
            if response.status_code >= 400:
                logger.warning(
                    "Supabase upsert rejected",
                    extra={"table": table, "status_code": response.status_code},
                )
                return False
            return True
        except httpx.RequestError:
            logger.warning("Supabase upsert unreachable", extra={"table": table})
            return False
