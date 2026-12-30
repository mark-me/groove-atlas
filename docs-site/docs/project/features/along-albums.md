---
icon: lucide/disc-3
---

# Connections along albums

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.10.0](../roadmap.md#v0100) | Done | [#216](https://github.com/mark-me/groove-atlas/issues/216) | [Connections](connections.md) · [The network around one artist](network-page.md) · [Scenes](scenes.md) · [Your collection as a universe](universe.md) · [D4](../decisions.md#d4) · [D5](../decisions.md#d5) |

## Why

The way from one artist to another goes from artist to artist, and the record that ties them is a line of small text. Two musicians who only met on a record by someone else take two steps, as if they never met.

**Everyone at once** divides the artists into communities. With [the galaxies](universe.md) of albums and [the scenes](scenes.md) of people, that would be a third way to divide the same collection, and the one that says the least: it has hundreds of dots without a name.

## What you see

**Find the way to…** shows the albums as steps of their own: an artist, the cover of the album where they met the next one, what each did on it, and then that next one. Who belongs together without a record, such as a member and their band, still has the kind of tie in between.

**Everyone at once** is gone, and so is the community of who is in the middle. **Network** opens with the ring around one artist, as it does now. The tabs are **Network**, **People** and **Scenes**.

## Rules

- **One step** is two people on the same album, also when neither of them made it, or a member or other name.
- **The shortest way** is shown. With as many steps, an album wins from a tie without one, and an album with fewer people from one with more, as those knew each other better.
- **Any version of an album** counts as that album ([D4](../decisions.md#d4)). The cover is that of a record you have.
- **Who is on an album** is as it was: who made it, and who plays, sings, arranges, conducts or produces on it ([D5](../decisions.md#d5)). The kinds of tie that are off do not count.
- **What someone did** is there for the two of that step only. Who has nothing there made the album; when both did, it says "By both".
- **The album** opens its page, and an artist goes to the middle.
- **Old addresses work**: one of **Everyone at once** or of a community opens the ring.
- **Who is in the network** does not change, and neither does the ring.

## Not included

A choice between several ways of the same length, a picture of the way, and a ring with albums in it.

## Open questions

None.

## Done when

- [x] Two people on the same album are one step apart in the way, with the album between them, checked by a test
- [x] The way is never longer than before, and there is one wherever there was one before
- [x] An address of **Everyone at once** or of a community opens the network around one artist, checked by a test
- [x] A load no longer divides or draws the whole network, and it is measured how much sooner that step is done
- [x] The way works on a screen of 360 pixels wide, with the keyboard and with a screen reader
- [x] The guides and the screenshots show it

## How it works {#how}

How the way is found is in the developer guide: [The way from one artist to another](../../developer/web-app.md#way). It needs no new table, and no change to the load.

| Tried on 1,483 records, for 400 pairs of artists in the collection | |
| ------------------------------------------------------------------ | --- |
| Pairs with a way | 121, the same ones as now |
| Steps, on average | 5.4, where it is 6.1 now |
| Shorter than now | 65 pairs, and none is longer |
| Steps along an album | 67% |
| Time for one way | 0.02 seconds |
| The step of a load that makes the network | 4 seconds, where it was 20 |

### Building it {#build}

Two pull requests:

1. **The way along albums** ([#217](https://github.com/mark-me/groove-atlas/issues/217)): built. It needs nothing else of this release.
2. **Everyone at once goes** ([#218](https://github.com/mark-me/groove-atlas/issues/218)): built, after the universe on the first page and the tab of the scenes, so nothing is taken away before there is something in its place. A database from before it still works: the columns that are left over are not read, and the next load drops the table of the communities.
