const BASE = "/api";

async function request(path, options = {}) {
  const res = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...options.headers },
    ...options,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || `HTTP ${res.status}`);
  }
  return res;
}

export const api = {
  getSettings: () => request("/settings").then((r) => r.json()),

  patchSettings: (body) =>
    request("/settings", {
      method: "PATCH",
      body: JSON.stringify(body),
    }).then((r) => r.json()),

  getModels: () => request("/models").then((r) => r.json()),

  listConversations: () => request("/conversations").then((r) => r.json()),

  createConversation: (body) =>
    request("/conversations", {
      method: "POST",
      body: JSON.stringify(body),
    }).then((r) => r.json()),

  getConversation: (id) =>
    request(`/conversations/${id}`).then((r) => r.json()),

  deleteConversation: (id) =>
    request(`/conversations/${id}`, { method: "DELETE" }),

  patchModel: (convId, model) =>
    request(`/conversations/${convId}/model`, {
      method: "PATCH",
      body: JSON.stringify({ model }),
    }).then((r) => r.json()),
    
  listMessages: (convId, branchId) => {
    const q = branchId ? `?branch_id=${encodeURIComponent(branchId)}` : "";
    return request(`/conversations/${convId}/messages${q}`).then((r) => r.json());
  },

  getConversationTree: (convId, activeBranchId) => {
    const q = activeBranchId
      ? `?active_branch_id=${encodeURIComponent(activeBranchId)}`
      : "";
    return request(`/conversations/${convId}/tree${q}`).then((r) => r.json());
  },

  listBranches: (convId) =>
    request(`/conversations/${convId}/branches`).then((r) => r.json()),

  forkBranch: (convId, messageId, title) =>
    request(`/conversations/${convId}/messages/${messageId}/fork`, {
      method: "POST",
      body: JSON.stringify(title != null ? { title } : {}),
    }).then((r) => r.json()),

  patchBranch: (convId, branchId, title) =>
    request(`/conversations/${convId}/branches/${branchId}`, {
      method: "PATCH",
      body: JSON.stringify({ title }),
    }).then((r) => r.json()),

  deleteBranch: (convId, branchId) =>
    request(`/conversations/${convId}/branches/${branchId}`, {
      method: "DELETE",
    }),

  sendMessageStream(convId, content, { branchId, onToken, onDone, onError }) {
    const body = { content };
    if (branchId) body.branch_id = branchId;
    return fetch(`${BASE}/conversations/${convId}/messages`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then(async (res) => {
      if (!res.ok) {
        const err = await res.json().catch(() => ({ detail: res.statusText }));
        throw new Error(err.detail || `HTTP ${res.status}`);
      }

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n");
        buffer = lines.pop() || "";

        for (const line of lines) {
          if (!line.startsWith("data: ")) continue;
          try {
            const data = JSON.parse(line.slice(6));
            if (data.type === "token") onToken?.(data.content);
            else if (data.type === "done") onDone?.(data);
            else if (data.type === "error") onError?.(data.content);
          } catch {
            /* ignore malformed SSE */
          }
        }
      }
    });
  },
};
