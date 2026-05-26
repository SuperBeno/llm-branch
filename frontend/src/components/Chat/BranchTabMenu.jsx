import { useEffect, useRef, useState } from "react";

export default function BranchTabMenu({
  branch,
  isMain,
  onRename,
  onDelete,
  /** Graphe React Flow : menu toujours visible au survol du nœud */
  variant = "tab",
}) {
  const isGraph = variant === "graph";
  const [open, setOpen] = useState(false);
  const ref = useRef(null);

  useEffect(() => {
    if (!open) return;
    const close = (e) => {
      if (ref.current && !ref.current.contains(e.target)) setOpen(false);
    };
    document.addEventListener("mousedown", close);
    return () => document.removeEventListener("mousedown", close);
  }, [open]);

  if (isMain) return null;

  return (
    <div ref={ref} className="relative shrink-0">
      <button
        type="button"
        onClick={(e) => {
          e.stopPropagation();
          setOpen((v) => !v);
        }}
        className={`nodrag nopan flex h-6 w-6 items-center justify-center rounded-md text-[10px] text-[var(--color-text-muted)] transition hover:bg-[var(--color-surface-overlay)] hover:text-[var(--color-text)] ${
          isGraph
            ? "bg-[var(--color-surface-raised)]/90 opacity-100 shadow-sm"
            : "opacity-0 group-hover/tab:opacity-100"
        }`}
        aria-label="Actions branche"
      >
        ⋮
      </button>
      {open && (
        <div className="nodrag nopan absolute right-0 top-full z-[1000] mt-1 min-w-[140px] rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-raised)] py-1 shadow-lg">
          <button
            type="button"
            className="block w-full px-3 py-2 text-left text-xs text-[var(--color-text)] transition hover:bg-[var(--color-surface-overlay)]"
            onClick={(e) => {
              e.stopPropagation();
              setOpen(false);
              onRename?.();
            }}
          >
            Renommer
          </button>
          <button
            type="button"
            className="block w-full px-3 py-2 text-left text-xs text-red-400 transition hover:bg-red-500/10"
            onClick={(e) => {
              e.stopPropagation();
              setOpen(false);
              onDelete?.();
            }}
          >
            Supprimer
          </button>
        </div>
      )}
    </div>
  );
}
