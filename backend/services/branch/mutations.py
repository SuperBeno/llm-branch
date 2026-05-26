from uuid import uuid4

import aiosqlite

from models.branch import BranchOut
from models.message import MessageOut
from utils.time import utc_now_iso

from .mappers import row_to_branch, row_to_message
from .resolve import get_or_create_main_branch


def _collect_descendant_branch_ids(
    branch_id: str,
    branches: list[BranchOut],
    messages_by_id: dict[str, MessageOut],
) -> list[str]:
    """Child branches forked from a message on branch_id (recursive)."""
    descendants: list[str] = []
    for b in branches:
        if not b.parent_msg_id:
            continue
        fork_msg = messages_by_id.get(b.parent_msg_id)
        if fork_msg and fork_msg.branch_id == branch_id:
            descendants.append(b.id)
            descendants.extend(
                _collect_descendant_branch_ids(b.id, branches, messages_by_id)
            )
    return descendants


async def rename_branch(
    db: aiosqlite.Connection,
    conv_id: str,
    branch_id: str,
    title: str,
) -> BranchOut:
    """Update a branch title. Raises ValueError if title is empty or branch missing."""
    title = (title or "").strip()
    if not title:
        raise ValueError("Le titre ne peut pas être vide")

    cursor = await db.execute(
        "SELECT * FROM branches WHERE id = ? AND conv_id = ?",
        (branch_id, conv_id),
    )
    row = await cursor.fetchone()
    if not row:
        raise ValueError("Branche introuvable")

    await db.execute(
        "UPDATE branches SET title = ? WHERE id = ? AND conv_id = ?",
        (title, branch_id, conv_id),
    )
    await db.commit()

    cursor = await db.execute("SELECT * FROM branches WHERE id = ?", (branch_id,))
    return row_to_branch(await cursor.fetchone())


async def delete_branch(
    db: aiosqlite.Connection,
    conv_id: str,
    branch_id: str,
) -> str:
    """
    Delete a branch and its descendants. Returns main_branch_id.
    Raises ValueError if branch is main or not found.
    """
    main_branch_id = await get_or_create_main_branch(db, conv_id)
    if branch_id == main_branch_id:
        raise ValueError("Impossible de supprimer la branche principale")

    cursor = await db.execute(
        "SELECT * FROM branches WHERE id = ? AND conv_id = ?",
        (branch_id, conv_id),
    )
    if not await cursor.fetchone():
        raise ValueError("Branche introuvable")

    mc = await db.execute("SELECT * FROM messages WHERE conv_id = ?", (conv_id,))
    messages = [row_to_message(r) for r in await mc.fetchall()]
    messages_by_id = {m.id: m for m in messages}

    bc = await db.execute("SELECT * FROM branches WHERE conv_id = ?", (conv_id,))
    branches = [row_to_branch(r) for r in await bc.fetchall()]

    to_delete = [branch_id] + _collect_descendant_branch_ids(
        branch_id, branches, messages_by_id
    )

    for bid in reversed(to_delete):
        await db.execute(
            "DELETE FROM messages WHERE conv_id = ? AND branch_id = ?",
            (conv_id, bid),
        )
        await db.execute(
            "DELETE FROM summaries WHERE conv_id = ? AND branch_id = ?",
            (conv_id, bid),
        )
        await db.execute(
            "DELETE FROM branches WHERE id = ? AND conv_id = ?",
            (bid, conv_id),
        )

    await db.commit()
    return main_branch_id


async def fork_from_message(
    db: aiosqlite.Connection,
    conv_id: str,
    message_id: str,
    title: str | None = None,
) -> BranchOut:
    """Create a branch starting after message_id; next send uses parent_id=message_id."""
    cursor = await db.execute(
        "SELECT id, conv_id FROM messages WHERE id = ? AND conv_id = ?",
        (message_id, conv_id),
    )
    msg = await cursor.fetchone()
    if not msg:
        raise ValueError("Message introuvable")

    branch_id = str(uuid4())
    now = utc_now_iso()
    branch_title = title or "Nouvelle branche"
    await db.execute(
        """
        INSERT INTO branches (id, conv_id, parent_msg_id, title, created_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        (branch_id, conv_id, message_id, branch_title, now),
    )
    await db.commit()

    cursor = await db.execute("SELECT * FROM branches WHERE id = ?", (branch_id,))
    row = await cursor.fetchone()
    return row_to_branch(row)

