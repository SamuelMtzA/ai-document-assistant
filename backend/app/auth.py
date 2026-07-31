"""
Authentication Module

Simple API key authentication for the AI Document Assistant.

IMPORTANT CONCEPT: API KEY AUTHENTICATION
=========================================
API keys are a simple way to authenticate requests:
- Client includes API key in request header
- Server validates key before processing
- Fast to implement, good for internal services

REAL-WORLD ANALOGY: Hotel key card
- Hotel key card grants access to your room
- API key grants access to the API
- Both can be revoked if compromised

PRODUCTION CONSIDERATIONS:
- Store API keys securely (hashed, not plain text)
- Use HTTPS in production
- Implement rate limiting
- Consider OAuth2/JWT for user-facing apps

For SDETs: Authentication testing means:
- Valid API key → Request allowed
- Missing API key → 401 Unauthorized
- Invalid API key → 401 Unauthorized
- Expired API key → 401 Unauthorized
"""

import os
import secrets
import hashlib
import logging
from typing import Optional
from fastapi import HTTPException, Security, status
from fastapi.security import APIKeyHeader

from app.config import settings

logger = logging.getLogger(__name__)

API_KEY_NAME = "x-api-key"

api_key_header = APIKeyHeader(name=API_KEY_NAME, auto_error=False)


def hash_api_key(api_key: str) -> str:
    """Hash an API key for secure storage."""
    return hashlib.sha256(api_key.encode()).hexdigest()


def verify_api_key(plain_key: str, hashed_key: str) -> bool:
    """Verify a plain API key against its hash."""
    return secrets.compare_digest(hash_api_key(plain_key), hashed_key)


class AuthService:
    """
    Simple API key authentication service.

    For a production app, you would:
    - Store API keys in a database
    - Allow multiple API keys per user
    - Add expiration dates
    - Track API key usage
    """

    def __init__(self):
        self._api_keys: dict[str, str] = {}
        self._load_api_keys()
        self._ensure_default_key()

    def _load_api_keys(self):
        """Load API keys from environment variable."""
        stored_keys = os.getenv("API_KEYS", "")
        if stored_keys:
            for key in stored_keys.split(","):
                key = key.strip()
                if key:
                    self._api_keys[key] = hash_api_key(key)

    def _ensure_default_key(self):
        """Ensure at least one API key exists for development."""
        if not self._api_keys:
            default_key = os.getenv("DEFAULT_API_KEY", "dev-api-key-12345")
            self._api_keys[default_key] = hash_api_key(default_key)
            logger.warning(f"Using default API key for development: {default_key}")

    def validate_key(self, plain_key: str) -> bool:
        """Validate an API key."""
        if not plain_key:
            return False
        hashed = hash_api_key(plain_key)
        return any(
            secrets.compare_digest(hashed, stored_hash)
            for stored_hash in self._api_keys.values()
        )

    def create_api_key(self) -> tuple[str, str]:
        """Create a new API key. Returns (plain_key, hashed_key)."""
        import uuid
        plain_key = f"sk-{uuid.uuid4().hex}"
        hashed_key = hash_api_key(plain_key)
        self._api_keys[plain_key] = hashed_key
        return plain_key, hashed_key


auth_service = AuthService()


async def verify_api_key_header(
    api_key: Optional[str] = Security(api_key_header),
) -> str:
    """
    FastAPI dependency to verify API key from request header.

    Usage:
        @app.post("/protected")
        async def protected_endpoint(api_key: str = Depends(verify_api_key_header)):
            ...

    Args:
        api_key: API key from X-API-Key header

    Returns:
        The validated API key

    Raises:
        HTTPException: 401 if API key is missing or invalid
    """
    if not api_key:
        logger.warning("Request missing API key")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "error": "missing_api_key",
                "message": "API key is required. Provide it in the X-API-Key header.",
            },
        )

    if not auth_service.validate_key(api_key):
        logger.warning(f"Invalid API key attempt: {api_key[:8]}...")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "error": "invalid_api_key",
                "message": "Invalid API key.",
            },
        )

    return api_key
