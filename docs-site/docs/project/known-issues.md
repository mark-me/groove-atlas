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
| A load that stops between making its copy and the backup, or whose backup fails, goes on later without one. | Low | The new collection then replaces the old one without a backup of it. | [#33](https://github.com/mark-me/groove-atlas/issues/33) · [The steps](../developer/discogs-etl.md#the-steps) |
