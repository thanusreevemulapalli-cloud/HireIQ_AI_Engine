import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

from app.config import settings
from app.core.key_manager import APIKey, key_manager


class RateLimiter:

    def __init__(self):

        self.default_cooldown = settings.KEY_COOLDOWN_SECONDS
        self.max_retries = settings.MAX_RETRIES

    def parse_retry_after(
        self,
        retry_after: str | None = None,
    ) -> float:

        if retry_after is None:
            return float(self.default_cooldown)

        try:
            return max(0.0, float(retry_after))

        except (ValueError, TypeError):

            try:
                retry_date = parsedate_to_datetime(retry_after)

                if retry_date.tzinfo is None:
                    retry_date = retry_date.replace(
                        tzinfo=timezone.utc
                    )

                delay = (
                    retry_date - datetime.now(timezone.utc)
                ).total_seconds()

                return max(0.0, delay)

            except (ValueError, TypeError, OverflowError):
                return float(self.default_cooldown)

    def handle_rate_limit(
        self,
        api_key: APIKey,
        retry_after: str | None = None,
    ) -> dict:

        cooldown = self.parse_retry_after(retry_after)

        # Respect potentially shared provider quotas.
        key_manager.cooldown_provider(
            api_key.provider,
            cooldown,
        )

        return {
            "status": "rate_limited",
            "provider": api_key.provider,
            "key_id": api_key.key_id,
            "retry_after": cooldown,
            "action": "provider_cooldown",
        }

    def handle_error(
        self,
        api_key: APIKey,
        status_code: int,
        retry_after: str | None = None,
    ) -> dict:

        key_manager.record_failure(api_key)

        if status_code == 429:

            return self.handle_rate_limit(
                api_key,
                retry_after,
            )

        if status_code == 401:

            key_manager.disable_key(api_key)

            return {
                "status": "authentication_error",
                "provider": api_key.provider,
                "key_id": api_key.key_id,
                "action": "key_disabled",
            }

        if status_code == 403:

            return {
                "status": "permission_denied",
                "provider": api_key.provider,
                "key_id": api_key.key_id,
                "action": "stop_request",
            }

        if status_code in (408, 500, 502, 503, 504):

            cooldown = self.parse_retry_after(retry_after)

            key_manager.cooldown_provider(
                api_key.provider,
                cooldown,
            )

            return {
                "status": "temporary_provider_error",
                "provider": api_key.provider,
                "key_id": api_key.key_id,
                "action": "provider_cooldown",
                "retry_after": cooldown,
            }

        return {
            "status": "request_failed",
            "provider": api_key.provider,
            "key_id": api_key.key_id,
            "status_code": status_code,
            "action": "stop_request",
        }

    def handle_success(self, api_key: APIKey):

        key_manager.record_success(api_key)

    def can_retry(self, retry_count: int) -> bool:

        return retry_count < self.max_retries

    def get_backoff_delay(self, retry_count: int) -> float:

        return float(min(2 ** max(0, retry_count), 60))

    def wait_before_retry(self, retry_count: int):

        time.sleep(self.get_backoff_delay(retry_count))


# Shared Rate Limiter instance
rate_limiter = RateLimiter()