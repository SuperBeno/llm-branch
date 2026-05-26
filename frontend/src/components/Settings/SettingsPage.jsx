import { useAppSettings } from "../../hooks/useAppSettings";
import { useSettingsStore } from "../../store/settingsStore";

function Field({ label, hint, children }) {
  return (
    <div className="space-y-1.5">
      <label className="block text-sm font-medium text-[var(--color-text)]">
        {label}
      </label>
      {children}
      {hint && (
        <p className="text-xs text-[var(--color-text-muted)]">{hint}</p>
      )}
    </div>
  );
}

function ApiKeyField({
  label,
  field,
  isSet,
  value,
  onChange,
  onClear,
  placeholder,
}) {
  return (
    <Field
      label={label}
      hint={
        isSet
          ? "Clé configurée — laissez vide pour conserver, ou saisissez une nouvelle clé."
          : "Non configurée"
      }
    >
      <div className="flex gap-2">
        <input
          type="password"
          value={value}
          onChange={(e) => onChange(field, e.target.value)}
          placeholder={placeholder}
          autoComplete="off"
          className="flex-1 rounded-lg border border-[var(--color-border)] bg-[var(--color-surface)] px-3 py-2 text-sm outline-none focus:border-[var(--color-accent)]"
        />
        {isSet && (
          <button
            type="button"
            onClick={() => onClear(field)}
            className="shrink-0 rounded-lg border border-[var(--color-border)] px-3 py-2 text-xs text-[var(--color-text-muted)] transition hover:border-red-500/50 hover:text-red-400"
          >
            Effacer
          </button>
        )}
      </div>
      {isSet && (
        <span className="inline-flex items-center gap-1 text-[11px] text-emerald-500/90">
          <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />
          Active
        </span>
      )}
    </Field>
  );
}

const BRANCH_LAYOUT_OPTIONS = [
  { id: "decision", label: "Arbre décisionnel", hint: "Graphe gauche → droite (défaut)" },
  { id: "mindmap", label: "Mind map", hint: "Graphe radial autour du hub (Principal)" },
];

