---
icon: lucide/archive-restore
---

# A record you may have forgotten

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.15.0](../roadmap.md#v0150) | Done | [#343](https://github.com/mark-me/groove-atlas/issues/343) | [User guide](../../user/home.md#today) · [A new first page](home-page.md) · [Your collection as a universe](universe.md) · [A collection to wander through](collection-pages.md) · [D1](../decisions.md#d1) · [D2](../decisions.md#d2) |

## Why

A record that stands alone in a collection is easily passed over: nothing leads to it. **Home** has a record of today, but any record can be that, and it does not say why this one.

## What you see

**Home** has a part below the universe: **When did you last play this one?** It is one record, with why it is there, and **Another one**.

![One record with its cover, and next to it since when it is on the shelf, that it is the only one by its artist, and that hardly any other has its style](../../images/sketches/forgotten-record.webp){ loading=lazy }

The picture is a mock-up with a real collection, and its cover is blurred.

## Rules

- **It is a guess, and it asks.** The app does not know what you play, so the title is a question, and nothing says that you forgot it.
- **Which records**: those in your collection for three years or more, that have two of these reasons:

| Reason | The page says |
| ------ | ------------- |
| No other album of yours is by any of its artists | Your only album by … |
| It is an outsider in [the universe](universe.md) | No other album of yours is really close to it |
| At most two of your albums have one of its styles, itself among them | Hardly any other … on your shelf |

- **With fewer than seven such records**, one reason is enough. Otherwise the same few would come back every week.
- **Since when** is the day it was added at Discogs, of the first copy you added. Who put a whole collection there at once has the same day for all of it, and it says nothing about when you bought it. The user guide says so.
- **Another each day**, the same all day, as with what else is of today. **Another one** gives one at random, and not the same again.
- **Not the one of the card Out of your collection**: that day another is taken.
- **An album is one**, whatever pressings you have ([D4](../decisions.md#d4)).
- **Records by "Various"** can only come in by the two other reasons, as they have no artist to be the only one of.
- **The cover and the title** open the record.
- **While you search**, it makes way for what is found, as the rest of **Home**.
- **Without such a record**, the part is not there. That is so for a collection of less than three years.

## Not included

- **A row at Records**, which was the other variant: one record with a story invites more than a row.
- **Keeping track of what you played.** Nothing at Discogs holds that, and the app changes nothing there ([D2](../decisions.md#d2)). A list of its own would need a decision first.
- **A button for "not this one again".**

## Done when

- [x] **Home** shows one such record a day, with its reasons, by these rules, checked by a test
- [x] It is never the record that **Out of your collection** has that day, checked by a test
- [x] **Another one** gives another, also without JavaScript
- [x] Without such a record the part is not there, checked by a test
- [x] It works with the keyboard and on a screen of 360 pixels wide
- [x] The user guide describes it, and says that the app does not know what you play

## How it is built {#how}

- **No new load is needed**: the day is in `collection_items`, the outsiders are in `album_place`, and the styles in `release_styles`.
- **`analytics/forgotten.py`** has the rules, with their numbers at the top. What it finds is kept until the day or the collection changes, as it takes half a second.

| Tried on 1,412 albums | Two reasons or more | One or more |
| --------------------- | ------------------- | ----------- |
| In the collection for one year | 58 | 381 |
| For three years | 47 | 315 |
| For five years | 32 | 199 |
