---
icon: lucide/bug
---

# Known Issues

Problems found in the app that are not fixed yet. They were found in December 2026 by running the app and its Docker image, with made-up collection data in place of Discogs. A fixed issue leaves this page.

**Risk** is how likely the problem is to bite, and how bad it is when it does. **Decision** marks an issue that waits for a choice of the owner.

## 📥 Loading a collection {#loading}

| Issue | Risk | Impact |
| ----- | ---- | ------ |
| Loading was tested with a made-up Discogs, not yet with a real account. | Medium | An answer of Discogs that differs from what was expected can still end a load. |
| **Decision** The artist network was written for pandas and SQLite, and does not run on Polars and DuckDB. Loads leave it out, and no page uses it. Finish it, or remove it? | Low | None. |
| Old backups of the database are not removed. | Low | Each load adds a copy to the disk. |

## 🖥️ Pages {#pages}

| Issue | Risk | Impact |
| ----- | ---- | ------ |
| Search text goes into the SQL unescaped. | High | A search with an apostrophe, such as *O'Neil*, fails, and anyone who can open the app can change the query. |
| Searching records without a match gives an error. | Medium | The old results stay on the page. |
| `/artists` and `/collection_items` fail with fewer than five artists or records. | Low | An error page for a very small collection. |
| A record or artist that is not in the database gives an error instead of "not found". | Low | An error page. |
| `app.js` looks for an install button that is not on the pages, and stops there. | Low | No warning when the browser is offline. |
| `/manifest.json` fails, and the service worker caches a picture that does not exist (`pwa-light.png`), so it does not install. | Medium | The offline page does not work. |
| The genres and styles on an artist's page are read under another name than they are stored. | Low | They are never shown. |
| The picture for an artist without one has a wrong address. | Low | A broken picture. |

## 🚢 Deployment {#deployment}

| Issue | Risk | Impact |
| ----- | ---- | ------ |
| In the container, `localhost` in the Redis address is the app itself. | High | With `docker-compose.yml` as it is, the app does not answer. |
| `MUSIC_EXPLORER_URL` and `url` have no effect: `os.environ` is called as a function, and the error is caught. | High | Discogs always sends the user back to `http://localhost:5000`. |
| Only loading a collection has automated tests, and no workflow runs them. | Medium | Problems like these go unnoticed. |
| The command `load` in `pyproject.toml` points at `app_loader`, which no longer exists. | Low | The command fails. |

## 🔒 Security {#security}

| Issue | Risk | Impact |
| ----- | ---- | ------ |
| **Decision** The key and secret of the app at Discogs are in the code, which is public. Replace them, and read them from the environment? | High | Others can pose as this app at Discogs. |
| `config.yml` holds an `app_key` and `app_secret` that nothing uses. | Medium | If they belong to an account that still exists, they are public. |
| The app has no login. | Medium | See [Installation](../user/installation.md#storage). |