export default function SettingsPage() {
  const { setSettingsOpen, branchTreeLayout, setBranchTreeLayout } =
    useSettingsStore();
  const {
    form,
    keyStatus,
    saving,
    saved,
    error,
    updateField,
    save,
    clearKey,
  } = useAppSettings();

  const handleSubmit = async (e) => {
    e.preventDefault();
    const ok = await save();
    if (ok) {
      // Refresh models list after API keys / Ollama URL change
      window.dispatchEvent(new CustomEvent("llm-branch:settings-saved"));
    }
  };

  return (
    <div className="flex flex-1 flex-col overflow-y-auto">
      <header className="flex items-center justify-between border-b border-[var(--color-border-subtle)] px-6 py-4">
        <div>
          <h2 className="text-lg font-semibold">Paramètres</h2>
          <p className="text-sm text-[var(--color-text-muted)]">
            Configuration des providers et de la mémoire
          </p>
        </div>
        <button
          type="button"
          onClick={() => setSettingsOpen(false)}
          className="rounded-lg border border-[var(--color-border)] px-3 py-1.5 text-sm text-[var(--color-text-muted)] transition hover:text-[var(--color-text)]"
        >
          Retour au chat
        </button>
      </header>

      <form
        onSubmit={handleSubmit}
        className="mx-auto w-full max-w-xl flex-1 space-y-8 px-6 py-8"
      >
        <section className="space-y-4">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-[var(--color-text-muted)]">
            Ollama (local)
          </h3>
          <Field
            label="URL de base"
            hint="Par défaut http://localhost:11434 — modifiable si Ollama tourne ailleurs."
          >
            <input
              type="url"
              value={form.ollama_base_url}
              onChange={(e) => updateField("ollama_base_url", e.target.value)}
              className="w-full rounded-lg border border-[var(--color-border)] bg-[var(--color-surface)] px-3 py-2 text-sm outline-none focus:border-[var(--color-accent)]"
            />
          </Field>
        </section>

        <section className="space-y-4">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-[var(--color-text-muted)]">
            Clés API cloud
          </h3>
          <ApiKeyField
            label="OpenAI"
            field="openai_api_key"
            isSet={keyStatus.openai_api_key_set}
            value={form.openai_api_key}
            onChange={updateField}
            onClear={clearKey}
            placeholder="sk-..."
          />
          <ApiKeyField
            label="Anthropic"
            field="anthropic_api_key"
            isSet={keyStatus.anthropic_api_key_set}
            value={form.anthropic_api_key}
            onChange={updateField}
            onClear={clearKey}
            placeholder="sk-ant-..."
          />
          <ApiKeyField
            label="Mistral"
            field="mistral_api_key"
            isSet={keyStatus.mistral_api_key_set}
            value={form.mistral_api_key}
            onChange={updateField}
            onClear={clearKey}
            placeholder="..."
          />
        </section>

        <section className="space-y-4">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-[var(--color-text-muted)]">
            Branches (phase 2)
          </h3>
          <Field
            label="Vue graphe par défaut"
            hint="Valeur initiale à l’ouverture de la modale — modifiable aussi dans la modale ⤢."
          >
            <div className="flex flex-col gap-2">
              {BRANCH_LAYOUT_OPTIONS.map((opt) => (
                <label
                  key={opt.id}
                  className={`flex cursor-pointer items-start gap-3 rounded-lg border px-3 py-2.5 transition ${
                    branchTreeLayout === opt.id
                      ? "border-[var(--color-accent)] bg-[var(--color-accent)]/10"
                      : "border-[var(--color-border)] hover:border-[var(--color-border-subtle)]"
                  }`}
                >
                  <input
                    type="radio"
                    name="branchTreeLayout"
                    value={opt.id}
                    checked={branchTreeLayout === opt.id}
                    onChange={() => setBranchTreeLayout(opt.id)}
                    className="mt-0.5 accent-[var(--color-accent)]"
                  />
                  <span>
                    <span className="block text-sm font-medium">{opt.label}</span>
                    <span className="text-xs text-[var(--color-text-muted)]">
                      {opt.hint}
                    </span>
                  </span>
                </label>
              ))}
            </div>
          </Field>
        </section>

        <section className="space-y-4">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-[var(--color-text-muted)]">
            RAG (embeddings)
          </h3>
          <Field
            label="Modèle d'embedding"
            hint="Défaut : ollama/nomic-embed-text. Ex. openai/text-embedding-3-small si clé OpenAI configurée."
          >
            <input
              type="text"
              value={form.embedding_model}
              onChange={(e) => updateField("embedding_model", e.target.value)}
              className="w-full rounded-lg border border-[var(--color-border)] bg-[var(--color-surface)] px-3 py-2 font-mono text-sm outline-none focus:border-[var(--color-accent)]"
            />
          </Field>
        </section>

        <section className="space-y-4">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-[var(--color-text-muted)]">
            Mémoire (phase 3)
          </h3>
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="Fenêtre de contexte (messages)">
              <input
                type="number"
                min={1}
                max={100}
                value={form.max_context_window}
                onChange={(e) =>
                  updateField("max_context_window", e.target.value)
                }
                className="w-full rounded-lg border border-[var(--color-border)] bg-[var(--color-surface)] px-3 py-2 text-sm outline-none focus:border-[var(--color-accent)]"
              />
            </Field>
            <Field label="Seuil résumé (tokens)">
              <input
                type="number"
                min={500}
                max={100000}
                step={500}
                value={form.summary_threshold_tokens}
                onChange={(e) =>
                  updateField("summary_threshold_tokens", e.target.value)
                }
                className="w-full rounded-lg border border-[var(--color-border)] bg-[var(--color-surface)] px-3 py-2 text-sm outline-none focus:border-[var(--color-accent)]"
              />
            </Field>
          </div>
        </section>

        {error && (
          <p className="rounded-lg border border-red-500/30 bg-red-500/10 px-3 py-2 text-sm text-red-400">
            {error}
          </p>
        )}
        {saved && (
          <p className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-3 py-2 text-sm text-emerald-400">
            Paramètres enregistrés
          </p>
        )}

        <div className="flex gap-3 pt-2">
          <button
            type="submit"
            disabled={saving}
            className="rounded-xl bg-[var(--color-accent)] px-5 py-2.5 text-sm font-medium text-white transition hover:bg-[var(--color-accent-hover)] disabled:opacity-50"
          >
            {saving ? "Enregistrement…" : "Enregistrer"}
          </button>
        </div>

        <p className="text-xs text-[var(--color-text-muted)]">
          Les paramètres sont stockés localement dans{" "}
          <code className="font-mono text-[11px]">backend/data/user_settings.json</code>
          . Les clés ne sont jamais renvoyées en clair par l&apos;API.
        </p>
      </form>
    </div>
  );
}
