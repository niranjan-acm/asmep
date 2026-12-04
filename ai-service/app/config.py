from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="AI_", env_file=".env", extra="ignore")

    django_base_url: str = "http://localhost:8000"
    llm_provider: str = "anthropic"
    llm_api_key: str = ""


settings = Settings()
