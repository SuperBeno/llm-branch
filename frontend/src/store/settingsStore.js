import { create } from "zustand";

export const useSettingsStore = create((set) => ({
  models: [],
  selectedModel: "",
  ollamaOnline: true,
  config: null,
  configLoaded: false,
  settingsOpen: false,

  setModels: (models) => set({ models }),
  setSelectedModel: (model) => set({ selectedModel: model }),
  setOllamaOnline: (online) => set({ ollamaOnline: online }),
  setConfig: (config) => set({ config }),
  setConfigLoaded: (loaded) => set({ configLoaded: loaded }),
  setSettingsOpen: (open) => set({ settingsOpen: open }),
}));
