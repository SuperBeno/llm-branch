"""
Indexation document : détection de structure (titres/chapitres) ou fallback paragraphes.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from config import settings
from services.chunking import split_text


@dataclass
class IndexedChunk:
    text: str
    section_title: str | None
    chunk_role: str  # intro | section | body
    chunk_index: int


def _is_likely_heading(line: str) -> str | None:
    s = line.strip()
    if not s or len(s) > 100:
        return None
    if re.match(r"^#{1,6}\s+\S", s):
        return re.sub(r"^#+\s*", "", s).strip()
    if re.match(
        r"^(?:chapitre|chapter|partie|part|section)\s+[\dIVXLCivxlc]+",
        s,
        re.IGNORECASE,
    ):
        return s
    if re.match(r"^\d{1,2}[\.\)]\s+\S.{2,}", s):
        return s
    return None


def _split_into_sections(text: str) -> list[tuple[str | None, str]]:
    """Découpe le texte en (titre_section, corps)."""
    lines = text.split("\n")
    sections: list[tuple[str | None, list[str]]] = []
    current_title: str | None = None
    current_lines: list[str] = []

    def flush() -> None:
        nonlocal current_title, current_lines
        body = "\n".join(current_lines).strip()
        if body or current_title:
            sections.append((current_title, body))
        current_title = None
        current_lines = []

    for line in lines:
        heading = _is_likely_heading(line)
        if heading:
            flush()
            current_title = heading
            current_lines = []
        else:
            current_lines.append(line)
    flush()

    if not sections:
        return [(None, text.strip())]
    return [(t, b) for t, b in sections if b]


def _count_section_headings(sections: list[tuple[str | None, str]]) -> int:
    return sum(1 for title, _ in sections if title)


def _make_intro_chunk(filename: str, text: str, chunk_index: int) -> IndexedChunk | None:
    intro_len = settings.rag_intro_chars
    if len(text.strip()) < intro_len // 2:
        return None
    intro = text.strip()[:intro_len]
    if len(intro) < 80:
        return None
    return IndexedChunk(
        text=f"[{filename}] [Début du document]\n{intro}",
        section_title="Début du document",
        chunk_role="intro",
        chunk_index=chunk_index,
    )


def build_index_chunks(
    text: str,
    filename: str,
) -> tuple[list[IndexedChunk], bool]:
    """
    Construit les chunks à indexer.
    Retourne (chunks, structure_detected).
    """
    text = text.strip()
    if not text:
        return [], False

    chunk_size = settings.rag_chunk_size
    overlap = settings.rag_chunk_overlap
    min_headings = settings.rag_min_structure_headings

    sections = _split_into_sections(text)
    structure_detected = _count_section_headings(sections) >= min_headings

    chunks: list[IndexedChunk] = []
    idx = 0

    intro = _make_intro_chunk(filename, text, idx)
    if intro:
        chunks.append(intro)
        idx += 1

    if structure_detected:
        for title, body in sections:
            if not body.strip():
                continue
            parts = split_text(body, chunk_size, overlap)
            for part in parts:
                prefix = f"[{filename}]"
                if title:
                    prefix += f" [{title}]"
                chunks.append(
                    IndexedChunk(
                        text=f"{prefix}\n{part}",
                        section_title=title,
                        chunk_role="section",
                        chunk_index=idx,
                    )
                )
                idx += 1
    else:
        body_parts = split_text(text, chunk_size, overlap)
        total = len(body_parts)
        for i, part in enumerate(body_parts):
            if i == 0:
                position = "début"
            elif i == total - 1:
                position = "fin"
            else:
                position = "milieu"
            chunks.append(
                IndexedChunk(
                    text=f"[{filename}] [{position}]\n{part}",
                    section_title=None,
                    chunk_role="body",
                    chunk_index=idx,
                )
            )
            idx += 1

    if not chunks:
        chunks.append(
            IndexedChunk(
                text=f"[{filename}]\n{text[:chunk_size]}",
                section_title=None,
                chunk_role="body",
                chunk_index=0,
            )
        )

    return chunks, structure_detected
