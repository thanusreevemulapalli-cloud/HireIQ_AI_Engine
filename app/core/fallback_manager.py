import time
from typing import Optional

from pydantic import BaseModel

from app.config import settings
from app.core.key_manager import key_manager
from app.core.round_robin import round_robin
from app.core.rate_limiter import rate_limiter
from app.core.validator import response_validator

from app.providers.base import ProviderResponse
from app.providers.gemini import gemini_provider
from app.providers.groq import groq_provider

from app.utils.logger import logger


class FallbackManager:

    def __init__(self):

        self.providers = {
            "gemini": gemini_provider,
            "groq": groq_provider,
        }

    def get_provider_order(
        self,
        preferred_provider: Optional[str] = None,
    ) -> list[str]:

        primary = (
            preferred_provider or settings.PRIMARY_PROVIDER
        ).lower()

        if primary not in self.providers:
            raise ValueError(
                f"Unsupported provider: {primary}"
            )

        order = [primary]

        if settings.ENABLE_PROVIDER_FALLBACK:

            secondary = (
                "groq" if primary == "gemini" else "gemini"
            )

            order.append(secondary)

        return order

    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        preferred_provider: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        json_mode: bool = False,
        schema: Optional[type[BaseModel]] = None,
    ) -> ProviderResponse:

        start_time = time.perf_counter()

        provider_order = self.get_provider_order(
            preferred_provider
        )

        json_mode = json_mode or schema is not None

        logger.info(
            "AI request started | provider_order=%s",
            provider_order,
        )

        last_response = None
        max_attempts_per_provider = settings.MAX_RETRIES + 1
        total_attempts = 0

        for index, provider_name in enumerate(provider_order):

            provider = self.providers[provider_name]
            provider_attempts = 0

            if index > 0:
                logger.warning(
                    "Fallback activated | provider=%s",
                    provider_name,
                )

            while provider_attempts < max_attempts_per_provider:

                api_key = round_robin.get_next_key(
                    provider_name
                )

                if api_key is None:
                    logger.warning(
                        "No available credentials | provider=%s",
                        provider_name,
                    )
                    break

                provider_attempts += 1
                total_attempts += 1

                logger.info(
                    "API request | provider=%s | key=%s | "
                    "provider_attempt=%s | total_attempts=%s",
                    provider_name,
                    api_key.key_id,
                    provider_attempts,
                    total_attempts,
                )

                response = provider.generate(
                    prompt=prompt,
                    api_key=api_key,
                    system_prompt=system_prompt,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    json_mode=json_mode,
                )

                last_response = response

                if response.success and json_mode:

                    validation = response_validator.validate_response(
                        response,
                        schema=schema,
                    )

                    if not validation.valid:

                        logger.warning(
                            "Response validation failed | provider=%s",
                            provider_name,
                        )

                        response.success = False
                        response.content = None
                        response.error = "Response validation failed"

                        key_manager.record_failure(api_key)

                        # Do not retry malformed output with the same provider.
                        break

                if response.success:

                    rate_limiter.handle_success(api_key)

                    total_latency = (
                        time.perf_counter() - start_time
                    ) * 1000

                    logger.info(
                        "AI request successful | provider=%s | "
                        "model=%s | key=%s | tokens=%s | "
                        "total_latency_ms=%.2f",
                        response.provider,
                        response.model,
                        api_key.key_id,
                        response.total_tokens,
                        total_latency,
                    )

                    return response

                status_code = response.status_code

                logger.warning(
                    "API request failed | provider=%s | "
                    "key=%s | status=%s",
                    provider_name,
                    api_key.key_id,
                    status_code,
                )

                if status_code is not None:

                    rate_limiter.handle_error(
                        api_key=api_key,
                        status_code=status_code,
                        retry_after=response.retry_after,
                    )

                else:

                    key_manager.record_failure(api_key)

                if status_code == 401:

                    logger.warning(
                        "Credential disabled | key=%s",
                        api_key.key_id,
                    )
                    continue

                if status_code in (
                    408, 429, 500, 502, 503, 504
                ):

                    logger.warning(
                        "Provider temporarily unavailable | "
                        "provider=%s | status=%s",
                        provider_name,
                        status_code,
                    )

                    # Move to the fallback provider.
                    break

                logger.error(
                    "Non-retryable request failure | "
                    "provider=%s | status=%s",
                    provider_name,
                    status_code,
                )

                return response

        logger.error(
            "AI generation failed | total_attempts=%s",
            total_attempts,
        )

        if last_response is not None:
            return last_response

        return ProviderResponse(
            success=False,
            provider="none",
            model="none",
            error="No available AI provider credentials",
            status_code=503,
            latency_ms=round(
                (time.perf_counter() - start_time) * 1000,
                2,
            ),
        )

    def get_status(self) -> dict:

        return {
            "fallback_enabled": settings.ENABLE_PROVIDER_FALLBACK,
            "primary_provider": settings.PRIMARY_PROVIDER,
            "secondary_provider": settings.SECONDARY_PROVIDER,
            "max_attempts_per_provider": settings.MAX_RETRIES + 1,
            "providers": {
                name: provider.get_info()
                for name, provider in self.providers.items()
            },
            "key_status": key_manager.get_status(),
        }


fallback_manager = FallbackManager()
