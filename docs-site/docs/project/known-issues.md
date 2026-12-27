---
icon: lucide/bug
---

# Known Issues

Problems found in the app that are not fixed yet. They were found in December 2026 by running the app and its Docker image, with made-up collection data in place of Discogs. A fixed issue leaves this page.

**Risk** is how likely the problem is to bite, and how bad it is when it does. **Decision** marks an issue that waits for a choice of the owner.

## 📥 Loading a collection {#loading}

No load can finish. The problems are in the order in which a load meets them, so that is also the order to fix them in.

| # | Issue | Risk | Where |
| - | ----- | ---- | ----- |
| 1 | **Start** on the settings page runs the simulation (`/simulate_etl`), not the load. | High | `templates/config.html` |
| 2 | The load is sent to the queue `cloud_queue`; the worker listens to `celery` only, so it never starts. | High | `celery_config.py`, `Procfile` |
| 3 | The task reads the setting `file_db`; it is called `db_file`. | High | `tasks.py` |
| 4 | `ETLCollection` does not pass on `progress`, and starts `ETLRelease` without `app_celery` and `progress`. | High | `extractor_collection.py` |
| 5 | `start_ETL` uses `self.celery`, which does not exist, and returns nothing, while the task calls `.start()` on the result. | High | `discogs.py`, `tasks.py` |
| 6 | `DeriveArtistNetwork` is started with `file_db`; its parameter is called `db_file`. | High | `derive.py`, `derive_artist_network.py` |
| 7 | `artist_relations` needs the table `role`, which is made after it. | High | `derive.py` |
| 8 | The roles are compared with text in double quotes, which DuckDB reads as column names. | High | `derive_release.py` |
| 9 | `group_membership` and the similarity tables are never made, so every page with artists fails. The SQL for `group_membership` has a Python comment in it. | High | `derive_artists.py` |
| 10 | **Decision** The artist network was written for pandas and SQLite: it calls methods that Polars and `DBStorage` do not have, and `IIF`, which DuckDB does not have. No page uses it. Finish it, or leave it out of the load? | High | `derive_artist_network.py` |
| 11 | The last page of an artist's releases is skipped; an artist with one page gets none. | Medium | `extractor_artist.py` |
| 12 | `store_replace` calls Polars with a wrong parameter, `con`. | Medium | `db.py` |

## 🖥️ Pages {#pages}

| Issue | Risk | Impact |
| ----- | ---- | ------ |
| Search text goes into the SQL unescaped. | High | A search with an apostrophe, such as *O'Neil*, fails, and anyone who can open the app can change the query. |
| Searching records without a match gives an error. | Medium | The old results stay on the page. |
| `/artists` and `/collection_items` fail with fewer than five artists or records. | Low | An error page for a very small collection. |
| An artist that is not in the collection gives an error instead of "not found". | Low | An error page. |
| `/manifest.json` fails, and the service worker caches a picture that does not exist (`pwa-light.png`), so it does not install. | Medium | The offline page does not work. |
| The genres and styles on an artist's page are read under another name than they are stored. | Low | They are never shown. |
| The picture for an artist without one has a wrong address. | Low | A broken picture. |

## 🚢 Deployment {#deployment}

| Issue | Risk | Impact |
| ----- | ---- | ------ |
| In the container, `localhost` in the Redis address is the app itself. | High | With `docker-compose.yml` as it is, the app does not answer. |
| `MUSIC_EXPLORER_URL` and `url` have no effect: `os.environ` is called as a function, and the error is caught. | High | Discogs always sends the user back to `http://localhost:5000`. |
| There are no automated tests. | Medium | Problems like these go unnoticed. |
| The command `load` in `pyproject.toml` points at `app_loader`, which no longer exists. | Low | The command fails. |

## 🔒 Security {#security}

| Issue | Risk | Impact |
| ----- | ---- | ------ |
| **Decision** The key and secret of the app at Discogs are in the code, which is public. Replace them, and read them from the environment? | High | Others can pose as this app at Discogs. |
| `config.yml` holds an `app_key` and `app_secret` that nothing uses. | Medium | If they belong to an account that still exists, they are public. |
| The app has no login. | Medium | See [Installation](../user/installation.md#storage). |
