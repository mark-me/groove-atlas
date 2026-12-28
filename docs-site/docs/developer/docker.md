---
icon: lucide/container
---

# Docker Image

The `Dockerfile` installs the app with uv on Python 3.13, in the versions of `uv.lock`, builds the [help](web-app.md#help), and starts the web app and the worker in one container with honcho. The web app listens on port 5000.

## 🏗️ Building

To try a change, build the image under the name that `docker-compose.yml` uses:

```bash
docker build -t ghcr.io/mark-me/groove-atlas:latest .
docker compose up -d
```

`--build-arg APP_VERSION=...` gives it a version, for the foot of each page; without it that is `dev`.

`docker compose pull` puts the published image back.

## 🚢 Publishing {#publishing}

`docker-image.yml` builds the image for amd64 and arm64, and publishes it at `ghcr.io/mark-me/groove-atlas`. It runs for a release, a tag on a commit of `main`:

```bash
git tag v0.1.0
git push origin v0.1.0
```

| Tag of the image | Is |
| ---------------- | -- |
| `0.1.0` | That release, and never another image |
| `0.1`, and from 1.0.0 on `1` | The newest release that starts with it |
| `latest` | The newest release |
| `test` | The branch `test`, for amd64 only, to try work before it is released |

Nothing is published when a test fails, or when a [check](checks.md) finds a serious vulnerability that has a fix. Every Monday the newest release is built again, so `latest` gets the security fixes of Debian; the version itself stays as it was released. The same can be started by hand, on the **Actions** page.

## 🧩 The files

| File | For |
| ---- | --- |
| `docker-compose.yml` | The app and Redis: see [Installation](../user/installation.md) |
| `docker-compose-redis.yml` | Redis alone, reachable from this computer only, for [running from source](setup.md) |

Both compose files name their Redis container `redis`, so they cannot run at the same time.
