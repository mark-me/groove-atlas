---
icon: lucide/circle-dot
---

# The network around one artist

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.8.0](../changelog.md#v080) | Released | [#185](https://github.com/mark-me/groove-atlas/issues/185) | [User guide](../../user/connections.md#connections) · [Connections](connections.md) · [What the pictures share](index.md#pictures) · [A new page for a person](person-page.md) · [D5](../decisions.md#d5) |

## Why

**Network** opened with everyone at once: hundreds of dots without a name, in colours that mean nothing outside this page. To see who belongs with whom you had to choose someone first, and then choose them again. What ties two artists was in one line of text below the picture.

## What you see

- **One artist in the middle**, with their picture. Around them, in a ring, is who they are tied to, each with picture and name. Behind those, faded, is who comes next.
- **Choosing someone puts them in the middle**, and the ring turns into theirs. So you walk through the network one artist at a time.
- **Next to it** is who is in the middle: how many records you have by them, to how many they are tied, and a list of who and by what. Each opens to the records that tie the two.
- **Two buttons**: **Open the page**, and **Find the way to…**, which draws the way to another artist as a row, with what ties each two.
- **Above it** are the kinds of tie, to switch on and off, and the search field.
- **Everyone** shows the whole network as it was, with its communities.

## Rules

- **The four kinds of tie** stay: another name, a member, together on a record, and on the record of the other. Each has a line of its own, which differs in more than its colour.
- **The colours** are those of the app. An artist you have a record of has a full ring in yellow, someone without a dashed one, and coral marks the middle.
- **Who opens the page** is the artist of your collection with the most ties. With as many, it is the first by name.
- **The ring** has at most twelve artists, on a phone six: the closest ties first, then those with the most records that tie the two. The list next to it has them all, and the page says how many there are.
- **The faded ones** have no name in the picture. They can be chosen too, and pointing at one says who it is. There are at most twelve.
- **No name covers another** or a picture.
- **Someone who is only on your records** opens [their page](person-page.md), an artist that of the artist. Who is on none has no button for it.
- **Communities** are in **Everyone**, each with its colour, and choosing one lights it up. The panel names the community of who is in the middle, with a link to it there.
- **The way** goes along the kinds that are on. Without one the page says so.
- **Who is in the middle, the way and the kinds** are in the address. Going back returns to the one before, and the addresses of before keep working, also the button **Connections** on other pages. One that asks for two steps opens the same page without them.
- **A name that several artists share** gives a choice.
- **The list holds everything the picture does**, and works without it. The picture works with the keyboard as well.
- **Nothing moves** for who asked their device for less motion: the new ring is there at once.
- **A collection without ties** says so.

## Not included

Other ties than these four, moving artists around by hand, and a new picture for **Everyone**. **People** keeps its page and its tape.

Since v0.10.0 **Everyone** and its communities are gone, and the way [goes along albums](along-albums.md).
