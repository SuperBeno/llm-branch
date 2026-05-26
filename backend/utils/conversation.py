import aiosqlite
from fastapi import HTTPException


async def conv_exists(db: aiosqlite.Connection, conv_id: str) -> bool:
    cursor = await db.execute(
        "SELECT id FROM conversations WHERE id = ?", (conv_id,)
    )
    return await cursor.fetchone() is not None


async def require_conversation(db: aiosqlite.Connection, conv_id: str) -> None:
    if not await conv_exists(db, conv_id):
        raise HTTPException(404, "Conversation introuvable")
