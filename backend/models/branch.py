from datetime import datetime

from pydantic import BaseModel


class BranchOut(BaseModel):
    id: str
    conv_id: str
    parent_msg_id: str | None
    title: str | None
    created_at: datetime


class BranchFork(BaseModel):
    title: str | None = None


class BranchRename(BaseModel):
    title: str
