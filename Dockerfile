FROM python:3.12.3-slim-bookworm

COPY --from=ghcr.io/astral-sh/uv:0.14.0 /uv /bin/uv

WORKDIR /app
COPY . /app

# The versions of uv.lock, the same as the tests run with
ENV UV_PROJECT_ENVIRONMENT=/opt/venv UV_PYTHON_DOWNLOADS=never
RUN uv sync --locked --no-dev --no-editable --no-cache

EXPOSE 5000
CMD . /opt/venv/bin/activate && exec honcho start
