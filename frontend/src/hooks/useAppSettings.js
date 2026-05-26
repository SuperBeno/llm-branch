import { useCallback, useEffect, useState } from "react";
import { api } from "../api/client";
import { useSettingsStore } from "../store/settingsStore";

const EMPTY_FORM = {
  ollama_base_url: "http://localhost:11434",
  embedding_model: "ollama/nomic-embed-text",
  max_context_window: 10,
  summary_threshold_tokens: 4000,
  openai_api_key: "",
  anthropic_api_key: "",
  mistral_api_key: "",
};

export function useAppSettings() {
  const { setConfig, setConfigLoaded } = useSettingsStore();
  const [form, setForm] = useState(EMPTY_FORM);
  const [keyStatus, setKeyStatus] = useState({
    openai_api_key_set: false,
    anthropic_api_key_set: false,
    mistral_api_key_set: false,
  });
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState(null);

  const load = useCallback(async () => {
    setError(null);
    try {
      const data = await api.getSettings();
      setConfig(data);
      setConfigLoaded(true);
      setForm({
        ollama_base_url: data.ollama_base_url,
        embedding_model: data.embedding_model || "ollama/nomic-embed-text",
        max_context_window: data.max_context_window,
        summary_threshold_tokens: data.summary_threshold_tokens,
        openai_api_key: "",
        anthropic_api_key: "",
        mistral_api_key: "",
      });
      setKeyStatus({
        openai_api_key_set: data.openai_api_key_set,
        anthropic_api_key_set: data.anthropic_api_key_set,
        mistral_api_key_set: data.mistral_api_key_set,
      });
    } catch (e) {
      setError(e.message);
    }
  }, [setConfig, setConfigLoaded]);

  useEffect(() => {
    load();
  }, [load]);

  const updateField = (field, value) => {
    setForm((f) => ({ ...f, [field]: value }));
    setSaved(false);
  };

  const save = async () => {
    setSaving(true);
    setError(null);
    setSaved(false);
    try {
      const patch = {
        ollama_base_url: form.ollama_base_url,
        embedding_model: form.embedding_model,
        max_context_window: Number(form.max_context_window),
        summary_threshold_tokens: Number(form.summary_threshold_tokens),
      };
      if (form.openai_api_key) patch.openai_api_key = form.openai_api_key;
      if (form.anthropic_api_key) patch.anthropic_api_key = form.anthropic_api_key;
      if (form.mistral_api_key) patch.mistral_api_key = form.mistral_api_key;

      const data = await api.patchSettings(patch);
      setConfig(data);
      setKeyStatus({
        openai_api_key_set: data.openai_api_key_set,
        anthropic_api_key_set: data.anthropic_api_key_set,
        mistral_api_key_set: data.mistral_api_key_set,
      });
      setForm((f) => ({
        ...f,
        openai_api_key: "",
        anthropic_api_key: "",
        mistral_api_key: "",
      }));
      setSaved(true);
      return true;
    } catch (e) {
      setError(e.message);
      return false;
    } finally {
      setSaving(false);
    }
  };

  const clearKey = async (key) => {
    setSaving(true);
    setError(null);
    try {
      const data = await api.patchSettings({ [key]: "" });
      setKeyStatus({
        openai_api_key_set: data.openai_api_key_set,
        anthropic_api_key_set: data.anthropic_api_key_set,
        mistral_api_key_set: data.mistral_api_key_set,
      });
      setSaved(true);
    } catch (e) {
      setError(e.message);
    } finally {
      setSaving(false);
    }
  };

  return {
    form,
    keyStatus,
    saving,
    saved,
    error,
    updateField,
    save,
    clearKey,
    reload: load,
  };
}
