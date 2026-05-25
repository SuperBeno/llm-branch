import { useSettingsStore } from "../../store/settingsStore";

export default function SettingsButton() {
  const { settingsOpen, setSettingsOpen } = useSettingsStore();

  return (
    <button
      type="button"
      onClick={() => setSettingsOpen(!settingsOpen)}
      className={`flex w-full items-center gap-2.5 px-4 py-3 text-sm transition ${
        settingsOpen
          ? "bg-[var(--color-surface-overlay)] text-[var(--color-text)]"
          : "text-[var(--color-text-muted)] hover:bg-[var(--color-surface-overlay)]/60 hover:text-[var(--color-text)]"
      }`}
    >
      <svg
        width="18"
        height="18"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.75"
        className="shrink-0 opacity-80"
      >
        <circle cx="12" cy="12" r="3" />
        <path d="M12 1v2M12 21v2M4.22 4.22l1.42 1.42M18.36 18.36l1.42 1.42M1 12h2M21 12h2M4.22 19.78l1.42-1.42M18.36 5.64l1.42-1.42" />
      </svg>
      Paramètres
    </button>
  );
}
