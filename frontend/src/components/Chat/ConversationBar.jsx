import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "../../api/client";
import { useChatStore } from "../../store/chatStore";
import DocumentLoadingModal from "./DocumentLoadingModal";

export default function ConversationBar({
  input,
  setInput,
  onSubmit,
  onKeyDown,
  isStreaming,
  textareaRef,
}) {
  const { activeConvId, conversations, updateConversationInList } = useChatStore();
  const [documents, setDocuments] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [uploadingFilename, setUploadingFilename] = useState(null);
  const fileInputRef = useRef(null);

  const activeConv = conversations.find((c) => c.id === activeConvId);
  const ragEnabled = Boolean(activeConv?.rag_enabled);

  const loadDocuments = useCallback(async () => {
    if (!activeConvId) return;
    try {
      const docs = await api.listDocuments(activeConvId);
      setDocuments(docs);
    } catch {
      setDocuments([]);
    }
  }, [activeConvId]);

  useEffect(() => {
    loadDocuments();
  }, [loadDocuments]);

  const handleToggleRag = async () => {
    if (!activeConvId) return;
    try {
      await api.toggleRag(activeConvId, !ragEnabled);
      updateConversationInList({
        id: activeConvId,
        rag_enabled: !ragEnabled,
      });
    } catch (e) {
      window.alert(e.message || "Impossible de modifier le RAG");
    }
  };

  const handleFileChange = async (e) => {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file || !activeConvId) return;
    setUploading(true);
    setUploadingFilename(file.name);
    try {
      await api.uploadDocument(activeConvId, file);
      await loadDocuments();
    } catch (err) {
      window.alert(err.message || "Échec de l'upload");
    } finally {
      setUploading(false);
      setUploadingFilename(null);
    }
  };

  const handleDeleteDoc = async (docId) => {
    if (!activeConvId) return;
    try {
      await api.deleteDocument(activeConvId, docId);
      await loadDocuments();
    } catch (e) {
      window.alert(e.message || "Impossible de supprimer le document");
    }
  };

  return (
    <>
    <DocumentLoadingModal open={uploading} filename={uploadingFilename} />
    <form
      onSubmit={onSubmit}
      className="border-t border-[var(--color-border-subtle)] bg-[var(--color-surface-raised)] p-4"
    >
      <div className="mx-auto max-w-3xl space-y-2">
        {documents.length > 0 && (
          <ul className="flex flex-wrap gap-1.5">
            {documents.map((doc) => (
              <li
                key={doc.id}
                className="flex items-center gap-1 rounded-md bg-[var(--color-surface-overlay)] px-2 py-1 text-[11px] text-[var(--color-text-muted)]"
                title={`${doc.chunk_count} extrait(s) — ${
                  doc.structure_detected ? "sections détectées" : "texte continu"
                }`}
              >
                <span className="max-w-[140px] truncate">
                  {doc.structure_detected ? "§ " : ""}
                  {doc.filename}
                </span>
                <button
                  type="button"
                  onClick={() => handleDeleteDoc(doc.id)}
                  className="rounded px-1 text-[10px] hover:bg-red-500/20 hover:text-red-400"
                  aria-label={`Supprimer ${doc.filename}`}
                >
                  ×
                </button>
              </li>
            ))}
          </ul>
        )}

        <div className="flex items-end gap-3 rounded-2xl border border-[var(--color-border)] bg-[var(--color-surface)] p-2 focus-within:border-[var(--color-accent)] transition-colors">
          <div className="mb-1 flex shrink-0 flex-col gap-1 pl-1">
            <button
              type="button"
              onClick={() => fileInputRef.current?.click()}
              disabled={uploading || isStreaming}
              title="Ajouter un document (PDF, DOCX, TXT, MD)"
              className="flex h-9 w-9 items-center justify-center rounded-lg border border-[var(--color-border)] text-sm transition hover:border-[var(--color-accent)] hover:bg-[var(--color-surface-overlay)] disabled:opacity-40"
              aria-label="Uploader un document"
            >
              {uploading ? "…" : "📎"}
            </button>
            <input
              ref={fileInputRef}
              type="file"
              accept=".txt,.md,.pdf,.docx"
              className="hidden"
              onChange={handleFileChange}
            />
            <button
              type="button"
              onClick={handleToggleRag}
              disabled={documents.length === 0}
              title={
                documents.length === 0
                  ? "Uploadez un document pour activer le RAG"
                  : ragEnabled
                    ? "RAG activé — cliquer pour désactiver"
                    : "RAG désactivé — cliquer pour activer"
              }
              className={`flex h-9 w-9 items-center justify-center rounded-lg border text-[10px] font-bold transition disabled:opacity-40 ${
                ragEnabled
                  ? "border-[var(--color-accent)] bg-[var(--color-accent)]/20 text-[var(--color-accent)]"
                  : "border-[var(--color-border)] text-[var(--color-text-muted)] hover:border-[var(--color-border-subtle)]"
              }`}
              aria-label="Activer ou désactiver le RAG"
            >
              RAG
            </button>
          </div>

          <textarea
            ref={textareaRef}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={onKeyDown}
            placeholder="Écrivez votre message…"
            rows={1}
            disabled={isStreaming}
            className="max-h-40 min-h-[44px] flex-1 resize-none bg-transparent px-1 py-2.5 text-[15px] outline-none placeholder:text-[var(--color-text-muted)] disabled:opacity-50"
          />
          <button
            type="submit"
            disabled={!input.trim() || isStreaming}
            className="mb-1 mr-1 flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-[var(--color-accent)] text-white transition hover:bg-[var(--color-accent-hover)] disabled:opacity-40 disabled:cursor-not-allowed"
            aria-label="Envoyer"
          >
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M12 19V5M5 12l7-7 7 7" />
            </svg>
          </button>
        </div>
      </div>
    </form>
    </>
  );
}
