FROM ghcr.io/astral-sh/uv:python3.11-bookworm

WORKDIR /app

ENV PYTHONUNBUFFERED=1

COPY crash_consumer/pyproject.toml crash_consumer/uv.lock /app/
ENV UV_PROJECT_ENVIRONMENT="/usr/local"
ENV UV_LINK_MODE=copy
RUN --mount=type=cache,target=/root/.cache/uv uv sync

COPY crash_consumer/main.py /app/
COPY resilient_uploader.py /app/

CMD ["uv", "run", "main.py"]
