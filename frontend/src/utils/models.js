/** Pick a model id that exists in the available list, or the first Ollama model. */
export function pickDefaultModel(models, preferred) {
  const available = models.filter((m) => m.available !== false);
  const ids = new Set(available.map((m) => m.id));

  if (preferred && ids.has(preferred)) return preferred;

  const ollama = available.find((m) => m.provider === "ollama");
  if (ollama) return ollama.id;

  return available[0]?.id || preferred || "";
}

export function isModelAvailable(models, modelId) {
  return models.some((m) => m.id === modelId && m.available !== false);
}
