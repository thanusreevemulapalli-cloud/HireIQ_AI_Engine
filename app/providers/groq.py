import time
from typing import Optional

from groq import Groq, APIStatusError, APITimeoutError

from app.config import settings
from app.core.key_manager import APIKey
from app.providers.base import BaseProvider, ProviderResponse


class GroqProvider(BaseProvider):

    def __init__(self, model: Optional[str] = None):

        super().__init__(
            provider_name="groq",
            model=model or settings.GROQ_MODEL,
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

            client = Groq(
                api_key=api_key.secret.get_secret_value(),
                timeout=settings.REQUEST_TIMEOUT,
                max_retries=0,
            )

            messages = []

            if system_prompt:
                messages.append({
                    "role": "system",
                    "content": system_prompt,
                })

            if json_mode:
                messages.append({
                    "role": "system",
                    "content": "Return only a valid JSON object.",
                })

            messages.append({
                "role": "user",
                "content": prompt,
            })

            request_params = {
                "model": self.model,
                "messages": messages,
                "temperature": (
                    settings.TEMPERATURE
                    if temperature is None
                    else temperature
                ),
                "max_completion_tokens": (
                    settings.MAX_OUTPUT_TOKENS
                    if max_tokens is None
                    else max_tokens
                ),
            }

            if json_mode:
                request_params["response_format"] = {
                    "type": "json_object"
                }

            response = client.chat.completions.create(
                **request_params
            )

            latency = (
                time.perf_counter() - start_time
            ) * 1000

            content = (
                response.choices[0].message.content
                if response.choices
                else None
            )

            if not content or not content.strip():

                return ProviderResponse(
                    success=False,
                    provider=self.provider_name,
                    model=self.model,
                    key_id=api_key.key_id,
                    latency_ms=round(latency, 2),
                    error="Empty model response",
                )

            usage = response.usage

            input_tokens = (
                getattr(usage, "prompt_tokens", 0) or 0
            )

            output_tokens = (
                getattr(usage, "completion_tokens", 0) or 0
            )

            total_tokens = (
                getattr(usage, "total_tokens", 0)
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

        except APIStatusError as error:

            latency = (
                time.perf_counter() - start_time
            ) * 1000

            status_code = error.status_code

            retry_after = error.response.headers.get(
                "Retry-After"
            )

            return ProviderResponse(
                success=False,
                provider=self.provider_name,
                model=self.model,
                key_id=api_key.key_id,
                latency_ms=round(latency, 2),
                error=f"Groq API error: {status_code}",
                status_code=status_code,
                retry_after=retry_after,
            )

        except APITimeoutError:

            return ProviderResponse(
                success=False,
                provider=self.provider_name,
                model=self.model,
                key_id=api_key.key_id,
                latency_ms=round(
                    (time.perf_counter() - start_time) * 1000,
                    2,
                ),
                error="Groq request timed out",
                status_code=408,
            )

        except Exception as error:

            return ProviderResponse(
                success=False,
                provider=self.provider_name,
                model=self.model,
                key_id=api_key.key_id,
                latency_ms=round(
                    (time.perf_counter() - start_time) * 1000,
                    2,
                ),
                error=type(error).__name__,
            )

        finally:

            if client is not None:
                client.close()


# Shared Groq Provider instance
groq_provider = GroqProvider()