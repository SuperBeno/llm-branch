import { useEffect, useRef, useState } from "react";

export default function ForkBranchModal({
  open,
  defaultTitle = "Nouvelle branche",
  onConfirm,
  onClose,
}) {
  const [title, setTitle] = useState(defaultTitle);
  const inputRef = useRef(null);

  useEffect(() => {
    if (open) {
      setTitle(defaultTitle);
      setTimeout(() => inputRef.current?.focus(), 0);
    }
  }, [open, defaultTitle]);

  useEffect(() => {
    if (!open) return;
    const onKey = (e) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  if (!open) return null;

  const handleSubmit = (e) => {
    e.preventDefault();
    const trimmed = title.trim();
    if (!trimmed) return;
    onConfirm(trimmed);
  };

  return (
    <div
      className="fixed inset-0 z-[60] flex items-center justify-center p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="fork-modal-title"
    >
      <button
        type="button"
        className="absolute inset-0 bg-black/60 backdrop-blur-[2px]"
        aria-label="Fermer"
        onClick={onClose}
      />
      <form
        onSubmit={handleSubmit}
        className="relative z-10 w-full max-w-md rounded-2xl border border-[var(--color-border)] bg-[var(--color-surface-raised)] p-5 shadow-xl"
      >
        <h2
          id="fork-modal-title"
          className="text-sm font-semibold text-[var(--color-text)]"
        >
          Nouvelle branche
        </h2>
        <p className="mt-1 text-xs text-[var(--color-text-muted)]">
          L&apos;historique jusqu&apos;à ce message sera conservé.
        </p>
        <input
          ref={inputRef}
          type="text"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          placeholder="Nom de la branche"
          className="mt-4 w-full rounded-lg border border-[var(--color-border)] bg-[var(--color-surface)] px-3 py-2.5 text-sm outline-none focus:border-[var(--color-accent)]"
        />
        <div className="mt-4 flex justify-end gap-2">
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg px-4 py-2 text-sm text-[var(--color-text-muted)] transition hover:bg-[var(--color-surface-overlay)] hover:text-[var(--color-text)]"
          >
            Annuler
          </button>
          <button
            type="submit"
            disabled={!title.trim()}
            className="rounded-lg bg-[var(--color-accent)] px-4 py-2 text-sm font-medium text-white transition hover:bg-[var(--color-accent-hover)] disabled:opacity-40"
          >
            Créer
          </button>
        </div>
      </form>
    </div>
  );
}
