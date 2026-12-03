# Roadmap

Phases come from the approved architecture doc (section 13). A phase is complete only when its code is tested and its components actually run.

| Phase | Output | State |
| --- | --- | --- |
| Phase 0 | Core Architecture + Security + Data Model | in progress |
| Phase 1 | Research & Source Discovery | not started |
| Phase 2 | Knowledge Processing & Graph | not started |
| Phase 3 | Skill Factory & Registry | not started |
| Phase 4 | Selection, Execution & Evaluation | not started |
| Phase 5 | Autonomous Evolution & Integrations | not started |

## Phase 0 slices

Each slice is one small pull request.

1. Bootstrap: package, app factory, `GET /system/health`, settings, unit tests, README, this roadmap, the architecture doc, CI workflow.
2. Data model and first migration (Alembic, `infrastructure/migrations`): sources, knowledge items with provenance (source, author, date, location, knowledge type, confidence, usage rights, relations), embeddings (pgvector), skills, skill versions with the eight states, benchmarks, benchmark runs, research tasks, approvals, audit log, agent roles. Postgres with pgvector in CI.
3. Unified registry APIs (`registries/`, `apps/api`): `/sources/ingest`, `/sources/search`, `/skills/search`, `/skills/{id}`, `/research/start`, `/research/tasks`, with Pydantic schemas following the skill record in the doc.
4. Policy engine and skill state machine (`core/policy_engine`): only the approval system can set a skill to Active; human approval for permission changes, purchases and external publishing; skill content never grants permissions; `POST /skills/{id}/promote` creates a request.
5. Benchmark engine skeleton (`evaluation/benchmarks`): fixed baselines, run records, version comparison; `POST /skills/{id}/test`.
   - Held-out case set `text.slugify.heldout` 1.0.0 (34 cases written from the skill's rules only, with its own fixed baseline): 0.2.0 passes 33 of 34, 0.1.0 passes 8 of 34. Run offline with `python -m evaluation.benchmarks [benchmark_key ...]`.
   - Fresh case set `text.slugify.fresh` 1.0.0 (20 cases written from the rules only, after the held-out run and before any fix, with its own fixed baseline): 0.2.0 passes 19 of 20, 0.1.0 passes 1 of 20.
   - `text.slugify` 0.3.0 fixes the separator bug both sets found (any run of non-letters, underscores included, becomes one `-`): 14 of 14 core, 34 of 34 held-out, 20 of 20 fresh. The fresh set was written before the fix, so 20 of 20 is the fair score; the held-out set had already seen the bug.
6. Workers and event bus (Celery with Redis, `core/event_bus`): job lifecycle and loop guards (budget, maximum depth and iterations); `POST /evolution/cycle` stub and `GET /evolution/history`.
7. Skill format: internal record, SKILL.md export, validator and one example skill; third-party notices.
8. Docker Compose and Dockerfiles (api, worker, Postgres with pgvector, Redis), plus a compose smoke step in CI.
   - Local stack in `docker-compose.yml` with `infrastructure/docker/Dockerfile`, checked statically by `tests/unit/test_compose.py`. The compose smoke step in CI is added by hand (the GitHub app cannot write workflow files).
9. Minimal Next.js dashboard skeleton (health and registry list), kept small: the research loop comes before a large UI.
   - Read-only dashboard in `apps/dashboard` (Next.js, TypeScript): System health, skill list with search and paging, skill detail. It never writes and has no promote action; it talks only to the EVOLVEX API it is pointed at (default `http://127.0.0.1:8000`). Benchmark run results are not shown, because the API does not expose them yet.

After slice 9: a Phase 0 verification report against the architecture doc, before Phase 1 starts.

## Priorities that are not deferred (doc section 16)

- One unified registry for sources, skills and versions from the start.
- A benchmark engine early, to tell real improvement from growth in size.
- The autonomous research loop before a large graphical interface.
