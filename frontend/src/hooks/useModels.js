import { useEffect } from "react";
import { api } from "../api/client";
import { useSettingsStore } from "../store/settingsStore";
import { pickDefaultModel } from "../utils/models";

export function useModels() {
  const { setModels, setSelectedModel, setOllamaOnline } = useSettingsStore();

  const fetchModels = () => {
    api
      .getModels()
      .then((data) => {
        const models = data.models || [];
        setModels(models);
        const hasOllama = models.some((m) => m.provider === "ollama");
        setOllamaOnline(hasOllama);

        const current = useSettingsStore.getState().selectedModel;
        setSelectedModel(pickDefaultModel(models, current));
      })
      .catch(() => setOllamaOnline(false));
  };

  useEffect(() => {
    fetchModels();
    const onSaved = () => fetchModels();
    window.addEventListener("llm-branch:settings-saved", onSaved);
    return () => window.removeEventListener("llm-branch:settings-saved", onSaved);
  }, [setModels, setSelectedModel, setOllamaOnline]);
}
