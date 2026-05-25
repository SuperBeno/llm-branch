function formatModel(model) {
  if (!model) return null;
  const parts = model.split("/");
  return parts[parts.length - 1];
}

export default function MessageBubble({ message, isStreaming }) {
  const isUser = message.role === "user";
  const modelLabel = formatModel(message.model);

  return (
    <div
      className={`flex w-full ${isUser ? "justify-end" : "justify-start"} animate-in fade-in duration-200`}
    >
      <div
        className={`max-w-[85%] rounded-2xl px-4 py-3 ${
          isUser
            ? "bg-[var(--color-user-bubble)] text-[var(--color-text)]"
            : "bg-[var(--color-assistant-bubble)] border border-[var(--color-border-subtle)]"
        }`}
      >
        {!isUser && modelLabel && (
          <span className="mb-1.5 inline-block rounded-md bg-[var(--color-surface-overlay)] px-2 py-0.5 font-mono text-[10px] text-[var(--color-text-muted)]">
            {modelLabel}
          </span>
        )}
        <p className="whitespace-pre-wrap text-[15px] leading-relaxed">
          {message.content}
          {isStreaming && (
            <span className="ml-0.5 inline-block h-4 w-0.5 animate-pulse bg-[var(--color-accent)]" />
          )}
        </p>
      </div>
    </div>
  );
}
