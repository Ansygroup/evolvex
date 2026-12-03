# Third-party software

Runtime dependencies, with the licence each package declares in its published metadata (read from the installed packages, versions as resolved on 2026-12-03).

## Core dependencies (slices 1 to 5)

| Package | Version seen | Licence | Why |
| --- | --- | --- | --- |
| fastapi | 0.165.1 | MIT | API framework |
| starlette | 1.10.0 | BSD-3-Clause | Installed by FastAPI |
| pydantic | 2.14.4 | MIT | Schemas and validation |
| pydantic-settings | 2.16.4 | MIT | Settings from environment variables |
| uvicorn | 0.55.0 | BSD-3-Clause | ASGI server |
| SQLAlchemy | 2.1.9 | MIT | Database access |
| alembic | 1.20.1 | MIT | Migrations |
| psycopg, psycopg-binary | 3.3.9 | LGPL-3.0-only | PostgreSQL driver, used unmodified as a library |
| pgvector (pgvector-python) | 0.5.1 | MIT | Vector column type |

## Worker dependencies (slice 6)

| Package | Version seen | Licence | Why |
| --- | --- | --- | --- |
| celery | 5.7.0 | BSD-3-Clause | Worker app and job queue |
| kombu | 5.7.0 | BSD-3-Clause | Celery messaging (Redis transport) |
| billiard | 4.3.2 | BSD | Celery process pool |
| vine | 5.1.0 | BSD | Celery promises |
| amqp | 5.4.2 | BSD | Kombu dependency |
| redis (redis-py) | 8.2.0 | MIT | Redis client, installed by `celery[redis]` |
| click, click-plugins | 8.5.1, 1.1.1.2 | BSD-3-Clause, BSD | Celery command line |
| click-didyoumean, click-repl | 0.3.1, 0.4.1 | MIT | Celery command line |
| python-dateutil | 2.9.0.post0 | BSD / Apache-2.0 (dual) | Celery scheduling helpers |
| tzlocal | 5.4.5 | MIT | Celery time zones |
| prompt_toolkit, wcwidth, six | 3.0.53, 0.9.6, 1.17.0 | BSD, MIT, MIT | Pulled in by click-repl |

Redis itself is a separate server, not shipped in this repository; it runs as a CI service (`redis:7`) and later in Docker Compose.

## Container images (slice 8, local Docker Compose only)

Pulled by the user's own Docker when the stack is started; no image is shipped or published by this repository.

| Image | Licence of the main software | Note |
| --- | --- | --- |
| `python:3.12-slim-bookworm` | Python: PSF-2.0; Debian packages: various free licences | Base of the EVOLVEX app image |
| `pgvector/pgvector:pg17` | PostgreSQL License (PostgreSQL and pgvector) | Same image as CI |
| `redis:7` | Redis 7.4 and later 7.x: RSALv2 or SSPLv1 (source-available, not OSI open source); Redis 7.2 and earlier: BSD-3-Clause | Same image as CI; free to run locally. Pinning `redis:7.2` or switching to Valkey (BSD-3-Clause) is an option if an OSI licence is required |

Dramatiq was not used (owner decision 2026-12-03, licence ambiguity).

## Dashboard (slice 9, `apps/dashboard`)

Exact versions pinned in `apps/dashboard/package.json`; the full tree is in `package-lock.json`.

| Package | Version | Licence | Why |
| --- | --- | --- | --- |
| next | 16.5.0 | MIT | Web framework |
| react, react-dom | 19.3.1 | MIT | UI library |
| typescript | 5.9.3 | Apache-2.0 | Type checking (development only) |
| @types/node, @types/react, @types/react-dom | 24.19.4, 19.3.3, 19.3.0 | MIT | Type definitions (development only) |

Packages installed by these (from `package-lock.json`, licences as declared there): MIT, ISC, Apache-2.0, BSD-3-Clause and 0BSD, plus `caniuse-lite` (CC-BY-4.0, browser support data). Next.js lists `sharp` as an optional package (Apache-2.0; its prebuilt libvips binaries are LGPL-3.0-or-later); the dashboard turns image optimisation off and does not use it.

Next.js telemetry is turned off in every script (`NEXT_TELEMETRY_DISABLED=1`). The dashboard uses system fonts only.

## Design process

- The dashboard's look was worked out with the unslop process by Damir Sokolovsky (@heydamir), https://github.com/heydamir/unslop, licensed CC BY 4.0. The process was followed; no text or code from it is included in this repository.

## Formats and specifications

- Agent Skills specification, agentskills.io (spec repository `agentskills/agentskills`, read 2026-12-03 at commit `83021e2b`; code Apache-2.0, documentation CC-BY-4.0). The SKILL.md exporter and validator in `engines/skill_compiler/` are written from the specification's rules; no code or text was copied, and the reference validator (`skills-ref`) is not used.
- AgentSkillOS (arXiv:2603.02176) and Book-to-Skill (virgiliojr94/book-to-skill, MIT) were read for ideas only; nothing from either is used in this repository.
