# syntax=docker/dockerfile:1

# ---- Build stage: resolve the locked runtime dependencies with uv ----------------
FROM python:3.14-slim AS build

COPY --from=ghcr.io/astral-sh/uv:0.11.7 /uv /usr/local/bin/uv

ENV UV_LINK_MODE=copy \
    UV_COMPILE_BYTECODE=1 \
    UV_PYTHON_DOWNLOADS=never

WORKDIR /app

# Only the dependency files are copied first, so this layer is cached until
# pyproject.toml or uv.lock changes. --locked fails if uv.lock is out of date.
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --locked --no-dev --no-install-project


# ---- Runtime stage: no uv, no dev tools, no root ---------------------------------
FROM python:3.14-slim

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    OMA_DATABASE__URL=sqlite:////data/order_management.db

# An unprivileged user, and a data directory it owns. A new named volume mounted
# on /data inherits this ownership.
RUN groupadd --system --gid 10001 app \
 && useradd --system --uid 10001 --gid app --no-create-home --shell /usr/sbin/nologin app \
 && mkdir /data \
 && chown app:app /data

WORKDIR /app

COPY --from=build /app/.venv /app/.venv
COPY alembic.ini ./
COPY config ./config
COPY migrations ./migrations
COPY app ./app

USER app
VOLUME ["/data"]
EXPOSE 8000

# Apply the migrations and run the seeder (a no-op unless OMA_SEED_ENABLED is true),
# then replace the shell with Uvicorn so that it receives the stop signal. A failed
# step stops the chain. The application is built by the existing factory.
CMD ["sh", "-c", "alembic upgrade head && python -m app.seed && exec uvicorn app.main:create_app --factory --host 0.0.0.0 --port 8000"]
