
from datetime import datetime, timezone

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.config import settings

from app.core.health_monitor import health_monitor
from app.core.embedding_service import embedding_service

from app.routes.interview import router as interview_router
from app.core.service_auth import require_service_api_key
from fastapi import Depends


# ==========================================================
# FASTAPI APPLICATION
# ==========================================================

app = FastAPI(
    title="HireIQ AI Engine",
    description=(
        "Internal AI service for HireIQ recruitment platform. "
        "Provides AI-powered interview intelligence capabilities."
    ),
    version=settings.APP_VERSION,
    debug=False,
    docs_url="/docs" if settings.APP_ENV == "development" else None,
    redoc_url="/redoc" if settings.APP_ENV == "development" else None,
    openapi_url=(
        "/openapi.json"
        if settings.APP_ENV == "development"
        else None
    ),
)


# ==========================================================
# REGISTER AI ROUTES
# ==========================================================

app.include_router(
    interview_router,
    prefix="/api/v1",
)


# ==========================================================
# ROOT ENDPOINT
# ==========================================================

@app.get("/", tags=["System"])
def root():

    return {
        "application": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
        "environment": settings.APP_ENV,
    }


# ==========================================================
# HEALTH CHECK
# ==========================================================

@app.get("/api/v1/health", tags=["System"])
def health_check():

    return {
        "success": True,
        "status": "running",
        "application": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


# ==========================================================
# READINESS CHECK
# ==========================================================

@app.get("/api/v1/ready", tags=["System"])
def readiness_check():

    system_health = health_monitor.get_system_health()

    authentication_configured = bool(
        settings.AI_SERVICE_API_KEY
        .get_secret_value()
        .strip()
    )

    provider_available = (
        health_monitor.is_system_available()
    )

    ready = (
        authentication_configured
        and provider_available
    )

    embedding_status = embedding_service.get_status()

    response = {
        "success": ready,
        "status": "ready" if ready else "not_ready",
        "authentication_configured": authentication_configured,
        "provider_available": provider_available,
        "provider_health": system_health.get("system_status"),
        "embedding_status": embedding_status.get(
            "status",
            "unknown",
        ),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

    return JSONResponse(
        status_code=200 if ready else 503,
        content=response,
    )

# ==========================================================
# PROVIDER DIAGNOSTICS
# ==========================================================

@app.get(
    "/api/v1/diagnostics",
    tags=["System"],
    dependencies=[Depends(require_service_api_key)],
)
def provider_diagnostics():

    return {
        "success": True,
        **health_monitor.get_diagnostics(),
    }


# ==========================================================
# SAFE REQUEST VALIDATION ERROR HANDLER
# ==========================================================

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
):

    errors = []

    for error in exc.errors():

        location = ".".join(
            str(item)
            for item in error.get("loc", [])
        )

        error_type = error.get(
            "type",
            "validation_error",
        )

        errors.append(
            f"{location}: {error_type}"
        )

    return JSONResponse(
        status_code=422,
        content={
            "success": False,
            "error_code": "VALIDATION_ERROR",
            "message": "Invalid request payload",
            "details": errors,
        },
    )


# ==========================================================
# SAFE INTERNAL ERROR HANDLER
# ==========================================================

@app.exception_handler(Exception)
async def internal_exception_handler(
    request: Request,
    exc: Exception,
):

    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "error_code": "INTERNAL_SERVER_ERROR",
            "message": "An internal AI service error occurred",
            "details": [],
        },
    )
