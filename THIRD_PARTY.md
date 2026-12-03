# Third-party software

Runtime dependencies added from slice 6 on, with the licence each package declares in its published metadata (read from the installed packages, versions as resolved on 2026-12-03). Earlier dependencies (FastAPI, Pydantic, SQLAlchemy, Alembic, psycopg, pgvector, uvicorn) are listed in `pyproject.toml`; a full table will be added with the skill format slice.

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

Dramatiq was not used (owner decision 2026-12-03, licence ambiguity).
