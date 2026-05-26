from io import BytesIO
from pathlib import Path

import fitz
from docx import Document

ALLOWED_EXTENSIONS = {".txt", ".md", ".pdf", ".docx"}


def allowed_filename(name: str) -> bool:
    return Path(name).suffix.lower() in ALLOWED_EXTENSIONS


def extract_text(filename: str, data: bytes) -> str:
    ext = Path(filename).suffix.lower()
    if ext in (".txt", ".md"):
        return data.decode("utf-8", errors="replace").strip()
    if ext == ".pdf":
        return _extract_pdf(data)
    if ext == ".docx":
        return _extract_docx(data)
    raise ValueError(f"Format non supporté : {ext}")


def _extract_pdf(data: bytes) -> str:
    doc = fitz.open(stream=data, filetype="pdf")
    try:
        parts = [page.get_text() for page in doc]
    finally:
        doc.close()
    return "\n".join(parts).strip()


def _extract_docx(data: bytes) -> str:
    document = Document(BytesIO(data))
    paragraphs = [p.text.strip() for p in document.paragraphs if p.text.strip()]
    return "\n".join(paragraphs).strip()
