"""Prescription review presenter enforcing human confirmation before schedule activation."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from caresaar.core.error.errors import ClientError
from caresaar.core.network.api_client import (
    CaresaarApiClient,
    RemoteExtractionResponse,
    RemotePrescriptionConfirmResponse,
)
from caresaar.data.local.database import LocalDatabase
from caresaar.domain.model.models import ConfirmedMedication, MedicationSchedule


class CandidateDecision(str, Enum):
    PENDING = "PENDING"
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"


@dataclass
class EditableMedicationCandidate:
    id: str
    name: str
    strength: str | None
    formulation: str | None
    dose_instruction: str | None
    frequency: str | None
    local_times: list[str]
    food_instruction: str | None
    source_quotes: list[str]
    confidence: float | None
    needs_review: bool
    missing_fields: list[str]
    decision: CandidateDecision = CandidateDecision.PENDING


@dataclass
class PrescriptionReviewState:
    prescription_id: str | None = None
    patient_id: str | None = None
    candidates: list[EditableMedicationCandidate] = field(default_factory=list)
    appointments: list[str] = field(default_factory=list)
    tests: list[str] = field(default_factory=list)
    lifestyle_instructions: list[str] = field(default_factory=list)
    is_confirmed: bool = False
    error_message: str | None = None


class PrescriptionReviewPresenter:
    """Separates unverified LLM extraction from locally activated medication schedules."""

    def __init__(self, api: CaresaarApiClient, db: LocalDatabase) -> None:
        self._api = api
        self._db = db
        self.state = PrescriptionReviewState()

    def load_from_extraction(self, extraction: RemoteExtractionResponse) -> PrescriptionReviewState:
        self.state = PrescriptionReviewState(
            prescription_id=extraction.prescription_id,
            patient_id=extraction.patient_id,
            candidates=[
                EditableMedicationCandidate(
                    id=m.id,
                    name=m.name,
                    strength=m.strength,
                    formulation=m.formulation,
                    dose_instruction=m.dose_instruction,
                    frequency=m.frequency,
                    local_times=list(m.times),
                    food_instruction=m.food_instruction,
                    source_quotes=list(m.source_quotes),
                    confidence=m.confidence,
                    needs_review=m.needs_review,
                    missing_fields=list(m.missing_fields),
                    decision=CandidateDecision.PENDING,
                )
                for m in extraction.medications
            ],
            appointments=list(extraction.payload.appointments),
            tests=list(extraction.payload.tests),
            lifestyle_instructions=list(extraction.payload.lifestyle_instructions),
            is_confirmed=(extraction.prescription_status == "CONFIRMED"),
        )
        return self.state

    def run_extraction(self, consultation_id: str) -> PrescriptionReviewState:
        try:
            extraction = self._api.extract_consultation(consultation_id)
            return self.load_from_extraction(extraction)
        except ClientError as exc:
            self.state.error_message = exc.message
            return self.state

    def edit_candidate(
        self,
        candidate_id: str,
        *,
        name: str | None = None,
        strength: str | None = None,
        formulation: str | None = None,
        frequency: str | None = None,
        local_times: list[str] | None = None,
        food_instruction: str | None = None,
        decision: CandidateDecision | None = None,
    ) -> EditableMedicationCandidate:
        for item in self.state.candidates:
            if item.id == candidate_id:
                if name is not None:
                    item.name = name
                if strength is not None:
                    item.strength = strength
                if formulation is not None:
                    item.formulation = formulation
                if frequency is not None:
                    item.frequency = frequency
                if local_times is not None:
                    item.local_times = list(local_times)
                if food_instruction is not None:
                    item.food_instruction = food_instruction
                if decision is not None:
                    item.decision = decision
                return item
        raise KeyError(f"Candidate medication not found: {candidate_id}")

    def confirm_and_activate(
        self,
        *,
        confirmed_by: str,
        timezone_name: str = "Asia/Kolkata",
    ) -> RemotePrescriptionConfirmResponse | None:
        self.state.error_message = None
        if not self.state.prescription_id or not self.state.patient_id:
            self.state.error_message = "No prescription loaded for confirmation."
            return None

        accepted = [
            c for c in self.state.candidates if c.decision == CandidateDecision.ACCEPTED
        ]
        if not accepted:
            self.state.error_message = (
                "Accept at least one reviewed medication with complete schedule times before confirming."
            )
            return None

        med_payloads: list[dict[str, object]] = []
        for c in accepted:
            if not c.name.strip() or not c.frequency or not c.local_times:
                self.state.error_message = (
                    f"Complete medication name, frequency, and reminder times for '{c.name}'."
                )
                return None
            med_payloads.append(
                {
                    "medication_id": c.id,
                    "name": c.name,
                    "strength": c.strength,
                    "formulation": c.formulation,
                    "dose_instruction": c.dose_instruction,
                    "frequency": c.frequency,
                    "local_times": c.local_times,
                    "food_instruction": c.food_instruction,
                    "timezone": timezone_name,
                }
            )

        try:
            response = self._api.confirm_prescription(
                prescription_id=self.state.prescription_id,
                confirmed_by=confirmed_by,
                medications=med_payloads,
            )
        except ClientError as exc:
            self.state.error_message = exc.message
            return None

        source_by_med = {c.id: " | ".join(c.source_quotes) for c in accepted}
        for sched in response.schedules:
            med = ConfirmedMedication(
                id=sched.medication_id,
                patient_id=response.patient_id,
                prescription_id=response.prescription_id,
                name=sched.name,
                strength=sched.strength,
                formulation=sched.formulation,
                dose_instruction=sched.dose_instruction,
                source_quote=source_by_med.get(sched.medication_id, ""),
                confirmed_at_utc=sched.confirmed_at,
            )
            local_sched = MedicationSchedule(
                id=sched.id,
                medication_id=sched.medication_id,
                patient_id=response.patient_id,
                frequency=sched.frequency,
                local_times=tuple(sched.local_times),
                food_instruction=sched.food_instruction,
                timezone=sched.timezone,
                is_active=sched.is_active,
                schedule_version=sched.schedule_version,
                confirmed_at_utc=sched.confirmed_at,
            )
            self._db.save_confirmed_medication_and_schedule(med, local_sched)

        self.state.is_confirmed = True
        return response
