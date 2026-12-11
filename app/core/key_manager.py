import time
from dataclasses import dataclass, field
from threading import RLock

from pydantic import SecretStr

from app.config import settings


@dataclass
class APIKey:

    key_id: str
    provider: str
    secret: SecretStr = field(repr=False)

    enabled: bool = True
    cooldown_until: float = 0.0

    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0

    @property
    def is_available(self) -> bool:
        return (
            self.enabled
            and time.monotonic() >= self.cooldown_until
        )


class APIKeyManager:

    def __init__(self):

        self._lock = RLock()

        self._keys: dict[str, list[APIKey]] = {
            "gemini": [],
            "groq": [],
        }

        self._provider_cooldowns = {
            "gemini": 0.0,
            "groq": 0.0,
        }

        self._load_keys()

    def _load_keys(self):

        for provider in self._keys:

            credentials = settings.get_provider_keys(provider)
            seen = set()

            for index, credential in enumerate(credentials, start=1):

                value = credential.get_secret_value().strip()

                if not value or value in seen:
                    continue

                seen.add(value)

                api_key = APIKey(
                    key_id=f"{provider}_key_{index}",
                    provider=provider,
                    secret=SecretStr(value),
                )

                self._keys[provider].append(api_key)

    def get_available_keys(self, provider: str) -> list[APIKey]:

        provider = provider.lower()

        with self._lock:

            if provider not in self._keys:
                raise ValueError(f"Unsupported provider: {provider}")

            if time.monotonic() < self._provider_cooldowns[provider]:
                return []

            return [
                key for key in self._keys[provider]
                if key.is_available
            ]

    def get_all_keys(self, provider: str) -> list[APIKey]:

        with self._lock:
            return list(self._keys.get(provider.lower(), []))

    def record_request(self, api_key: APIKey):

        with self._lock:
            api_key.total_requests += 1

    def record_success(self, api_key: APIKey):

        with self._lock:
            api_key.successful_requests += 1

    def record_failure(self, api_key: APIKey):

        with self._lock:
            api_key.failed_requests += 1

    def cooldown_key(
        self,
        api_key: APIKey,
        seconds: float | None = None,
    ):

        with self._lock:

            duration = (
                settings.KEY_COOLDOWN_SECONDS
                if seconds is None
                else max(0, seconds)
            )

            api_key.cooldown_until = max(
                api_key.cooldown_until,
                time.monotonic() + duration,
            )

    def cooldown_provider(
        self,
        provider: str,
        seconds: float | None = None,
    ):

        provider = provider.lower()

        with self._lock:

            if provider not in self._keys:
                raise ValueError(f"Unsupported provider: {provider}")

            duration = (
                settings.KEY_COOLDOWN_SECONDS
                if seconds is None
                else max(0, seconds)
            )

            self._provider_cooldowns[provider] = max(
                self._provider_cooldowns[provider],
                time.monotonic() + duration,
            )

    def disable_key(self, api_key: APIKey):

        with self._lock:
            api_key.enabled = False

    def enable_key(self, api_key: APIKey):

        with self._lock:
            api_key.enabled = True
            api_key.cooldown_until = 0.0

    def get_status(self) -> dict:

        with self._lock:

            status = {}

            for provider, keys in self._keys.items():

                status[provider] = {
                    "total_keys": len(keys),
                    "available_keys": len(
                        self.get_available_keys(provider)
                    ),
                    "disabled_keys": sum(
                        not key.enabled for key in keys
                    ),
                    "provider_cooldown": (
                        time.monotonic()
                        < self._provider_cooldowns[provider]
                    ),
                    "total_requests": sum(
                        key.total_requests for key in keys
                    ),
                    "successful_requests": sum(
                        key.successful_requests for key in keys
                    ),
                    "failed_requests": sum(
                        key.failed_requests for key in keys
                    ),
                }

            return status


# Shared API Key Manager instance
key_manager = APIKeyManager()