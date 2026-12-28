---
icon: lucide/calendar-clock
---

# Load by itself

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.4.0](../roadmap.md#v040) | Planned | [#42](https://github.com/mark-me/groove-atlas/issues/42) | [Loading a collection](loading.md) · [Say when a load is done](load-message.md) |

## Why

New records only show up when you think of loading. A line of what the collection is worth also needs a load now and then.

## What you see

A load that starts each week at a day and time you set. The settings page says when the next one is.

## Rules

- **Off by default.**
- **One load at a time**: when one is running at that moment, no second one starts.
- **An unfinished load goes on** at that moment, instead of a new one starting. Until now, only the button did that.
- **When the app was off** at that moment, the load waits for the next week.
- **Without access to Discogs**, no load starts.

## Not included

Loading more often than once a week, or only a part of the collection.

## Open questions

- Is the moment set in the environment, as the other settings are, or on the settings page? The app has no place yet to keep a setting made on a page. The proposal is the environment.

## Done when

- [ ] A load starts at the moment that was set, in the time zone of the owner
- [ ] It does not start next to one that runs, and goes on with one that did not finish
- [ ] The settings page says when the next one is
