from unittest.mock import patch

from fastapi import FastAPI, Depends
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.config import settings
from app.core.service_auth import require_service_api_key


app = FastAPI()


@app.get("/test-auth")
def test_endpoint(
    _: None = Depends(require_service_api_key),
):
    return {"success": True}


client = TestClient(app)

valid_key = (
    settings.AI_SERVICE_API_KEY
    .get_secret_value()
    .strip()
)

assert valid_key, "Service API key is not configured"

# Test 1: Missing API key
response = client.get("/test-auth")

assert response.status_code == 401
print("PASS: Missing API key rejected")


# Test 2: Invalid API key
response = client.get(
    "/test-auth",
    headers={"X-API-Key": "invalid-test-key"},
)

assert response.status_code == 401
print("PASS: Invalid API key rejected")


# Test 3: Valid API key
response = client.get(
    "/test-auth",
    headers={"X-API-Key": valid_key},
)

assert response.status_code == 200
assert response.json()["success"] is True

print("PASS: Valid API key accepted")


# Test 4: Authentication not configured
with patch.object(
    settings,
    "AI_SERVICE_API_KEY",
    SecretStr(""),
):
    response = client.get(
        "/test-auth",
        headers={"X-API-Key": valid_key},
    )

    assert response.status_code == 503

print("PASS: Unconfigured authentication rejected")

print("\nAll service authentication tests passed!")