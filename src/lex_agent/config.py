"""Runtime settings, read from the environment and `.env` (variables prefixed with LEX_)."""

from functools import cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="LEX_", env_file=".env", extra="ignore")

    database_url: str = "postgresql://lex:lex@localhost:5432/lex"
    ollama_host: str = "http://localhost:11434"
    embed_model: str = "bge-m3"
    chat_model: str = "hf.co/speakleash/Bielik-4.5B-v3.0-Instruct-GGUF:Q8_0"


@cache
def get_settings() -> Settings:
    return Settings()
