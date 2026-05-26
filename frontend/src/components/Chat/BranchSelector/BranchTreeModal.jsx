import { useEffect } from "react";
import { useSettingsStore } from "../../../store/settingsStore";
import BranchTreeFlow from "../BranchTreeFlow";

export default function BranchTreeModal({
  open,
  onClose,
  tree,
  activeBranchId,
  branchCount,
  onSelect,
  onRename,
  onDelete,
}) {
  const branchTreeLayout = useSettingsStore((s) => s.branchTreeLayout);
  const setBranchTreeLayout = useSettingsStore((s) => s.setBranchTreeLayout);
  const graphLayout = branchTreeLayout === "mindmap" ? "mindmap" : "decision";

  useEffect(() => {
    if (!open) return;
    const onKey = (e) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  if (!open || !tree) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="branch-modal-title"
    >
      <button
        type="button"
        className="absolute inset-0 bg-black/60 backdrop-blur-[2px]"
        aria-label="Fermer"
        onClick={onClose}
      />
      <div className="relative z-10 flex max-h-[min(85vh,640px)] w-full max-w-4xl flex-col rounded-2xl border border-[var(--color-border)] bg-[var(--color-surface-raised)] shadow-xl">
        <div className="flex items-center justify-between gap-3 border-b border-[var(--color-border-subtle)] px-5 py-4">
          <div>
            <h2
              id="branch-modal-title"
              className="text-sm font-semibold text-[var(--color-text)]"
            >
              Arbre des branches
            </h2>
            <p className="text-xs text-[var(--color-text-muted)]">
              {branchCount} branche{branchCount > 1 ? "s" : ""} — clic sur un
              nœud pour changer de branche
            </p>
          </div>
          <div className="flex shrink-0 items-center gap-2">
            <div
              className="flex rounded-lg border border-[var(--color-border)] p-0.5"
              role="group"
              aria-label="Type de graphe"
            >
              <button
                type="button"
                onClick={() => setBranchTreeLayout("decision")}
                className={`rounded-md px-2.5 py-1 text-[11px] font-medium transition ${
                  graphLayout === "decision"
                    ? "bg-[var(--color-accent)] text-white"
                    : "text-[var(--color-text-muted)] hover:text-[var(--color-text)]"
                }`}
              >
                Arbre décisionnel
              </button>
              <button
                type="button"
                onClick={() => setBranchTreeLayout("mindmap")}
                className={`rounded-md px-2.5 py-1 text-[11px] font-medium transition ${
                  graphLayout === "mindmap"
                    ? "bg-[var(--color-accent)] text-white"
                    : "text-[var(--color-text-muted)] hover:text-[var(--color-text)]"
                }`}
              >
                Mind map
              </button>
            </div>
            <button
              type="button"
              onClick={onClose}
              className="flex h-8 w-8 items-center justify-center rounded-lg text-[var(--color-text-muted)] transition hover:bg-[var(--color-surface-overlay)]"
              aria-label="Fermer"
            >
              ✕
            </button>
          </div>
        </div>

        <div className="min-h-0 flex-1 px-5 py-4">
          <BranchTreeFlow
            key={graphLayout}
            tree={tree}
            layout={graphLayout}
            activeBranchId={activeBranchId}
            onSelectBranch={(id) => {
              onSelect(id);
              onClose();
            }}
            onRename={onRename}
            onDelete={onDelete}
          />
        </div>
      </div>
    </div>
  );
}
