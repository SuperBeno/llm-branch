import aiosqlite

from services.app_settings import get_app_settings
from services.branch import get_active_path_ids


async def get_branch_history_messages(
    db: aiosqlite.Connection,
    conv_id: str,
    branch_id: str,
    n: int | None = None,
) -> list[dict]:
    """
    Full linear history for LLM: shared prefix (via parent_id) + messages on this branch.
    """
    limit = n or get_app_settings().get().max_context_window
    path_ids = await get_active_path_ids(db, conv_id, branch_id)
    if not path_ids:
        return []

    # Keep last N messages of the full thread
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
    """Return the last N messages for a branch thread (includes shared prefix)."""
    return await get_branch_history_messages(db, conv_id, branch_id, n)


async def build_context(
    db: aiosqlite.Connection,
    conv_id: str,
    branch_id: str,
    user_message: str,
) -> list[dict]:
    """Sliding window on full branch thread. Summaries/RAG come in later phases."""
    recent = await get_branch_history_messages(db, conv_id, branch_id)
    messages = list(recent)
    messages.append({"role": "user", "content": user_message})
    return messages
