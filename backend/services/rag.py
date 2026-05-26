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


def build_embedding_query(user_message: str, filenames: list[str]) -> str:
    """Requête pour l'embedding Chroma — sans historique (évite la dilution sémantique)."""
    parts: list[str] = []
    if filenames:
        parts.append("Fichiers uploadés : " + ", ".join(filenames))
    parts.append("Question : " + user_message)
    return "\n".join(parts)


def build_retrieval_query(
    user_message: str,
    history: list[dict],
    filenames: list[str],
) -> str:
    """Alias legacy : préférer build_embedding_query pour la recherche vectorielle."""
    return build_embedding_query(user_message, filenames)


def _filter_candidates_absolute(
    candidates: list[tuple[float, dict]],
) -> list[dict]:
    """Seuil absolu uniquement (pas de marge relative au meilleur match)."""
    if not candidates:
        return []

    max_dist = settings.rag_max_distance
    seen: set[str] = set()
    filtered: list[dict] = []
    for dist, item in sorted(candidates, key=lambda x: x[0]):
        if dist > max_dist:
            continue
        key = f"{item.get('doc_id')}:{item.get('chunk_index')}"
        if key in seen:
            continue
        seen.add(key)
        filtered.append(item)

    if candidates and not filtered:
        best = min(d for d, _ in candidates)
        logger.info(
            "RAG filtre absolu: tous > %.4f (meilleur=%.4f) → 0 source",
            max_dist,
            best,
        )
    else:
        logger.debug(
            "RAG filtre absolu: seuil=%.4f → %d/%d chunk(s)",
            max_dist,
            len(filtered),
            len(candidates),
        )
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
                        "chunk_role": meta.get("chunk_role"),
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
    return _filter_candidates_absolute(candidates)


async def search_multi(
    conv_id: str,
    queries: list[str],
    top_k: int | None = None,
) -> list[dict]:
    """
    Top-k par requête, filtre absolu (dist <= rag_max_distance), puis union.
    Pas de marge relative : un match intro à 0,37 ne bloque plus le chapitre à 0,46.
    """
    k = top_k or settings.rag_top_k
    if not queries:
        return []

    max_dist = settings.rag_max_distance
    merged: dict[str, tuple[float, dict]] = {}
    per_query_k = k

    for qi, query in enumerate(queries, 1):
        if not query.strip():
            continue
        raw = await _query_raw(conv_id, query, per_query_k)
        log_candidates(f"query[{qi}] brut", raw)
        kept = 0
        for dist, item in raw:
            if dist > max_dist:
                continue
            kept += 1
            key = f"{item.get('doc_id')}:{item.get('chunk_index')}"
            if key not in merged or dist < merged[key][0]:
                merged[key] = (dist, item)
        logger.debug(
            "query[%d] après filtre absolu (≤%.2f): %d/%d gardé(s)",
            qi,
            max_dist,
            kept,
            len(raw),
        )

    union = sorted(merged.values(), key=lambda x: x[0])
    log_candidates("union", union)
    filtered = _select_final_sources(union, k)
    log_sources(filtered)
    return filtered


def _source_rank_key(dist: float, item: dict) -> float:
    """Score de tri (plus bas = meilleur). Pénalise intro / métadonnées éditeur."""
    score = dist
    role = item.get("chunk_role") or ""
    if role == "intro":
        score += 0.2
    excerpt = (item.get("excerpt") or "").lower()
    if "copyright" in excerpt and "packt" in excerpt:
        score += 0.25
    if not item.get("section_title") and role not in ("section",):
        score += 0.08
    return score


def _select_final_sources(
    union: list[tuple[float, dict]],
    k: int,
) -> list[dict]:
    ranked = sorted(union, key=lambda pair: _source_rank_key(pair[0], pair[1]))
    out: list[dict] = []
    for dist, item in ranked[:k]:
        entry = dict(item)
        entry["distance"] = round(dist, 4)
        out.append(entry)
    return out


