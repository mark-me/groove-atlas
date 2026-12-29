---
icon: lucide/panel-top
---

# The menu and the foot

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.2.0](../changelog.md#v020) | Released | [#30](https://github.com/mark-me/groove-atlas/issues/30) | [Help](help.md) |

## Why

The menu showed two bare icons, and did not say which page you were on. Nothing in the app said which version runs, which matters when you report a problem.

## What you see

A menu in the style of Mnemosynce, in the colours of Groove Atlas: an icon and a word for each page, the music on the left, and **Help** and **Settings** on the right. The foot of each page has the year, the name of the app and its version, as in Mixtape Society.

## Rules

- **The page you are on** is white, the others are muted. Which page belongs to which part is on [the page about the menu's parts](find-your-way.md).
- **The menu stays in sight** when you scroll. On a phone or a small window it folds into a button.
- **The version** is the one the image was built as, such as 0.2.0, or `test` for a test image. Run from source, it is `dev`.

## Not included

A light theme, and a choice of language.

## Done when

- [x] The menu looks like the one of Mnemosynce, in the colours of Groove Atlas, and marks the page you are on
- [x] The foot of each page names the version, as in Mixtape Society
