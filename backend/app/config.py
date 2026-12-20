from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    database_url: str
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-3.5-flash-lite"
    gemini_fallback_model: str | None = None
    
    refill_threshold: int = 5
    refill_batch_size: int = 10
    max_per_difficulty: int = 200
    report_limit: int = 3


settings = Settings()