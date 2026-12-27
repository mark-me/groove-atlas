---
icon: lucide/terminal
---

# Running from Source

You need Python 3.12, [uv](https://docs.astral.sh/uv/), and Docker for Redis. The pinned package versions were checked on Python 3.12.

1. Install the packages:

    ```bash
    uv sync --python 3.12
    ```

2. Make a data folder that you can write to:

    ```bash
    sudo mkdir -p /data
    sudo chown "$USER" /data
    ```

3. Start Redis. Without it, the web app and the worker wait for it at startup and do not answer.

    ```bash
    docker compose -f docker-compose-redis.yml up -d
    ```

4. Start the web app and the worker, from the root of the repository. The app looks for its configuration, templates and static files from there.

    ```bash
    uv run honcho start
    ```

5. Open `http://localhost:5000`.

## 🐞 Debugging

Start the worker by itself, and run `src/app_explorer/app.py` in the debugger of your editor:

```bash
uv run celery --app=app_explorer.celery_config worker --loglevel=info
```

Open `/simulate_etl` to run a fake load. It tests Redis, the worker and the progress bars without Discogs or a database.

## 🧪 Tests

```bash
uv run python -m pytest
```

They load small made-up collections and open the pages on the result. `tests/fake_discogs.py` answers in place of the Discogs API, so they need no Redis, login or internet.

## 📚 The documentation

This site is built with [Zensical](https://zensical.org) from `docs-site/`:

```bash
cd docs-site
uv run --only-group docs python -m zensical serve
```

Check a change with a strict build, which fails on a broken link. Remove `docs-site/.cache` first, as it hides warnings.

```bash
uv run --only-group docs python -m zensical build --strict
```

`.github/workflows/docs.yml` does the same on every pull request, and publishes the site on a push to `main`.
