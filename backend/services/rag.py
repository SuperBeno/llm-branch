from __future__ import annotations

import chromadb
from chromadb.config import Settings as ChromaSettings

from config import settings
from services.document_index import build_index_chunks
from services.embeddings import embed_texts
from services.rag_log import (
    log_candidates,
    log_sources,
    logger,
    truncate,
)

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
) -> tuple[int, bool]:
    """Indexe un document. Retourne (nombre de chunks, structure_detected)."""
    indexed, structure_detected = build_index_chunks(text, filename)
    if not indexed:
        raise ValueError("Aucun texte extractible dans le document")

    texts = [c.text for c in indexed]
    embeddings = await embed_texts(texts)
    collection = _get_or_create_collection(conv_id)

    ids = [f"{doc_id}_{c.chunk_index}" for c in indexed]
    metadatas = [
        {
            "doc_id": doc_id,
            "filename": filename,
            "chunk_index": c.chunk_index,
            "chunk_role": c.chunk_role,
            "section_title": c.section_title or "",
            "structure_detected": 1 if structure_detected else 0,
        }
        for c in indexed
    ]

    collection.add(
        ids=ids,
        embeddings=embeddings,
        documents=texts,
        metadatas=metadatas,
    )
    logger.info(
        "RAG ingest conv=%s file=%s chunks=%d structured=%s",
        conv_id,
        filename,
        len(indexed),
        structure_detected,
    )
    for c in indexed[:3]:
        logger.debug(
            "  chunk[%s] role=%s section=%s | %s",
            c.chunk_index,
            c.chunk_role,
            c.section_title or "-",
            truncate(c.text, 100),
        )
    if len(indexed) > 3:
        logger.debug("  … et %d autre(s) chunk(s)", len(indexed) - 3)
    return len(indexed), structure_detected


def build_retrieval_query(
    user_message: str,
    history: list[dict],
    filenames: list[str],
) -> str:
    parts: list[str] = []
    if filenames:
        parts.append("Fichiers uploadés : " + ", ".join(filenames))
    user_turns = [m["content"] for m in history if m.get("role") == "user"][-3:]
    if user_turns:
        parts.append("Historique utilisateur : " + " | ".join(user_turns))
    parts.append("Question actuelle : " + user_message)
    return "\n".join(parts)


def _filter_candidates(
    candidates: list[tuple[float, dict]],
) -> list[dict]:
    if not candidates:
        return []

    max_dist = settings.rag_max_distance
    best_dist = min(d for d, _ in candidates)
    if best_dist > max_dist:
        logger.info(
            "RAG filtre: meilleur dist=%.4f > seuil=%.4f → 0 source",
            best_dist,
            max_dist,
        )
        return []

    relative_cap = best_dist * (1.0 + settings.rag_relative_margin)
    cutoff = min(max_dist, relative_cap)
    logger.debug(
        "RAG filtre: best=%.4f cutoff=%.4f (max=%.4f)",
        best_dist,
        cutoff,
        max_dist,
    )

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


async def _query_raw(
    conv_id: str,
    query: str,
    n_results: int,
) -> list[tuple[float, dict]]:
    client = get_chroma_client()
    name = _collection_name(conv_id)
    try:
        collection = client.get_collection(name)
    except Exception as e:
        logger.warning("RAG collection absente conv=%s: %s", conv_id, e)
        return []

    count = collection.count()
    if count == 0:
        return []

    query_embedding = (await embed_texts([query]))[0]
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(n_results, count),
        include=["documents", "metadatas", "distances"],
    )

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
                        "section_title": meta.get("section_title") or None,
                        "excerpt": text[:500] if text else "",
                    },
                )
            )
    return candidates


async def search(
    conv_id: str,
    query: str,
    top_k: int | None = None,
) -> list[dict]:
    k = top_k or settings.rag_top_k
    candidates = await _query_raw(conv_id, query, k)
    return _filter_candidates(candidates)


async def search_multi(
    conv_id: str,
    queries: list[str],
    top_k: int | None = None,
) -> list[dict]:
    """Fusionne les résultats de plusieurs requêtes (meilleure distance par chunk)."""
    k = top_k or settings.rag_top_k
    if not queries:
        return []

    merged: dict[str, tuple[float, dict]] = {}
    per_query = max(k, 3)

    for qi, query in enumerate(queries, 1):
        if not query.strip():
            continue
        raw = await _query_raw(conv_id, query, per_query)
        log_candidates(f"query[{qi}]", raw)
        for dist, item in raw:
            key = f"{item.get('doc_id')}:{item.get('chunk_index')}"
            if key not in merged or dist < merged[key][0]:
                merged[key] = (dist, item)

    candidates = list(merged.values())
    log_candidates("fusionné", candidates)
    filtered = _filter_candidates(candidates)[:k]
    log_sources(filtered)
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


def format_sources_for_prompt(
    sources: list[dict],
    filenames: list[str],
    *,
    any_structured: bool = False,
) -> str:
    if not sources:
        return ""
    doc_list = ", ".join(filenames) if filenames else "fichiers uploadés"
    struct_note = (
        "Le document contient des sections/chapitres : privilégie les extraits dont le titre correspond à la question."
        if any_structured
        else "Le document n'a pas de chapitres clairs : les extraits peuvent provenir de n'importe quelle partie du fichier."
    )
    lines = [
        f"L'utilisateur a uploadé : {doc_list}.",
        struct_note,
        "Tu DOIS répondre UNIQUEMENT à partir des extraits ci-dessous.",
        "INTERDIT d'utiliser tes connaissances générales (internet, livres connus, etc.).",
        "Si la réponse n'est pas dans les extraits, dis : "
        "\"Je ne trouve pas cette information dans votre document.\"",
        "",
        "Extraits :",
    ]
    for i, s in enumerate(sources, 1):
        title = s.get("section_title")
        label = f"{s['filename']}" + (f" — {title}" if title else "")
        lines.append(f"[{i}] {label} — {s['excerpt']}")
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
