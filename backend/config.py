from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

_ROOT = Path(__file__).resolve().parent.parent
_ENV_FILES = [str(_ROOT / ".env"), str(Path(__file__).parent / ".env")]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=_ENV_FILES,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    openai_api_key: str = ""
    anthropic_api_key: str = ""
    mistral_api_key: str = ""

    ollama_base_url: str = "http://localhost:11434"

    database_url: str = "sqlite+aiosqlite:///./chat.db"
    chroma_path: str = "./chroma_db"

    max_context_window: int = 10
    summary_threshold_tokens: int = 4000

    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]


settings = Settings()
