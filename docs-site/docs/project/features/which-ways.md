---
icon: lucide/signpost
---

# Which ways?

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.25.0](../changelog.md#v0250) | Released | [#498](https://github.com/mark-me/groove-atlas/issues/498) | [Explore from your own records](explorer.md) · [Ways to who you have](whose-ways.md) |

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

## How it is built {#how}

- **`Ways.from_album`** gets `only`, a key of `ONLY`. Each question to the database keeps to it before it takes a few of many, as those few could all be of the other kind.
- **The choice** is in the cookie `explorer-only` of `/explore`, which the answer to one of the three links sets. So it works without JavaScript too, and the address does not have it.
- **Choosing one** is no stop: the same place is asked for again.

The [developer guide](../../developer/web-app.md) has the rest.
