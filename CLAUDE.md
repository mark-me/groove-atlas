# Working in this repository

Groove Atlas: a self-hosted Flask app that loads a record collection from Discogs and shows the music around it. Mark owns it and decides; you work in it as an assistant. Mark writes in Dutch: reply in Dutch. Code, docs, texts in the app, commits and pull requests are in English.

Follows the playbook, version 2.10 ([PLAYBOOK.md](https://github.com/mark-me/.github/blob/main/PLAYBOOK.md)). Read it before you change anything: it holds the docs, the roadmap and functional design, the known issues and decisions, the issues and the project board, and how to work here. What follows is particular to this repository.

- Main branch: `main`. Project board: [Groove Atlas](https://github.com/users/mark-me/projects/6).
- Branches that stay: `main`, and `test` when there is one (its push builds the `test` image). Others go once merged, as the playbook says.
- Decisions: [docs-site/docs/project/decisions.md](docs-site/docs/project/decisions.md). A decision names the test that checks it, where there is one.
- Tests: `uv run python -m pytest -n auto --dist worksteal` (on every core, about four minutes; leave out the options for a few tests) and `uv run python -m ruff check src tests`. They need no Redis, Discogs or `/data`; the fixtures `app_dir`, `load` and `client` in `tests/conftest.py` see to that. A test that imports `app_explorer` without `app_dir` waits for Redis and hangs.
- Docs: `docs-site/docs`, built with Zensical. Check a change with `uv run --only-group docs python -m zensical build --strict` from `docs-site`, in a copy without `docs-site/.cache`.
- Changelog: a release that needs a new load for something says so in a block `!!! warning "Load your collection again"` below the date, before the text: for what, in the words of the pages. Without a block no load is needed. Under **Unreleased** it comes in the pull request that changes what a load fetches or works out. In the release on GitHub it is `> [!WARNING]`.
- Its own issue forms are in [.github/ISSUE_TEMPLATE](.github/ISSUE_TEMPLATE). The pull request template comes from `mark-me/.github`.

## The code

For the review before a release. How it works is in the [developer guide](docs-site/docs/developer/index.md).

| Part of `src/` | What it does | Uses, besides the log and the settings |
| -------------- | ------------ | ---- |
| `app_explorer/app.py`, `navigation.py`, `templates/`, `static/` | The pages of the collection and the menu | `analytics`, `hidden`, `names`, `settings_page.py` |
| `app_explorer/sets_page.py` | The pages of the sets, and the window to choose a track in | `analytics`, `asked_albums.py`, `sets.py` |
| `app_explorer/asked_albums.py` | What Discogs has of an album that the explorer comes by, asked for once | `settings_page.py` |
| `app_explorer/explorer_page.py` | The explorer: a star, the ways on, the logbook, a course, and what there is to hear | `analytics`, `asked_albums.py`, `course.py`, `journey.py` |
| `app_explorer/about.py` | The page About, and where at Discogs the data of a page is | `analytics`, `navigation.py`, `settings_page.py` |
| `app_explorer/whats_new.py` | The window with what is new after an update, which version the owner has seen, in `seen.yml`, and what a new load brings | `load_version.py`, `login.py`, `utils` |
| `app_explorer/load_version.py` | Which version of the app did the last load | `db_operations` |
| `app_explorer/settings_page.py` | The settings page, the access to Discogs, and the start of a load | `discogs_extractor`, `message.py`, `tasks`, `utils`, `whats_new.py` |
| `app_explorer/analytics/` | Reads what the pages show | `compare.py`, `db_operations`, `hidden`, `instruments`, `journey.py`, `label_choice`, `missing`, `names`, `roles`, `shopping`, `trip.py`, `vinyl`, `world`, and `albums.py`, `alike.py`, `family_map.py` and `open_stars.py` of `discogs_extractor` |
| `app_explorer/tasks.py`, `celery_config.py`, `message.py`, `schedule.py` | The load as a task of the worker, when it starts by itself, and the message about how it ended | `discogs_extractor`, `utils` |
| `app_explorer/discogs_extractor/` | Fetches from Discogs, stores it, and derives the rest. And asks Wikidata where the artists come from and which albums are studio albums, and what the chosen labels released, when that is on ([D11](docs-site/docs/project/decisions.md#d11)) | `compare.py`, `db_operations`, `instruments`, `label_choice`, `load_version.py`, `missing`, `names`, `roles`, `utils` |
| `app_explorer/missing.py` | Which releases are the same album, and which albums count as missing ([D4](docs-site/docs/project/decisions.md#d4)), for the pages and the load | `db_operations`, `hidden`, `names` |
| `app_explorer/hidden.py` | The albums that the owner has hidden, in `hidden.yml` | `choices.py` |
| `app_explorer/shopping.py` | The albums that the owner looks for in a shop, in `shopping.yml` | `choices.py` |
| `app_explorer/label_choice.py` | The labels of which the owner wants to see what they miss, in `labels.yml` | `choices.py` |
| `app_explorer/trip.py` | The year the owner is in on the trip through time, in `trip.yml`, and that of the guests in `trip-guests.yml` | `choices.py` |
| `app_explorer/sets.py` | The sets of the owner and of guests, tracks to play after each other, in `sets.yml` | `choices.py` |
| `app_explorer/journey.py` | The logbook of the explorer, in `journey.yml`, and that of the guests in `journey-guests.yml` | `choices.py` |
| `app_explorer/course.py` | The star that the owner has set a course to, in `course.yml`, and that of the guests in `course-guests.yml` | `choices.py` |
| `app_explorer/choices.py` | Reads and writes such a file with choices, for these seven | `utils` |
| `app_explorer/world.py` | The countries, and where a place is on the map of them | nothing |
| `app_explorer/compare.py` | Texts as they are compared, without capitals, accents and signs | nothing |
| `app_explorer/names.py` | What the ids and names of artists at Discogs mean, such as "Various" | nothing |
| `app_explorer/roles.py` | Which credits put someone on a record ([D5](docs-site/docs/project/decisions.md#d5)) | nothing |
| `app_explorer/vinyl.py` | What the formats of Discogs say of a pressing: its colour, how heavy it is, and what else is special | nothing |
| `app_explorer/instruments.py` | Which instruments there are, and what else Discogs calls them | `roles` |
| `db_operations/`, `utils/`, `log_config/` | The database; its copies and backups, the secrets file, and writing a file as a whole; the log | nothing of `app_explorer`; `utils` uses `db_operations` |

A mistake costs the most in the load: `tasks.py`, `utils/manage_db.py` and the order in which `discogs_extractor` stores things. A load takes hours, and has to survive a stop at any moment ([D6](docs-site/docs/project/decisions.md#d6)).

## Easy to get wrong

- **Packages that belong together**: DuckDB, Polars, pandas, pyarrow and SQLAlchemy only work in versions that fit each other. Update them together. redis comes with `celery[redis]`, without a version of its own.
- **The Python version** is in `.python-version` and twice in `docker/Dockerfile`. Move them together.
- **A library from a CDN** needs a fixed version and an `integrity` hash in its template.
- **`/data`** on the owner's computer holds a real collection, or an unfinished load. Never delete or change it to try something out.
- **`.env`, `settings.yml` and `secrets.yml`** hold keys. Never commit or print them.
