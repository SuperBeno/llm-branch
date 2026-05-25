import aiosqlite

from services.app_settings import get_app_settings


async def get_last_n_messages(
    db: aiosqlite.Connection,
    conv_id: str,
    branch_id: str,
    n: int | None = None,
) -> list[dict]:
    """Return the last N messages for a branch, formatted for LiteLLM."""
    limit = n or get_app_settings().get().max_context_window
    cursor = await db.execute(
        """
        SELECT role, content FROM (
            SELECT role, content, created_at FROM messages
            WHERE conv_id = ? AND branch_id = ?
            ORDER BY created_at DESC
            LIMIT ?
        ) ORDER BY created_at ASC
        """,
        (conv_id, branch_id, limit),
    )
    rows = await cursor.fetchall()
    return [{"role": row["role"], "content": row["content"]} for row in rows]


async def build_context(
    db: aiosqlite.Connection,
    conv_id: str,
    branch_id: str,
    user_message: str,
) -> list[dict]:
    """Phase 1: sliding window only. Summaries/RAG come in later phases."""
    recent = await get_last_n_messages(db, conv_id, branch_id)
    messages = list(recent)
    messages.append({"role": "user", "content": user_message})
    return messages
