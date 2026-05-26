import { useCallback } from "react";
import { api } from "../api/client";
import { useBranches } from "./useBranches";
import { useChatStore } from "../store/chatStore";
import { getActiveThreadMessages } from "../utils/buildBranchGraph";

export function useChat() {
  const { loadConversationBranches, refreshTree } = useBranches();
  const {
    activeConvId,
    activeBranchId,
    isStreaming,
    setConversations,
    setActiveConvId,
    setMessages,
    addMessage,
    setStreaming,
    appendStreamToken,
    clearStream,
    updateConversationInList,
  } = useChatStore();

  const loadConversations = useCallback(async () => {
    const list = await api.listConversations();
    setConversations(list);
    return list;
  }, [setConversations]);

  const selectConversation = useCallback(
    async (convId) => {
      setActiveConvId(convId);
      await loadConversationBranches(convId);
    },
    [setActiveConvId, loadConversationBranches]
  );

  const createConversation = useCallback(
    async (model) => {
      const conv = await api.createConversation({
        title: "Nouvelle conversation",
        model,
      });
      await loadConversations();
      setActiveConvId(conv.id);
      setMessages([]);
      await loadConversationBranches(conv.id);
      return conv;
    },
    [loadConversations, setActiveConvId, setMessages, loadConversationBranches]
  );

  const sendMessage = useCallback(
    async (content) => {
      if (!activeConvId || isStreaming || !content.trim()) return;

      const userMsg = {
        id: `temp-${Date.now()}`,
        role: "user",
        content: content.trim(),
        model: null,
      };
      addMessage(userMsg);
      addMessage({
        id: `temp-assistant-${Date.now()}`,
        role: "assistant",
        content: "",
        model: null,
      });

      setStreaming(true);
      clearStream();
      let accumulated = "";

      try {
        await api.sendMessageStream(activeConvId, content.trim(), {
          branchId: activeBranchId,
          onToken: (token) => {
            accumulated += token;
            appendStreamToken(token);
          },
          onDone: async (data) => {
            if (data?.sources?.length) {
              const msgs = [...useChatStore.getState().messages];
              const last = msgs[msgs.length - 1];
              if (last?.role === "assistant") {
                msgs[msgs.length - 1] = { ...last, sources: data.sources };
                setMessages(msgs);
              }
            }
            const t = await refreshTree();
            if (t) {
              const thread = getActiveThreadMessages(t);
              if (data?.sources?.length) {
                const lastIdx = thread.length - 1;
                if (lastIdx >= 0 && thread[lastIdx].role === "assistant") {
                  thread[lastIdx] = {
                    ...thread[lastIdx],
                    sources: data.sources,
                  };
                }
              }
              setMessages(thread);
            }
            if (data?.title) {
              updateConversationInList({
                id: activeConvId,
                title: data.title,
              });
            } else {
              await loadConversations();
            }
            setStreaming(false);
            clearStream();
          },
          onError: (err) => {
            const msgs = [...useChatStore.getState().messages];
            const last = msgs[msgs.length - 1];
            if (last?.role === "assistant") {
              msgs[msgs.length - 1] = { ...last, content: `Erreur : ${err}` };
            }
            setMessages(msgs);
            setStreaming(false);
          },
        });
      } catch (e) {
        const msgs = useChatStore.getState().messages;
        const updated = [...msgs];
        const last = updated[updated.length - 1];
        if (last?.role === "assistant") {
          updated[updated.length - 1] = {
            ...last,
            content: `Erreur : ${e.message}`,
          };
        }
        setMessages(updated);
        setStreaming(false);
      }
    },
    [
      activeConvId,
      activeBranchId,
      refreshTree,
      isStreaming,
      addMessage,
      setStreaming,
      appendStreamToken,
      clearStream,
      setMessages,
      loadConversations,
      updateConversationInList,
    ]
  );

  const changeModel = useCallback(
    async (model) => {
      if (!activeConvId) return;
      const conv = await api.patchModel(activeConvId, model);
      updateConversationInList(conv);
    },
    [activeConvId, updateConversationInList]
  );

  const deleteConversation = useCallback(
    async (convId) => {
      await api.deleteConversation(convId);
      const list = await loadConversations();
      if (useChatStore.getState().activeConvId === convId) {
        if (list.length > 0) {
          await selectConversation(list[0].id);
        } else {
          setActiveConvId(null);
          setMessages([]);
        }
      }
    },
    [loadConversations, selectConversation, setActiveConvId, setMessages]
  );

  return {
    loadConversations,
    selectConversation,
    createConversation,
    sendMessage,
    changeModel,
    deleteConversation,
  };
}
