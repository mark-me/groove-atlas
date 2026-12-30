---
icon: lucide/palette
---

# The look of the app

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.12.0](../roadmap.md#v0120) | Planned | [#260](https://github.com/mark-me/groove-atlas/issues/260) | [What the pictures share](index.md#pictures) · [The menu](menu.md) · [Settings in tabs](settings-tabs.md) |

## Why

The logo, the universe, the tuner and the record are in the style of the fifties and sixties. What is around them is the standard look of Bootstrap: a neutral grey ground, and on the settings page bright blue buttons that are nowhere else. So the app looks like two apps.

## What you see

The same pages, in one look that stays calm:

- **The ground** is a very dark petrol, close to that of the universe and the menu.
- **The main button** is cream with an edge below it, and goes down when you press it, like the key of an old radio. The others have a petrol line.
- **A panel** has two wide corners and two small ones, as an old television has.
- **Headings** are in Righteous, the letter of the tuner. A heading of a part has a small coral star.
- **The chosen tab** has a coral line, as the needle of the tuner.
- **While you wait** for an answer an atom turns.
- **Logging in, a page that is not there and being offline** have boomerangs and stars around them. These are the only pages with decoration, as nothing of the collection is on them.

## Rules

- **Covers and pictures get no decoration.** They stay the loudest thing on a page.
- **At most one thing moves by itself** on a screen. Who asked their device for less motion gets an atom that stands still, and a button that does not move.
- **The colours keep what they mean** in [the pictures](index.md#pictures). Yellow says that something is on, or is yours; so the main button is not yellow.
- **One main button** in a form or at the top of a page. The rest are the others.
- **The same everywhere**: a page has no button, panel or message with a look of its own.
- **Text can be read**: it has a contrast of 4.5 to 1 or more with what is behind it, and a line around a field or a button 3 to 1.
- **A name in letters that Righteous does not have**, such as Japanese or Cyrillic, is in the standard letter.
- **Running text** stays in the standard letter.
- **The page to log in** uses only what is open without a password, and **the offline page** has everything in itself, as nothing else can be fetched then. Both work without the letter too.

## Not included

A light theme, a choice of looks, and boomerangs or coloured panels on the other pages: that was tried in the sketch, and is too much for every day.

## How it is built {#how}

The look goes in `static/css/style.css`, as values of Bootstrap where it has them, so most templates stay as they are. `style.css` is loaded before Bootstrap now, and has to come after it.

| What | Value |
| ---- | ----- |
| Ground | `#0A2226` |
| Panel | `#0F3036`, corners `2.25rem .75rem` |
| Line | `#2B4F55`; around a field `#5F8A91` |
| Main button | `#EFE6D0` with `#06191C` on it, edge of 3 pixels `#A99C7C`, 44 pixels high |
| Other button | line of 2 pixels `#3FA9B5` |
| Star, chosen tab | `#FF7A59` |

The service worker keeps the offline page, so its number goes up when that page changes.

## Done when

- [ ] No page has a blue button or the grey ground of Bootstrap, checked by a test on the templates
- [ ] Text and lines have the contrast above, measured on the pages of the demo collection
- [ ] The pages work on a screen of 360 pixels wide, and with the keyboard one sees where one is
- [ ] The offline page shows without the app and without a connection
- [ ] The guides and the screenshots show the new look
