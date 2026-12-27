# syntax=docker/dockerfile:1

# Both stages run on the same Python image: the virtual environment made in the build stage only
# works with the Python it was made for. A new Python version comes with .python-version, which
# the tests run on.
#
# uv comes from its own image, at a fixed version.
FROM ghcr.io/astral-sh/uv:0.14.0 AS uv


# Build stage: the packages in the versions of uv.lock, the same as the tests run with, and the app.
FROM python:3.13-slim-trixie AS build

COPY --from=uv /uv /usr/local/bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never

WORKDIR /app

# The packages first, so this layer is reused while only the source changes.
COPY pyproject.toml uv.lock README.md ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --no-install-project

COPY src ./src
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --no-editable


# Runtime stage: only Python, the virtual environment and what the app reads.
FROM python:3.13-slim-trixie

ENV PATH=/app/.venv/bin:$PATH

# Debian's security fixes, for when the Python image was not yet rebuilt with them. SECURITY_DAY is
# the day of the build: a new day runs this step again, instead of taking it from the build cache.
# The app does not use pip.
ARG SECURITY_DAY=unset
RUN echo "Debian updates of ${SECURITY_DAY}" \
    && apt-get update \
    && apt-get upgrade --yes --no-install-recommends \
    && rm -rf /var/lib/apt/lists/* \
    && python -m pip uninstall --yes --root-user-action=ignore pip

WORKDIR /app
COPY --from=build /app/.venv ./.venv
# The templates and the static files are read from src
COPY src ./src
COPY config ./config
COPY Procfile ./

EXPOSE 5000
CMD ["honcho", "start"]
