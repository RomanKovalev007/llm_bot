from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Telegram
    BOT_TOKEN: str

    # YandexGPT
    YANDEX_API_KEY: str  # API-ключ или IAM-токен
    YANDEX_FOLDER_ID: str  # ID каталога в Yandex Cloud
    LLM_MODEL: str = "yandexgpt-lite"  # yandexgpt-lite, yandexgpt, yandexgpt-32k
    DEFAULT_TEMPERATURE: float = 0.6
    MAX_CONTEXT_TOKENS: int = 4000
    MAX_RESPONSE_TOKENS: int = 1000

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    CONTEXT_TTL: int = 3600  # 1 hour

    class Config:
        env_file = ".env"


settings = Settings()
