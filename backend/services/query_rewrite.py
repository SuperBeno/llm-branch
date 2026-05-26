"""
Réécriture de la question utilisateur en plusieurs requêtes de recherche (petit LLM).
L'historique est utilisé ici uniquement — pas dans les embeddings Chroma.
"""
from __future__ import annotations

import json
import re

import litellm

from config import settings
from services.app_settings import get_app_settings
from services.rag import build_embedding_query
from services.rag_log import log_queries, logger, truncate


async def rewrite_retrieval_queries(
    user_message: str,
    history: list[dict],
    filenames: list[str],
    *,
    any_structured: bool = False,
) -> list[str]:
    """
    Retourne des requêtes pour Chroma (sans historique dans les vecteurs).
    L'historique alimente seulement le LLM de rewrite.
    """
    focused = build_embedding_query(user_message, filenames)

    if not settings.rag_rewrite_enabled:
        logger.debug("RAG rewrite désactivé, requête focalisée seule")
        log_queries([focused])
        return [focused]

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

Génère exactement {settings.rag_rewrite_query_count} requêtes courtes pour la RECHERCHE VECTORIELLE.
Règles importantes :
- Si le fichier / document est en anglais, TOUTES les requêtes doivent être en ANGLAIS
  (ex. "error handling python", pas "gestion des erreurs").
- Mots-clés du sujet, synonymes EN, numéro de chapitre seulement si la question le mentionne.
- Corrige les fautes de frappe évidentes dans les requêtes (ex. Oython → Python).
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
        llm_queries = _parse_queries_json(raw)
        if llm_queries:
            merged: list[str] = []
            seen: set[str] = set()
            # Requêtes LLM d'abord (souvent EN ciblées), puis requête focalisée langue user
            for q in [*llm_queries, focused]:
                q = q.strip()
                if q and q.lower() not in seen:
                    seen.add(q.lower())
                    merged.append(q)
            result = merged[: settings.rag_rewrite_query_count + 1]
            log_queries(result)
            return result
        logger.warning("RAG rewrite: JSON invalide ou vide, fallback requête focalisée")
    except Exception as e:
        logger.exception("RAG rewrite échoué (%s), fallback requête focalisée", e)

    log_queries([focused])
    return [focused]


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
