---
icon: lucide/container
---

# Docker Image

The `Dockerfile` installs the app with uv on Python 3.12, in the versions of `uv.lock`, and starts the web app and the worker in one container with honcho. The web app listens on port 5000.

## 🏗️ Building

`build_image.sh` pulls the published images, builds `ghcr.io/mark-me/music_explorer` with the tags `latest` and the version at the top of the script, and pushes both with `--push`:

```bash
./build_image.sh
./build_image.sh --push
```

There is no workflow that builds the image.

## 🧩 The files

| File | For |
| ---- | --- |
| `docker-compose.yml` | The app and Redis: see [Installation](../user/installation.md) |
| `docker-compose-redis.yml` | Redis alone, reachable from this computer only, for [running from source](setup.md) |
| `music-explorer.subdomain.conf` | An nginx configuration for a reverse proxy on a subdomain |

Both compose files name their Redis container `redis`, so they cannot run at the same time.
