import type { ApiResult, ComponentState } from "./api";

export const COMPONENT_LABELS: Record<string, string> = {
  api: "API",
  database: "Database",
  cache: "Cache (Redis)",
  workers: "Workers",
  knowledge_graph: "Knowledge graph",
};

export const STATE_TEXT: Record<ComponentState, { label: string; note: string; tone: Tone }> = {
  ok: { label: "OK", note: "Checked and answering.", tone: "good" },
  unreachable: { label: "Unreachable", note: "Configured, but the check failed.", tone: "bad" },
  not_configured: { label: "Not configured", note: "No connection setting given.", tone: "quiet" },
  configured_unchecked: {
    label: "Configured, not checked",
    note: "A setting exists; nothing checks it yet.",
    tone: "quiet",
  },
  not_built: { label: "Not built", note: "This part does not exist yet.", tone: "quiet" },
};

export type Tone = "good" | "bad" | "quiet";

export function StatusMark({ tone, label }: { tone: Tone; label: string }) {
  return (
    <span className={`mark mark-${tone}`}>
      <span className="mark-dot" aria-hidden="true" />
      {label}
    </span>
  );
}

export function ApiProblem({ result, what }: { result: Exclude<ApiResult<unknown>, { kind: "ok" }>; what: string }) {
  if (result.kind === "unreachable") {
    return (
      <div className="notice notice-bad" role="alert">
        <p className="notice-title">Can&apos;t reach the EVOLVEX API</p>
        <p>
          No answer from <code>{result.baseUrl}</code> while loading {what}. Start the API, or set{" "}
          <code>EVOLVEX_API_URL</code> for the dashboard, then reload.
        </p>
      </div>
    );
  }
  return (
    <div className="notice notice-bad" role="alert">
      <p className="notice-title">The API answered with an error</p>
      <p>
        HTTP {result.status}
        {result.detail ? <> &middot; {result.detail}</> : null} while loading {what}.
        {result.status === 503 ? " The database may be unset or unreachable; check System health." : null}
      </p>
    </div>
  );
}
