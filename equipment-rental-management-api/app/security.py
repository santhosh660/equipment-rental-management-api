import os
from fastapi import Header
from .errors import APIError

API_KEY = os.getenv("API_KEY", "dev-secret-change-me")

def require_api_key(x_api_key: str | None = Header(default=None)):
    if x_api_key != API_KEY:
        raise APIError(401, "UNAUTHORIZED", "A valid X-API-Key header is required.")
