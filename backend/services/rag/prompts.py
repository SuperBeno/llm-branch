from __future__ import annotations


def _not_found_phrase(user_message: str) -> str:
    if any(c in user_message for c in "éèêàùçâîôûëï"):
        return "Je ne trouve pas cette information dans votre document."
    return "I cannot find this information in your uploaded document."


def format_sources_for_prompt(
    sources: list[dict],
    filenames: list[str],
    *,
    user_message: str = "",
    any_structured: bool = False,
) -> str:
    if not sources:
        return ""
    doc_list = ", ".join(filenames) if filenames else "fichiers uploadés"
    not_found = _not_found_phrase(user_message)
    struct_note = (
        "Le document contient des sections/chapitres : utilise surtout les extraits de chapitre pertinents."
        if any_structured
        else "Le document n'a pas de chapitres clairs : les extraits peuvent provenir de n'importe quelle partie du fichier."
    )
    lines = [
        f"L'utilisateur a uploadé : {doc_list}.",
        struct_note,
        "Réponds dans la MÊME LANGUE que la question de l'utilisateur.",
        "Les extraits peuvent être en anglais (ou autre langue que la question) : tu DOIS quand même "
        "en déduire la réponse et la reformuler dans la langue de l'utilisateur.",
        "Base ta réponse UNIQUEMENT sur les extraits ci-dessous (pas de connaissances générales hors document).",
        "Si les extraits contiennent clairement la réponse, tu DOIS la donner — ne dis pas que tu ne trouves pas.",
        f"Dis « {not_found} » UNIQUEMENT si aucun extrait ne traite du sujet de la question.",
        "",
        "Extraits :",
    ]
    for i, s in enumerate(sources, 1):
        title = s.get("section_title")
        label = f"{s['filename']}" + (f" — {title}" if title else "")
        lines.append(f"[{i}] {label} — {s['excerpt']}")
    return "\n".join(lines)


def format_no_match_prompt(filenames: list[str], *, user_message: str = "") -> str:
    doc_list = ", ".join(filenames) if filenames else "des documents"
    not_found = _not_found_phrase(user_message)
    return (
        f"L'utilisateur a uploadé {doc_list} et le RAG est activé, "
        "mais aucun extrait pertinent n'a été trouvé pour cette question. "
        "Ne réponds PAS depuis tes connaissances générales. "
        f"Réponds dans la langue de l'utilisateur avec exactement cette idée : « {not_found} » "
        "et suggère de reformuler la question."
    )


def format_off_document_prompt(filenames: list[str], *, user_message: str = "") -> str:
    """Question sans rapport avec le fichier : réponse de connaissance générale."""
    doc_list = ", ".join(filenames) if filenames else "the uploaded file(s)"
    in_french = any(c in user_message for c in "éèêàùçâîôûëï")
    if in_french:
        return (
            f"L'utilisateur a indexé : {doc_list}, mais sa question ne concerne PAS ce fichier "
            "(hors sujet par rapport au contenu indexé). "
            "Le RAG est activé mais tu dois répondre avec tes connaissances générales, "
            "dans la même langue que l'utilisateur. "
            "Commence par une courte phrase du type : « Cette réponse ne provient pas de votre document. » "
            "Puis réponds normalement à la question (ex. géographie, culture, etc.). "
            "INTERDIT de répondre « Je ne trouve pas dans votre document » — la question est hors sujet du PDF."
        )
    return (
        f"The user indexed {doc_list}, but their question is NOT about that file "
        "(off-topic relative to the indexed content). "
        "RAG is on, but answer from your general knowledge in the user's language. "
        "Begin with a short note: « This answer is not from your uploaded document. » "
        "Then answer the question normally. "
        "Do NOT say you cannot find the information in the document."
    )
