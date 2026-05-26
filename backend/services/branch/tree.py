import aiosqlite

from models.message import MessageOut
from models.tree import ConversationTreeOut, ForkPointOut

from .mappers import row_to_branch, row_to_message
from .resolve import get_branch_id, get_or_create_main_branch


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
    messages = [row_to_message(r) for r in all_rows]
    messages_by_id = {m.id: m for m in messages}
    branch_messages = [m for m in messages if m.branch_id == branch_id]

    return _compute_active_path(messages_by_id, branch_messages, branch_parent_msg_id)


def _compute_fork_points(branches) -> list[ForkPointOut]:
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
    branches = [row_to_branch(r) for r in branch_rows]

    mc = await db.execute(
        """
        SELECT * FROM messages WHERE conv_id = ?
        ORDER BY created_at ASC
        """,
        (conv_id,),
    )
    message_rows = await mc.fetchall()
    messages = [row_to_message(r) for r in message_rows]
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

