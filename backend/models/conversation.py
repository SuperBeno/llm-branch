from datetime import datetime

from pydantic import BaseModel, Field


class ConversationCreate(BaseModel):
    title: str | None = None
    model: str = Field(..., min_length=1)


class ConversationUpdate(BaseModel):
    title: str | None = None


class ConversationModelPatch(BaseModel):
    model: str


class ConversationOut(BaseModel):
    id: str
    title: str | None
    current_model: str
    rag_enabled: bool = False
    created_at: datetime
    updated_at: datetime


class ConversationDetail(ConversationOut):
    branch_count: int = 0
    message_count: int = 0
