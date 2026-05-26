"""
Réécriture de la question utilisateur en plusieurs requêtes de recherche (petit LLM).
"""
from __future__ import annotations

import json
import re

import litellm

from config import settings
from services.app_settings import get_app_settings
from services.rag import build_retrieval_query
from services.rag_log import log_queries, logger, truncate


async def rewrite_retrieval_queries(
    user_message: str,
    history: list[dict],
    filenames: list[str],
    *,
    any_structured: bool = False,
) -> list[str]:
    """
    Retourne 2–3 requêtes pour Chroma. Fallback sur build_retrieval_query si échec.
    """
    if not settings.rag_rewrite_enabled:
        queries = [build_retrieval_query(user_message, history, filenames)]
        logger.debug("RAG rewrite désactivé, requête enrichie seule")
        log_queries(queries)
        return queries

    doc_hint = ", ".join(filenames) if filenames else "document"
    struct_hint = (
        "Le document a des sections/chapitres détectés."
        if any_structured
        else "Le document n'a pas de structure claire (pas de chapitres numérotés)."
    )
    user_turns = [m["content"] for m in history if m.get("role") == "user"][-2:]
    hist = " | ".join(user_turns) if user_turns else "(aucun)"

    system = (
        "Tu génères des requêtes de recherche vectorielle dans un document uploadé. "
        "Réponds UNIQUEMENT en JSON valide, sans markdown."
    )
    user_prompt = f"""Fichiers : {doc_hint}
{struct_hint}

Historique récent : {hist}
Question : {user_message}

Génère exactement {settings.rag_rewrite_query_count} requêtes courtes (mots-clés, synonymes,
variantes FR/EN, numéros de chapitre SEULEMENT si la question les mentionne).
Ne invente pas de contenu du document.

Format :
{{"queries": ["requête 1", "requête 2", "requête 3"]}}"""

    logger.debug(
        "RAG rewrite LLM model=%s question=%s",
        settings.rag_rewrite_model,
        truncate(user_message, 120),
    )

    get_app_settings().apply_env()
    try:
        response = await litellm.acompletion(
            model=settings.rag_rewrite_model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.2,
            max_tokens=300,
        )
        raw = response.choices[0].message.content or ""
        logger.debug("RAG rewrite réponse brute: %s", truncate(raw, 500))
        queries = _parse_queries_json(raw)
        if queries:
            base = build_retrieval_query(user_message, history, filenames)
            merged: list[str] = []
            seen: set[str] = set()
            for q in [base, *queries]:
                q = q.strip()
                if q and q.lower() not in seen:
                    seen.add(q.lower())
                    merged.append(q)
            result = merged[: settings.rag_rewrite_query_count + 1]
            log_queries(result)
            return result
        logger.warning("RAG rewrite: JSON invalide ou vide, fallback")
    except Exception as e:
        logger.exception("RAG rewrite échoué (%s), fallback requête enrichie", e)

    fallback = [build_retrieval_query(user_message, history, filenames)]
    log_queries(fallback)
    return fallback


def _parse_queries_json(raw: str) -> list[str]:
    raw = raw.strip()
    try:
        data = json.loads(raw)
        if isinstance(data, dict) and isinstance(data.get("queries"), list):
            return [str(q).strip() for q in data["queries"] if str(q).strip()]
    except json.JSONDecodeError:
        pass
    match = re.search(r"\{[\s\S]*\}", raw)
    if match:
        try:
            data = json.loads(match.group())
            if isinstance(data.get("queries"), list):
                return [str(q).strip() for q in data["queries"] if str(q).strip()]
        except json.JSONDecodeError:
            pass
    return []
