from __future__ import annotations

from config import settings
from services.embeddings import embed_texts
from services.rag_log import log_candidates, log_sources, logger

from .client import collection_name, get_chroma_client


def build_embedding_query(user_message: str, filenames: list[str]) -> str:
    """Requête pour l'embedding Chroma — sans historique (évite la dilution sémantique)."""
    parts: list[str] = []
    if filenames:
        parts.append("Fichiers uploadés : " + ", ".join(filenames))
    parts.append("Question : " + user_message)
    return "\n".join(parts)


def _filter_by_max_distance(
    candidates: list[tuple[float, dict]],
) -> list[tuple[float, dict]]:
    """Garde les chunks sous rag_max_distance, dédupliqués par doc/chunk."""
    if not candidates:
        return []

    max_dist = settings.rag_max_distance
    seen: set[str] = set()
    filtered: list[tuple[float, dict]] = []
    for dist, item in sorted(candidates, key=lambda x: x[0]):
        if dist > max_dist:
            continue
        key = f"{item.get('doc_id')}:{item.get('chunk_index')}"
        if key in seen:
            continue
        seen.add(key)
        filtered.append((dist, item))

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
    name = collection_name(conv_id)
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

    merged: dict[str, tuple[float, dict]] = {}

    for qi, query in enumerate(queries, 1):
        if not query.strip():
            continue
        raw = await _query_raw(conv_id, query, k)
        log_candidates(f"query[{qi}] brut", raw)
        filtered = _filter_by_max_distance(raw)
        logger.debug(
            "query[%d] après filtre absolu (≤%.2f): %d/%d gardé(s)",
            qi,
            settings.rag_max_distance,
            len(filtered),
            len(raw),
        )
        for dist, item in filtered:
            key = f"{item.get('doc_id')}:{item.get('chunk_index')}"
            if key not in merged or dist < merged[key][0]:
                merged[key] = (dist, item)

    union = sorted(merged.values(), key=lambda x: x[0])
    log_candidates("union", union)
    final = _select_final_sources(union, k)
    log_sources(final)
    return final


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
