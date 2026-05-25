import { useCallback } from "react";
import { api } from "../api/client";
import { useChatStore } from "../store/chatStore";

export function useChat() {
  const {
    activeConvId,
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
      const msgs = await api.listMessages(convId);
      setMessages(msgs);
    },
    [setActiveConvId, setMessages]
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
      return conv;
    },
    [loadConversations, setActiveConvId, setMessages]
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
          onToken: (token) => {
            accumulated += token;
            appendStreamToken(token);
          },
          onDone: async (data) => {
            const msgs = await api.listMessages(activeConvId);
            setMessages(msgs);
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
