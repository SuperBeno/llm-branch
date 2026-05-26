import { useRef, useState } from "react";
import SourcesPopup from "./SourcesPopup";

function formatModel(model) {
  if (!model) return null;
  const parts = model.split("/");
  return parts[parts.length - 1];
}

function isRealMessageId(id) {
  return id && !String(id).startsWith("temp-");
}

export default function MessageBubble({
  message,
  isStreaming,
  isPrefix = false,
  sharedContextBranchName = null,
  hasFork = false,
  forkBranches = [],
  activeBranchId,
  onForkRequest,
  onSwitchBranch,
  forkDisabled = false,
}) {
  const [sourcesOpen, setSourcesOpen] = useState(false);
  const sourcesBtnRef = useRef(null);
  const isUser = message.role === "user";
  const modelLabel = formatModel(message.model);
  const canFork = isRealMessageId(message.id) && !forkDisabled && onForkRequest;
  const hasSources = !isUser && message.sources?.length > 0;

  const handleFork = () => {
    if (!canFork) return;
    const defaultTitle =
      message.role === "user"
        ? `Branche — ${message.content.slice(0, 24).trim()}…`
        : "Nouvelle branche";
    onForkRequest(message.id, defaultTitle);
  };

  return (
    <div
      className={`group flex w-full flex-col gap-1.5 ${isUser ? "items-end" : "items-start"}`}
    >
      <div
        className={`flex max-w-[92%] items-start gap-1.5 ${
          isUser ? "flex-row-reverse" : "flex-row"
        }`}
      >
        {canFork && (
          <button
            type="button"
            onClick={handleFork}
            title="Bifurquer à partir de ce message"
            className="mt-1 flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-raised)] text-sm opacity-0 shadow-sm transition-all duration-150 hover:border-[var(--color-accent)] hover:bg-[var(--color-surface-overlay)] focus:opacity-100 group-hover:opacity-100 group-focus-within:opacity-100"
            aria-label="Bifurquer ici"
          >
            🌿
          </button>
        )}

        <div
          className={`min-w-0 flex-1 rounded-2xl px-4 py-3 transition ${
            isPrefix
              ? "border border-dashed border-[var(--color-border-subtle)] opacity-75"
              : ""
          } ${
            isUser
              ? "bg-[var(--color-user-bubble)] text-[var(--color-text)]"
              : "bg-[var(--color-assistant-bubble)] border border-[var(--color-border-subtle)]"
          }`}
        >
          {isPrefix && sharedContextBranchName && (
            <span className="mb-1.5 block text-[10px] uppercase tracking-wide text-[var(--color-text-muted)]">
              Contexte partagé de {sharedContextBranchName}
            </span>
          )}
          <div className="mb-1.5 flex flex-wrap items-center gap-2">
            {!isUser && modelLabel && (
              <span className="inline-block rounded-md bg-[var(--color-surface-overlay)] px-2 py-0.5 font-mono text-[10px] text-[var(--color-text-muted)]">
                {modelLabel}
              </span>
            )}
            {hasSources && (
              <div className="relative">
                <button
                  ref={sourcesBtnRef}
                  type="button"
                  onClick={() => setSourcesOpen((o) => !o)}
                  className="rounded-md border border-[var(--color-border)] bg-[var(--color-surface-overlay)] px-2 py-0.5 text-[10px] font-medium text-[var(--color-accent)] transition hover:border-[var(--color-accent)]"
                >
                  Sources ({message.sources.length})
                </button>
                {sourcesOpen && (
                  <SourcesPopup
                    sources={message.sources}
                    anchorRef={sourcesBtnRef}
                    onClose={() => setSourcesOpen(false)}
                  />
                )}
              </div>
            )}
          </div>
          <p className="whitespace-pre-wrap text-[15px] leading-relaxed">
            {message.content}
            {isStreaming && (
              <span className="ml-0.5 inline-block h-4 w-0.5 animate-pulse bg-[var(--color-accent)]" />
            )}
          </p>
        </div>
      </div>

      {hasFork && forkBranches.length > 0 && (
        <div
          className={`flex max-w-[85%] flex-wrap gap-1.5 ${isUser ? "justify-end" : "justify-start"}`}
        >
          <span className="self-center text-[10px] text-[var(--color-text-muted)]">
            {forkBranches.length} branche{forkBranches.length > 1 ? "s" : ""} :
          </span>
          {forkBranches.map((b) => {
            const isActive = b.id === activeBranchId;
            return (
              <button
                key={b.id}
                type="button"
                onClick={() => onSwitchBranch?.(b.id)}
                className={`rounded-md px-2 py-1 text-[11px] font-medium transition ${
                  isActive
                    ? "bg-[var(--color-accent)]/25 text-[var(--color-accent-hover)] ring-1 ring-[var(--color-accent)]"
                    : "bg-[var(--color-surface-overlay)] text-[var(--color-text-muted)] hover:bg-[var(--color-border)] hover:text-[var(--color-text)]"
                }`}
              >
                {b.title || "Branche"}
              </button>
            );
          })}
        </div>
      )}
    </div>
  );
}
