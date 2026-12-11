import time
from typing import Optional

from google import genai
from google.genai import types, errors

from app.config import settings
from app.core.key_manager import APIKey
from app.providers.base import BaseProvider, ProviderResponse


class GeminiProvider(BaseProvider):

    def __init__(self, model: Optional[str] = None):

        super().__init__(
            provider_name="gemini",
            model=model or settings.GEMINI_MODEL,
        )

    def generate(
        self,
        prompt: str,
        api_key: APIKey,
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        json_mode: bool = False,
    ) -> ProviderResponse:

        start_time = time.perf_counter()
        client = None

        try:

            client = genai.Client(
                api_key=api_key.secret.get_secret_value(),
                http_options=types.HttpOptions(
                    timeout=settings.REQUEST_TIMEOUT * 1000,
                    retry_options=types.HttpRetryOptions(
                        attempts=1,
                    ),
                ),
            )

            config = types.GenerateContentConfig(
                temperature=(
                    settings.TEMPERATURE
                    if temperature is None
                    else temperature
                ),
                max_output_tokens=(
                    settings.MAX_OUTPUT_TOKENS
                    if max_tokens is None
                    else max_tokens
                ),
                system_instruction=system_prompt,
                response_mime_type=(
                    "application/json"
                    if json_mode
                    else "text/plain"
                ),
            )

            response = client.models.generate_content(
                model=self.model,
                contents=prompt,
                config=config,
            )

            latency = (
                time.perf_counter() - start_time
            ) * 1000

            content = response.text

            if not content or not content.strip():

                return ProviderResponse(
                    success=False,
                    provider=self.provider_name,
                    model=self.model,
                    key_id=api_key.key_id,
                    latency_ms=round(latency, 2),
                    error="Empty or blocked model response",
                )

            usage = response.usage_metadata

            input_tokens = (
                getattr(usage, "prompt_token_count", 0) or 0
            )

            output_tokens = (
                getattr(usage, "candidates_token_count", 0) or 0
            )

            total_tokens = (
                getattr(usage, "total_token_count", 0)
                or input_tokens + output_tokens
            )

            return ProviderResponse(
                success=True,
                provider=self.provider_name,
                model=self.model,
                content=content,
                key_id=api_key.key_id,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                total_tokens=total_tokens,
                latency_ms=round(latency, 2),
                status_code=200,
            )

        except errors.APIError as error:

            latency = (
                time.perf_counter() - start_time
            ) * 1000

            status_code = getattr(error, "code", None)

            response = getattr(error, "response", None)
            headers = getattr(response, "headers", {})

            retry_after = (
                headers.get("Retry-After")
                if headers
                else None
            )

            return ProviderResponse(
                success=False,
                provider=self.provider_name,
                model=self.model,
                key_id=api_key.key_id,
                latency_ms=round(latency, 2),
                error=f"Gemini API error: {status_code}",
                status_code=status_code,
                retry_after=retry_after,
            )

        except Exception as error:

            latency = (
                time.perf_counter() - start_time
            ) * 1000

            return ProviderResponse(
                success=False,
                provider=self.provider_name,
                model=self.model,
                key_id=api_key.key_id,
                latency_ms=round(latency, 2),
                error=type(error).__name__,
            )

        finally:

            if client is not None:
                client.close()


# Shared Gemini Provider instance
gemini_provider = GeminiProvider()