---
icon: lucide/music
---

# Songs that others have too

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.25.0](../roadmap.md#v0250) | Planned | [#507](https://github.com/mark-me/groove-atlas/issues/507) | [Explore from your own records](explorer.md) · [The same song by others](same-song.md) · [Which ways?](which-ways.md) |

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

## Done when

- [ ] At an album of yours each song that is on an album by another artist is there, with those artists, checked by a test
- [ ] Choosing an artist flies there by that song, and the logbook says so, checked by a test
- [ ] An artist with more albums with the song is there once, checked by a test
- [ ] Without a shared song, or at an album you do not have, the line is not there, checked by a test
- [ ] The five ways are the same as before, checked by a test
- [ ] An album with more than thirty of these songs stays easy to read, also at 360 pixels wide
- [ ] It works without JavaScript, with the keyboard and with a screen reader
- [ ] The guide has it

## How it could be built {#how}

No new load is needed.

- **`Ways._shared`** has all of it, with the kind `song`, and `from_album` asks it already. Ask it once for the page and use it for both, as it can take a quarter of a second. What `from_album` leaves out, such as the stars where you were lately, has to stay in here.
- **The order of the record** is `place` in `song_track`, which `_shared` does not give yet. The page of the song needs its `key`.
- **The links** are as those of a way: `kind=song`, the `name` of the song and the album it starts `at`. `place` works out again what ties the two, so the logbook and the sentence come by themselves.
- **The flight**: `tripOf` in `explorer.js` looks a way up by its place among the five. Give these links the star and the sentence themselves, as `data-back` does for the logbook.
- **In `place_alone.html`** a `details`, after **Other ways**. The keys ++1++ to ++5++ and the sky go by `.way`, so give these another class.
