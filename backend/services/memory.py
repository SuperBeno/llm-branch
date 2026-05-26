import aiosqlite

from services.app_settings import get_app_settings
from services.branch import get_active_path_ids
from services.query_rewrite import rewrite_retrieval_queries
from services.rag import (
    format_no_match_prompt,
    format_off_document_prompt,
    format_sources_for_prompt,
    is_rag_confident,
    search_multi,
    sources_for_ui,
)
from services.rag_log import log_llm_context, log_system_prompt, logger, truncate

# none | document | off_document | no_match
RagMode = str


async def _get_document_filenames(
    db: aiosqlite.Connection, conv_id: str
) -> list[str]:
    cursor = await db.execute(
        "SELECT filename FROM documents WHERE conv_id = ? ORDER BY created_at",
        (conv_id,),
    )
    rows = await cursor.fetchall()
    return [r["filename"] for r in rows]


async def _any_document_structured(
    db: aiosqlite.Connection, conv_id: str
) -> bool:
    cursor = await db.execute(
        "SELECT structure_detected FROM documents WHERE conv_id = ?",
        (conv_id,),
    )
    rows = await cursor.fetchall()
    return any(bool(r["structure_detected"]) for r in rows)


async def get_branch_history_messages(
    db: aiosqlite.Connection,
    conv_id: str,
    branch_id: str,
    n: int | None = None,
) -> list[dict]:
    limit = n or get_app_settings().get().max_context_window
    path_ids = await get_active_path_ids(db, conv_id, branch_id)
    if not path_ids:
        return []

    path_ids = path_ids[-limit:]

    placeholders = ",".join("?" * len(path_ids))
    cursor = await db.execute(
        f"""
        SELECT role, content, id FROM messages
        WHERE id IN ({placeholders})
        """,
        path_ids,
    )
    rows = await cursor.fetchall()
    by_id = {row["id"]: row for row in rows}
    return [
        {"role": by_id[mid]["role"], "content": by_id[mid]["content"]}
        for mid in path_ids
        if mid in by_id
    ]


async def get_last_n_messages(
    db: aiosqlite.Connection,
    conv_id: str,
    branch_id: str,
    n: int | None = None,
) -> list[dict]:
    return await get_branch_history_messages(db, conv_id, branch_id, n)


async def _is_rag_enabled(db: aiosqlite.Connection, conv_id: str) -> bool:
    cursor = await db.execute(
        "SELECT rag_enabled FROM conversations WHERE id = ?", (conv_id,)
    )
    row = await cursor.fetchone()
    return bool(row and row["rag_enabled"])


async def build_context(
    db: aiosqlite.Connection,
    conv_id: str,
    branch_id: str,
    user_message: str,
) -> tuple[list[dict], list[dict], RagMode]:
    """
    Retourne (messages LLM, sources pour l'UI, mode RAG).
    mode: none | document | off_document | no_match
    """
    recent = await get_branch_history_messages(db, conv_id, branch_id)
    messages: list[dict] = list(recent)
    ui_sources: list[dict] = []
    rag_mode: RagMode = "none"

    if await _is_rag_enabled(db, conv_id):
        filenames = await _get_document_filenames(db, conv_id)
        if filenames:
            logger.info(
                "RAG actif conv=%s branch=%s files=%s question=%s",
                conv_id,
                branch_id,
                filenames,
                truncate(user_message, 100),
            )
            any_structured = await _any_document_structured(db, conv_id)
            queries = await rewrite_retrieval_queries(
                user_message,
                recent,
                filenames,
                any_structured=any_structured,
            )
            raw_sources = await search_multi(conv_id, queries)

            if raw_sources and is_rag_confident(raw_sources):
                rag_mode = "document"
                ui_sources = sources_for_ui(raw_sources)
                best = min(s["distance"] for s in raw_sources)
                logger.info("RAG mode=document best_dist=%.4f", best)
                sys_content = format_sources_for_prompt(
                    ui_sources,
                    filenames,
                    user_message=user_message,
                    any_structured=any_structured,
                )
                log_system_prompt(sys_content, kind="sources")
                messages.append({"role": "system", "content": sys_content})
            elif raw_sources:
                best = min(s["distance"] for s in raw_sources)
                rag_mode = "off_document"
                logger.info(
                    "RAG mode=off_document (chunks faibles) best_dist=%.4f",
                    best,
                )
                sys_content = format_off_document_prompt(
                    filenames, user_message=user_message
                )
                log_system_prompt(sys_content, kind="off_document")
                messages.append({"role": "system", "content": sys_content})
            else:
                rag_mode = "no_match"
                sys_content = format_no_match_prompt(
                    filenames, user_message=user_message
                )
                log_system_prompt(sys_content, kind="no_match")
                messages.append({"role": "system", "content": sys_content})

    messages.append({"role": "user", "content": user_message})
    log_llm_context(messages)
    return messages, ui_sources, rag_mode
