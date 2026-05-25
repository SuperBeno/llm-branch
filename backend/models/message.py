from datetime import datetime

from pydantic import BaseModel, Field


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
    created_at: datetime
