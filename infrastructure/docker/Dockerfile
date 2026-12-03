# One image for the API, the worker and the one-shot migration job.
# Build context is the repository root (see docker-compose.yml).
FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN groupadd --system --gid 10001 evolvex \
    && useradd --system --uid 10001 --gid evolvex --no-create-home \
        --home-dir /nonexistent --shell /usr/sbin/nologin evolvex

WORKDIR /app

COPY pyproject.toml README.md LICENSE THIRD_PARTY.md alembic.ini ./
COPY apps ./apps
COPY core ./core
COPY engines ./engines
COPY evaluation ./evaluation
COPY registries ./registries
COPY infrastructure/migrations ./infrastructure/migrations

RUN pip install --editable .

USER 10001:10001

EXPOSE 8000

CMD ["uvicorn", "apps.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
