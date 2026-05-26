from datetime import datetime

import aiosqlite

from models.branch import BranchOut
from models.message import MessageOut, parse_sources_field


def row_to_branch(row: aiosqlite.Row) -> BranchOut:
    return BranchOut(
        id=row["id"],
        conv_id=row["conv_id"],
        parent_msg_id=row["parent_msg_id"],
        title=row["title"],
        created_at=datetime.fromisoformat(row["created_at"]),
    )


def row_to_message(row: aiosqlite.Row) -> MessageOut:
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

