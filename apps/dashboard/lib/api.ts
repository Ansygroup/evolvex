export const DEFAULT_API_URL = "http://127.0.0.1:8000";

const TIMEOUT_MS = 4000;

export type ComponentState =
  | "ok"
  | "unreachable"
  | "not_configured"
  | "configured_unchecked"
  | "not_built";

export type Health = {
  status: "ok" | "degraded";
  version: string;
  phase: string;
  components: Record<string, ComponentState>;
};

export type ApiResult<T> =
  | { kind: "ok"; data: T }
  | { kind: "unreachable"; baseUrl: string }
  | { kind: "http_error"; status: number; detail: string | null; baseUrl: string };

export function apiBaseUrl(): string {
  const raw = process.env.EVOLVEX_API_URL?.trim();
  if (!raw) return DEFAULT_API_URL;
  try {
    const url = new URL(raw);
    if (url.protocol !== "http:" && url.protocol !== "https:") return DEFAULT_API_URL;
    if (url.username || url.password) return DEFAULT_API_URL;
    return url.origin + url.pathname.replace(/\/+$/, "");
  } catch {
    return DEFAULT_API_URL;
  }
}

async function getJson<T>(path: string): Promise<ApiResult<T>> {
  const baseUrl = apiBaseUrl();
  let response: Response;
  try {
    response = await fetch(baseUrl + path, {
      method: "GET",
      cache: "no-store",
      headers: { accept: "application/json" },
      signal: AbortSignal.timeout(TIMEOUT_MS),
    });
  } catch {
    return { kind: "unreachable", baseUrl };
  }
  if (!response.ok) {
    let detail: string | null = null;
    try {
      const body: unknown = await response.json();
      if (body && typeof body === "object" && "detail" in body) {
        const value = (body as { detail: unknown }).detail;
        detail = typeof value === "string" ? value : null;
      }
    } catch {
      detail = null;
    }
    return { kind: "http_error", status: response.status, detail, baseUrl };
  }
  return { kind: "ok", data: (await response.json()) as T };
}

export function getHealth(): Promise<ApiResult<Health>> {
  return getJson<Health>("/system/health");
}
