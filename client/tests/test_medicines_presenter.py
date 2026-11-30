"""Tests for client MedicinesPresenter enrichment and fallback states."""

from __future__ import annotations

import httpx

from caresaar.core.network.api_client import CaresaarApiClient
from caresaar.feature.medicines.presenter import MedicinesPresenter


def test_medicines_presenter_handles_demo_and_unavailable_states() -> None:
    def ok_handler(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "provider_status": "demo_mode",
                "is_demo": True,
                "warnings": ["DEMO mode active"],
                "candidates": [
                    {
                        "name": "Dolo 650",
                        "brand_name": "Dolo 650",
                        "generic_name": "Paracetamol",
                        "strength": "650 mg",
                        "formulation": "tablet",
                        "source_id": "demo_catalog",
                        "source": "DEMO Catalog",
                        "source_url": None,
                        "retrieved_at_utc": "2026-11-30T00:00:00Z",
                        "raw_payload_hash": "abcd1234",
                        "image_url": None,
                        "match_status": "DEMO",
                    }
                ],
            },
        )

    presenter = MedicinesPresenter(CaresaarApiClient(transport=httpx.MockTransport(ok_handler)))
    st = presenter.search("Paracetamol", "650 mg", "tablet")
    assert st.is_demo is True
    assert len(st.candidates) == 1
    assert st.candidates[0].image_url is None

    def fail_handler(_req: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("offline")

    offline_presenter = MedicinesPresenter(
        CaresaarApiClient(transport=httpx.MockTransport(fail_handler))
    )
    err_st = offline_presenter.search("Metformin")
    assert err_st.provider_status == "unavailable"
    assert err_st.error_message is not None
