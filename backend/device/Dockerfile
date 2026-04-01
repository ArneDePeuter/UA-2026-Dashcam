FROM ghcr.io/astral-sh/uv:python3.11-bookworm

WORKDIR /app

COPY pyproject.toml uv.lock /app/
ENV UV_PROJECT_ENVIRONMENT="/usr/local"
ENV UV_LINK_MODE=copy
RUN --mount=type=cache,target=/root/.cache/uv uv sync

COPY app /app/app

CMD uvicorn app.main:app --host 0.0.0.0 --port 8000