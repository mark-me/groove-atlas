---
icon: lucide/layers
---

# Architecture

Music Explorer is a Flask app that reads a DuckDB database, and a Celery worker that fills that database from the Discogs API.

```mermaid
flowchart LR
    Browser --> Web["Web app<br>Flask, gunicorn"]
    Web -->|reads| DB[("DuckDB<br>collection.db")]
    Web -->|starts a load| Redis
    Redis --> Worker["Worker<br>Celery"]
    Worker -->|progress| Redis
    Worker -->|writes| DB
    Worker --> Discogs["Discogs API"]
    Web -->|asks for access| Discogs
```

The web app and the worker are two processes with the same code. [honcho](https://honcho.readthedocs.io) starts both from the `Procfile`.

!!! warning
    The path from **starts a load** to **writes** is designed and written, but does not run from start to finish. These pages describe the design; [Known Issues](../project/known-issues.md) lists where the code falls short of it.

## 📁 The code

| Path | Holds |
| ---- | ----- |
| `src/app_explorer/app.py` | The routes: see [Web App](web-app.md) |
| `src/app_explorer/analytics/` | The queries behind the pages |
| `src/app_explorer/tasks.py`, `celery_config.py` | The Celery tasks and the connection to Redis |
| `src/app_explorer/discogs_extractor/` | Loading and deriving data: see [Loading from Discogs](discogs-etl.md) |
| `src/app_explorer/task_simulator.py` | A fake load, for working on the progress bars |
| `src/db_operations/` | `DBStorage`, the base class for everything that touches the database |
| `src/utils/` | The secrets file, and copies and backups of the database |
| `src/log_config/` | Logging as JSON, to the console and `log.json` |
| `src/boilerplates/` | An example that the app does not use |
