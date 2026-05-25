import { useChatStore } from "../../store/chatStore";
import { useChat } from "../../hooks/useChat";
import { useSettingsStore } from "../../store/settingsStore";
import { pickDefaultModel } from "../../utils/models";

function formatDate(iso) {
  const d = new Date(iso);
  const now = new Date();
  if (d.toDateString() === now.toDateString()) {
    return d.toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" });
  }
  return d.toLocaleDateString("fr-FR", { day: "numeric", month: "short" });
}

export default function ConversationList() {
  const { conversations, activeConvId } = useChatStore();
  const { selectedModel, models } = useSettingsStore();
  const { selectConversation, createConversation, deleteConversation } =
    useChat();

  const handleNew = () => {
    const model = pickDefaultModel(models, selectedModel);
    if (!model) return;
    createConversation(model);
  };

  return (
    <div className="flex flex-1 flex-col min-h-0">
      <div className="p-3">
        <button
          type="button"
          onClick={handleNew}
          className="flex w-full items-center justify-center gap-2 rounded-xl border border-dashed border-[var(--color-border)] py-2.5 text-sm font-medium text-[var(--color-text-muted)] transition hover:border-[var(--color-accent)] hover:text-[var(--color-accent)]"
        >
          <span className="text-lg leading-none">+</span>
          Nouvelle conversation
        </button>
      </div>

      <ul className="flex-1 overflow-y-auto px-2 pb-2">
        {conversations.length === 0 && (
          <li className="px-3 py-6 text-center text-xs text-[var(--color-text-muted)]">
            Aucune conversation
          </li>
        )}
        {conversations.map((conv) => (
          <li key={conv.id} className="group relative mb-0.5">
            <button
              type="button"
              onClick={() => selectConversation(conv.id)}
              className={`w-full rounded-lg px-3 py-2.5 text-left transition ${
                activeConvId === conv.id
                  ? "bg-[var(--color-surface-overlay)] text-[var(--color-text)]"
                  : "text-[var(--color-text-muted)] hover:bg-[var(--color-surface-overlay)]/60"
              }`}
            >
              <span className="block truncate text-sm font-medium">
                {conv.title || "Sans titre"}
              </span>
              <span className="mt-0.5 block text-[10px] opacity-60">
                {formatDate(conv.updated_at)}
              </span>
            </button>
            <button
              type="button"
              onClick={(e) => {
                e.stopPropagation();
                if (confirm("Supprimer cette conversation ?")) {
                  deleteConversation(conv.id);
                }
              }}
              className="absolute right-2 top-1/2 -translate-y-1/2 hidden rounded p-1 text-[var(--color-text-muted)] hover:text-red-400 group-hover:block"
              aria-label="Supprimer"
            >
              ×
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}
