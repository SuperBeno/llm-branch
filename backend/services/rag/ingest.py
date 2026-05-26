from __future__ import annotations

from services.document_index import build_index_chunks
from services.embeddings import embed_texts
from services.rag_log import logger, truncate

from .client import collection_name, get_chroma_client, get_or_create_collection


async def ingest_document(
    conv_id: str,
    doc_id: str,
    filename: str,
    text: str,
) -> tuple[int, bool]:
    """Indexe un document. Retourne (nombre de chunks, structure_detected)."""
    indexed, structure_detected = build_index_chunks(text, filename)
    if not indexed:
        raise ValueError("Aucun texte extractible dans le document")

    texts = [c.text for c in indexed]
    embeddings = await embed_texts(texts)
    collection = get_or_create_collection(conv_id)

    ids = [f"{doc_id}_{c.chunk_index}" for c in indexed]
    metadatas = [
        {
            "doc_id": doc_id,
            "filename": filename,
            "chunk_index": c.chunk_index,
            "chunk_role": c.chunk_role,
            "section_title": c.section_title or "",
            "structure_detected": 1 if structure_detected else 0,
        }
        for c in indexed
    ]

    collection.add(
        ids=ids,
        embeddings=embeddings,
        documents=texts,
        metadatas=metadatas,
    )
    logger.info(
        "RAG ingest conv=%s file=%s chunks=%d structured=%s",
        conv_id,
        filename,
        len(indexed),
        structure_detected,
    )
    for c in indexed[:3]:
        logger.debug(
            "  chunk[%s] role=%s section=%s | %s",
            c.chunk_index,
            c.chunk_role,
            c.section_title or "-",
            truncate(c.text, 100),
        )
    if len(indexed) > 3:
        logger.debug("  … et %d autre(s) chunk(s)", len(indexed) - 3)
    return len(indexed), structure_detected


def delete_document_chunks(conv_id: str, doc_id: str) -> None:
    client = get_chroma_client()
    name = collection_name(conv_id)
    try:
        collection = client.get_collection(name)
    except Exception:
        return
    collection.delete(where={"doc_id": doc_id})


def delete_conversation_collection(conv_id: str) -> None:
    client = get_chroma_client()
    name = collection_name(conv_id)
    try:
        client.delete_collection(name)
    except Exception:
        pass
