from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from config import settings
from database import get_db
from models.document import DocumentOut, RagToggle
from services.rag import delete_conversation_collection, delete_document_chunks, ingest_document
from services.text_extract import allowed_filename, extract_text

router = APIRouter(prefix="/conversations", tags=["documents"])


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


async def _conv_exists(db, conv_id: str) -> bool:
    cursor = await db.execute(
        "SELECT id FROM conversations WHERE id = ?", (conv_id,)
    )
    return await cursor.fetchone() is not None


@router.get("/{conv_id}/documents", response_model=list[DocumentOut])
async def list_documents(conv_id: str, db=Depends(get_db)):
    if not await _conv_exists(db, conv_id):
        raise HTTPException(404, "Conversation introuvable")
    cursor = await db.execute(
        """
        SELECT id, conv_id, filename, mime_type, chunk_count, structure_detected, created_at
        FROM documents WHERE conv_id = ?
        ORDER BY created_at ASC
        """,
        (conv_id,),
    )
    rows = await cursor.fetchall()
    return [
        DocumentOut(
            id=r["id"],
            conv_id=r["conv_id"],
            filename=r["filename"],
            mime_type=r["mime_type"],
            chunk_count=r["chunk_count"],
            structure_detected=bool(r["structure_detected"]),
            created_at=datetime.fromisoformat(r["created_at"]),
        )
        for r in rows
    ]


@router.post("/{conv_id}/documents", response_model=DocumentOut, status_code=201)
async def upload_document(
    conv_id: str,
    file: UploadFile = File(...),
    db=Depends(get_db),
):
    if not await _conv_exists(db, conv_id):
        raise HTTPException(404, "Conversation introuvable")

    filename = file.filename or "document"
    if not allowed_filename(filename):
        raise HTTPException(
            400,
            "Format non supporté. Utilisez .txt, .md, .pdf ou .docx",
        )

    data = await file.read()
    if len(data) > settings.rag_max_upload_bytes:
        raise HTTPException(400, "Fichier trop volumineux (max 10 Mo)")

    try:
        text = extract_text(filename, data)
    except Exception as e:
        raise HTTPException(400, f"Impossible de lire le fichier : {e}") from e

    if not text.strip():
        raise HTTPException(400, "Le document ne contient pas de texte extractible")

    doc_id = str(uuid4())
    try:
        chunk_count, structure_detected = await ingest_document(
            conv_id, doc_id, filename, text
        )
    except Exception as e:
        raise HTTPException(502, f"Erreur d'indexation : {e}") from e

    now = _now()
    await db.execute(
        """
        INSERT INTO documents (id, conv_id, filename, mime_type, chunk_count, structure_detected, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            doc_id,
            conv_id,
            filename,
            file.content_type,
            chunk_count,
            1 if structure_detected else 0,
            now,
        ),
    )
    await db.execute(
        "UPDATE conversations SET updated_at = ? WHERE id = ?",
        (now, conv_id),
    )
    await db.commit()

    return DocumentOut(
        id=doc_id,
        conv_id=conv_id,
        filename=filename,
        mime_type=file.content_type,
        chunk_count=chunk_count,
        structure_detected=structure_detected,
        created_at=datetime.fromisoformat(now),
    )


@router.delete("/{conv_id}/documents/{doc_id}", status_code=204)
async def remove_document(conv_id: str, doc_id: str, db=Depends(get_db)):
    cursor = await db.execute(
        "SELECT id FROM documents WHERE id = ? AND conv_id = ?",
        (doc_id, conv_id),
    )
    if not await cursor.fetchone():
        raise HTTPException(404, "Document introuvable")

    delete_document_chunks(conv_id, doc_id)
    await db.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
    await db.commit()


@router.patch("/{conv_id}/rag")
async def toggle_rag(conv_id: str, body: RagToggle, db=Depends(get_db)):
    cursor = await db.execute(
        "SELECT id FROM conversations WHERE id = ?", (conv_id,)
    )
    if not await cursor.fetchone():
        raise HTTPException(404, "Conversation introuvable")

    now = _now()
    await db.execute(
        "UPDATE conversations SET rag_enabled = ?, updated_at = ? WHERE id = ?",
        (1 if body.enabled else 0, now, conv_id),
    )
    await db.commit()
    return {"rag_enabled": body.enabled}
