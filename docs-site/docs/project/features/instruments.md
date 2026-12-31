---
icon: lucide/guitar
---

# Who plays what

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.18.0](../roadmap.md#v0180) | Planned | [#380](https://github.com/mark-me/groove-atlas/issues/380) | [The people behind your records](people.md) · [A new page for a person](person-page.md) · [A new page for a record](record-page.md) · [What the pictures share](index.md#pictures) · [D4](../decisions.md#d4) · [D5](../decisions.md#d5) |

## Why

The credits of your records say who plays the vibraphone and on which record there is a theremin. The app uses them to tie people together, and shows them on the page of a record. You cannot go the other way: from the sound to the records that have it.

## What you see

- **By instrument**, on **People**: all instruments on your records, in nine sections from voices to what is electric and strange, each with the number of your albums.
- **The page of an instrument**: on how many of your albums it is, who plays it, and the albums.
- **On the page of a record**, what a musician plays leads to the page of that instrument.

## Rules

- **A list in the app says what is an instrument**, in which section it is, and what else it is called. At Discogs there are over 300 roles for who is on a record, and "Performer", "Featuring" and "Orchestra" say nothing about the sound. What is not on the list is left out, so a new name at Discogs is missing until it is added.
- **One instrument has one name.** "Contrabass", "Acoustic Bass" and "Bass [Upright Bass]" are the double bass, and "Fiddle" is the violin.
- **What is between brackets counts for a few that have a sound of their own**: the Hammond organ, the Fender Rhodes, the Wurlitzer and the Moog. The others stay what they are.
- **"Bass" and "Saxophone" stay apart** from the double bass, the bass guitar and the kinds of saxophone: Discogs does not say which one it is.
- **The voice is an instrument** here.
- **An album counts once**, whichever pressings you have ([D4](../decisions.md#d4)), and records by various artists count too.
- **Who plays the most comes first**: by the number of your albums on which they play this instrument. Each leads to their page. Someone Discogs has no number for is not in it.
- **It says what is missing.** For more than a third of the albums Discogs does not say who plays what. The page gives the number.
- **It takes over the mistakes of Discogs.** Some who play the blues harp, a harmonica, are there with "Harp".
- **It makes no new ties**: [D5](../decisions.md#d5) stays as it is.
- **No new tab**: **Connections** has the five it can have. **People** gets the choice between **By name** and **By instrument**.

## Not included

- **What an album you do not have sounds like.** Only for some of those does the app have the credits.
- **Who plays on which track.** The page of the record has that.
- **Records without an instrument**, such as those without drums. Credits that are missing look the same.

## Open questions

- **How are all instruments shown?** As a list by section, or on a stage where a larger circle is more albums. The advice is the stage with the list below it: the stage holds some fifty of them.
- **How does the page of an instrument show the albums?** By who plays, or by decade. The advice is by who plays, as that is mostly the question.

## Done when

- [ ] Each role on the list gives the right instrument, also with a remark between brackets, checked by a test
- [ ] What is no instrument is not there, checked by a test
- [ ] An album with two pressings, or with an instrument on five tracks, counts once, checked by a test
- [ ] The page of a record leads to its instruments, and each player to their page
- [ ] It works with the keyboard, without JavaScript and on a screen of 360 pixels wide
- [ ] The user guide describes it

## How it could be built {#how}

No new load is needed: `release_credits` and `release_track_artists` have the roles. The list can be next to the other rules in `roles.py`.

| Tried on 1,412 albums | |
| --------------------- | --- |
| Albums with at least one instrument | 899 |
| Instruments | 108, of which 104 on three albums or more |
| The most | drums on 720, the bass on 648, voices on 589 |
| Some others | the vibraphone on 83, the mellotron on 37, the theremin on 11 |
