---
icon: lucide/settings
---

# Configuration

`settings.py` reads `config/config.yml` and then the environment, which wins. Variables can also be in a file `.env`; `.env.example` shows how. Both files are looked for in the folder the app is started from.

| In `config.yml` | In the environment | Meaning |
| --------------- | ------------------ | ------- |
| `db_file` | | The database. Its name has to be `collection.db`: the queries name the DuckDB catalog `collection`, which DuckDB takes from the file name. |
| `url` | `GROOVE_ATLAS_URL` | The address of the app, to which Discogs sends the user back |
| `celery_broker_url`, `celery_result_backend` | `REDIS_URL`, for both | Redis, for passing on tasks, and for progress and results |
| | `DISCOGS_CONSUMER_KEY`, `DISCOGS_CONSUMER_SECRET` | The key and secret with which the app identifies itself to Discogs. Without them, the settings page says so. |
| | `APP_VERSION` | The version at the foot of each page. The Docker image sets it; without it, that is `dev`. |
| | `GROOVE_ATLAS_PASSWORD` | The password for every page, asked for on the [login page](web-app.md#login). Without it, there is no login. |
| | `GROOVE_ATLAS_NTFY_URL` | The topic at ntfy for a [message](../user/connect-discogs.md#message) about how a load ended. Without it, nothing is sent. |
| | `GROOVE_ATLAS_LOAD_AT` | The day and time at which a load [starts by itself](discogs-etl.md#schedule), such as `sunday 03:00`. Without it, none does. |
| | `GROOVE_ATLAS_CURRENCY` | The [currency](../user/connect-discogs.md#currency) to ask the price of a record in, one of `CURRENCIES` in `currency.py`. Without it, or with another one, it is that of the account at Discogs. |
| | `TZ` | The time zone of that time. `docker-compose.yml` sets it. |

The login of the user at Discogs is in `/data/secrets.yml`, a path that is fixed in `app.py` and `tasks.py`.
