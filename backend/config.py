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
    chroma_host: str = "localhost"
    chroma_port: int = 8001

    embedding_model: str = "ollama/nomic-embed-text"
    rag_chunk_size: int = 512
    rag_chunk_overlap: int = 50
    rag_top_k: int = 5
    # Distance cosine Chroma (0 = identique). Au-delà → hors sujet (filtre absolu).
    rag_max_distance: float = 0.50
    # Meilleur match doit être ≤ cette valeur pour injecter les extraits (sinon hors document).
    rag_inject_max_best_distance: float = 0.40
    rag_max_upload_bytes: int = 10 * 1024 * 1024
    rag_intro_chars: int = 2000
    rag_min_structure_headings: int = 2

    rag_rewrite_enabled: bool = True
    rag_rewrite_model: str = "ollama/llama3.2"
    rag_rewrite_query_count: int = 3

    log_level: str = "INFO"
    rag_log_verbose: bool = False

    max_context_window: int = 10
    summary_threshold_tokens: int = 4000

    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]


settings = Settings()
