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

## 🔒 Security {#security}

| Issue | Risk | Impact |
| ----- | ---- | ------ |
| The key and secret the app used at Discogs before are still in the history of the repository, which is public. | High | Others can pose as the app at Discogs, until the owner replaces them there. |
| The app has no protection against a page elsewhere that starts a load, as `/discogs_etl` is an ordinary link. | Low | A load that nobody asked for. |
