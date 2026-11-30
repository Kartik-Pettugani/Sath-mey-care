"""Tests for medication normalization, ABDM stub, isolated DEMO mode, and openFDA adapter."""

from __future__ import annotations

from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from caresaar_api.app import create_app
from caresaar_api.config.settings import Settings
from caresaar_api.repositories.consultation_repo import BackendStateRepository
from caresaar_api.services.medication.image_provider_adapter import (
    AbdmDrugRegistryStubAdapter,
    MedicationSearchInput,
    OpenFdaMedicationAdapter,
)
from caresaar_api.services.medication.normalizer import (
    canonicalize_formulation,
    canonicalize_ingredient,
    canonicalize_strength,
    is_fdc_combination,
)
from caresaar_api.services.storage.audio_storage import PrivateAudioStorage


def test_normalizer_canonicalizes_units_synonyms_and_fdc() -> None:
    assert canonicalize_ingredient("Acetaminophen") == "paracetamol"
    assert canonicalize_ingredient("Amoxycillin + Clavulanic Acid") == "amoxicillin + clavulanic acid"
    assert canonicalize_strength("500mg") == "500 mg"
    assert canonicalize_strength("250ug") == "250 mcg"
    assert canonicalize_formulation("Tabs") == "tablet"
    assert is_fdc_combination("Metformin + Glimepiride") is True


def test_demo_catalog_distinguishes_strength_form_and_warns_when_unspecified(tmp_path: Path) -> None:
    settings = Settings(
        app_env="development",
        auth_mode="dev_local",
        medicine_search_provider="DEMO",
    )
    app = create_app(
        settings=settings,
        repo=BackendStateRepository(tmp_path / "med.db"),
        audio_storage=PrivateAudioStorage(tmp_path / "audio"),
    )
    client = TestClient(app)
    headers = {"Authorization": "Bearer dev:owner-1"}

    # Missing strength returns both 500 mg and 1000 mg with warning
    multi = client.post(
        "/api/v1/medications/search",
        headers=headers,
        json={"name": "Metformin", "formulation": "tablet"},
    )
    assert multi.status_code == 200
    body = multi.json()
    assert body["is_demo"] is True
    assert len(body["candidates"]) == 2
    assert any("strength" in w.lower() for w in body["warnings"])
    assert all(c["match_status"] == "DEMO" for c in body["candidates"])

    # Specific strength + formulation filters out syrup vs tablet
    syrup = client.post(
        "/api/v1/medications/search",
        headers=headers,
        json={"name": "Acetaminophen", "strength": "250 mg", "formulation": "syrup"},
    )
    assert syrup.status_code == 200
    s_body = syrup.json()
    assert len(s_body["candidates"]) == 1
    assert s_body["candidates"][0]["brand_name"] == "Calpol Syrup"

    # Non-existent drug returns empty list honestly
    missing = client.post(
        "/api/v1/medications/search",
        headers=headers,
        json={"name": "NonexistentCompoundXYZ"},
    )
    assert missing.status_code == 200
    assert missing.json()["candidates"] == []


@pytest.mark.anyio
async def test_abdm_stub_reports_not_configured_and_openfda_parses_provenance() -> None:
    abdm = AbdmDrugRegistryStubAdapter()
    abdm_res = await abdm.search(MedicationSearchInput(name="Metformin", strength="500 mg"))
    assert abdm_res.provider_status == "not_configured"
    assert abdm_res.candidates == []

    def fda_handler(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "results": [
                    {
                        "openfda": {
                            "brand_name": ["GLUCOPHAGE"],
                            "generic_name": ["METFORMIN HYDROCHLORIDE"],
                            "dosage_form": ["TABLET"],
                        }
                    }
                ]
            },
        )

    fda = OpenFdaMedicationAdapter(transport=httpx.MockTransport(fda_handler))
    res = await fda.search(
        MedicationSearchInput(name="Metformin", strength="500 mg", formulation="tablet")
    )
    assert res.provider_status == "ok"
    assert len(res.candidates) == 1
    assert res.candidates[0].match_status.value == "VERIFIED_TEXT_MATCH"
    assert res.candidates[0].image_url is None
    assert len(res.candidates[0].raw_payload_hash) == 16
