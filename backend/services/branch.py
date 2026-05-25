from datetime import datetime, timezone
from uuid import uuid4

import aiosqlite


async def get_or_create_main_branch(
    db: aiosqlite.Connection, conv_id: str
) -> str:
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
    now = datetime.now(timezone.utc).isoformat()
    await db.execute(
        """
        INSERT INTO branches (id, conv_id, parent_msg_id, title, created_at)
        VALUES (?, ?, NULL, 'Principal', ?)
        """,
        (branch_id, conv_id, now),
    )
    await db.commit()
    return branch_id


async def get_branch_id(db: aiosqlite.Connection, conv_id: str, branch_id: str | None) -> str:
    if branch_id:
        cursor = await db.execute(
            "SELECT id FROM branches WHERE id = ? AND conv_id = ?",
            (branch_id, conv_id),
        )
        row = await cursor.fetchone()
        if row:
            return row["id"]
    return await get_or_create_main_branch(db, conv_id)
