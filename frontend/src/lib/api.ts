import type { ActionRecord, AuditRecord, ExceptionRecord, Investigation, JsonRecord } from "../types";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000/api/v1";
const TOKEN_KEY = "opsbridge_access_token";

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function clearToken(): void {
  localStorage.removeItem(TOKEN_KEY);
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  headers.set("Accept", "application/json");
  if (init.body) headers.set("Content-Type", "application/json");
  const token = getToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);

  let response: Response;
  try {
    response = await fetch(`${API_BASE}${path}`, { ...init, headers });
  } catch {
    throw new Error("Cannot reach OpsBridge API. Check that the backend is running.");
  }
  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const body = await response.json() as JsonRecord;
      const detail = body.detail ?? body.message ?? body.error;
      if (typeof detail === "string") message = detail;
      else if (detail && typeof detail === "object" && "message" in detail) {
        message = String((detail as JsonRecord).message);
      }
    } catch {
      // Keep the useful HTTP status when the server does not return JSON.
    }
    if (response.status === 401) {
      clearToken();
      window.dispatchEvent(new Event("opsbridge:unauthorized"));
    }
    throw new Error(message);
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}

export const api = {
  login: (username: string, password: string) =>
    request<{ access_token?: string; token?: string; token_type?: string; user?: JsonRecord }>("/login", {
      method: "POST",
      body: JSON.stringify({ username, password }),
    }),
  importSample: () => request<JsonRecord>("/ingestion/import", { method: "POST", body: "{}" }),
  overview: () => request<JsonRecord>("/overview"),
  exceptions: (params: URLSearchParams) =>
    request<{ items: ExceptionRecord[]; total: number }>(`/exceptions?${params.toString()}`),
  exception: (id: string) => request<ExceptionRecord>(`/exceptions/${encodeURIComponent(id)}`),
  investigate: (question: string, time_horizon_hours: number) =>
    request<Investigation>("/investigations", {
      method: "POST",
      body: JSON.stringify({ question, time_horizon_hours, context: { company_id: "NORTHSTAR-DEMO" } }),
    }),
  investigation: (id: string) => request<Investigation>(`/investigations/${encodeURIComponent(id)}`),
  actions: () => request<{ items: ActionRecord[]; total: number }>("/actions"),
  createAction: (body: JsonRecord) =>
    request<ActionRecord>("/actions", { method: "POST", body: JSON.stringify(body) }),
  decideAction: (id: string, decision: "approve" | "reject", comment: string) =>
    request<ActionRecord>(`/actions/${encodeURIComponent(id)}/decision`, {
      method: "POST",
      body: JSON.stringify({ decision, comment }),
    }),
  executeAction: (id: string) =>
    request<ActionRecord>(`/actions/${encodeURIComponent(id)}/execute`, { method: "POST", body: "{}" }),
  auditLogs: () => request<{ items: AuditRecord[]; total: number }>("/audit-logs"),
};
