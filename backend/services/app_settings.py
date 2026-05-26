import json
import os
from dataclasses import dataclass
from pathlib import Path

from config import Settings

_DATA_DIR = Path(__file__).resolve().parent.parent / "data"
_SETTINGS_FILE = _DATA_DIR / "user_settings.json"

PERSISTED_KEYS = (
    "openai_api_key",
    "anthropic_api_key",
    "mistral_api_key",
    "ollama_base_url",
    "embedding_model",
    "max_context_window",
    "summary_threshold_tokens",
)


@dataclass
class RuntimeSettings:
    openai_api_key: str = ""
    anthropic_api_key: str = ""
    mistral_api_key: str = ""
    ollama_base_url: str = "http://localhost:11434"
    embedding_model: str = "ollama/nomic-embed-text"
    max_context_window: int = 10
    summary_threshold_tokens: int = 4000


_manager: "AppSettingsManager | None" = None


class AppSettingsManager:
    def __init__(self) -> None:
        self._runtime = RuntimeSettings()
        self.reload()

    def reload(self) -> None:
        base = Settings()
        overrides = self._read_file()
        self._runtime = RuntimeSettings(
            openai_api_key=overrides.get("openai_api_key", base.openai_api_key) or "",
            anthropic_api_key=overrides.get("anthropic_api_key", base.anthropic_api_key) or "",
            mistral_api_key=overrides.get("mistral_api_key", base.mistral_api_key) or "",
            ollama_base_url=overrides.get("ollama_base_url", base.ollama_base_url),
            embedding_model=overrides.get("embedding_model", base.embedding_model),
            max_context_window=int(
                overrides.get("max_context_window", base.max_context_window)
            ),
            summary_threshold_tokens=int(
                overrides.get("summary_threshold_tokens", base.summary_threshold_tokens)
            ),
        )
        self.apply_env()

    def get(self) -> RuntimeSettings:
        return self._runtime

    def to_public(self) -> dict:
        r = self._runtime
        return {
            "ollama_base_url": r.ollama_base_url,
            "embedding_model": r.embedding_model,
            "max_context_window": r.max_context_window,
            "summary_threshold_tokens": r.summary_threshold_tokens,
            "openai_api_key_set": bool(r.openai_api_key),
            "anthropic_api_key_set": bool(r.anthropic_api_key),
            "mistral_api_key_set": bool(r.mistral_api_key),
        }

    def update(self, patch: dict) -> RuntimeSettings:
        data = self._read_file()
        r = self._runtime

        if patch.get("ollama_base_url") is not None:
            r.ollama_base_url = patch["ollama_base_url"]
            data["ollama_base_url"] = r.ollama_base_url
        if patch.get("embedding_model") is not None:
            r.embedding_model = patch["embedding_model"]
            data["embedding_model"] = r.embedding_model
        if patch.get("max_context_window") is not None:
            r.max_context_window = patch["max_context_window"]
            data["max_context_window"] = r.max_context_window
        if patch.get("summary_threshold_tokens") is not None:
            r.summary_threshold_tokens = patch["summary_threshold_tokens"]
            data["summary_threshold_tokens"] = r.summary_threshold_tokens

        for key in ("openai_api_key", "anthropic_api_key", "mistral_api_key"):
            if key not in patch or patch[key] is None:
                continue
            value = patch[key]
            if value == "":
                setattr(r, key, "")
                data.pop(key, None)
            else:
                setattr(r, key, value)
                data[key] = value

        self._write_file(data)
        self.apply_env()
        return r

    def apply_env(self) -> None:
        r = self._runtime
        os.environ["OLLAMA_API_BASE"] = r.ollama_base_url
        os.environ["OPENAI_API_KEY"] = r.openai_api_key or ""
        os.environ["ANTHROPIC_API_KEY"] = r.anthropic_api_key or ""
        os.environ["MISTRAL_API_KEY"] = r.mistral_api_key or ""

    def _read_file(self) -> dict:
        if not _SETTINGS_FILE.exists():
            return {}
        try:
            return json.loads(_SETTINGS_FILE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return {}

    def _write_file(self, data: dict) -> None:
        _DATA_DIR.mkdir(parents=True, exist_ok=True)
        filtered = {k: data[k] for k in PERSISTED_KEYS if k in data}
        _SETTINGS_FILE.write_text(
            json.dumps(filtered, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )


def get_app_settings() -> AppSettingsManager:
    global _manager
    if _manager is None:
        _manager = AppSettingsManager()
    return _manager
