FROM ghcr.io/astral-sh/uv:0.9.17 AS uv

FROM python:3.12-slim-bookworm AS base
ENV PATH=/app/.venv/bin:$PATH \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    XDG_CACHE_HOME=/tmp
RUN --mount=type=cache,target=/var/lib/apt/lists \
    --mount=type=cache,target=/var/cache/apt \
    apt-get update \
    && apt-get install -y --no-install-recommends \
        fonts-dejavu-core libharfbuzz-subset0 libpango-1.0-0 libpangoft2-1.0-0 \
    && useradd --uid 10001 --create-home shop
WORKDIR /app

FROM base AS dependencies
COPY --from=uv /uv /bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv uv sync --locked --no-dev

FROM dependencies AS development
RUN --mount=type=cache,target=/root/.cache/uv uv sync --locked
COPY src ./src
COPY tests ./tests
USER shop
WORKDIR /app/src
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]

FROM base AS production
COPY --from=dependencies /app/.venv ./.venv
COPY docker/healthcheck.py ./healthcheck.py
COPY src ./src
WORKDIR /app/src
# These values only let the settings load. None of them reaches a running container.
RUN env DEBUG=false SECRET_KEY=build ALLOWED_HOSTS=build FRONTEND_URL=https://build \
        POSTGRES_DB=build POSTGRES_USER=build POSTGRES_PASSWORD=build POSTGRES_HOST=build \
        CACHE_URL=redis://build CELERY_BROKER_URL=redis://build \
        AWS_ACCESS_KEY_ID=build AWS_SECRET_ACCESS_KEY=build AWS_S3_REGION_NAME=build \
        AWS_STORAGE_BUCKET_NAME=build AWS_S3_ENDPOINT_URL=http://build \
        MEDIA_PUBLIC_ENDPOINT_URL=https://build \
        STRIPE_SECRET_KEY=build STRIPE_WEBHOOK_SECRET=build \
        python manage.py collectstatic --noinput
USER shop
EXPOSE 8000
CMD ["gunicorn", "shopdjango.wsgi:application", \
     "--bind", "0.0.0.0:8000", "--worker-class", "gthread", "--threads", "4", \
     "--timeout", "90", "--max-requests", "1000", "--max-requests-jitter", "100", \
     "--worker-tmp-dir", "/dev/shm", "--no-control-socket", "--access-logfile", "-"]
