---
icon: lucide/terminal
---

# Running from Source

You need [uv](https://docs.astral.sh/uv/), which gets the right version of Python, and Docker for Redis.

1. Install the packages:

    ```bash
    uv sync
    ```

2. Make a data folder that you can write to:

    ```bash
    sudo mkdir -p /data
    sudo chown "$USER" /data
    ```

3. Copy `docker/.env.example` to `.env` in the root of the repository, and fill in the key and secret of an [application at Discogs](https://www.discogs.com/settings/developers). The first start makes `/data/settings.yml` from it; after that, [change that file](configuration.md#owner).

4. Start Redis. Without it, the web app and the worker wait for it at startup and do not answer.

    ```bash
    docker run --detach --rm --name groove-atlas-redis --publish 127.0.0.1:6379:6379 redis:8.0-M03-alpine3.21
    ```

    Only this computer can reach it. `docker stop groove-atlas-redis` stops it, and takes it away.

5. Start the web app and the worker, from the root of the repository. The app looks for its configuration, templates and static files from there.

    ```bash
    uv run honcho start -f docker/Procfile
    ```

6. Open `http://localhost:5000`.

## 🐞 Debugging

Start the worker by itself, and run `src/app_explorer/app.py` in the debugger of your editor:

```bash
uv run celery --app=app_explorer.celery_config worker --loglevel=info
```

With `FLASK_DEBUG=1` in the environment, `app.py` starts in the debug mode of Flask: it restarts when the code changes, and shows an error in the browser. Never use it where others can reach the app, as it lets them run code.

To test Redis and the worker without Discogs or a database, run a fake load:

```bash
curl -X POST -H "X-Groove-Atlas: 1" http://localhost:5000/simulate_etl
```

Once the app is connected to Discogs, the settings page shows its progress.

## 🧪 Tests {#tests}

```bash
uv run python -m pytest -n auto --dist worksteal   # On every core; about four minutes with eight
uv run python -m ruff check src tests
```

The tests load small made-up collections and open the pages on the result. `tests/test_player.py` runs a script of the pages in Node, and is skipped without it. `tests/fake_discogs.py` answers in place of the Discogs API, so they need no Redis, login or internet. Each process has a folder and a database of its own, so the tests can run at the same time; for one file, `uv run python -m pytest tests/<file>` is quicker. Ruff finds unused names, missing docstrings and functions that are too complex; its rules are in `pyproject.toml`. GitHub runs both, and [more](checks.md), on every pull request.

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
