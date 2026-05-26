export default function DocumentLoadingModal({ open, filename }) {
  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-[60] flex items-center justify-center p-4"
      role="dialog"
      aria-modal="true"
      aria-busy="true"
      aria-labelledby="document-loading-title"
      aria-describedby="document-loading-desc"
    >
      <div
        className="absolute inset-0 bg-black/60 backdrop-blur-[2px]"
        aria-hidden="true"
      />
      <div className="relative z-10 flex w-full max-w-sm flex-col items-center rounded-2xl border border-[var(--color-border)] bg-[var(--color-surface-raised)] px-8 py-7 shadow-xl">
        <div
          className="h-11 w-11 animate-spin rounded-full border-2 border-[var(--color-border)] border-t-[var(--color-accent)]"
          aria-hidden="true"
        />
        <h2
          id="document-loading-title"
          className="mt-5 text-sm font-semibold text-[var(--color-text)]"
        >
          Chargement du document
        </h2>
        <p
          id="document-loading-desc"
          className="mt-1.5 text-center text-xs text-[var(--color-text-muted)]"
        >
          {filename ? (
            <>
              Indexation de{" "}
              <span className="font-medium text-[var(--color-text)]">{filename}</span>
              …
            </>
          ) : (
            "Indexation en cours…"
          )}
        </p>
      </div>
    </div>
  );
}
