import { create } from "zustand";

export const useChatStore = create((set, get) => ({
  conversations: [],
  activeConvId: null,
  activeBranchId: null,
  tree: null,
  messages: [],
  isStreaming: false,
  streamingContent: "",

  setConversations: (conversations) => set({ conversations }),
  setActiveConvId: (id) =>
    set({
      activeConvId: id,
      activeBranchId: null,
      tree: null,
      messages: [],
      streamingContent: "",
    }),
  setActiveBranchId: (activeBranchId) => set({ activeBranchId }),
  setTree: (tree) => set({ tree, activeBranchId: tree?.active_branch_id ?? null }),
  setMessages: (messages) => set({ messages }),
  addMessage: (msg) => set((s) => ({ messages: [...s.messages, msg] })),

  setStreaming: (isStreaming) =>
    set({ isStreaming, streamingContent: isStreaming ? "" : get().streamingContent }),
  appendStreamToken: (token) =>
    set((s) => ({ streamingContent: s.streamingContent + token })),
  clearStream: () => set({ streamingContent: "" }),

  updateConversationInList: (conv) =>
    set((s) => ({
      conversations: s.conversations.map((c) =>
        c.id === conv.id ? { ...c, ...conv } : c
      ),
    })),
}));
