---
icon: lucide/bug
---

# Known Issues

Problems found in the app that are not fixed yet. A fixed issue leaves this page; the fix goes into the [changelog](changelog.md). When each is planned is on the [roadmap](roadmap.md).

**Risk** is how likely the problem is to bite, and how bad it is when it does.

## 📥 Loading a collection {#loading}

| Issue | Risk | Impact | More |
| ----- | ---- | ------ | ---- |
| Loading was tested with a made-up Discogs, not yet with a real account. | Medium | An answer of Discogs that differs from what was expected can still end a load. | [#19](https://github.com/mark-me/groove-atlas/issues/19) · [What a load does](../developer/discogs-etl.md) |

## 🔒 Security {#security}

| Issue | Risk | Impact | More |
| ----- | ---- | ------ | ---- |
| The key and secret the app used at Discogs before are still in the history of the repository, which is public. | High | Others can pose as the app at Discogs, until the owner replaces them there. | [#18](https://github.com/mark-me/groove-atlas/issues/18) · [Settings](../developer/configuration.md) |
| The app has no protection against a page elsewhere that starts a load, as `/discogs_etl` is an ordinary link. | Low | A load that nobody asked for. | [#20](https://github.com/mark-me/groove-atlas/issues/20) · [Loading](features/loading.md) |
