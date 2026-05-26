/**
 * Utilitaires sur le payload GET /conversations/:id/tree (backend).
 *
 * - `buildBranchTree` + `branchGraphToFlow` : arbre de branches → React Flow
 * - `getForksAtMessage` : chips de bifurcation dans le chat
 * - helpers fil actif, fil d’Ariane, descendance
 *
 * Vocabulaire :
 * - `parent_id` (message) : chaîne linéaire dans une branche
 * - `parent_msg_id` (branche) : message où la branche a été créée
 * - `active_path` : ids du fil actif (préfixe partagé + messages de la branche active)
 */

/**
 * @typedef {Object} ForkPoint
 * @property {string} message_id
 * @property {string[]} branch_ids
 */

/**
 * @typedef {Object} ConversationTree
 * @property {string} conv_id
 * @property {string} main_branch_id
 * @property {string} active_branch_id
 * @property {object[]} branches
 * @property {object[]} messages
 * @property {ForkPoint[]} fork_points
 * @property {string[]} active_path
 */

/**
 * @typedef {Object} BranchTreeNode
 * @property {object} branch
 * @property {BranchTreeNode[]} children
 */

/**
 * Branches qui bifurquent depuis un message (chips sous la bulle).
 *
 * @param {ConversationTree|null|undefined} tree
 * @param {string} messageId
 * @returns {{ branchIds: string[], branches: object[] }}
 */
export function getForksAtMessage(tree, messageId) {
  if (!tree) return { branchIds: [], branches: [] };

  const fork = (tree.fork_points || []).find((fp) => fp.message_id === messageId);
  const branchIds = fork?.branch_ids ?? [];
  const byId = new Map(tree.branches.map((b) => [b.id, b]));
  const branches = branchIds.map((id) => byId.get(id)).filter(Boolean);
  return { branchIds, branches };
}

/** True si au moins une branche part de ce message. */
export function hasForkAtMessage(tree, messageId) {
  return getForksAtMessage(tree, messageId).branchIds.length > 0;
}

/**
 * Fil d’Ariane : branche principale → … → branche active.
 *
 * @param {ConversationTree|null|undefined} tree
 * @param {string|null|undefined} activeBranchId
 * @returns {object[]}
 */
export function getBranchLineage(tree, activeBranchId) {
  if (!tree || !activeBranchId) return [];

  const messagesById = new Map(tree.messages.map((m) => [m.id, m]));
  const lineage = [];
  let current = tree.branches.find((b) => b.id === activeBranchId);

  while (current) {
    lineage.unshift(current);
    if (!current.parent_msg_id) break;
    const forkMsg = messagesById.get(current.parent_msg_id);
    if (!forkMsg) break;
    current = tree.branches.find((b) => b.id === forkMsg.branch_id);
  }

  return lineage;
}

/**
 * Messages ordonnés du fil actif.
 *
 * @param {ConversationTree|null|undefined} tree
 * @returns {object[]}
 */
export function getActiveThreadMessages(tree) {
  if (!tree) return [];
  const byId = new Map(tree.messages.map((m) => [m.id, m]));
  return (tree.active_path || [])
    .map((id) => byId.get(id))
    .filter(Boolean);
}

/**
 * True si `branchId` est `ancestorBranchId` ou une sous-branche.
 *
 * @param {ConversationTree|null|undefined} tree
 * @param {string} branchId
 * @param {string} ancestorBranchId
 * @returns {boolean}
 */
export function isBranchDescendant(tree, branchId, ancestorBranchId) {
  if (!tree || branchId === ancestorBranchId) return branchId === ancestorBranchId;
  const messagesById = new Map(tree.messages.map((m) => [m.id, m]));

  function parentOf(b) {
    if (!b.parent_msg_id) return null;
    const forkMsg = messagesById.get(b.parent_msg_id);
    return forkMsg?.branch_id ?? null;
  }

  let current = tree.branches.find((b) => b.id === branchId);
  while (current) {
    const pid = parentOf(current);
    if (pid === ancestorBranchId) return true;
    if (!pid) return false;
    current = tree.branches.find((b) => b.id === pid);
  }
  return false;
}

/**
 * Arbre des branches pour React Flow (mindmap / arbre décisionnel).
 *
 * @param {ConversationTree|null|undefined} tree
 * @returns {BranchTreeNode|null}
 */
export function buildBranchTree(tree) {
  if (!tree?.branches?.length) return null;

  const { branches, messages, main_branch_id: mainBranchId } = tree;
  const messagesById = new Map(messages.map((m) => [m.id, m]));

  function parentBranchId(branch) {
    if (branch.id === mainBranchId || !branch.parent_msg_id) return null;
    const forkMsg = messagesById.get(branch.parent_msg_id);
    return forkMsg?.branch_id ?? mainBranchId;
  }

  const childrenByParent = new Map();
  for (const b of branches) {
    const pid = parentBranchId(b);
    if (pid == null) continue;
    if (!childrenByParent.has(pid)) childrenByParent.set(pid, []);
    childrenByParent.get(pid).push(b);
  }
  for (const kids of childrenByParent.values()) {
    kids.sort((a, b) => new Date(a.created_at) - new Date(b.created_at));
  }

  function toNode(branchId) {
    const branch = branches.find((b) => b.id === branchId);
    if (!branch) return null;
    const kids = childrenByParent.get(branchId) || [];
    return {
      branch,
      children: kids.map((c) => toNode(c.id)).filter(Boolean),
    };
  }

  return toNode(mainBranchId);
}

/**
 * Titre de la branche parente dont le contexte est partagé (avant le 1er message de la branche active).
 *
 * @param {ConversationTree|null|undefined} tree
 * @param {string|null|undefined} activeBranchId
 * @returns {string|null}
 */
export function getSharedContextBranchName(tree, activeBranchId) {
  if (!tree || !activeBranchId) return null;

  const activeBranch = tree.branches.find((b) => b.id === activeBranchId);
  if (!activeBranch?.parent_msg_id) return null;

  const forkMessage = tree.messages.find((m) => m.id === activeBranch.parent_msg_id);
  if (!forkMessage) return "Branche";

  const parentBranch = tree.branches.find((b) => b.id === forkMessage.branch_id);
  if (!parentBranch) return "Branche";

  if (parentBranch.id === tree.main_branch_id) {
    return parentBranch.title || "Principal";
  }
  return parentBranch.title || "Branche";
}
