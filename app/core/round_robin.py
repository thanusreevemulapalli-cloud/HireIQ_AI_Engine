from threading import RLock

from app.core.key_manager import APIKey, key_manager


class RoundRobin:

    def __init__(self):

        self._lock = RLock()

        self._indices = {
            "gemini": 0,
            "groq": 0,
        }

    def get_next_key(self, provider: str) -> APIKey | None:

        provider = provider.lower()

        with self._lock:

            if provider not in self._indices:
                raise ValueError(
                    f"Unsupported provider: {provider}"
                )

            all_keys = key_manager.get_all_keys(provider)
            available_keys = key_manager.get_available_keys(provider)

            if not all_keys or not available_keys:
                return None

            available_ids = {
                key.key_id for key in available_keys
            }

            total_keys = len(all_keys)
            start_index = self._indices[provider]

            for offset in range(total_keys):

                index = (start_index + offset) % total_keys

                selected_key = all_keys[index]

                if selected_key.key_id in available_ids:

                    self._indices[provider] = (
                        index + 1
                    ) % total_keys

                    key_manager.record_request(selected_key)

                    return selected_key

            return None

    def reset(self, provider: str | None = None):

        with self._lock:

            if provider is None:

                for name in self._indices:
                    self._indices[name] = 0

            else:

                provider = provider.lower()

                if provider not in self._indices:
                    raise ValueError(
                        f"Unsupported provider: {provider}"
                    )

                self._indices[provider] = 0

    def get_status(self) -> dict:

        with self._lock:

            return {
                "strategy": "round_robin",
                "current_indices": dict(self._indices),
                "providers": key_manager.get_status(),
            }


# Shared Round Robin instance
round_robin = RoundRobin()