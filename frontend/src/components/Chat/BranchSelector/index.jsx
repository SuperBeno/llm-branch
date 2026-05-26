import { useCallback, useMemo, useState } from "react";
import { useBranches } from "../../../hooks/useBranches";
import { getBranchLineage } from "../../../utils/buildBranchGraph";
import RenameBranchModal from "../RenameBranchModal";
import BranchBreadcrumb from "./BranchBreadcrumb";
import BranchTreeModal from "./BranchTreeModal";
import { branchLabel } from "./branchLabel";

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
