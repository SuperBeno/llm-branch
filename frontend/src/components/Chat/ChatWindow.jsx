import { useEffect, useRef, useState } from "react";
import { useChatStore } from "../../store/chatStore";
import { useChat } from "../../hooks/useChat";
import { useBranches } from "../../hooks/useBranches";
import {
  getForksAtMessage,
  getSharedContextBranchName,
  hasForkAtMessage,
} from "../../utils/buildBranchGraph";
import BranchSelector from "./BranchSelector";
import ForkBranchModal from "./ForkBranchModal";
import ConversationBar from "./ConversationBar";
import MessageBubble from "./MessageBubble";

export default function ChatWindow({ currentModel }) {
  const { activeConvId, activeBranchId, messages, isStreaming, streamingContent } =
    useChatStore();
  const { sendMessage } = useChat();
  const { forkFromMessage, switchBranch, tree } = useBranches();
  const sharedContextBranchName = getSharedContextBranchName(tree, activeBranchId);
  const [input, setInput] = useState("");
  const [forking, setForking] = useState(false);
  const [forkModal, setForkModal] = useState(null);
  const bottomRef = useRef(null);
  const textareaRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, streamingContent]);

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!input.trim() || isStreaming) return;
    const text = input;
    setInput("");
    sendMessage(text);
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  };

  const handleForkRequest = (messageId, defaultTitle) => {
    if (forking || isStreaming) return;
    setForkModal({ messageId, defaultTitle });
  };

  const handleForkConfirm = async (title) => {
    if (!forkModal) return;
    setForking(true);
    try {
      await forkFromMessage(forkModal.messageId, title);
      setForkModal(null);
    } catch (e) {
      window.alert(e.message || "Impossible de créer la branche");
    } finally {
      setForking(false);
    }
  };

  const displayMessages = [...messages];
  if (isStreaming && displayMessages.length > 0) {
    const last = displayMessages[displayMessages.length - 1];
    if (last.role === "assistant") {
      displayMessages[displayMessages.length - 1] = {
        ...last,
        content: streamingContent || last.content,
      };
    }
  }

  if (!activeConvId) {
    return (
      <div className="flex flex-1 flex-col items-center justify-center gap-4 p-8 text-center">
        <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-[var(--color-surface-overlay)] text-3xl">
          🌿
        </div>
        <h2 className="text-xl font-semibold">LLM Branch</h2>
        <p className="max-w-sm text-[var(--color-text-muted)]">
          Créez une conversation ou sélectionnez-en une dans la barre latérale
          pour commencer.
        </p>
      </div>
    );
  }

  return (
    <div className="flex flex-1 flex-col min-h-0">
      <BranchSelector />

      <div className="flex-1 overflow-y-auto px-4 py-6 md:px-8">
        <div className="mx-auto flex max-w-3xl flex-col gap-4">
          {displayMessages.length === 0 && (
            <p className="py-12 text-center text-[var(--color-text-muted)]">
              Envoyez un message pour démarrer — modèle actif :{" "}
              <span className="font-mono text-sm text-[var(--color-accent)]">
                {currentModel?.split("/").pop() || "—"}
              </span>
              <span className="mt-2 block text-xs">
                Survolez un message pour bifurquer 🌿
              </span>
            </p>
          )}
          {displayMessages.map((msg, i) => {
            const { branches: forkBranches } = getForksAtMessage(tree, msg.id);
            const isPrefix =
              activeBranchId && msg.branch_id && msg.branch_id !== activeBranchId;

            return (
              <MessageBubble
                key={msg.id || i}
                message={msg}
                isStreaming={
                  isStreaming &&
                  i === displayMessages.length - 1 &&
                  msg.role === "assistant"
                }
                isPrefix={isPrefix}
                sharedContextBranchName={sharedContextBranchName}
                hasFork={hasForkAtMessage(tree, msg.id)}
                forkBranches={forkBranches}
                activeBranchId={activeBranchId}
                onForkRequest={handleForkRequest}
                onSwitchBranch={switchBranch}
                forkDisabled={isStreaming || forking}
              />
            );
          })}
          <div ref={bottomRef} />
        </div>
      </div>

      <ConversationBar
        input={input}
        setInput={setInput}
        onSubmit={handleSubmit}
        onKeyDown={handleKeyDown}
        isStreaming={isStreaming}
        textareaRef={textareaRef}
      />

      <ForkBranchModal
        open={!!forkModal}
        defaultTitle={forkModal?.defaultTitle ?? "Nouvelle branche"}
        onConfirm={handleForkConfirm}
        onClose={() => setForkModal(null)}
      />
    </div>
  );
}
