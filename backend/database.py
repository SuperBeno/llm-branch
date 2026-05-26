import aiosqlite
from pathlib import Path

from config import settings

DB_PATH = Path(__file__).parent / "chat.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS conversations (
  id            TEXT PRIMARY KEY,
  title         TEXT,
  current_model TEXT,
  rag_enabled   INTEGER NOT NULL DEFAULT 0,
  created_at    TEXT NOT NULL,
  updated_at    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS documents (
  id          TEXT PRIMARY KEY,
  conv_id     TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
  filename    TEXT NOT NULL,
  mime_type   TEXT,
  chunk_count INTEGER NOT NULL DEFAULT 0,
  structure_detected INTEGER NOT NULL DEFAULT 0,
  created_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS branches (
  id            TEXT PRIMARY KEY,
  conv_id       TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
  parent_msg_id TEXT,
  title         TEXT,
  created_at    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS messages (
  id          TEXT PRIMARY KEY,
  conv_id     TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
  branch_id   TEXT NOT NULL REFERENCES branches(id) ON DELETE CASCADE,
  parent_id   TEXT,
  role        TEXT NOT NULL,
  content     TEXT NOT NULL,
  model       TEXT,
  token_count INTEGER,
  sources     TEXT,
  created_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS summaries (
  id           TEXT PRIMARY KEY,
  conv_id      TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
  branch_id    TEXT NOT NULL REFERENCES branches(id) ON DELETE CASCADE,
  content      TEXT NOT NULL,
  covers_up_to TEXT,
  created_at   TEXT NOT NULL
);
"""


async def get_db():
    db = await aiosqlite.connect(DB_PATH)
    db.row_factory = aiosqlite.Row
    await db.execute("PRAGMA foreign_keys = ON")
    try:
        yield db
    finally:
        await db.close()


async def _column_exists(db: aiosqlite.Connection, table: str, column: str) -> bool:
    cursor = await db.execute(f"PRAGMA table_info({table})")
    rows = await cursor.fetchall()
    return any(row[1] == column for row in rows)


async def _migrate(db: aiosqlite.Connection) -> None:
    if not await _column_exists(db, "conversations", "rag_enabled"):
        await db.execute(
            "ALTER TABLE conversations ADD COLUMN rag_enabled INTEGER NOT NULL DEFAULT 0"
        )
    if not await _column_exists(db, "messages", "sources"):
        await db.execute("ALTER TABLE messages ADD COLUMN sources TEXT")
    if not await _column_exists(db, "documents", "structure_detected"):
        await db.execute(
            "ALTER TABLE documents ADD COLUMN structure_detected INTEGER NOT NULL DEFAULT 0"
        )
    if not await _column_exists(db, "documents", "embedding_centroid"):
        await db.execute("ALTER TABLE documents ADD COLUMN embedding_centroid TEXT")


async def init_db() -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("PRAGMA foreign_keys = ON")
        await db.executescript(SCHEMA)
        await _migrate(db)
        await db.commit()
