from litellm import aembedding

from services.app_settings import get_app_settings


async def embed_texts(texts: list[str], model: str | None = None) -> list[list[float]]:
    if not texts:
        return []
    model = model or get_app_settings().get().embedding_model
    response = await aembedding(model=model, input=texts)
    data = sorted(response.data, key=lambda x: x["index"] if isinstance(x, dict) else x.index)
    out: list[list[float]] = []
    for item in data:
        emb = item["embedding"] if isinstance(item, dict) else item.embedding
        out.append(emb)
    return out
