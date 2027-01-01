# syntax=docker/dockerfile:1

# Build it from the root of the repository: docker build -f docker/Dockerfile .
# What stays out is in Dockerfile.dockerignore, next to this file.

# The stages run on the same Python image: the virtual environment made in the build stage only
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


# Docs stage: the user guide and the changelog, which the app serves as its help. The version that the image is
# built as goes at the foot of each page.
FROM python:3.13-slim-trixie AS docs

COPY --from=uv /uv /usr/local/bin/uv

ENV UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never

WORKDIR /app

# Only what the documentation needs, not the app itself
COPY pyproject.toml uv.lock README.md ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --only-group docs --no-install-project

COPY docs-site ./docs-site
ARG APP_VERSION=dev
RUN cd docs-site && ../.venv/bin/python build_help.py --strict --version "${APP_VERSION}" /app/help


# Runtime stage: only Python, the virtual environment, the help and what the app reads.
FROM python:3.13-slim-trixie

ARG APP_VERSION=dev
ENV PATH=/app/.venv/bin:$PATH \
    APP_VERSION=${APP_VERSION}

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
COPY --from=docs /app/help ./help
# The templates, the static files and config.yml are read from src
COPY src ./src
COPY docker/Procfile ./

EXPOSE 5000
CMD ["honcho", "start"]
