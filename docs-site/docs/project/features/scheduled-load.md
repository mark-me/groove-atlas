---
icon: lucide/calendar-clock
---

# Load by itself

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.4.0](../changelog.md#v040) | Released | [#42](https://github.com/mark-me/groove-atlas/issues/42) | [User guide](../../user/connect-discogs.md#schedule) · [Loading a collection](loading.md) · [Say when a load is done](load-message.md) |

## Why

New records only show up when you think of loading. A line of what the collection is worth also needs a load now and then.

## What you see

A load that starts each week at a day and time you set in the environment, as the other settings of the installation. The settings page says when the next one is.

## Rules

- **Off by default.**
- **One load at a time**: when one is running at that moment, no second one starts.
- **An unfinished load goes on** at that moment, instead of a new one starting, also when it had failed.
- **When the app was off** at that moment, or the computer slept through it, the load waits for the next week.
- **When Redis does not answer** at that moment, the load starts once it does, up to two hours later.
- **A moment that cannot be read** starts nothing. The settings page and the log say so.
- **Without access to Discogs**, no load starts.

## Not included

Loading more often than once a week, only a part of the collection, or setting the moment on the settings page: the app has no place to keep a setting made on a page.

## Done when

- [x] A load starts at the moment that was set, in the time zone of the owner
- [x] It does not start next to one that runs, and goes on with one that did not finish
- [x] The settings page says when the next one is
