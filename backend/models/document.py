from datetime import datetime

from pydantic import BaseModel


class DocumentOut(BaseModel):
    id: str
    conv_id: str
    filename: str
    mime_type: str | None
    chunk_count: int
    structure_detected: bool = False
    created_at: datetime


class RagToggle(BaseModel):
    enabled: bool
