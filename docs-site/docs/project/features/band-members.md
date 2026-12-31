---
icon: lucide/link
---

# Band members who tie your artists

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.15.0](../roadmap.md#v0150) | Planned | [#338](https://github.com/mark-me/groove-atlas/issues/338) | [User guide](../../user/connections.md#connections) · [The network around one artist](network-page.md) · [Connections along albums](along-albums.md) · [D5](../decisions.md#d5) |

## Why

Judah Bauer is a member of The Jon Spencer Blues Explosion, and plays guitar on *Jukebox* by Cat Power. With records of both, you would expect the network to show that. It does not have him, and goes from the one to the other through four other artists.

Without a record of their own, someone is only in the network as a member of two of your bands, or as a musician on five of your records. One band and one record of another artist is neither, although it ties two of your artists just as well.

## What you see

- **In the ring of the band** is the member, with a dashed ring and the line of **Member**.
- **In the ring of the other artist** is the same person, with the line of **On the record**. The list next to it says on which album, and what they play.
- **Find the way to…** goes through them: Cat Power, Judah Bauer, The Jon Spencer Blues Explosion.

## Rules

- **Who comes in**: a member of an artist in your collection, now or before, who plays or sings on a record of yours by another artist in your collection. One record is enough.
- **What counts as playing** stays as it is ([D5](../decisions.md#d5)). Only producing that record is not enough to come in. Who is in the network also has their ties as a producer, as now.
- **Another artist** is one they are not a member of, and that is not another name of theirs. Records of their own band do not count.
- **The two rules of now stay**, next to this one: a member of two of your bands, and a musician on five records or more by more than one artist.
- **A group can come in too**, when an artist of yours is in it and it plays on a record of someone else.
- **"Various" and the like** are nobody here either.
- **The ring keeps its order and its twelve places**, on a phone six. The closest ties come first, so a member can take the place of an artist you have. In the tried collection that happens in 8 of the 735 rings, and the list next to it still has everyone.
- **It is there after the next load**, as a load makes the network. The update notes say so.

## What it does to the network {#effect}

Tried on a real collection, with 735 artists who have a record in it:

| | Now | With this rule |
| - | --- | -------------- |
| In the network without a record of their own | 1,247 | 1,692 |
| Pairs that are tied | 4,693 | 5,746 |
| Your artists without any tie | 254 | 203 |
| Your artists who can all reach each other | 423 | 484 |
| Your artists with more ties than the ring has places | 117 | 140 |

Half of your artists still have two ties or fewer. Making and reading the network take about as long as now: about a second, and a tenth of a second.

## Not included

- **Two records or more**, as a stricter rule. It lets in 128 people instead of 445, but 231 of your artists would still have no tie, and one record is as true as two.
- **Everyone who plays on two of your records.** Without a band they are on the tab [People](people.md), and the network would be [a grey ball](../../graphs/ties.md) again.
- **Another look** for who comes in by this rule: a dashed ring already says that you have no record of theirs.

## Done when

- [ ] Someone in one band of the collection who plays on a record of another artist is in the network with both ties, checked by a test
- [ ] Someone in one band who plays only on its records, or only produces another, is not, checked by a test
- [ ] **Find the way to…** goes through them, checked by a test
- [ ] The page is as quick as before with a real collection
- [ ] The [user guide](../../user/connections.md#rings) and [the story of the graphs](../../graphs/build.md) say who is in the network without a record of their own
- [ ] The update notes ask for a load

## How it is built {#how}

A third rule in `_outside` of `derive_artist_network.py`, which already gets who is a member of what and who plays on what. The page needs no change, and there is no new table.
