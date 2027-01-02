---
icon: lucide/spline
---

# Ways to who you have, and to who you do not

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.25.0](../changelog.md#v0250) | Released | [#497](https://github.com/mark-me/groove-atlas/issues/497) | [Explore from your own records](explorer.md) · [Which ways?](which-ways.md) |

## Why

In the sky of the explorer all ordinary ways are the same thin yellow line. Whether you have the artist at the end of one is only in the panel. And the names there begin with a number, such as "3 Karen Dalton", that nothing explains: it is the key that flies there.

## What you see

| A way to | Its line | Its name |
| -------- | -------- | -------- |
| An artist you have | Cream and broad | Dark on cream, in bold |
| An artist you do not have | Blue-grey and thin | Light, with a thin border |
| An unknown signal | Coral, as now | Coral, as now |
| The next step of your course | Green, as now | Green, as now |

The names in the sky have no number any more. In the panel the number is drawn as a key of a keyboard, and the ways to who you have get a cream edge.

## Rules

- **You have an artist** when the star is one of yours, so with a record of theirs. It is the same as **You have this one** in the panel, which stays.
- **Cream and blue-grey** are the colours that the orbits have already: your albums, and the others.
- **Not by colour alone**: the line is broader and the name is filled.
- **No dots**: on [the road travelled](road-travelled.md) a dotted line is a star that you chose yourself.
- **A signal gives nothing away**, and the course stays green, also when it goes to an artist you have.
- **The keys stay** ++1++ to ++5++. Where there is no keyboard, as on a phone, the panel has no numbers.
- **The road and the sets** keep their own lines.

## Not included

- **Another line for each kind of way**, such as a song or a studio: the panel says it in words.

## How it is built {#how}

- **What the sky gets of a way** has `isYours`, from `_for_the_sky` in `explorer_page.py`, and never for an unknown signal.
- **The broad lines** go through `strip` and `setRoad` in `sky.js`, as those of the road travelled do: a line of WebGL is one pixel wide.
- **The keys** are only in the style of the panel, and left out with `@media (hover: none)`.

The [developer guide](../../developer/web-app.md) has the rest.
