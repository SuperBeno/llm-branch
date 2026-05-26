from __future__ import annotations

from uuid import uuid4

import chromadb
from chromadb.config import Settings as ChromaSettings

from config import settings
from services.chunking import split_text
from services.embeddings import embed_texts

_client: chromadb.HttpClient | None = None

COLLECTION_PREFIX = "conv_"


def _collection_name(conv_id: str) -> str:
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


def _get_or_create_collection(conv_id: str):
    client = get_chroma_client()
    return client.get_or_create_collection(
        name=_collection_name(conv_id),
        metadata={"conv_id": conv_id, "hnsw:space": "cosine"},
    )


async def ingest_document(
    conv_id: str,
    doc_id: str,
    filename: str,
    text: str,
) -> int:
    raw_chunks = split_text(
        text,
        chunk_size=settings.rag_chunk_size,
        overlap=settings.rag_chunk_overlap,
    )
    if not raw_chunks:
        raise ValueError("Aucun texte extractible dans le document")

    # Préfixe fichier : améliore la recherche (« Clean Code », titre, etc.)
    chunks = [f"[{filename}]\n{c}" for c in raw_chunks]

    embeddings = await embed_texts(chunks)
    collection = _get_or_create_collection(conv_id)

    ids = [f"{doc_id}_{i}" for i in range(len(chunks))]
    metadatas = [
        {
            "doc_id": doc_id,
            "filename": filename,
            "chunk_index": i,
        }
        for i in range(len(chunks))
    ]

    collection.add(
        ids=ids,
        embeddings=embeddings,
        documents=chunks,
        metadatas=metadatas,
    )
    return len(chunks)


def build_retrieval_query(
    user_message: str,
    history: list[dict],
    filenames: list[str],
) -> str:
    """
    Requête enrichie pour l'embedding : noms de fichiers + derniers messages user
    (résout « le livre que j'ai partagé », typos partielles, etc.).
    """
    parts: list[str] = []
    if filenames:
        parts.append("Fichiers uploadés : " + ", ".join(filenames))
    user_turns = [m["content"] for m in history if m.get("role") == "user"][-3:]
    if user_turns:
        parts.append("Historique utilisateur : " + " | ".join(user_turns))
    parts.append("Question actuelle : " + user_message)
    return "\n".join(parts)


async def search(
    conv_id: str,
    query: str,
    top_k: int | None = None,
) -> list[dict]:
    """Retourne les chunks les plus pertinents pour une requête."""
    k = top_k or settings.rag_top_k
    client = get_chroma_client()
    name = _collection_name(conv_id)
    try:
        collection = client.get_collection(name)
    except Exception:
        return []

    count = collection.count()
    if count == 0:
        return []

    query_embedding = (await embed_texts([query]))[0]
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(k, count),
        include=["documents", "metadatas", "distances"],
    )

    max_dist = settings.rag_max_distance
    candidates: list[tuple[float, dict]] = []
    docs = results.get("documents") or [[]]
    metas = results.get("metadatas") or [[]]
    dists = results.get("distances") or [[]]
    for doc_list, meta_list, dist_list in zip(docs, metas, dists):
        for text, meta, dist in zip(
            doc_list or [], meta_list or [], dist_list or []
        ):
            if dist is None:
                continue
            candidates.append(
                (
                    float(dist),
                    {
                        "filename": meta.get("filename", "document"),
                        "doc_id": meta.get("doc_id"),
                        "chunk_index": meta.get("chunk_index"),
                        "excerpt": text[:500] if text else "",
                    },
                )
            )

    if not candidates:
        return []

    best_dist = min(d for d, _ in candidates)
    if best_dist > max_dist:
        return []

    # Chunks proches du meilleur match (même passage / chapitre voisin)
    relative_cap = best_dist * (1.0 + settings.rag_relative_margin)
    cutoff = min(max_dist, relative_cap)

    seen: set[str] = set()
    filtered: list[dict] = []
    for dist, item in sorted(candidates, key=lambda x: x[0]):
        if dist > cutoff:
            continue
        key = f"{item.get('doc_id')}:{item.get('chunk_index')}"
        if key in seen:
            continue
        seen.add(key)
        filtered.append(item)
    return filtered


def delete_document_chunks(conv_id: str, doc_id: str) -> None:
    client = get_chroma_client()
    name = _collection_name(conv_id)
    try:
        collection = client.get_collection(name)
    except Exception:
        return
    collection.delete(where={"doc_id": doc_id})


def delete_conversation_collection(conv_id: str) -> None:
    client = get_chroma_client()
    name = _collection_name(conv_id)
    try:
        client.delete_collection(name)
    except Exception:
        pass


def format_sources_for_prompt(sources: list[dict], filenames: list[str]) -> str:
    if not sources:
        return ""
    doc_list = ", ".join(filenames) if filenames else "fichiers uploadés"
    lines = [
        f"L'utilisateur a uploadé : {doc_list}.",
        "Tu DOIS répondre UNIQUEMENT à partir des extraits ci-dessous.",
        "INTERDIT d'utiliser tes connaissances générales (internet, livres connus, Wikipedia, etc.) "
        "même si tu « connais » le sujet — seuls les extraits comptent.",
        "Si la réponse n'est pas dans les extraits, dis : "
        "\"Je ne trouve pas cette information dans votre document.\"",
        "",
        "Extraits :",
    ]
    for i, s in enumerate(sources, 1):
        lines.append(f"[{i}] {s['filename']} — {s['excerpt']}")
    return "\n".join(lines)


def format_no_match_prompt(filenames: list[str]) -> str:
    doc_list = ", ".join(filenames) if filenames else "des documents"
    return (
        f"L'utilisateur a uploadé {doc_list} et le RAG est activé, "
        "mais aucun extrait pertinent n'a été trouvé pour cette question. "
        "Ne réponds PAS depuis tes connaissances générales sur le contenu supposé du fichier. "
        "Indique clairement que l'information ne figure pas dans le document uploadé "
        "et suggère de reformuler ou de vérifier que le bon fichier est indexé."
    )
