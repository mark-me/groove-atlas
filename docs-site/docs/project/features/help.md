---
icon: lucide/circle-help
---

# The user guide in the app

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.3.0](../roadmap.md#v030) | Planned | [#21](https://github.com/mark-me/groove-atlas/issues/21) | [Installation](../../user/installation.md) |

## Why

The guide on the web describes the newest state of the app, not the version you run, and needs the internet.

## What you see

A question mark in the menu opens the user guide inside the app. The foot of each page names the version of the app.

## Rules

- **The help is the user guide alone**, without the pages for developers and about the project.
- **It belongs to the version that runs**, as the Docker image brings it along.
- **It loads nothing from outside.**
- **With a password set**, the help asks for it too, as every page does.

## Not included

A second text next to the user guide: both come from the same pages.

## Open questions

- What the menu shows when the app runs from source, without a built help.

## Done when

- [ ] The image holds the user guide, built without a warning
- [ ] The menu opens it, and each page names the version
- [ ] A test shows that it loads nothing from outside
