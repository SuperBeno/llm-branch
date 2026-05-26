import json
from datetime import datetime

from pydantic import BaseModel, Field


class RagSourceOut(BaseModel):
    filename: str
    excerpt: str
    doc_id: str | None = None
    chunk_index: int | None = None


def parse_sources_field(raw: str | None) -> list[RagSourceOut] | None:
    if not raw:
        return None
    try:
        data = json.loads(raw)
        return [RagSourceOut(**s) for s in data]
    except (json.JSONDecodeError, TypeError, ValueError):
        return None


class MessageCreate(BaseModel):
    content: str = Field(..., min_length=1)
    branch_id: str | None = None


class MessageOut(BaseModel):
    id: str
    conv_id: str
    branch_id: str
    parent_id: str | None
    role: str
    content: str
    model: str | None
    token_count: int | None
    sources: list[RagSourceOut] | None = None
    created_at: datetime
