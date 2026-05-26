from datetime import datetime

from pydantic import BaseModel

from models.branch import BranchOut
from models.message import MessageOut


class ForkPointOut(BaseModel):
    """Message où au moins une branche a bifurqué."""

    message_id: str
    branch_ids: list[str]


class ConversationTreeOut(BaseModel):
    """
    Graphe complet d'une conversation — consommé par chat, chips, mind map, arbre décisionnel.
    """

    conv_id: str
    main_branch_id: str
    active_branch_id: str
    branches: list[BranchOut]
    messages: list[MessageOut]
    fork_points: list[ForkPointOut]
    active_path: list[str]
