---
icon: lucide/spline
---

# Ways to who you have, and to who you do not

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.25.0](../roadmap.md#v0250) | Planned | [#497](https://github.com/mark-me/groove-atlas/issues/497) | [Explore from your own records](explorer.md) · [Which ways?](which-ways.md) |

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

## Done when

- [ ] A way to an artist you have is broad and cream with a filled name, and another one thin and blue-grey, checked by a test
- [ ] What the sky gets of an unknown signal does not say whether you have it, checked by a test
- [ ] The names in the sky have no number, the panel shows it as a key, and the keys still work
- [ ] On a device without a mouse or a keyboard the panel has no numbers
- [ ] The names can be read on the sky, at 360 pixels wide too, with enough contrast
- [ ] The guide has the lines and the keys, and the screenshot is new

## How it could be built {#how}

No new load is needed.

- **`_for_the_sky` in `explorer_page.py`** gives each way `isYours`: `is_yours`, and never for a hidden one.
- **`sky.js`**: a line of WebGL is one pixel, so the broad ones go through `strip` and `setRoad`, as those of the road travelled. That buffer is free as long as no road is open. Empty it while you fly.
- **The colours** are `YOURS` for the one, and for the other a lighter `NOT_YOURS`: about `[.5, .8, .86]`, as a thin line in the colour of the orbits is hard to see.
- **The keys** are `.explorer-ways li::before`, hidden with `@media (hover: none)`.
