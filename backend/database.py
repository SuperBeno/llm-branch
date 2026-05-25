import aiosqlite
from pathlib import Path

from config import settings

DB_PATH = Path(__file__).parent / "chat.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS conversations (
  id            TEXT PRIMARY KEY,
  title         TEXT,
  current_model TEXT,
  created_at    TEXT NOT NULL,
  updated_at    TEXT NOT NULL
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


async def init_db() -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("PRAGMA foreign_keys = ON")
        await db.executescript(SCHEMA)
        await db.commit()
