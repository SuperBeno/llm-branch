import { create } from "zustand";

/** @typedef {'mindmap' | 'decision'} BranchTreeLayout */

const LAYOUT_KEY = "llm-branch:branchTreeLayout";

function loadLayout() {
  try {
    const v = localStorage.getItem(LAYOUT_KEY);
    if (v === "mindmap" || v === "decision") return v;
    if (v === "linear") return "decision";
  } catch {
    /* ignore */
  }
  return "decision";
}

export const useSettingsStore = create((set) => ({
  models: [],
  selectedModel: "",
  ollamaOnline: true,
  config: null,
  configLoaded: false,
  settingsOpen: false,
  branchTreeLayout: /** @type {BranchTreeLayout} */ (loadLayout()),

  setModels: (models) => set({ models }),
  setSelectedModel: (model) => set({ selectedModel: model }),
  setOllamaOnline: (online) => set({ ollamaOnline: online }),
  setConfig: (config) => set({ config }),
  setConfigLoaded: (loaded) => set({ configLoaded: loaded }),
  setSettingsOpen: (open) => set({ settingsOpen: open }),
  setBranchTreeLayout: (branchTreeLayout) => {
    try {
      localStorage.setItem(LAYOUT_KEY, branchTreeLayout);
    } catch {
      /* ignore */
    }
    set({ branchTreeLayout });
  },
}));
