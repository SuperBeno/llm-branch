from collections.abc import AsyncIterator

import litellm

from services.app_settings import get_app_settings

PROVIDER_MAP = {
    "ollama": lambda m: f"ollama/{m}",
    "openai": lambda m: f"openai/{m}",
    "mistral": lambda m: f"mistral/{m}",
    "anthropic": lambda m: f"anthropic/{m}",
}

# Modèles API connus (affichés même si la clé n'est pas configurée)
API_MODELS = [
    {"id": "openai/gpt-4o", "provider": "openai", "name": "GPT-4o"},
    {"id": "openai/gpt-4o-mini", "provider": "openai", "name": "GPT-4o Mini"},
    {"id": "anthropic/claude-sonnet-4-6", "provider": "anthropic", "name": "Claude Sonnet 4.6"},
    {"id": "mistral/mistral-large-latest", "provider": "mistral", "name": "Mistral Large"},
]


async def stream_completion(
    model_string: str,
    messages: list[dict],
    **kwargs,
) -> AsyncIterator[str]:
    """Stream tokens from any provider via LiteLLM."""
    get_app_settings().apply_env()
    response = await litellm.acompletion(
        model=model_string,
        messages=messages,
        stream=True,
        **kwargs,
    )
    async for chunk in response:
        delta = chunk.choices[0].delta.content
        if delta:
            yield delta


async def list_ollama_models() -> list[dict]:
    """Fetch models from local Ollama instance."""
    import httpx

    cfg = get_app_settings().get()
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(f"{cfg.ollama_base_url}/api/tags")
            resp.raise_for_status()
            data = resp.json()
            return [
                {
                    "id": f"ollama/{m['name']}",
                    "provider": "ollama",
                    "name": m["name"],
                }
                for m in data.get("models", [])
            ]
    except Exception:
        return []


async def list_available_models() -> list[dict]:
    """Merge Ollama + API models; set available=True when provider key is configured."""
    cfg = get_app_settings().get()
    models = await list_ollama_models()
    for m in API_MODELS:
        provider = m["provider"]
        key_map = {
            "openai": cfg.openai_api_key,
            "anthropic": cfg.anthropic_api_key,
            "mistral": cfg.mistral_api_key,
        }
        if key_map.get(provider):
            models.append({**m, "available": True})
        else:
            models.append({**m, "available": False})
    for m in models:
        if m.get("provider") == "ollama":
            m["available"] = True
    return models
