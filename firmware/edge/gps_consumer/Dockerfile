FROM ghcr.io/astral-sh/uv:python3.11-bookworm

WORKDIR /app

ENV PYTHONUNBUFFERED=1

COPY gps_consumer/pyproject.toml gps_consumer/uv.lock /app/
ENV UV_PROJECT_ENVIRONMENT="/usr/local"
ENV UV_LINK_MODE=copy
RUN --mount=type=cache,target=/root/.cache/uv uv sync

COPY gps_consumer/main.py /app/
COPY resilient_uploader.py /app/

CMD ["python", "main.py"]
