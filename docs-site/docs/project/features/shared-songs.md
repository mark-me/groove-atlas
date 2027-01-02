---
icon: lucide/music
---

# Songs that others have too

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.25.0](../changelog.md#v0250) | Released | [#507](https://github.com/mark-me/groove-atlas/issues/507) | [Explore from your own records](explorer.md) · [The same song by others](same-song.md) · [Which ways?](which-ways.md) |

## Why

You are at **Grace** by Jeff Buckley, and expect a way to Nina Simone: both have **Lilac Wine**, and the app knows. But of the five ways at most one goes by a song, a studio or a label, and chance decides which. On that album it went to Nina Simone in 47 of 100 tries.

Of 300 albums in one collection 157 share a song with an album by someone else, and often more than one. A way that you know is there should be there when you look for it.

## What you see

Below the five ways, closed until you choose it:

> **Songs here that others have too** · 3

Open, it has each song with who else has it:

> **Lilac Wine** · Nina Simone
>
> **The Other Woman** · Kitty White, Lana Del Rey, Nina Simone

Each artist is a button that flies there. You land on their album with that song, and the logbook says "Jeff Buckley and Nina Simone both have a track called “Lilac Wine”".

## Rules

- **It is about the album where you are**, not about all albums of the artist. So it is not there at an album you do not have: of those the app does not know the songs.
- **All shared songs are there**, in the order of the record. What a shared song is, is as in [The same song by others](same-song.md).
- **The artists go by name**, each once for a song. With more than one album of theirs with it, you land on the one that most people at Discogs have.
- **With more than six artists** for a song the first six are there, and **and 5 more** leads to the page of the song.
- **The five ways stay as they are**, surprise and all. A song can be in both.
- **Which ways you chose to see** changes nothing here: all of these are artists you have, and you asked for them yourself.
- **It is a way, and not a choice of your own**: on the road travelled its line is whole.
- **It closes again** at the next place.

In that collection half of the albums with a shared song have two or fewer, one in ten has seven or more, and the most is 34.

## Not included

- **The same for studios and labels.** Nobody expects those by heart, and the page of a record has them.
- **Names or lines in the sky** for them: five is what fits there.
- **Songs of albums you do not have.** That would take questions to Discogs.

## How it is built {#how}

- **`Ways.shared`** reads what an album has in common with others once for the page. Both `from_album` and `Ways.songs` use it.
- **The links** are those of a way, so the page works out again what ties the two records, and the logbook has it.
- **The flight** gets the star and the sentence from the link itself, as these are not among the five ways of the sky.

The [developer guide](../../developer/web-app.md) has the rest.
