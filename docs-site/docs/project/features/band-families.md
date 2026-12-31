---
icon: lucide/git-fork
---

# Band families

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.15.0](../roadmap.md#v0150) | Planned | [#341](https://github.com/mark-me/groove-atlas/issues/341) | [User guide](../../user/connections.md#scenes) · [Scenes](scenes.md) · [Band members who tie your artists](band-members.md) · [The network around one artist](network-page.md) · [What the pictures share](index.md#pictures) · [D5](../decisions.md#d5) |

## Why

Belly, Kristin Hersh, Throwing Muses, The Breeders and Pixies belong together, as members went from one to the other. [Scenes](scenes.md) does not show that: a scene needs people who kept playing together, and here one person moved at a time. The network shows them one artist at a time, and not as a whole.

## What you see

The tab **Scenes** has a switch: **Scenes** or **Families**. Under **Families** are your families, those with the most albums first, each named after the two artists in it with the most albums.

Opening one shows it as a map. The covers are artists on your shelf, and in coral is who played with more than one of them. Choosing someone lights up their lines, and the card next to the map has the albums they are on, by artist.

![A map of a family of six artists: covers in circles with lines to who played with more than one of them, and a card with the albums of the one who is chosen](../../images/sketches/band-families.webp){ loading=lazy }

The picture is a mock-up with a real collection, and its covers are blurred.

## Rules

- **Who ties two artists** is a member of the one who is also a member of the other, or that other artist themself. Discogs has to list them as a member, **and** they play or sing on an album of yours by that artist. So a member who is on none of your records ties nothing.
- **What counts as playing** is that of [D5](../decisions.md#d5), without only producing.
- **A guest is no member**, however often they play along.
- **Groups named after one leader** are one artist, as in [Close to it](close-to-it.md): "The Miles Davis Quintet" is Miles Davis.
- **A family** has three artists or more. Two of them are for [the network](network-page.md).
- **A family of more than twelve** is divided into parts that hang together the most. Without that, one of the tried collection has 55 artists, nearly all of its jazz.
- **An artist is in one family**, and someone who ties can be in more than one.
- **Jazz is in it**, although its groups changed with every session.
- **On the map** an artist who also ties others is a cover with a coral edge. Someone without a record of their own is a name. No name covers another.
- **Below the map** is a list with everything it has: who ties whom, and by which albums. It works without the picture.
- **Choosing** works with a finger and with the keyboard. From the card you go to the page of the artist or the person, and to the albums.
- **On a phone** the map moves sideways, and the card is below it.
- **Its address** has the number of its first artist. That of another artist in it leads there too. When a family is gone, the page says so.
- **Without a family** there is no switch, and without a scene but with families the tab opens with those. Without either there is no tab, as now.

## Not included

- **The family through the years**, which was the other variant. It tells better when someone moved, but gets long with a large family. The page of a band has [who played when](line-up.md).
- **Bands you have nothing of**, also when a member of yours was in them.
- **When someone joined or left**, which Discogs does not say.
- **A name for a family** that you choose yourself.

## Done when

- [ ] **Scenes** has the switch, with every family of the collection by these rules, checked by a test
- [ ] Only a member who also plays on an album of the collection counts, checked by a test
- [ ] Groups named after one leader are one artist, and a family that is too large is divided, checked by tests
- [ ] Choosing someone shows what ties them, and the list has everything the map has
- [ ] A collection without a family has no switch, checked by a test
- [ ] It works with the keyboard and on a screen of 360 pixels wide
- [ ] The user guide describes it, and the update notes ask for a load

## How it is built {#how}

- **It needs a load**, that finds the families from what is stored already: `artist_members`, `artist_groups` and the credits. Nothing more is asked of Discogs.
- **What there is to use**: `plays` in `roles.py`, `leader` in `alike.py`, and `leiden.py` to divide a large family.

| Tried on 1,412 albums by 735 artists | |
| ------------------------------------ | --- |
| Families | 19, with 99 artists |
| Artists in a family | 3 to 11 |
| Who ties them, in one family | 2 to 18 people |
| Pairs of two artists, left out | 14 |
