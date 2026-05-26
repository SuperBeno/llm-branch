import json
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from database import DB_PATH, get_db
import aiosqlite
from models.branch import BranchFork, BranchOut
from models.message import MessageCreate, MessageOut, parse_sources_field
from services.branch import fork_from_message, get_branch_id, get_or_create_main_branch
from services.llm_router import stream_completion
from services.memory import build_context

router = APIRouter(tags=["messages"])

DEFAULT_TITLE = "Nouvelle conversation"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _title_from_message(content: str, max_len: int = 50) -> str:
    """Derive a short title from the first line of the user message."""
    line = content.strip().split("\n")[0]
    text = " ".join(line.split())
    if not text:
        return DEFAULT_TITLE
    if len(text) <= max_len:
        return text
    return text[: max_len - 1].rstrip() + "…"


@router.get("/conversations/{conv_id}/messages", response_model=list[MessageOut])
async def list_messages(
    conv_id: str,
    branch_id: str | None = None,
    db=Depends(get_db),
):
    try:
        bid = await get_branch_id(db, conv_id, branch_id, strict=bool(branch_id))
    except ValueError as e:
        raise HTTPException(404, str(e)) from e
    cursor = await db.execute(
        """
        SELECT * FROM messages
        WHERE conv_id = ? AND branch_id = ?
        ORDER BY created_at ASC
        """,
        (conv_id, bid),
    )
    rows = await cursor.fetchall()
    return [
        MessageOut(
            id=r["id"],
            conv_id=r["conv_id"],
            branch_id=r["branch_id"],
            parent_id=r["parent_id"],
            role=r["role"],
            content=r["content"],
            model=r["model"],
            token_count=r["token_count"],
            sources=parse_sources_field(r["sources"]),
            created_at=datetime.fromisoformat(r["created_at"]),
        )
        for r in rows
    ]


@router.post(
    "/conversations/{conv_id}/messages/{msg_id}/fork",
    response_model=BranchOut,
    status_code=201,
)
async def fork_message(
    conv_id: str,
    msg_id: str,
    body: BranchFork | None = None,
    db=Depends(get_db),
):
    cursor = await db.execute(
        "SELECT id FROM conversations WHERE id = ?", (conv_id,)
    )
    if not await cursor.fetchone():
        raise HTTPException(404, "Conversation introuvable")
    try:
        return await fork_from_message(
            db, conv_id, msg_id, body.title if body else None
        )
    except ValueError as e:
        raise HTTPException(404, str(e)) from e


@router.post("/conversations/{conv_id}/messages")
async def send_message(
    conv_id: str,
    body: MessageCreate,
    db=Depends(get_db),
):
    cursor = await db.execute(
        "SELECT current_model, title FROM conversations WHERE id = ?", (conv_id,)
    )
    conv = await cursor.fetchone()
    if not conv:
        raise HTTPException(404, "Conversation introuvable")

    model = conv["current_model"]
    conv_title = conv["title"]
    auto_title: str | None = None
    if conv_title == DEFAULT_TITLE:
        auto_title = _title_from_message(body.content)
    try:
        branch_id = await get_branch_id(
            db, conv_id, body.branch_id, strict=bool(body.branch_id)
        )
    except ValueError as e:
        raise HTTPException(404, str(e)) from e

    # parent_id chain: last message on branch, or fork point for first message
    pc = await db.execute(
        """
        SELECT id FROM messages
        WHERE conv_id = ? AND branch_id = ?
        ORDER BY created_at DESC LIMIT 1
        """,
        (conv_id, branch_id),
    )
    last = await pc.fetchone()
    if last:
        parent_id = last["id"]
    else:
        bc = await db.execute(
            "SELECT parent_msg_id FROM branches WHERE id = ? AND conv_id = ?",
            (branch_id, conv_id),
        )
        branch_row = await bc.fetchone()
        parent_id = branch_row["parent_msg_id"] if branch_row else None

    # Contexte avant insert : évite de dupliquer le message user dans l'historique LLM
    context, rag_sources, rag_mode = await build_context(
        db, conv_id, branch_id, body.content
    )
    sources_json = json.dumps(rag_sources) if rag_sources else None
    # document = strict + reproductible ; off_document = connaissance générale
    llm_temperature = 0.0 if rag_mode in ("document", "off_document") else None

    user_msg_id = str(uuid4())
    now = _now()
    await db.execute(
        """
        INSERT INTO messages (id, conv_id, branch_id, parent_id, role, content, model, token_count, created_at)
        VALUES (?, ?, ?, ?, 'user', ?, NULL, NULL, ?)
        """,
        (user_msg_id, conv_id, branch_id, parent_id, body.content, now),
    )
    if auto_title:
        conv_title = auto_title
        await db.execute(
            "UPDATE conversations SET title = ? WHERE id = ?",
            (auto_title, conv_id),
        )
    await db.commit()
    assistant_id = str(uuid4())

    async def event_stream():
        full_content: list[str] = []
        try:
            kwargs = {"temperature": llm_temperature} if llm_temperature is not None else {}
            async for token in stream_completion(model, context, **kwargs):
                full_content.append(token)
                yield f"data: {json.dumps({'type': 'token', 'content': token})}\n\n"
        except Exception as e:
            err = str(e)
            yield f"data: {json.dumps({'type': 'error', 'content': err})}\n\n"
            return

        content = "".join(full_content)
        asst_now = _now()
        async with aiosqlite.connect(DB_PATH) as save_db:
            save_db.row_factory = aiosqlite.Row
            await save_db.execute("PRAGMA foreign_keys = ON")
            await save_db.execute(
                """
                INSERT INTO messages (id, conv_id, branch_id, parent_id, role, content, model, token_count, sources, created_at)
                VALUES (?, ?, ?, ?, 'assistant', ?, ?, NULL, ?, ?)
                """,
                (
                    assistant_id,
                    conv_id,
                    branch_id,
                    user_msg_id,
                    content,
                    model,
                    sources_json,
                    asst_now,
                ),
            )
            await save_db.execute(
                "UPDATE conversations SET updated_at = ? WHERE id = ?",
                (asst_now, conv_id),
            )
            await save_db.commit()

        done_payload = {
            "type": "done",
            "message_id": assistant_id,
            "user_message_id": user_msg_id,
            "title": conv_title,
        }
        if rag_sources:
            done_payload["sources"] = rag_sources
        yield f"data: {json.dumps(done_payload)}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
