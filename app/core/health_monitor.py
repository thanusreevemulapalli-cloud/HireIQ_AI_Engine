from datetime import datetime, timezone

from app.config import settings
from app.core.key_manager import key_manager
from app.core.fallback_manager import fallback_manager
from app.utils.logger import logger


class HealthMonitor:

    def __init__(self):

        self.providers = ["gemini", "groq"]

    def get_provider_health(self, provider: str) -> dict:

        provider = provider.lower()

        all_status = key_manager.get_status()

        if provider not in all_status:
            raise ValueError(
                f"Unsupported provider: {provider}"
            )

        status = all_status[provider]

        total_requests = status["total_requests"]
        successful_requests = status["successful_requests"]
        failed_requests = status["failed_requests"]

        completed_requests = (
            successful_requests + failed_requests
        )

        success_rate = (
            round(
                successful_requests / completed_requests * 100,
                2,
            )
            if completed_requests > 0
            else None
        )

        if status["total_keys"] == 0:
            health = "not_configured"

        elif status["provider_cooldown"]:
            health = "cooldown"

        elif status["available_keys"] == 0:
            health = "unavailable"

        elif status["available_keys"] < status["total_keys"]:
            health = "degraded"

        else:
            health = "available"

        return {
            "provider": provider,
            "status": health,
            "total_keys": status["total_keys"],
            "available_keys": status["available_keys"],
            "disabled_keys": status["disabled_keys"],
            "provider_cooldown": status["provider_cooldown"],
            "total_requests": total_requests,
            "successful_requests": successful_requests,
            "failed_requests": failed_requests,
            "success_rate": success_rate,
        }

    def get_system_health(self) -> dict:

        providers = {
            provider: self.get_provider_health(provider)
            for provider in self.providers
        }

        available_providers = [
            name
            for name, data in providers.items()
            if data["available_keys"] > 0
        ]

        if not available_providers:
            system_status = "unavailable"

        elif all(
            data["status"] == "available"
            for data in providers.values()
        ):
            system_status = "operational"

        else:
            system_status = "degraded"

        return {
            "application": settings.APP_NAME,
            "version": settings.APP_VERSION,
            "environment": settings.APP_ENV,
            "timestamp": datetime.now(
                timezone.utc
            ).isoformat(),
            "system_status": system_status,
            "primary_provider": settings.PRIMARY_PROVIDER,
            "secondary_provider": settings.SECONDARY_PROVIDER,
            "fallback_enabled": settings.ENABLE_PROVIDER_FALLBACK,
            "available_providers": available_providers,
            "providers": providers,
        }

    def is_provider_available(self, provider: str) -> bool:

        return (
            self.get_provider_health(provider)["available_keys"] > 0
        )

    def is_system_available(self) -> bool:

        return bool(
            self.get_system_health()["available_providers"]
        )

    def get_diagnostics(self) -> dict:

        return {
            "health": self.get_system_health(),
            "fallback": fallback_manager.get_status(),
        }

    def log_health(self) -> dict:

        health = self.get_system_health()

        logger.info(
            "System health | status=%s | available_providers=%s",
            health["system_status"],
            health["available_providers"],
        )

        for provider, status in health["providers"].items():

            logger.info(
                "Provider health | provider=%s | status=%s | "
                "available_keys=%s | total_requests=%s",
                provider,
                status["status"],
                status["available_keys"],
                status["total_requests"],
            )

        return health


# Shared Health Monitor instance
health_monitor = HealthMonitor()