import { API_BASE, announceLogout, clearTokens, getAccessToken, refreshAccessToken } from "@platform/auth";

export class ApiError extends Error {
  constructor(public status: number, public body: unknown) {
    super(messageFrom(body, status));
  }
}

function messageFrom(body: unknown, status: number): string {
  if (body && typeof body === "object") {
    const b = body as Record<string, unknown>;
    if (typeof b.detail === "string") return b.detail;
    for (const [field, v] of Object.entries(b)) {
      const first = Array.isArray(v) ? v[0] : v;
      if (typeof first === "string") return field === "non_field_errors" ? first : `${field.replace(/_/g, " ")}: ${first}`;
    }
  }
  return status === 403 ? "You do not have permission to do this." : `Request failed (${status}).`;
}

export const errorMessage = (e: unknown): string => (e instanceof Error ? e.message : "Something went wrong.");

type Init = Omit<RequestInit, "body"> & { json?: unknown; body?: BodyInit | null };

export async function apiFetch<T>(path: string, init: Init = {}): Promise<T> {
  const { json, body, ...rest } = init;
  const send = (token: string | null) => {
    const headers = new Headers(rest.headers);
    if (token) headers.set("Authorization", `Bearer ${token}`);
    if (json !== undefined) headers.set("Content-Type", "application/json");
    return fetch(`${API_BASE}${path}`, { ...rest, headers, body: json !== undefined ? JSON.stringify(json) : body });
  };

  let res = await send(getAccessToken());
  if (res.status === 401 && !path.includes("/auth/")) {
    const fresh = await refreshAccessToken();
    if (fresh) res = await send(fresh);
    else { clearTokens(); announceLogout(); }
  }
  const text = await res.text();
  let data: unknown = null;
  if (text) { try { data = JSON.parse(text); } catch { data = text; } }
  if (!res.ok) throw new ApiError(res.status, data);
  return data as T;
}

export const post = <T>(path: string, json: unknown = {}) => apiFetch<T>(path, { method: "POST", json });
export const patch = <T>(path: string, json: unknown) => apiFetch<T>(path, { method: "PATCH", json });
