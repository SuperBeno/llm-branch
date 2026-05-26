from uuid import uuid4

import aiosqlite

from utils.time import utc_now_iso


async def get_or_create_main_branch(db: aiosqlite.Connection, conv_id: str) -> str:
    """Return the main branch id for a conversation (parent_msg_id IS NULL)."""
    cursor = await db.execute(
        """
        SELECT id FROM branches
        WHERE conv_id = ? AND parent_msg_id IS NULL
        LIMIT 1
        """,
        (conv_id,),
    )
    row = await cursor.fetchone()
    if row:
        return row["id"]

    branch_id = str(uuid4())
    now = utc_now_iso()
    await db.execute(
        """
        INSERT INTO branches (id, conv_id, parent_msg_id, title, created_at)
        VALUES (?, ?, NULL, 'Principal', ?)
        """,
        (branch_id, conv_id, now),
    )
    await db.commit()
    return branch_id


async def get_branch_id(
    db: aiosqlite.Connection,
    conv_id: str,
    branch_id: str | None,
    *,
    strict: bool = False,
) -> str:
    """
    Resolve branch id for a conversation.
    strict=True: raise ValueError if branch_id is set but missing (deleted/invalid).
    """
    if branch_id:
        cursor = await db.execute(
            "SELECT id FROM branches WHERE id = ? AND conv_id = ?",
            (branch_id, conv_id),
        )
        row = await cursor.fetchone()
        if row:
            return row["id"]
        if strict:
            raise ValueError("Branche introuvable")
    return await get_or_create_main_branch(db, conv_id)

