from .ingest import delete_conversation_collection, delete_document_chunks, ingest_document
from .prompts import format_no_match_prompt, format_off_document_prompt, format_sources_for_prompt
from .search import (
    build_embedding_query,
    is_rag_confident,
    search_multi,
    sources_for_ui,
)

__all__ = [
    # ingest
    "ingest_document",
    "delete_document_chunks",
    "delete_conversation_collection",
    # search
    "build_embedding_query",
    "search_multi",
    "is_rag_confident",
    "sources_for_ui",
    # prompts
    "format_sources_for_prompt",
    "format_no_match_prompt",
    "format_off_document_prompt",
]
