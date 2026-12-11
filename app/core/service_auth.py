import secrets

from fastapi import Depends, HTTPException, status
from fastapi.security import APIKeyHeader

from app.config import settings


api_key_header = APIKeyHeader(
    name="X-API-Key",
    auto_error=False,
    description="Internal HireIQ AI service authentication key",
)


def require_service_api_key(
    api_key: str | None = Depends(api_key_header),
) -> None:

    expected_key = (
        settings.AI_SERVICE_API_KEY
        .get_secret_value()
        .strip()
    )

    # Reject requests if authentication is not configured
    if not expected_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service authentication is not configured",
        )

    # Reject missing API keys
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing service API key",
        )

    # Secure comparison
    is_valid = secrets.compare_digest(
        api_key.encode("utf-8"),
        expected_key.encode("utf-8"),
    )

    # Reject invalid API keys
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid service API key",
        )