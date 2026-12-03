# EVOLVEX

Autonomous Knowledge Evolution System.

EVOLVEX is planned as an independent engine that researches, acquires knowledge, builds skills and improves them over time. It is designed so that no skill is promoted, and no approved change is made, without passing quality and safety gates, and so that the system never grants itself permissions. The approved architecture is in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) (Arabic, the owner's spec).

## Status: Phase 0, skeleton only

Nothing autonomous exists yet. This repository currently contains:

- a Python package with a FastAPI app factory (`apps/api`)
- settings loaded from environment variables (`core/config`)
- `GET /system/health` and the first registry API (see [docs/API.md](docs/API.md)): register and search sources (metadata only, nothing is downloaded), read skills and their versions, and queue research tasks (nothing runs them yet)
- the first data model (`core/db`) with Alembic migrations (`infrastructure/migrations`): sources, knowledge items with provenance, embeddings (pgvector), skills and skill versions, benchmarks, research tasks, approvals, an append-only audit log, and the 14 agent roles
- the policy engine (`core/policy_engine`): the skill state machine, runtime permissions per actor, and promotion gates, backed by database triggers; promotion to active is refused while the security review gate is `not_built` (see [docs/SECURITY.md](docs/SECURITY.md))
- a Celery worker (`apps/worker`, Redis broker) and an event bus (`core/event_bus`) that writes every event to the audit log; evolution cycles with job states and loop guards (`core/orchestration`, see [docs/SECURITY.md](docs/SECURITY.md)); the cycle step is a stub until the research engine exists
- a skill compiler (`engines/skill_compiler`): exports a skill version as an Agent Skills `SKILL.md` folder and validates such folders with a standard-library-only checker; one example skill, `text-slugify` (see below)
- unit tests, plus integration tests that run when `EVOLVEX_DATABASE_URL` points at PostgreSQL with pgvector

`/system/health` reports `api: ok` and reports every other component honestly: `not_configured` when no connection setting is given, `configured_unchecked` when a setting is given but nothing checks it yet, and `not_built` for parts that do not exist yet. The database is checked with a real connection: `ok` or `unreachable` (overall status `degraded`). It never reports `ok` for a service it has not checked, and never returns connection strings.

The research engine, knowledge processing, skill factory, evaluation and evolution layers are not built. See [docs/ROADMAP.md](docs/ROADMAP.md).

## Run locally

Requires Python 3.12.

```bash
python3.12 -m venv .venv
. .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
uvicorn apps.api.main:app --host 127.0.0.1 --port 8000
```

Then open `http://127.0.0.1:8000/system/health`.

Worker (needs `EVOLVEX_REDIS_URL` and `EVOLVEX_DATABASE_URL`):

```bash
celery -A apps.worker.main worker --concurrency 1 --loglevel INFO
```

## Run locally with Docker Compose

Local development only. Nothing here is meant for a server: the API is published on `127.0.0.1` only, and PostgreSQL and Redis are not published at all.

```bash
cp .env.example .env
# edit .env and set EVOLVEX_POSTGRES_PASSWORD to a local password of your choice (letters and digits)
docker compose config --quiet
docker compose up --build -d
docker compose ps
curl http://127.0.0.1:8000/system/health
```

The stack has five services: `postgres` (`pgvector/pgvector:pg17`, the same image as CI), `redis` (`redis:7`), `migrate` (runs `alembic upgrade head` once, then exits), `api` and `worker`. The API and the worker start only after the migrations finish successfully. Data lives in the named volumes `evolvex-postgres` and `evolvex-redis`. Compose refuses to start while `EVOLVEX_POSTGRES_PASSWORD` is empty. The app image (`infrastructure/docker/Dockerfile`) runs as a non-root user and contains no `.env` file.

```bash
docker compose logs -f api worker
docker compose down        # stop, keep the data
docker compose down -v     # stop and delete the volumes
```

`tests/unit/test_compose.py` checks the compose file and the Dockerfile statically (loopback-only ports, required password, healthchecks, pinned images, named volumes, non-root user); it does not need Docker.

## Dashboard (read-only)

`apps/dashboard` is a small Next.js app with three pages: System health, Skills (search and paging) and a skill detail page (versions, status, listed benchmarks, assets, requested permissions). It only reads from the API; there is no promote or test button. Requires Node.js 20.9 or newer.

```bash
cd apps/dashboard
npm ci
npm run typecheck
npm run build
EVOLVEX_API_URL=http://127.0.0.1:8000 npm start
```

Then open `http://127.0.0.1:3000`. `EVOLVEX_API_URL` defaults to `http://127.0.0.1:8000`; the pages call the API from the dashboard server, so the browser only ever talks to the dashboard itself (its Content-Security-Policy sets `connect-src 'self'`). The scripts bind to `127.0.0.1` and turn Next.js telemetry off. No web fonts, analytics or CDN files are loaded. When the API is down or the database is not set, the pages say so instead of showing empty data. The dashboard is not part of Docker Compose yet.

`tests/unit/test_dashboard.py` checks the dashboard statically (exact version pins, lockfile from the npm registry only, telemetry off, loopback binding, no outbound URLs, read-only, security headers); it does not need Node.js.

## Database

PostgreSQL 16 or newer with the pgvector extension. Set `EVOLVEX_DATABASE_URL` (for example `postgresql://evolvex@127.0.0.1:5432/evolvex`), then:

```bash
alembic upgrade head
```

`alembic downgrade base` removes every EVOLVEX table; it leaves the `vector` extension installed. The embedding column is `vector(384)`, a placeholder size (`EMBEDDING_DIMENSION` in `core/db/base.py`) until the research engine picks a free local embedding model. The audit log rejects `UPDATE`, `DELETE` and `TRUNCATE` through a database trigger.

Integration tests create and drop their own scratch databases, so the user in `EVOLVEX_DATABASE_URL` needs permission to create databases.

## Checks

```bash
ruff check .
ruff format --check .
mypy
pytest
```

CI runs the same checks on every pull request once `.github/workflows/ci.yml` is on `main`.

## Skill format

Each exported skill is one folder named after the skill with a `SKILL.md` inside, following the Agent Skills specification (pinned in [THIRD_PARTY.md](THIRD_PARTY.md)). The registry id `text.slugify` becomes the name `text-slugify`; the original id is kept in `metadata`.

```bash
python -m engines.skill_compiler export --example text.slugify --out exported
python -m engines.skill_compiler export --skill text.slugify --version 0.2.0 --out exported
python -m engines.skill_compiler validate exported
```

The second form reads the registry and needs `EVOLVEX_DATABASE_URL`. Export never overwrites an existing folder and never writes `allowed-tools`. The validator reads only the frontmatter shape the exporter writes (double-quoted values, one-level `metadata` map); it is not a general YAML parser and reports anything else as unsupported. The committed example is `engines/skill_compiler/examples/text-slugify/SKILL.md`.

## Layout

The repository follows the target tree in the architecture doc (`apps/`, `core/`, `agents/`, `engines/`, `registries/`, `runtimes/`, `integrations/`, `evaluation/`, `infrastructure/`, `tests/`, `docs/`). Folders are added only when a slice puts real code in them.

## Rules for this project

- Free tools only, no spending.
- Human approval is required for changing system permissions, buying books or services, and publishing data or skills externally.
- Sources are reached only through legal means.
- A skill's content never grants permissions; permissions come from runtime policy.

## License

MIT License. Copyright (c) 2026 Ansy Group. See [LICENSE](LICENSE).
