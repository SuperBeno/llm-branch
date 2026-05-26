import { useEffect, useRef } from "react";

export default function SourcesPopup({ sources, anchorRef, onClose }) {
  const panelRef = useRef(null);

  useEffect(() => {
    const handleClick = (e) => {
      if (
        panelRef.current?.contains(e.target) ||
        anchorRef?.current?.contains(e.target)
      ) {
        return;
      }
      onClose();
    };
    const handleKey = (e) => {
      if (e.key === "Escape") onClose();
    };
    document.addEventListener("mousedown", handleClick);
    document.addEventListener("keydown", handleKey);
    return () => {
      document.removeEventListener("mousedown", handleClick);
      document.removeEventListener("keydown", handleKey);
    };
  }, [anchorRef, onClose]);

  if (!sources?.length) return null;

  return (
    <div
      ref={panelRef}
      className="absolute bottom-full left-0 z-50 mb-2 w-80 max-w-[90vw] rounded-xl border border-[var(--color-border)] bg-[var(--color-surface-raised)] p-3 shadow-xl"
      role="dialog"
      aria-label="Sources documentaires"
    >
      <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-[var(--color-text-muted)]">
        Sources ({sources.length})
      </p>
      <ul className="max-h-64 space-y-2 overflow-y-auto">
        {sources.map((s, i) => (
          <li
            key={`${s.doc_id}-${s.chunk_index}-${i}`}
            className="rounded-lg border border-[var(--color-border-subtle)] bg-[var(--color-surface)] p-2.5"
          >
            <p className="truncate text-xs font-medium text-[var(--color-accent)]">
              {s.filename}
            </p>
            <p className="mt-1 text-[11px] leading-relaxed text-[var(--color-text-muted)]">
              {s.excerpt}
            </p>
          </li>
        ))}
      </ul>
    </div>
  );
}
