# API (Phase 0)

All routes return JSON. Routes that need the database answer `503 {"detail": "database is not configured"}` when `EVOLVEX_DATABASE_URL` is unset, and `503 {"detail": "database error"}` on a database failure. Connection strings and database error text are never returned.

There is no authentication yet. `requested_by` is a free-text name recorded in the audit log; it is not verified.

| Method | Path | What it does |
| --- | --- | --- |
| GET | `/system/health` | Component states; only checked components report `ok` |
| POST | `/sources/ingest` | Registers a source record (metadata and claimed usage rights). Nothing is fetched or downloaded. The record is always stored with `license_status: unreviewed` and `verified: false`; clients cannot set either. A repeated `content_sha256` returns `409` with the existing id. Writes an audit entry |
| GET | `/sources/search` | `q` (title, author, publisher; case-insensitive, literal), `kind`, `license_status`, `limit` 1-100 (default 20), `offset` |
| GET | `/skills/search` | `q` (skill id, name), `domain`, `status` (skills with any version in that state), `limit`, `offset` |
| GET | `/skills/{skill_id}` | Skill record in the architecture doc's shape for the active version, or the highest version when none is active (`current_reason`), plus all versions newest first. Unknown id `404`, malformed id `422` |
| POST | `/research/start` | Queues a research task (`level`: discovery, deep, gap). Depth is computed from `parent_id` (limit 5); budget limits: `max_sources` 1-200, `max_minutes` 1-240, `max_tokens` 1,000-2,000,000; at most 100 queued tasks. Returns `engine: not_built`: nothing runs the task in Phase 0. Writes an audit entry |
| GET | `/research/tasks` | `status`, `level`, `limit`, `offset`, newest first |
| POST | `/skills/{skill_id}/promote` | Body `requested_by`, `requested_by_kind` (`agent` or `human`), optional `version` and `reason`. Creates a pending `promotion` approval for a version in `staging` and returns `202`; it never changes the version. Agents need `promotion.request` in the runtime policy (`403` otherwise). One open request per version (`409`). Writes an audit entry |
| POST | `/skills/{skill_id}/test` | Body `version`, `benchmark_key`, `requested_by`, `requested_by_kind` (`agent` or `human`), optional `baseline`. Runs the version's built-in runnable asset against the benchmark's pinned case file (sha256 checked; no network, no shell, no code loaded from the database) and stores a run: `passed`, `total`, pass rate as `score`, per-case results. Returns the run, the fixed baseline and `comparison` (`beats`, `ties`, `worse`, `no_baseline`). `baseline: true` records the benchmark's one fixed baseline; only a human may set it and it can never be replaced (`409`). Agents need `skill.test` (`403`). Never changes the version's status. Writes an audit entry |
| GET | `/approvals` | `status`, `kind`, `limit`, `offset`, newest first |
| POST | `/approvals/{approval_id}/decide` | Body `decision` (`approved` or `rejected`), `decided_by`, `actor_kind`, optional `reason`. Only `actor_kind: human` may decide, and not with an agent role name or on their own request (`403`); decided approvals return `409`. An approved promotion runs the gates; the result is in `promotion` (`applied`, `reason`, `gates`). While the security review gate is `not_built`, promotion is refused. Writes audit entries |
| POST | `/evolution/cycle` | Body `requested_by`, optional `max_iterations` 1-50 (default 10), `timeout_seconds` 1-3600 (default 300), `budget.max_research_tasks` 0-100 (default 10). Queues one evolution cycle and returns `202` with `engine: not_built`. `worker: queued` when a worker is configured (`EVOLVEX_REDIS_URL`, or `EVOLVEX_WORKER_EAGER=true` which runs it inside the request); `worker: not_configured` leaves it `queued`. Only one cycle may be queued or running (`409`). The cycle step is a stub: it never promotes and never grants permissions. Writes audit entries for every state change |
| POST | `/evolution/cycle/{cycle_id}/cancel` | Body `requested_by`. Cancels a queued or running cycle; finished cycles return `409`, unknown `404` |
| GET | `/evolution/history` | `status`, `limit`, `offset`, newest first: limits, iterations used, result (guard name and limit when a loop guard stopped it) |

No route creates skills or sets a version's status directly. Only the approval system can make a version `active`, after a human-approved promotion and passing gates; see [SECURITY.md](SECURITY.md). `actor_kind` and names come from the request because there is no authentication yet.
