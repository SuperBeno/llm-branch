from pydantic import BaseModel, Field


class SettingsOut(BaseModel):
    ollama_base_url: str
    embedding_model: str
    max_context_window: int
    summary_threshold_tokens: int
    openai_api_key_set: bool
    anthropic_api_key_set: bool
    mistral_api_key_set: bool


class SettingsUpdate(BaseModel):
    ollama_base_url: str | None = None
    embedding_model: str | None = Field(None, min_length=3)
    max_context_window: int | None = Field(None, ge=1, le=100)
    summary_threshold_tokens: int | None = Field(None, ge=500, le=100_000)
    # None = ne pas modifier, "" = effacer
    openai_api_key: str | None = None
    anthropic_api_key: str | None = None
    mistral_api_key: str | None = None
