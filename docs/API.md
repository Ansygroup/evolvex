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

Skills are read-only in this slice. No route creates skills or changes a version's status; promotion to `active` belongs to the approval system (slice 4).
