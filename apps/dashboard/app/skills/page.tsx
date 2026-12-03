import Link from "next/link";
import { PAGE_SIZE, searchSkills } from "@/lib/api";
import { ApiProblem } from "@/lib/ui";

export const dynamic = "force-dynamic";

export const metadata = { title: "Skills" };

type Props = { searchParams: Promise<Record<string, string | string[] | undefined>> };

function first(value: string | string[] | undefined): string {
  return (Array.isArray(value) ? value[0] : value) ?? "";
}

function pageHref(query: string, offset: number): string {
  const params = new URLSearchParams();
  if (query) params.set("q", query);
  if (offset > 0) params.set("offset", String(offset));
  const text = params.toString();
  return text ? `/skills?${text}` : "/skills";
}

export default async function SkillsPage({ searchParams }: Props) {
  const params = await searchParams;
  const query = first(params.q).trim().slice(0, 200);
  const parsed = Number.parseInt(first(params.offset), 10);
  const offset = Number.isFinite(parsed) && parsed > 0 ? Math.min(parsed, 1_000_000) : 0;
  const result = await searchSkills(query, offset);

  return (
    <>
      <div className="head">
        <h1>Skills</h1>
        <p className="lede">Every skill in the registry. This view only reads; promotion happens through approvals.</p>
      </div>
      <div className="filter">
        <form action="/skills" method="get" role="search">
          <label htmlFor="q">Search by id or name</label>
          <div className="filter-row">
            <input id="q" name="q" type="search" defaultValue={query} maxLength={200} autoComplete="off" />
            <button type="submit">Search</button>
          </div>
        </form>
      </div>
      {result.kind !== "ok" ? (
        <ApiProblem result={result} what="skills" />
      ) : result.data.items.length === 0 ? (
        <div className="notice">
          <p className="notice-title">{query ? "No skills match" : "No skills yet"}</p>
          <p>{query ? <>Nothing matches &ldquo;{query}&rdquo;. Try a shorter search.</> : "The registry is empty."}</p>
        </div>
      ) : (
        <section aria-labelledby="list" className="card">
          <h2 id="list" className="sr-only">
            Skill list
          </h2>
          <p className="count num" aria-live="polite">
            {offset + 1}&ndash;{offset + result.data.items.length} of {result.data.total}
          </p>
          <div className="table-wrap">
            <table className="stack">
              <thead>
                <tr>
                  <th scope="col">Skill</th>
                  <th scope="col">Domain</th>
                  <th scope="col">Active</th>
                  <th scope="col">Latest</th>
                  <th scope="col" className="r">
                    Versions
                  </th>
                </tr>
              </thead>
              <tbody>
                {result.data.items.map((skill) => (
                  <tr key={skill.skill_id}>
                    <td>
                      <Link href={`/skills/${encodeURIComponent(skill.skill_id)}`} className="skill-link">
                        {skill.name}
                      </Link>
                      <code className="sub">{skill.skill_id}</code>
                    </td>
                    <td data-label="Domain">{skill.domain}</td>
                    <td className="num" data-label="Active">{skill.active_version ?? <span className="none">none</span>}</td>
                    <td className="num" data-label="Latest">{skill.latest_version ?? <span className="none">none</span>}</td>
                    <td className="num r" data-label="Versions">{skill.version_count}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <nav className="pager" aria-label="Pages">
            {offset > 0 ? (
              <Link href={pageHref(query, Math.max(0, offset - PAGE_SIZE))}>Previous</Link>
            ) : (
              <span aria-disabled="true">Previous</span>
            )}
            {offset + PAGE_SIZE < result.data.total ? (
              <Link href={pageHref(query, offset + PAGE_SIZE)}>Next</Link>
            ) : (
              <span aria-disabled="true">Next</span>
            )}
          </nav>
        </section>
      )}
    </>
  );
}
