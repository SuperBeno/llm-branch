from __future__ import annotations

import chromadb
from chromadb.config import Settings as ChromaSettings

from config import settings

_client: chromadb.HttpClient | None = None

COLLECTION_PREFIX = "conv_"


def collection_name(conv_id: str) -> str:
    return f"{COLLECTION_PREFIX}{conv_id}"


def get_chroma_client() -> chromadb.HttpClient:
    global _client
    if _client is None:
        _client = chromadb.HttpClient(
            host=settings.chroma_host,
            port=settings.chroma_port,
            settings=ChromaSettings(anonymized_telemetry=False),
        )
    return _client


def get_or_create_collection(conv_id: str):
    return get_chroma_client().get_or_create_collection(
        name=collection_name(conv_id),
        metadata={"conv_id": conv_id, "hnsw:space": "cosine"},
    )
