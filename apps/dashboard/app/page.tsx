import { getHealth } from "@/lib/api";
import { ApiProblem, COMPONENT_LABELS, STATE_TEXT, StatusMark } from "@/lib/ui";

export const dynamic = "force-dynamic";

export const metadata = { title: "System health" };

export default async function HealthPage() {
  const result = await getHealth();
  return (
    <>
      <div className="head">
        <h1>System health</h1>
        <p className="lede">What the API reports right now. Only the API and the database are actually checked.</p>
      </div>
      {result.kind !== "ok" ? (
        <ApiProblem result={result} what="system health" />
      ) : (
        <>
          <dl className="facts">
            <div>
              <dt>Overall</dt>
              <dd>
                <StatusMark
                  tone={result.data.status === "ok" ? "good" : "bad"}
                  label={result.data.status === "ok" ? "OK" : "Degraded"}
                />
              </dd>
            </div>
            <div>
              <dt>Version</dt>
              <dd className="num">{result.data.version}</dd>
            </div>
            <div>
              <dt>Phase</dt>
              <dd className="num">{result.data.phase}</dd>
            </div>
          </dl>
          <section aria-labelledby="components" className="card">
            <h2 id="components">Components</h2>
            <ul className="rows">
              {Object.entries(result.data.components).map(([key, state]) => {
                const text = STATE_TEXT[state] ?? { label: state, note: "Unknown state.", tone: "quiet" as const };
                return (
                  <li key={key} className="row">
                    <span className="row-name">{COMPONENT_LABELS[key] ?? key}</span>
                    <StatusMark tone={text.tone} label={text.label} />
                    <span className="row-note">{text.note}</span>
                    <code className="row-code">{state}</code>
                  </li>
                );
              })}
            </ul>
          </section>
        </>
      )}
    </>
  );
}
