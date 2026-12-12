import os
from fastapi import Security
from fastapi.security import APIKeyHeader
from .errors import APIError

API_KEY_HEADER = APIKeyHeader(
    name="X-API-Key",
    auto_error=False,
    description="API key required for write operations (POST, PUT, DELETE).",
)


def get_configured_api_key() -> str:
    """Return the active API key from the environment (with local demo fallback)."""
    return os.getenv("API_KEY", "dev-secret-change-me")


def require_api_key(x_api_key: str | None = Security(API_KEY_HEADER)):
    """Validate the X-API-Key header for protected write endpoints."""
    if not x_api_key:
        raise APIError(
            401,
            "UNAUTHORIZED",
            "A valid X-API-Key header is required.",
        )
    if x_api_key != get_configured_api_key():
        raise APIError(
            403,
            "FORBIDDEN",
            "The provided X-API-Key is invalid.",
        )
