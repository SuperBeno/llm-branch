/** Libellé affiché pour une branche (titre ou défaut Principal / Branche). */
export function branchLabel(branch, mainBranchId) {
  return branch.title || (branch.id === mainBranchId ? "Principal" : "Branche");
}
