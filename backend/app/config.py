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
    conversation_refill_threshold: int = 2
    conversation_batch_size: int = 3
    max_conversations: int = 20
    conversation_turns: int = 12
    cors_origins: str = "http://localhost:5173"
    client_requests_per_minute: int = 60
    client_checks_per_minute: int = 20
    global_ai_calls_per_minute: int = 20
    global_ai_calls_per_day: int = 200


settings = Settings()