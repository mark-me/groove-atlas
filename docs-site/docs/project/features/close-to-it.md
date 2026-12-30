---
icon: lucide/footprints
---

# Close to it

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.10.0](../roadmap.md#v0100) | Done | [#205](https://github.com/mark-me/groove-atlas/issues/205) | [A new page for a record](record-page.md) · [Your collection as a universe](universe.md) · [D5](../decisions.md#d5) |

## Why

The page of a record leads to the other records of the people on it, one person at a time. It does not say which albums are closest to this one as a whole, and nothing leads to an album that sounds alike without anyone in common.

## What you see

On the page of a record, **Close to it** shows up to four albums of your collection by other artists. With each is why: "Both with Mick Ronson · Both Glam", or "Blues Rock is close to Electric Blues". Choosing one opens its page, which has a **Close to it** of its own. So you walk from album to album through your collection.

## Rules

- **Only albums by others.** One that shares an artist with this album is on the page of that artist already.
- **At most two are by the same artist**, so one other artist does not fill it.
- **An album is there once**, however many pressings you have ([D4](../decisions.md#d4)). It is the master release, or the release when there is no master, and leads to the pressing that was added first.
- **People and style count as much as each other.** Who is rare says more than who is on many albums, and the same goes for a style.
- **Who is on it** follows [D5](../decisions.md#d5), with `roles.py`. "Various", "No Artist" and "Unknown Artist" are nobody.
- **The reason** names at most three people and at most three styles they share. When they share no style, it names the two that are the closest family. There is always a reason.
- **What is close is not there twice.** **Sounds like it**, further down the page, leaves those albums out.
- **An album with nothing close to it** has no such part on its page.
- **It is worked out in a load.** A database from before this has no such part until the next one.

## Not included

Albums you do not have, as who is on those is not loaded, and a list of more than four.

## Open questions

None. On a collection of 1,412 albums one artist filled three or four of the places for one album in eleven, so it is at most two.

## Done when

- [x] Each reason is true, checked by a test
- [x] No album by one of its own artists is there, nor one twice, checked by a test
- [x] Two styles that are often together are family, and two that never are, are not, checked by a test
- [x] The same collection gives the same albums, checked by a test
- [x] It works for an album without styles, without credits, and for the only one in a collection
- [x] The user guide and its screenshots show it
