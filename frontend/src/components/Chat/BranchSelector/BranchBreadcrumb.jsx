import BranchTabMenu from "../BranchTabMenu";
import { branchLabel } from "./branchLabel";

export default function BranchBreadcrumb({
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
