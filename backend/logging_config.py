"""
Configuration du logging applicatif.

Variables d'environnement :
  LOG_LEVEL=DEBUG|INFO|WARNING|ERROR  (défaut INFO)
  RAG_LOG_VERBOSE=true                  (logs RAG détaillés : requêtes, chunks, prompts)
"""
import logging
import sys

from config import settings


def setup_logging() -> None:
    level_name = settings.log_level.upper()
    level = getattr(logging, level_name, logging.INFO)

    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
        datefmt="%H:%M:%S",
        handlers=[logging.StreamHandler(sys.stdout)],
        force=True,
    )

    # Réduire le bruit des libs tierces
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("chromadb").setLevel(logging.WARNING)

    rag_logger = logging.getLogger("llm_branch.rag")
    if settings.rag_log_verbose:
        rag_logger.setLevel(logging.DEBUG)

    logging.getLogger("llm_branch").info(
        "Logging initialisé (level=%s, rag_verbose=%s)",
        level_name,
        settings.rag_log_verbose,
    )
