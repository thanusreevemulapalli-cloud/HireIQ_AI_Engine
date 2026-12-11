from pathlib import Path
from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):

    # Application configuration
    APP_NAME: str = "HireIQ_AI_Engine"
    APP_VERSION: str = "1.0.0"
    APP_ENV: str = "development"
    DEBUG: bool = True
    HOST: str = "127.0.0.1"
    PORT: int = Field(default=8000, ge=1, le=65535)

    # Internal AI service authentication
    AI_SERVICE_API_KEY: SecretStr = SecretStr("")

    # Gemini API credentials
    GEMINI_API_KEY_1: SecretStr = SecretStr("")
    GEMINI_API_KEY_2: SecretStr = SecretStr("")
    GEMINI_API_KEY_3: SecretStr = SecretStr("")

    # Groq API credentials
    GROQ_API_KEY_1: SecretStr = SecretStr("")
    GROQ_API_KEY_2: SecretStr = SecretStr("")
    GROQ_API_KEY_3: SecretStr = SecretStr("")

    # AI model configuration
    GEMINI_MODEL: str = "gemini-3.6-flash"
    GROQ_MODEL: str = "openai/gpt-oss-20b"

    # Provider configuration
    PRIMARY_PROVIDER: Literal["gemini", "groq"] = "gemini"
    SECONDARY_PROVIDER: Literal["gemini", "groq"] = "groq"

    ENABLE_PROVIDER_FALLBACK: bool = True
    API_ROTATION_STRATEGY: Literal["round_robin"] = "round_robin"

    # Retry and rate limiting
    MAX_RETRIES: int = Field(default=2, ge=0)
    REQUEST_TIMEOUT: int = Field(default=60, gt=0)
    KEY_COOLDOWN_SECONDS: int = Field(default=60, gt=0)
    ENABLE_RATE_LIMITING: bool = True

    # Embedding configuration
    EMBEDDING_MODEL: str = "BAAI/bge-m3"
    EMBEDDING_DEVICE: str = "cpu"
    EMBEDDING_BATCH_SIZE: int = Field(default=16, gt=0)
    NORMALIZE_EMBEDDINGS: bool = True

    # AI generation configuration
    TEMPERATURE: float = Field(default=0.3, ge=0, le=1)
    MAX_OUTPUT_TOKENS: int = Field(default=4096, gt=0)

    # Language configuration
    DEFAULT_LANGUAGE: str = "en"
    ENABLE_MULTILINGUAL: bool = True

    # Logging configuration
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = "logs/hireiq.log"
    LOG_API_KEYS: bool = Field(default=False, frozen=True)

    # Billing policy configuration
    FREE_TIER_ONLY: bool = True
    ALLOW_PAID_FALLBACK: bool = False

    # Environment configuration
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls,
        init_settings,
        env_settings,
        dotenv_settings,
        file_secret_settings,
    ):
        return (
            init_settings,
            dotenv_settings,
            env_settings,
            file_secret_settings,
        )

    @field_validator("LOG_API_KEYS")
    @classmethod
    def prevent_key_logging(cls, value: bool) -> bool:

        if value:
            raise ValueError(
                "API key logging must remain disabled"
            )

        return value

    @property
    def gemini_api_keys(self) -> list[SecretStr]:

        keys = [
            self.GEMINI_API_KEY_1,
            self.GEMINI_API_KEY_2,
            self.GEMINI_API_KEY_3,
        ]

        return [
            key for key in keys
            if key.get_secret_value().strip()
        ]

    @property
    def groq_api_keys(self) -> list[SecretStr]:

        keys = [
            self.GROQ_API_KEY_1,
            self.GROQ_API_KEY_2,
            self.GROQ_API_KEY_3,
        ]

        return [
            key for key in keys
            if key.get_secret_value().strip()
        ]

    def get_provider_keys(
        self,
        provider: str,
    ) -> list[SecretStr]:

        provider = provider.lower()

        if provider == "gemini":
            return self.gemini_api_keys

        if provider == "groq":
            return self.groq_api_keys

        raise ValueError(
            f"Unsupported provider: {provider}"
        )

    def get_config_summary(self) -> dict:

        return {
            "app_name": self.APP_NAME,
            "version": self.APP_VERSION,
            "environment": self.APP_ENV,
            "primary_provider": self.PRIMARY_PROVIDER,
            "secondary_provider": self.SECONDARY_PROVIDER,
            "gemini_model": self.GEMINI_MODEL,
            "groq_model": self.GROQ_MODEL,
            "gemini_keys_count": len(self.gemini_api_keys),
            "groq_keys_count": len(self.groq_api_keys),
            "rotation_strategy": self.API_ROTATION_STRATEGY,
            "fallback_enabled": self.ENABLE_PROVIDER_FALLBACK,
            "embedding_model": self.EMBEDDING_MODEL,
            "embedding_device": self.EMBEDDING_DEVICE,
            "multilingual_enabled": self.ENABLE_MULTILINGUAL,
        }


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()