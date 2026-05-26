import { useCallback } from "react";
import { api } from "../api/client";
import { useChatStore } from "../store/chatStore";
import {
  getActiveThreadMessages,
  isBranchDescendant,
} from "../utils/buildBranchGraph";

/**
 * Navigation et état des branches (tree API, fil actif, fork, rename, delete).
 */
export function useBranches() {
  const {
    activeConvId,
    activeBranchId,
    tree,
    setTree,
    setActiveBranchId,
    setMessages,
  } = useChatStore();

  const refreshTree = useCallback(
    async (convId = activeConvId, branchId = activeBranchId) => {
      if (!convId) return null;
      const t = await api.getConversationTree(convId, branchId);
      setTree(t);
      if (t.active_branch_id !== branchId) {
        setActiveBranchId(t.active_branch_id);
      }
      return t;
    },
    [activeConvId, activeBranchId, setTree, setActiveBranchId]
  );

  const switchBranch = useCallback(
    async (branchId) => {
      if (!activeConvId || !branchId) return;
      setActiveBranchId(branchId);
      const t = await api.getConversationTree(activeConvId, branchId);
      setTree(t);
      const thread = getActiveThreadMessages(t);
      setMessages(thread);
    },
    [activeConvId, setActiveBranchId, setTree, setMessages]
  );

  const loadConversationBranches = useCallback(
    async (convId) => {
      const t = await api.getConversationTree(convId);
      setTree(t);
      setActiveBranchId(t.active_branch_id);
      setMessages(getActiveThreadMessages(t));
      return t;
    },
    [setTree, setActiveBranchId, setMessages]
  );

  const forkFromMessage = useCallback(
    async (messageId, title) => {
      if (!activeConvId) return null;
      const branch = await api.forkBranch(activeConvId, messageId, title);
      await switchBranch(branch.id);
      return branch;
    },
    [activeConvId, switchBranch]
  );

  const renameBranch = useCallback(
    async (branchId, title) => {
      if (!activeConvId) return;
      await api.patchBranch(activeConvId, branchId, title);
      await refreshTree(activeConvId, activeBranchId);
    },
    [activeConvId, activeBranchId, refreshTree]
  );

  const deleteBranch = useCallback(
    async (branchId) => {
      if (!activeConvId) return;
      const currentTree = useChatStore.getState().tree;
      const mainId = currentTree?.main_branch_id;
      const mustSwitch =
        activeBranchId === branchId ||
        (currentTree &&
          activeBranchId &&
          isBranchDescendant(currentTree, activeBranchId, branchId));
      await api.deleteBranch(activeConvId, branchId);
      if (mustSwitch && mainId) {
        await switchBranch(mainId);
      } else {
        await refreshTree();
      }
    },
    [activeConvId, activeBranchId, switchBranch, refreshTree]
  );

  const branches = tree?.branches ?? [];
  const mainBranchId = tree?.main_branch_id ?? null;

  return {
    activeBranchId: activeBranchId ?? tree?.active_branch_id ?? null,
    mainBranchId,
    branches,
    tree,
    refreshTree,
    switchBranch,
    loadConversationBranches,
    forkFromMessage,
    renameBranch,
    deleteBranch,
  };
}
