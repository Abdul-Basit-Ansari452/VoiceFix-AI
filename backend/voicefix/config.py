from pydantic import PositiveFloat, PositiveInt, SecretStr
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    openai_api_key: SecretStr = SecretStr("")
    database_url: str = "sqlite:///./voicefix.db"
    transcription_model: str = "gpt-transcribe"
    primary_model: str = "gpt-4o-mini"
    secondary_model: str = "gpt-5-mini"
    provider_timeout_seconds: PositiveFloat = 30
    max_audio_bytes: PositiveInt = 10485760
    max_comparisons_per_session: PositiveInt = 30
    frontend_origin: str = "http://localhost:3000"
    usd_per_million: dict[str, tuple[float, float, float]] = {
        "gpt-4o-mini": (0.15, 0.075, 0.60),
        "gpt-5-mini": (0.25, 0.025, 2),
    }
    usd_per_audio_minute: PositiveFloat | None = 0.0045


settings = Settings(_env_file=".env")
