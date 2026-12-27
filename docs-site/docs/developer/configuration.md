---
icon: lucide/settings
---

# Configuration

The app reads `config/config.yml`, relative to the folder it is started from.

| Setting | Meaning |
| ------- | ------- |
| `db_file` | The database. Its name has to be `collection.db`: the queries name the DuckDB catalog `collection`, which DuckDB takes from the file name. |
| `celery_broker_url` | Redis, for passing on tasks |
| `celery_result_backend` | Redis, for progress and results |
| `url` | Meant as the address of the app, for the way back from Discogs. [Has no effect](../project/known-issues.md#deployment). |
| `app_key`, `app_secret` | Not used |

The environment variable `MUSIC_EXPLORER_URL` is meant to replace `url`, and has no effect either.

Two things are fixed in the code:

- The Discogs login is in `/data/secrets.yml`, set in `app.py` and `tasks.py`.
- The key and secret with which the app identifies itself to Discogs are in `discogs_extractor/discogs.py`.
