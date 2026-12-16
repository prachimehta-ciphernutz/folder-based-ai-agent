const API_BASE = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

async function parseError(response) {
  try {
    const data = await response.json();
    if (typeof data?.detail === "string") return data.detail;
    return JSON.stringify(data);
  } catch {
    return response.statusText || "Request failed";
  }
}

export async function createTask(task, workspace) {
  const response = await fetch(`${API_BASE}/tasks`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ task, workspace: workspace || null }),
  });

  if (!response.ok) {
    throw new Error(await parseError(response));
  }

  return response.json();
}

export async function getTaskResult(taskId) {
  const response = await fetch(`${API_BASE}/tasks/${taskId}/result`);
  if (!response.ok) {
    throw new Error(await parseError(response));
  }
  return response.json();
}

export async function listWorkspaceFiles(workspace) {
  const params = new URLSearchParams();
  if (workspace) params.set("workspace", workspace);

  const response = await fetch(
    `${API_BASE}/workspace/files?${params.toString()}`,
  );

  if (!response.ok) {
    throw new Error(await parseError(response));
  }

  return response.json();
}

export function getApiBase() {
  return API_BASE;
}
