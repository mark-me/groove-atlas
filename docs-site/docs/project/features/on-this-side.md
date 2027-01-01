---
icon: lucide/users
---

# Who plays on this side

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.25.0](../roadmap.md#v0250) | Planned | [#457](https://github.com/mark-me/groove-atlas/issues/457) | [A new page for a record](record-page.md) · [Which side?](which-side.md) · [Guess the record: who plays what](guess-roles.md) · [D5](../decisions.md#d5) |

## Why

The page of a record has one list of who plays on it, also when its sides were made by different people. Side A of "Blue Valentine" has another band than most of side B. With the needle on a side you want to know who you hear.

## What you see

On [the page of a record](record-page.md), below the tracks of the side that is up: **On this side**, with who plays there and what. Who is on another side as well is below that, under **Here and on side B**. Turning the record turns the list with it.

![The five tracks of side A of Blue Valentine, below them On this side with four names and what they play, Here and on side B with five, and a line that Discogs does not say who is on Somewhere](../../images/sketches/on-this-side.webp){ loading=lazy }

The picture is a mock-up with a real collection.

## Rules

- **Only when Discogs names the players by track.** That is so for 323 of the 1,206 records with sides in the tried collection. All others stay as they are.
- **Who plays** is as everywhere ([D5](../decisions.md#d5)): who only produced, wrote or recorded a track is not in it.
- **It never says "only on this side".** Of 215 of those 323 records there is a track on a side of which nobody is named, and of 124 a whole side. So the headings say where someone is, and not where they are not.
- **A track of which nobody is named** is, in a line below: "Discogs does not say who is on Somewhere". Of more than three it says how many.
- **A side on which nobody is named** has only that line.
- **With more than two sides**, the second list says which for each name: "sides B and D".
- **When everyone is on all sides** there is one list, **On this side**, without the second heading.
- **What they play** is in the words of [Guess the record](guess-roles.md): at most three instruments, of this side only.
- **Twelve names are shown**, and a button shows the rest. There can be 54.
- **Each name leads to their page.**
- **Who is named with the whole record** is only in the list above, as it is not known on which side they are.

## Not included

- **The names behind each track.** It was tried: it is more precise, and makes the list of tracks long and hard to read.
- **Discs of a set of CDs.** They turn as sides do, and could have it too. First see whether it is of use.

## Done when

- [ ] Who is on a track of a side is there with that side, with what they play, checked by a test
- [ ] Who is on another side too is in the second list, with the sides, checked by a test
- [ ] A track of which Discogs does not say who plays is named, checked by a test
- [ ] A record without players by track is as before, checked by a test
- [ ] Turning the record turns the list, and without JavaScript each side has its own, checked by a test
- [ ] It fits a screen of 360 pixels wide
- [ ] The user guide and the developer guide describe it

## How it could be built {#how}

No new load is needed: `release_track_artists` has the position of each track.

- **The list belongs to the side** in `macro_record.html`, so it turns with it by the script that is there, and without JavaScript each side shows its own.
- **The instruments** come from `played` in `instruments.py`, in the words of `in_a_sentence`.
- **Take the pressing of the page**, and not all pressings of the album: the sides can be divided in another way.
- **A position in the credits can differ from that of the tracks**, by a space for one. Compare them without.
