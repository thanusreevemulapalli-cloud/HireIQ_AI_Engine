from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional

from app.core.key_manager import APIKey


@dataclass
class ProviderResponse:

    success: bool
    provider: str
    model: str

    content: Optional[str] = None
    key_id: Optional[str] = None

    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0

    latency_ms: float = 0.0

    error: Optional[str] = None
    status_code: Optional[int] = None
    retry_after: Optional[str] = None


class BaseProvider(ABC):

    def __init__(self, provider_name: str, model: str):

        self.provider_name = provider_name
        self.model = model

    @abstractmethod
    def generate(
        self,
        prompt: str,
        api_key: APIKey,
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        json_mode: bool = False,
    ) -> ProviderResponse:

        raise NotImplementedError

    def get_info(self) -> dict:

        return {
            "provider": self.provider_name,
            "model": self.model,
        }