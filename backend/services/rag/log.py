"""Helpers de log pour le pipeline RAG (troncature, formatage)."""
from __future__ import annotations

import logging

logger = logging.getLogger("llm_branch.rag")


def truncate(text: str, max_len: int = 280) -> str:
    text = (text or "").replace("\n", " ↵ ")
    if len(text) <= max_len:
        return text
    return text[: max_len - 1] + "…"


def log_queries(queries: list[str]) -> None:
    logger.info("RAG rewrite → %d requête(s) de recherche", len(queries))
    for i, q in enumerate(queries, 1):
        logger.debug("  query[%d]: %s", i, truncate(q, 400))


def log_candidates(
    label: str,
    candidates: list[tuple[float, dict]],
) -> None:
    logger.debug("%s → %d candidat(s) brut(s)", label, len(candidates))
    for dist, item in sorted(candidates, key=lambda x: x[0]):
        logger.debug(
            "  dist=%.4f | %s | chunk=%s | %s | %s",
            dist,
            item.get("filename", "?"),
            item.get("chunk_index", "?"),
            item.get("section_title") or "-",
            truncate(item.get("excerpt", ""), 120),
        )


def log_sources(sources: list[dict]) -> None:
    if not sources:
        logger.info("RAG retrieval → 0 source retenue")
        return
    logger.info("RAG retrieval → %d source(s) retenue(s)", len(sources))
    for i, s in enumerate(sources, 1):
        logger.info(
            "  source[%d] %s chunk=%s | %s",
            i,
            s.get("filename"),
            s.get("chunk_index"),
            truncate(s.get("excerpt", ""), 160),
        )


def log_llm_context(messages: list[dict]) -> None:
    logger.debug("Contexte LLM (%d messages) :", len(messages))
    for i, m in enumerate(messages):
        role = m.get("role", "?")
        content = m.get("content", "")
        if role == "system" and len(content) > 500:
            logger.debug(
                "  [%d] system (%d chars): %s …",
                i,
                len(content),
                truncate(content, 400),
            )
        else:
            logger.debug("  [%d] %s: %s", i, role, truncate(content, 300))


def log_system_prompt(content: str, *, kind: str) -> None:
    logger.info("RAG prompt système (%s, %d chars)", kind, len(content))
    if logger.isEnabledFor(logging.DEBUG):
        logger.debug("--- début prompt ---\n%s\n--- fin prompt ---", content)
