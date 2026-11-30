"""Client domain, network, and permission error categories."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class ErrorKind(str, Enum):
    NETWORK_UNAVAILABLE = "network_unavailable"
    UNAUTHORIZED = "unauthorized"
    SERVER_ERROR = "server_error"
    VALIDATION = "validation"
    PERMISSION_DENIED = "permission_denied"
    UNAVAILABLE = "unavailable"


@dataclass
class ClientError(Exception):
    """Safe, user-facing error wrapper for client layers."""

    kind: ErrorKind
    message: str
    diagnostic_id: str | None = None

    def __str__(self) -> str:
        return self.message
