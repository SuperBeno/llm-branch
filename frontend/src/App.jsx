import { useEffect } from "react";
import { useChatStore } from "./store/chatStore";
import { useSettingsStore } from "./store/settingsStore";
import { useChat } from "./hooks/useChat";
import { useModels } from "./hooks/useModels";
import ChatWindow from "./components/Chat/ChatWindow";
import ConversationList from "./components/Sidebar/ConversationList";
import ModelSelector from "./components/Sidebar/ModelSelector";
import SettingsButton from "./components/Sidebar/SettingsButton";
import SettingsPage from "./components/Settings/SettingsPage";

export default function App() {
  useModels();
  const { loadConversations, selectConversation } = useChat();
  const { conversations, activeConvId } = useChatStore();
  const { settingsOpen } = useSettingsStore();

  useEffect(() => {
    loadConversations().then((list) => {
      if (list.length > 0 && !activeConvId) {
        selectConversation(list[0].id);
      }
    });
  }, []);

  const activeConv = conversations.find((c) => c.id === activeConvId);

  return (
    <div className="flex h-full">
      <aside className="flex w-72 shrink-0 flex-col border-r border-[var(--color-border-subtle)] bg-[var(--color-surface-raised)]">
        <header className="flex items-center gap-2.5 border-b border-[var(--color-border-subtle)] px-4 py-4">
          <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-[var(--color-accent)]/20 text-lg">
            🌿
          </span>
          <div>
            <h1 className="text-sm font-semibold tracking-tight">LLM Branch</h1>
            <p className="text-[10px] text-[var(--color-text-muted)]">
              Phase 1 — Chat & streaming
            </p>
          </div>
        </header>
        <ModelSelector />
        <ConversationList />
        <div className="mt-auto border-t border-[var(--color-border-subtle)]">
          <SettingsButton />
        </div>
      </aside>

      <main className="flex flex-1 flex-col min-w-0 bg-[var(--color-surface)]">
        {settingsOpen ? (
          <SettingsPage />
        ) : (
          <>
            {activeConv && (
              <div className="flex items-center justify-between border-b border-[var(--color-border-subtle)] px-6 py-3">
                <h2 className="truncate text-sm font-medium">
                  {activeConv.title}
                </h2>
              </div>
            )}
            <ChatWindow currentModel={activeConv?.current_model} />
          </>
        )}
      </main>
    </div>
  );
}
