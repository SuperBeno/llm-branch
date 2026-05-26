import aiosqlite

from services.app_settings import get_app_settings
from services.branch import get_active_path_ids
from services.query_rewrite import rewrite_retrieval_queries
from services.rag import (
    format_no_match_prompt,
    format_sources_for_prompt,
    search_multi,
)
from services.rag_log import log_llm_context, log_system_prompt, logger, truncate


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
) -> tuple[list[dict], list[dict]]:
    recent = await get_branch_history_messages(db, conv_id, branch_id)
    messages: list[dict] = list(recent)
    sources: list[dict] = []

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
            sources = await search_multi(conv_id, queries)
            if sources:
                sys_content = format_sources_for_prompt(
                    sources, filenames, any_structured=any_structured
                )
                log_system_prompt(sys_content, kind="sources")
                messages.append({"role": "system", "content": sys_content})
            else:
                sys_content = format_no_match_prompt(filenames)
                log_system_prompt(sys_content, kind="no_match")
                messages.append({"role": "system", "content": sys_content})

    messages.append({"role": "user", "content": user_message})
    log_llm_context(messages)
    return messages, sources
