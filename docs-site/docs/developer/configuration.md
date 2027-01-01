---
icon: lucide/settings
---

# Configuration

`settings.py` reads two kinds of settings: those of the installation, and those of the owner.

## 🖥️ The installation

In `src/config.yml` and the environment, which wins. Variables can also be in a file `.env`. Both files are looked for in the folder the app is started from.

| In `config.yml` | In the environment | Meaning |
| --------------- | ------------------ | ------- |
| `db_file` | | The database. Its name has to be `collection.db`: the queries name the DuckDB catalog `collection`, which DuckDB takes from the file name. |
| `url` | | The address of the app, as long as the owner gives none |
| `celery_broker_url`, `celery_result_backend` | `REDIS_URL`, for both | Redis, for passing on tasks, and for progress and results |
| | `APP_VERSION` | The version at the foot of each page. The Docker image sets it; without it, that is `dev`. |
| | `TZ` | The time zone of the owner's clock. `docker-compose.yml` sets it. |

## 📄 The owner {#owner}

In `settings.yml`, next to the database ([D9](../project/decisions.md#d9)). The [user guide](../user/settings.md#file) says how to change it. When there is no file, `make_settings_file` makes it at the start, from these variables. They do nothing after that.

| In `settings.yml` | Made from | Meaning |
| ----------------- | --------- | ------- |
| `url` | `GROOVE_ATLAS_URL` | The address of the app, to which Discogs sends the user back |
| `password` | `GROOVE_ATLAS_PASSWORD` | The hash of the password for every page, asked for on the [login page](web-app.md#login). Without it, there is no login. |
| `guest_password` | None | The hash of the password [for guests](web-app.md#guests). Without it, there are none. With it and without `password`, or with the same text as that, the file cannot be used: everybody would be the owner. |
| `discogs_consumer_key`, `discogs_consumer_secret` | `DISCOGS_CONSUMER_KEY`, `DISCOGS_CONSUMER_SECRET` | The key and secret with which the app identifies itself to Discogs. Without them, the settings page says so. |
| `currency` | `GROOVE_ATLAS_CURRENCY` | The [currency](../user/settings.md#currency) to ask the price of a record in, one of `CURRENCIES` in `currency.py`. Without it, or with another one, it is that of the account at Discogs. |
| `load_at` | `GROOVE_ATLAS_LOAD_AT` | The day and time at which a load [starts by itself](discogs-etl.md#schedule), such as `sunday 03:00` for every week, or `day 15 03:00` for every month. Without it, none does. |
| `ntfy_url` | `GROOVE_ATLAS_NTFY_URL` | The topic at ntfy for a [message](../user/settings.md#message) about how a load ended. Without it, nothing is sent. |
| `places` | None | `wikidata` when a load may ask there [where the artists come from, and which albums are studio albums](discogs-etl.md#places). Without it, nothing is asked. |
| `backups` | None | How many [backups](../user/settings.md#backups) stay, each of another day: a number from 1 on. Without it that is `BACKUPS` in `settings.py`. With something else, none is removed. |

- **Ask `load_settings()` each time** a setting is needed, and do not keep the answer: the owner can change the file at any moment. It only reads the file again when that has changed.
- **`SettingsError`** means that the file cannot be used. `login.py` then shows nothing but what is wrong, and the worker starts no load. Its text has a line number, and never what is in the file.
- **A new setting** needs a line in `REMARKS`, which is also what goes above it in the file, and a field on the [settings page](web-app.md#settings).
- **A password that is no hash**, of the owner or for guests, was written there by the owner. `load_settings` replaces it by its hash, in the file too.

The login of the user at Discogs is in `/data/secrets.yml`, a path that is fixed in `settings_page.py` and `tasks.py`.
