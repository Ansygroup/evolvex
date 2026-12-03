import Link from "next/link";
import { notFound } from "next/navigation";
import { getSkill, type SkillStatus } from "@/lib/api";
import { ApiProblem, StatusMark, type Tone } from "@/lib/ui";

export const dynamic = "force-dynamic";

type Props = { params: Promise<{ skillId: string }> };

const SKILL_ID = /^[a-z0-9]+(-[a-z0-9]+)*(\.[a-z0-9]+(-[a-z0-9]+)*)+$/;

const STATUS_TONE: Record<SkillStatus, Tone> = {
  discovered: "quiet",
  researching: "quiet",
  candidate: "quiet",
  testing: "quiet",
  staging: "quiet",
  active: "good",
  deprecated: "quiet",
  quarantined: "bad",
};

const REASON_TEXT = {
  active: "Showing the active version.",
  latest: "No version is active; showing the highest version.",
  none: "This skill has no versions.",
} as const;

function describe(entry: unknown): string {
  if (typeof entry === "string") return entry;
  try {
    return JSON.stringify(entry);
  } catch {
    return String(entry);
  }
}

function ListOrNone({ items, empty }: { items: unknown[]; empty: string }) {
  if (items.length === 0) return <p className="none">{empty}</p>;
  return (
    <ul className="plain">
      {items.map((item, index) => (
        <li key={index}>
          <code>{describe(item)}</code>
        </li>
      ))}
    </ul>
  );
}

export async function generateMetadata({ params }: Props) {
  const { skillId } = await params;
  return { title: decodeURIComponent(skillId) };
}

export default async function SkillPage({ params }: Props) {
  const { skillId: raw } = await params;
  const skillId = decodeURIComponent(raw);
  if (skillId.length > 200 || !SKILL_ID.test(skillId)) notFound();
  const result = await getSkill(skillId);
  if (result.kind === "http_error" && result.status === 404) notFound();

  return (
    <>
      <p className="crumb">
        <Link href="/skills">Skills</Link>
      </p>
      {result.kind !== "ok" ? (
        <>
          <h1>
            <code>{skillId}</code>
          </h1>
          <ApiProblem result={result} what="this skill" />
        </>
      ) : (
        <>
          <div className="head">
            <h1>{result.data.name}</h1>
            <p className="lede">
              <code>{result.data.skill_id}</code> · {result.data.domain}
            </p>
          </div>
          <p className="reason">{REASON_TEXT[result.data.current_reason]}</p>
          {result.data.current ? (
            <section aria-labelledby="current" className="card">
              <h2 id="current">
                Version <span className="num">{result.data.current.version}</span>
              </h2>
              <dl className="facts facts-tight">
                <div>
                  <dt>Status</dt>
                  <dd>
                    <StatusMark tone={STATUS_TONE[result.data.current.status]} label={result.data.current.status} />
                  </dd>
                </div>
                <div>
                  <dt>Quality score</dt>
                  <dd className="num">
                    {result.data.current.quality.last_evaluated_at
                      ? result.data.current.quality.score
                      : "Not evaluated"}
                  </dd>
                </div>
                <div>
                  <dt>Provenance</dt>
                  <dd>
                    {result.data.current.provenance.verified ? "Verified" : "Not verified"} · licence{" "}
                    {result.data.current.provenance.license_status}
                  </dd>
                </div>
              </dl>
              {result.data.current.description ? <p className="desc">{result.data.current.description}</p> : null}
              <h3>Benchmarks</h3>
              <ListOrNone items={result.data.current.benchmarks} empty="No benchmarks listed on this version." />
              <p className="hint">
                Benchmark run results and scores are not exposed by the API yet, so they are not shown here.
              </p>
              <h3>Assets</h3>
              <ListOrNone items={result.data.current.assets} empty="No assets." />
              <h3>Permissions requested</h3>
              <ListOrNone items={result.data.current.permissions} empty="None." />
              <p className="hint">A skill never grants itself permissions; only the runtime policy does.</p>
            </section>
          ) : null}
          <section aria-labelledby="versions" className="card">
            <h2 id="versions">All versions</h2>
            {result.data.versions.length === 0 ? (
              <p className="none">No versions.</p>
            ) : (
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th scope="col">Version</th>
                      <th scope="col">Status</th>
                      <th scope="col">Created (UTC)</th>
                    </tr>
                  </thead>
                  <tbody>
                    {result.data.versions.map((version) => (
                      <tr key={version.version}>
                        <td className="num">{version.version}</td>
                        <td>
                          <StatusMark tone={STATUS_TONE[version.status]} label={version.status} />
                        </td>
                        <td className="num">{version.created_at.slice(0, 16).replace("T", " ")}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </>
      )}
    </>
  );
}