def is_rag_confident(sources: list[dict]) -> bool:
    """Meilleur chunk assez proche pour injecter les extraits dans le prompt."""
    if not sources:
        return False
    best = min(s.get("distance", 1.0) for s in sources)
    if best > settings.rag_inject_max_best_distance:
        logger.info(
            "RAG confiance: dist %.4f > %.4f",
            best,
            settings.rag_inject_max_best_distance,
        )
        return False
    return True


def sources_for_ui(sources: list[dict]) -> list[dict]:
    """Retire distance des sources renvoyées au client."""
    return [{k: v for k, v in s.items() if k != "distance"} for s in sources]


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


def _not_found_phrase(user_message: str) -> str:
    msg = user_message.lower()
    if any(c in user_message for c in "éèêàùçâîôûëï"):
        return "Je ne trouve pas cette information dans votre document."
    return "I cannot find this information in your uploaded document."


def format_sources_for_prompt(
    sources: list[dict],
    filenames: list[str],
    *,
    user_message: str = "",
    any_structured: bool = False,
) -> str:
    if not sources:
        return ""
    doc_list = ", ".join(filenames) if filenames else "fichiers uploadés"
    not_found = _not_found_phrase(user_message)
    struct_note = (
        "Le document contient des sections/chapitres : utilise surtout les extraits de chapitre pertinents."
        if any_structured
        else "Le document n'a pas de chapitres clairs : les extraits peuvent provenir de n'importe quelle partie du fichier."
    )
    lines = [
        f"L'utilisateur a uploadé : {doc_list}.",
        struct_note,
        "Réponds dans la MÊME LANGUE que la question de l'utilisateur.",
        "Les extraits peuvent être en anglais (ou autre langue que la question) : tu DOIS quand même "
        "en déduire la réponse et la reformuler dans la langue de l'utilisateur.",
        "Base ta réponse UNIQUEMENT sur les extraits ci-dessous (pas de connaissances générales hors document).",
        "Si les extraits contiennent clairement la réponse, tu DOIS la donner — ne dis pas que tu ne trouves pas.",
        f"Dis « {not_found} » UNIQUEMENT si aucun extrait ne traite du sujet de la question.",
        "",
        "Extraits :",
    ]
    for i, s in enumerate(sources, 1):
        title = s.get("section_title")
        label = f"{s['filename']}" + (f" — {title}" if title else "")
        lines.append(f"[{i}] {label} — {s['excerpt']}")
    return "\n".join(lines)


def format_no_match_prompt(filenames: list[str], *, user_message: str = "") -> str:
    doc_list = ", ".join(filenames) if filenames else "des documents"
    not_found = _not_found_phrase(user_message)
    return (
        f"L'utilisateur a uploadé {doc_list} et le RAG est activé, "
        "mais aucun extrait pertinent n'a été trouvé pour cette question. "
        "Ne réponds PAS depuis tes connaissances générales. "
        f"Réponds dans la langue de l'utilisateur avec exactement cette idée : « {not_found} » "
        "et suggère de reformuler la question."
    )


def format_off_document_prompt(filenames: list[str], *, user_message: str = "") -> str:
    """Question sans rapport avec le fichier : réponse de connaissance générale."""
    doc_list = ", ".join(filenames) if filenames else "the uploaded file(s)"
    in_french = any(c in user_message for c in "éèêàùçâîôûëï")
    if in_french:
        return (
            f"L'utilisateur a indexé : {doc_list}, mais sa question ne concerne PAS ce fichier "
            "(hors sujet par rapport au contenu indexé). "
            "Le RAG est activé mais tu dois répondre avec tes connaissances générales, "
            "dans la même langue que l'utilisateur. "
            "Commence par une courte phrase du type : « Cette réponse ne provient pas de votre document. » "
            "Puis réponds normalement à la question (ex. géographie, culture, etc.). "
            "INTERDIT de répondre « Je ne trouve pas dans votre document » — la question est hors sujet du PDF."
        )
    return (
        f"The user indexed {doc_list}, but their question is NOT about that file "
        "(off-topic relative to the indexed content). "
        "RAG is on, but answer from your general knowledge in the user's language. "
        "Begin with a short note: « This answer is not from your uploaded document. » "
        "Then answer the question normally. "
        "Do NOT say you cannot find the information in the document."
    )
