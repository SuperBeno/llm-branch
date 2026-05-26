import { useCallback, useEffect, useMemo, useState } from "react";
import { useBranches } from "../../hooks/useBranches";
import { useSettingsStore } from "../../store/settingsStore";
import {
  buildBranchTree,
  getBranchLineage,
} from "../../utils/buildBranchGraph";
import BranchTabMenu from "./BranchTabMenu";
import BranchTreeFlow from "./BranchTreeFlow";
import RenameBranchModal from "./RenameBranchModal";

function branchLabel(branch, mainBranchId) {
  return branch.title || (branch.id === mainBranchId ? "Principal" : "Branche");
}

function BranchBreadcrumb({
  lineage,
  mainBranchId,
  activeBranchId,
  onSelect,
  onRename,
  onDelete,
}) {
  return (
    <nav
      className="flex min-w-0 flex-1 flex-wrap items-center gap-1 py-0.5"
      aria-label="Fil de la branche active"
    >
      {lineage.map((branch, i) => {
        const isActive = branch.id === activeBranchId;
        const isMain = branch.id === mainBranchId;
        const isLast = i === lineage.length - 1;
        const label = branchLabel(branch, mainBranchId);

        return (
          <span key={branch.id} className="flex shrink-0 items-center gap-1">
            {i > 0 && (
              <span
                className="text-[var(--color-text-muted)] opacity-50"
                aria-hidden
              >
                ›
              </span>
            )}
            <div className="group/tab flex items-center gap-0.5">
              <button
                type="button"
                onClick={() => !isActive && onSelect(branch.id)}
                disabled={isActive}
                className={`max-w-[180px] truncate rounded-lg px-2.5 py-1.5 text-xs font-medium transition ${
                  isActive
                    ? "cursor-default bg-[var(--color-accent)] text-white"
                    : "bg-[var(--color-surface-overlay)] text-[var(--color-text-muted)] hover:bg-[var(--color-border)] hover:text-[var(--color-text)]"
                }`}
                title={label}
              >
                <span className="mr-1 opacity-80" aria-hidden>
                  🌿
                </span>
                {label}
              </button>
              {isLast && !isMain && (
                <BranchTabMenu
                  branch={branch}
                  isMain={false}
                  onRename={() => onRename(branch)}
                  onDelete={() => onDelete(branch)}
                />
              )}
            </div>
          </span>
        );
      })}
    </nav>
  );
}

function BranchTreeModal({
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

export default function BranchSelector() {
  const {
    activeBranchId,
    mainBranchId,
    switchBranch,
    renameBranch,
    deleteBranch,
    tree,
  } = useBranches();
  const [modalOpen, setModalOpen] = useState(false);
  const [renameTarget, setRenameTarget] = useState(null);

  const branchCount = tree?.branches?.length ?? 0;
  const resolvedMainId = mainBranchId ?? tree?.main_branch_id;

  const lineage = useMemo(
    () => getBranchLineage(tree, activeBranchId),
    [tree, activeBranchId]
  );

  const handleRename = useCallback((branch) => setRenameTarget(branch), []);

  const handleRenameConfirm = async (title) => {
    if (!renameTarget) return;
    try {
      await renameBranch(renameTarget.id, title);
      setRenameTarget(null);
    } catch (e) {
      window.alert(e.message || "Renommage impossible");
    }
  };

  const handleDelete = useCallback(
    async (branch) => {
      const name = branchLabel(branch, resolvedMainId);
      if (
        !window.confirm(
          `Supprimer la branche « ${name} » et ses sous-branches ? Cette action est irréversible.`
        )
      ) {
        return;
      }
      try {
        await deleteBranch(branch.id);
      } catch (e) {
        window.alert(e.message || "Suppression impossible");
      }
    },
    [deleteBranch, resolvedMainId]
  );

  if (!tree || branchCount <= 1 || lineage.length === 0) return null;

  return (
    <>
      <div className="flex shrink-0 items-center gap-2 border-b border-[var(--color-border-subtle)] px-4 py-2 md:px-6">
        <BranchBreadcrumb
          lineage={lineage}
          mainBranchId={resolvedMainId}
          activeBranchId={activeBranchId}
          onSelect={switchBranch}
          onRename={handleRename}
          onDelete={handleDelete}
        />

        <button
          type="button"
          onClick={() => setModalOpen(true)}
          className="shrink-0 rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-overlay)] px-2.5 py-1.5 text-[11px] font-medium text-[var(--color-text-muted)] transition hover:border-[var(--color-accent)] hover:text-[var(--color-text)]"
          title="Voir toutes les branches"
        >
          <span className="leading-none" aria-hidden>
            ⤢
          </span>
          <span className="ml-1 hidden sm:inline">Toutes</span>
        </button>
      </div>

      <BranchTreeModal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        tree={tree}
        activeBranchId={activeBranchId}
        branchCount={branchCount}
        onSelect={switchBranch}
        onRename={handleRename}
        onDelete={handleDelete}
      />

      <RenameBranchModal
        open={!!renameTarget}
        branchName={
          renameTarget ? branchLabel(renameTarget, resolvedMainId) : ""
        }
        onConfirm={handleRenameConfirm}
        onClose={() => setRenameTarget(null)}
      />
    </>
  );
}
