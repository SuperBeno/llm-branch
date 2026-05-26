from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException

from database import get_db
from models.branch import BranchOut
from models.conversation import (
    ConversationCreate,
    ConversationDetail,
    ConversationModelPatch,
    ConversationOut,
    ConversationUpdate,
)
from models.tree import ConversationTreeOut
from models.branch import BranchRename
from services.branch import (
    build_conversation_tree,
    delete_branch,
    rename_branch,
)
from services.rag import delete_conversation_collection

router = APIRouter(prefix="/conversations", tags=["conversations"])


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


@router.post("", response_model=ConversationOut, status_code=201)
async def create_conversation(body: ConversationCreate, db=Depends(get_db)):
    conv_id = str(uuid4())
    now = _now()
    title = body.title or "Nouvelle conversation"
    await db.execute(
        """
        INSERT INTO conversations (id, title, current_model, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        (conv_id, title, body.model, now, now),
    )
    branch_id = str(uuid4())
    await db.execute(
        """
        INSERT INTO branches (id, conv_id, parent_msg_id, title, created_at)
        VALUES (?, ?, NULL, 'Principal', ?)
        """,
        (branch_id, conv_id, now),
    )
    await db.commit()
    return ConversationOut(
        id=conv_id,
        title=title,
        current_model=body.model,
        rag_enabled=False,
        created_at=datetime.fromisoformat(now),
        updated_at=datetime.fromisoformat(now),
    )


@router.get("", response_model=list[ConversationOut])
async def list_conversations(db=Depends(get_db)):
    cursor = await db.execute(
        """
        SELECT id, title, current_model, rag_enabled, created_at, updated_at
        FROM conversations ORDER BY updated_at DESC
        """
    )
    rows = await cursor.fetchall()
    return [
        ConversationOut(
            id=r["id"],
            title=r["title"],
            current_model=r["current_model"],
            rag_enabled=bool(r["rag_enabled"]),
            created_at=datetime.fromisoformat(r["created_at"]),
            updated_at=datetime.fromisoformat(r["updated_at"]),
        )
        for r in rows
    ]


@router.get("/{conv_id}", response_model=ConversationDetail)
async def get_conversation(conv_id: str, db=Depends(get_db)):
    cursor = await db.execute(
        "SELECT * FROM conversations WHERE id = ?", (conv_id,)
    )
    row = await cursor.fetchone()
    if not row:
        raise HTTPException(404, "Conversation introuvable")

    bc = await db.execute(
        "SELECT COUNT(*) as c FROM branches WHERE conv_id = ?", (conv_id,)
    )
    branch_count = (await bc.fetchone())["c"]
    mc = await db.execute(
        "SELECT COUNT(*) as c FROM messages WHERE conv_id = ?", (conv_id,)
    )
    message_count = (await mc.fetchone())["c"]

    return ConversationDetail(
        id=row["id"],
        title=row["title"],
        current_model=row["current_model"],
        rag_enabled=bool(row["rag_enabled"]),
        created_at=datetime.fromisoformat(row["created_at"]),
        updated_at=datetime.fromisoformat(row["updated_at"]),
        branch_count=branch_count,
        message_count=message_count,
    )


@router.patch("/{conv_id}", response_model=ConversationOut)
async def update_conversation(
    conv_id: str, body: ConversationUpdate, db=Depends(get_db)
):
    cursor = await db.execute(
        "SELECT * FROM conversations WHERE id = ?", (conv_id,)
    )
    row = await cursor.fetchone()
    if not row:
        raise HTTPException(404, "Conversation introuvable")

    title = body.title if body.title is not None else row["title"]
    now = _now()
    await db.execute(
        "UPDATE conversations SET title = ?, updated_at = ? WHERE id = ?",
        (title, now, conv_id),
    )
    await db.commit()
    return ConversationOut(
        id=conv_id,
        title=title,
        current_model=row["current_model"],
        rag_enabled=bool(row["rag_enabled"]),
        created_at=datetime.fromisoformat(row["created_at"]),
        updated_at=datetime.fromisoformat(now),
    )


@router.get("/{conv_id}/branches", response_model=list[BranchOut])
async def list_branches(conv_id: str, db=Depends(get_db)):
    cursor = await db.execute(
        "SELECT id FROM conversations WHERE id = ?", (conv_id,)
    )
    if not await cursor.fetchone():
        raise HTTPException(404, "Conversation introuvable")

    tree = await build_conversation_tree(db, conv_id)
    return tree.branches


@router.get("/{conv_id}/tree", response_model=ConversationTreeOut)
async def get_conversation_tree(
    conv_id: str,
    active_branch_id: str | None = None,
    db=Depends(get_db),
):
    cursor = await db.execute(
        "SELECT id FROM conversations WHERE id = ?", (conv_id,)
    )
    if not await cursor.fetchone():
        raise HTTPException(404, "Conversation introuvable")

    return await build_conversation_tree(db, conv_id, active_branch_id)


@router.patch("/{conv_id}/branches/{branch_id}", response_model=BranchOut)
async def patch_branch(
    conv_id: str,
    branch_id: str,
    body: BranchRename,
    db=Depends(get_db),
):
    cursor = await db.execute(
        "SELECT id FROM conversations WHERE id = ?", (conv_id,)
    )
    if not await cursor.fetchone():
        raise HTTPException(404, "Conversation introuvable")
    try:
        return await rename_branch(db, conv_id, branch_id, body.title)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e


@router.delete("/{conv_id}/branches/{branch_id}", status_code=204)
async def remove_branch(conv_id: str, branch_id: str, db=Depends(get_db)):
    cursor = await db.execute(
        "SELECT id FROM conversations WHERE id = ?", (conv_id,)
    )
    if not await cursor.fetchone():
        raise HTTPException(404, "Conversation introuvable")
    try:
        await delete_branch(db, conv_id, branch_id)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e


@router.patch("/{conv_id}/model", response_model=ConversationOut)
async def patch_model(conv_id: str, body: ConversationModelPatch, db=Depends(get_db)):
    cursor = await db.execute(
        "SELECT * FROM conversations WHERE id = ?", (conv_id,)
    )
    row = await cursor.fetchone()
    if not row:
        raise HTTPException(404, "Conversation introuvable")

    now = _now()
    await db.execute(
        "UPDATE conversations SET current_model = ?, updated_at = ? WHERE id = ?",
        (body.model, now, conv_id),
    )
    await db.commit()
    return ConversationOut(
        id=conv_id,
        title=row["title"],
        current_model=body.model,
        rag_enabled=bool(row["rag_enabled"]),
        created_at=datetime.fromisoformat(row["created_at"]),
        updated_at=datetime.fromisoformat(now),
    )


@router.delete("/{conv_id}", status_code=204)
async def delete_conversation(conv_id: str, db=Depends(get_db)):
    cursor = await db.execute(
        "SELECT id FROM conversations WHERE id = ?", (conv_id,)
    )
    if not await cursor.fetchone():
        raise HTTPException(404, "Conversation introuvable")
    await db.execute("DELETE FROM messages WHERE conv_id = ?", (conv_id,))
    await db.execute("DELETE FROM branches WHERE conv_id = ?", (conv_id,))
    await db.execute("DELETE FROM summaries WHERE conv_id = ?", (conv_id,))
    await db.execute("DELETE FROM documents WHERE conv_id = ?", (conv_id,))
    await db.execute("DELETE FROM conversations WHERE id = ?", (conv_id,))
    await db.commit()
    delete_conversation_collection(conv_id)
