import { create } from "zustand";

export const useChatStore = create((set, get) => ({
  conversations: [],
  activeConvId: null,
  messages: [],
  isStreaming: false,
  streamingContent: "",

  setConversations: (conversations) => set({ conversations }),
  setActiveConvId: (id) => set({ activeConvId: id, messages: [], streamingContent: "" }),
  setMessages: (messages) => set({ messages }),
  addMessage: (msg) => set((s) => ({ messages: [...s.messages, msg] })),
  updateLastAssistant: (content, model) =>
    set((s) => {
      const msgs = [...s.messages];
      const last = msgs[msgs.length - 1];
      if (last?.role === "assistant") {
        msgs[msgs.length - 1] = { ...last, content, model };
      }
      return { messages: msgs };
    }),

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
