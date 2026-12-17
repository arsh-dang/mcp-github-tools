"""Structured error payloads returned by tools (never raised out of a tool)."""

from typing import Any

INVALID_INPUT = "INVALID_INPUT"
NOT_FOUND = "NOT_FOUND"
RATE_LIMITED = "RATE_LIMITED"
AUTH_ERROR = "AUTH_ERROR"
FORBIDDEN = "FORBIDDEN"
NETWORK_ERROR = "NETWORK_ERROR"
UPSTREAM_ERROR = "UPSTREAM_ERROR"


def make_error(code: str, message: str, retryable: bool, **extra: Any) -> dict[str, Any]:
    """Build the `{"error": {...}}` payload described in docs/SPEC.md."""
    return {"error": {"code": code, "message": message, "retryable": retryable, **extra}}
