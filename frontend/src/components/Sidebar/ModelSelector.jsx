import { useEffect } from "react";
import { useSettingsStore } from "../../store/settingsStore";
import { useChatStore } from "../../store/chatStore";
import { useChat } from "../../hooks/useChat";
import { isModelAvailable, pickDefaultModel } from "../../utils/models";

const PROVIDER_LABELS = {
  ollama: "Ollama",
  openai: "OpenAI",
  anthropic: "Anthropic",
  mistral: "Mistral",
};

export default function ModelSelector() {
  const { models, ollamaOnline, selectedModel, setSelectedModel } =
    useSettingsStore();
  const { activeConvId, conversations } = useChatStore();
  const { changeModel } = useChat();

  const activeConv = conversations.find((c) => c.id === activeConvId);
  const storedModel = activeConv?.current_model || selectedModel;
  const currentModel = pickDefaultModel(models, storedModel);
  const modelMissing =
    models.length > 0 && storedModel && !isModelAvailable(models, storedModel);

  // Sync conversation when stored model isn't installed (e.g. default llama3.2)
  useEffect(() => {
    if (!activeConvId || !models.length || !activeConv) return;
    if (activeConv.current_model === currentModel) return;
    if (!isModelAvailable(models, activeConv.current_model)) {
      changeModel(currentModel);
    }
  }, [activeConvId, models, currentModel, activeConv, changeModel]);

  useEffect(() => {
    if (currentModel && currentModel !== selectedModel) {
      setSelectedModel(currentModel);
    }
  }, [currentModel, selectedModel, setSelectedModel]);

  const grouped = models.reduce((acc, m) => {
    const p = m.provider || "other";
    if (!acc[p]) acc[p] = [];
    acc[p].push(m);
    return acc;
  }, {});

  const handleChange = (e) => {
    const model = e.target.value;
    setSelectedModel(model);
    if (activeConvId) changeModel(model);
  };

  return (
    <div className="px-3 py-3 border-b border-[var(--color-border-subtle)]">
      <label className="mb-1.5 block text-[11px] font-medium uppercase tracking-wider text-[var(--color-text-muted)]">
        Modèle
      </label>
      <select
        value={currentModel}
        onChange={handleChange}
        className="w-full rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-overlay)] px-3 py-2 text-sm outline-none focus:border-[var(--color-accent)] disabled:opacity-50"
      >
        {modelMissing && storedModel && (
          <option value={storedModel} disabled>
            {storedModel.split("/").pop()} (non installé)
          </option>
        )}
        {Object.entries(grouped).map(([provider, providerModels]) => (
          <optgroup
            key={provider}
            label={PROVIDER_LABELS[provider] || provider}
          >
            {providerModels.map((m) => (
              <option
                key={m.id}
                value={m.id}
                disabled={m.available === false}
              >
                {m.name}
                {m.available === false ? " (clé API manquante)" : ""}
              </option>
            ))}
          </optgroup>
        ))}
        {models.length === 0 && (
          <option value={currentModel || ""}>
            {ollamaOnline ? "Chargement…" : "Ollama hors ligne"}
          </option>
        )}
      </select>
      {modelMissing && (
        <p className="mt-2 text-[11px] text-amber-500/90">
          Modèle par défaut introuvable — bascule vers un modèle Ollama installé.
        </p>
      )}
      {!ollamaOnline && models.length === 0 && (
        <p className="mt-2 text-[11px] text-amber-500/90">
          Ollama inaccessible — lancez <code className="font-mono">ollama serve</code>
        </p>
      )}
    </div>
  );
}
