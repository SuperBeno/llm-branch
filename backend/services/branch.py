from datetime import datetime, timezone
from uuid import uuid4

import aiosqlite

from models.branch import BranchOut
from models.message import MessageOut, parse_sources_field
from models.tree import ConversationTreeOut, ForkPointOut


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


def _row_to_branch(row: aiosqlite.Row) -> BranchOut:
    """Map a branches table row to BranchOut."""
    return BranchOut(
        id=row["id"],
        conv_id=row["conv_id"],
        parent_msg_id=row["parent_msg_id"],
        title=row["title"],
        created_at=datetime.fromisoformat(row["created_at"]),
    )


def _row_to_message(row: aiosqlite.Row) -> MessageOut:
    """Map a messages table row to MessageOut."""
    return MessageOut(
        id=row["id"],
        conv_id=row["conv_id"],
        branch_id=row["branch_id"],
        parent_id=row["parent_id"],
        role=row["role"],
        content=row["content"],
        model=row["model"],
        token_count=row["token_count"],
        sources=parse_sources_field(row["sources"]),
        created_at=datetime.fromisoformat(row["created_at"]),
    )


def _ancestor_message_ids(
    messages_by_id: dict[str, MessageOut], msg_id: str | None
) -> list[str]:
    """Chain from root to msg_id (inclusive)."""
    if not msg_id or msg_id not in messages_by_id:
        return []
    parent = messages_by_id[msg_id].parent_id
    return _ancestor_message_ids(messages_by_id, parent) + [msg_id]


def _compute_active_path(
    messages_by_id: dict[str, MessageOut],
    branch_messages: list[MessageOut],
    branch_parent_msg_id: str | None = None,
) -> list[str]:
    """Prefix shared via parent_id chain + messages of the active branch."""
    if branch_messages:
        first = branch_messages[0]
        # Fallback si ancienne bifurcation sans parent_id sur le 1er message
        link = first.parent_id or branch_parent_msg_id
        prefix = _ancestor_message_ids(messages_by_id, link)
        return prefix + [m.id for m in branch_messages]

    if branch_parent_msg_id:
        return _ancestor_message_ids(messages_by_id, branch_parent_msg_id)

    return []


async def get_active_path_ids(
    db: aiosqlite.Connection, conv_id: str, branch_id: str
) -> list[str]:
    """Message ids for the linear thread of a branch (shared prefix + branch messages)."""
    bc = await db.execute(
        "SELECT parent_msg_id FROM branches WHERE id = ? AND conv_id = ?",
        (branch_id, conv_id),
    )
    branch_row = await bc.fetchone()
    branch_parent_msg_id = branch_row["parent_msg_id"] if branch_row else None

    mc = await db.execute(
        "SELECT * FROM messages WHERE conv_id = ? ORDER BY created_at ASC",
        (conv_id,),
    )
    all_rows = await mc.fetchall()
    messages = [_row_to_message(r) for r in all_rows]
    messages_by_id = {m.id: m for m in messages}
    branch_messages = [m for m in messages if m.branch_id == branch_id]

    return _compute_active_path(
        messages_by_id, branch_messages, branch_parent_msg_id
    )


def _compute_fork_points(branches: list[BranchOut]) -> list[ForkPointOut]:
    """Group branches by parent_msg_id (message where they forked)."""
    by_parent: dict[str, list[str]] = {}
    for b in branches:
        if b.parent_msg_id:
            by_parent.setdefault(b.parent_msg_id, []).append(b.id)
    return [
        ForkPointOut(message_id=msg_id, branch_ids=ids)
        for msg_id, ids in sorted(by_parent.items())
    ]


async def build_conversation_tree(
    db: aiosqlite.Connection,
    conv_id: str,
    active_branch_id: str | None = None,
) -> ConversationTreeOut:
    """Build the full branch graph payload for a conversation."""
    main_branch_id = await get_or_create_main_branch(db, conv_id)
    active_id = await get_branch_id(db, conv_id, active_branch_id)

    bc = await db.execute(
        """
        SELECT * FROM branches WHERE conv_id = ?
        ORDER BY created_at ASC
        """,
        (conv_id,),
    )
    branch_rows = await bc.fetchall()
    branches = [_row_to_branch(r) for r in branch_rows]

    mc = await db.execute(
        """
        SELECT * FROM messages WHERE conv_id = ?
        ORDER BY created_at ASC
        """,
        (conv_id,),
    )
    message_rows = await mc.fetchall()
    messages = [_row_to_message(r) for r in message_rows]
    messages_by_id = {m.id: m for m in messages}

    active_branch = next((b for b in branches if b.id == active_id), None)
    branch_messages = [m for m in messages if m.branch_id == active_id]
    active_path = _compute_active_path(
        messages_by_id,
        branch_messages,
        active_branch.parent_msg_id if active_branch else None,
    )
    fork_points = _compute_fork_points(branches)

    return ConversationTreeOut(
        conv_id=conv_id,
        main_branch_id=main_branch_id,
        active_branch_id=active_id,
        branches=branches,
        messages=messages,
        fork_points=fork_points,
        active_path=active_path,
    )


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

    cursor = await db.execute(
        "SELECT * FROM branches WHERE id = ?", (branch_id,)
    )
    return _row_to_branch(await cursor.fetchone())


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

    mc = await db.execute(
        "SELECT * FROM messages WHERE conv_id = ?", (conv_id,)
    )
    messages = [_row_to_message(r) for r in await mc.fetchall()]
    messages_by_id = {m.id: m for m in messages}

    bc = await db.execute(
        "SELECT * FROM branches WHERE conv_id = ?", (conv_id,)
    )
    branches = [_row_to_branch(r) for r in await bc.fetchall()]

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
    now = datetime.now(timezone.utc).isoformat()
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
    return _row_to_branch(row)
