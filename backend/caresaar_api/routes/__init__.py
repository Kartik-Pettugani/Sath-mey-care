"""API route modules."""

from caresaar_api.routes.caregivers import router as caregivers_router
from caresaar_api.routes.consultations import router as consultations_router
from caresaar_api.routes.health import router as health_router
from caresaar_api.routes.medications import router as medications_router
from caresaar_api.routes.prescriptions import router as prescriptions_router
from caresaar_api.routes.reminders import router as reminders_router

__all__ = [
    "caregivers_router",
    "consultations_router",
    "health_router",
    "medications_router",
    "prescriptions_router",
    "reminders_router",
]
