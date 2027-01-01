---
icon: lucide/circle-help
---

# The user guide in the app

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.2.0](../changelog.md#v020) | Released | [#21](https://github.com/mark-me/groove-atlas/issues/21) | [How it is built](../../developer/web-app.md#help) · [Menu](menu.md) |

## Why

The guide on the web describes the newest state of the app, not the version you run, and needs the internet.

## What you see

**Help** in the menu opens the user guide in a tab of its own, so the page you were on stays. The foot of each page names the version of the app.

## Rules

- **The help is the user guide**, without the pages for developers and about the project. Since v0.24.0 it has the changelog too, for [what is new after an update](whats-new.md).
- **It belongs to the version that runs**, as the Docker image brings it along.
- **It loads nothing from outside.**
- **With a password set**, the help asks for it too, as every page does.
- **Run from source**, the app has no built help. It then opens the guide on the web.

## Not included

A second text next to the user guide: both come from the same pages.

## Done when

- [x] The image holds the user guide, built without a warning
- [x] The menu opens it, and each page names the version
- [x] A test shows that it loads nothing from outside
