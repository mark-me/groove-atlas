---
icon: lucide/signpost
---

# Which ways?

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.25.0](../roadmap.md#v0250) | Planned | [#498](https://github.com/mark-me/groove-atlas/issues/498) | [Explore from your own records](explorer.md) · [Ways to who you have](whose-ways.md) |

## Why

Sometimes you want to find new music, and sometimes to see how your own records hang together. About half of the ways go to an artist you have, whichever of the two you are after. Now you ask for **Other ways** until it fits.

## What you see

Three buttons below **Where to?**: **All ways**, **New to me** and **To my own**. The five ways are then only of that kind, in the panel and in the sky.

When there is none:

> Nobody here leads to another artist you have. **All ways** has the others.

## Rules

- **It is about the artist**: **To my own** goes to artists of whom you have a record, also by way of an album that you do not have. **New to me** goes to the others.
- **The next step of a course** is always there, as you chose where that goes.
- **Unknown signals** are always new, so **To my own** has none.
- **Other ways** gives five others of the same kind.
- **The choice stays** in this browser, until you choose another. Someone else who looks has their own.
- **The buttons are always there**, also when nothing is found.
- **The explorer still recommends nothing**: you choose the direction.

Tried on 120 albums of one collection, half of them by artists that are not in it: with **New to me** all of them have five ways, and with **To my own** 117 have five, and none has nothing.

## Not included

- **A choice by genre or by years**. One choice that always gives something is enough to begin with.
- **The same for See it all**: there you can already see who is lit.

## Done when

- [ ] With **New to me** no way goes to an artist you have, and with **To my own** each one does, checked by a test
- [ ] The step of a course is there with each choice, checked by a test
- [ ] Someone on hundreds of albums does not hide the few that fit, checked by a test
- [ ] The choice stays after a flight and after the browser was closed, and **Other ways** keeps to it
- [ ] Without a way it says so, and how to go on, checked by a test
- [ ] It works without JavaScript, with the keyboard, and at 360 pixels wide
- [ ] The guide has it

## How it could be built {#how}

No new load is needed.

- **`Ways.from_album`** gets `only`: `mine`, `new` or None. `_Search` keeps to it in `_rows`, `_home` and `_shared`.
- **In `_rows` it goes before the count**: `QTY_EACH` albums of each person are looked at, so filter on `star.qty_own` first. `qty_albums` stays that of all their albums, as the score uses it. `_shared` has the same: filter before chance picks one.
- **A cookie** `explorer-only` for `/explore` holds the choice, so the server has it with each place, without the address. Without JavaScript the buttons are links with `only` in the address, and the answer sets the cookie. An unknown value is **All ways**.
- **Choosing one** is no stop: ask for the same place again, with the focus on the heading, as `steer` does for a course.
