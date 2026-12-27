# syntax=docker/dockerfile:1

FROM ghcr.io/astral-sh/uv:0.14.0 AS uv

FROM python:3.12-slim-trixie

# Debian's security fixes, for when the Python image was not yet rebuilt with them. SECURITY_DAY is
# the day of the build: a new day runs this step again, instead of taking it from the build cache.
# The app does not use pip; uv installs the packages.
ARG SECURITY_DAY=unset
RUN echo "Debian updates of ${SECURITY_DAY}" \
    && apt-get update \
    && apt-get upgrade --yes --no-install-recommends \
    && rm -rf /var/lib/apt/lists/* \
    && python -m pip uninstall --yes --root-user-action=ignore pip

WORKDIR /app
COPY . /app

# The versions of uv.lock, the same as the tests run with
ENV UV_PROJECT_ENVIRONMENT=/opt/venv UV_PYTHON_DOWNLOADS=never
RUN --mount=from=uv,source=/uv,target=/bin/uv uv sync --locked --no-dev --no-editable --no-cache

EXPOSE 5000
CMD . /opt/venv/bin/activate && exec honcho start
