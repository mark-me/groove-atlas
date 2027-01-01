---
icon: lucide/drum
---

# Guess the record: who plays what

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.21.0](../roadmap.md#v0210) | Planned | [#440](https://github.com/mark-me/groove-atlas/issues/440) | [Guess the record](guess-the-record.md) · [Sets, and the turntable](sets.md) · [Who plays what](instruments.md) · [D5](../decisions.md#d5) |

## Why

After **Who plays on both?** [the game](guess-the-record.md) only says that someone plays on both. What they play is what makes it stick, and what guests talk about. It also says why the other three were not it.

## What you see

After your answer, the sentence says what the right one plays: "Percy Heath plays bass on both". When it is not the same on the two: "Rick Wakeman plays piano on Lou Reed, and plays harpsichord and mellotron on Space Oddity". Each of the other three has a line under the name, such as "Plays flute on Space Oddity".

![After an answer: Izzy Stradlin sings on Bubblegum, and sings backing vocals and plays electric guitar and percussion on Greatest Hits. The other three have what they do on Bubblegum under their names](../../images/sketches/guess-roles.webp){ loading=lazy }

The picture is of a working version with a real collection. The covers are blurred for this page only.

## Rules

- **Only after an answer.** Before it, it would be a hint, and the page has nothing of it.
- **All credits of an album count**, of each of its pressings and its tracks, as for who plays on it.
- **Instruments are those of [Who plays what](instruments.md)**: "Organ [Hammond B-3]" is a Hammond organ. "Saxophone" is left out next to "tenor saxophone".
- **At most three instruments** for one record, and then "and more".
- **A singer sings**, and someone with a rap raps.
- **Where Discogs does not say what it is**, as with "Performer", it is only that they play.
- **Two records by one title** are told apart by their artist: "on the one by Nina Simone".

## Not included

- **What they play as a hint** before the answer, for a point.
- **Which record is this?** That question is about a cover and not about players.

## Done when

- [ ] After an answer the sentence says what the right one plays on each record, once when it is the same on both, checked by a test
- [ ] The other three each have what they play, with the record they are on, checked by a test
- [ ] Without an instrument at Discogs it is only that they play, checked by a test
- [ ] Before the answer the page has none of it, checked by a test
- [ ] It fits a screen of 360 pixels wide
- [ ] The user guide and the developer guide describe it

## How it could be built {#how}

There is a working version with tests and both guides, made on the code of v0.20.0. It is not in this repository: the owner has it, as a patch. Start from that.

- **No new load is needed.** `Play` in `analytics/guess.py` reads the credits with the rest of the game, and keeps what someone plays per album.
- **The words** are made on the server, and given to the template only when there is an answer.
- **`in_a_sentence` in `instruments.py`** writes an instrument in small letters with the names in it. [Sets](sets.md) use the same one.
