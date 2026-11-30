"""Global exception handlers returning safe, consistent error objects."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from caresaar_api.schemas.common import ErrorResponse
from caresaar_api.utils.logging import request_id_ctx

logger = logging.getLogger("caresaar_api.errors")


def _diagnostic_id() -> str:
    cid = request_id_ctx.get()
    return cid if cid and cid != "-" else "unavailable"


def register_exception_handlers(app: FastAPI) -> None:
    """Register HTTP, validation, and fallback exception handlers."""

    @app.exception_handler(HTTPException)
    async def http_exception_handler(_request: Request, exc: HTTPException) -> JSONResponse:
        detail = exc.detail if isinstance(exc.detail, str) else "Request failed"
        payload = ErrorResponse(
            code=f"http_{exc.status_code}",
            message=detail,
            diagnostic_id=_diagnostic_id(),
        )
        return JSONResponse(status_code=exc.status_code, content=payload.model_dump())

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        _request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        safe_errors: list[dict[str, Any]] = [
            {
                "loc": list(err.get("loc", ())),
                "msg": str(err.get("msg", "Invalid value")),
                "type": str(err.get("type", "value_error")),
            }
            for err in exc.errors()
        ]
        payload = ErrorResponse(
            code="validation_error",
            message="Request validation failed.",
            diagnostic_id=_diagnostic_id(),
            details={"errors": safe_errors},
        )
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content=payload.model_dump(),
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
        logger.error("Unhandled backend error: %s", type(exc).__name__)
        payload = ErrorResponse(
            code="internal_error",
            message="An unexpected server error occurred.",
            diagnostic_id=_diagnostic_id(),
        )
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=payload.model_dump(),
        )
