---
icon: lucide/timer
---

# How long do you have?

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.18.0](../roadmap.md#v0180) | Done | [#382](https://github.com/mark-me/groove-atlas/issues/382) | [An evening of records](an-evening.md) · [A record you may have forgotten](forgotten-record.md) · [D1](../decisions.md#d1) · [D4](../decisions.md#d4) |

## Why

There is an hour before you have to go, or only time for one side. The app knows how long most of your records are, and shows it nowhere as a reason to choose one.

## What you see

On **An evening**, next to the way from one artist to another: **By the time you have**. You choose one side, half an hour, three quarters, an hour, or an hour and a quarter. Below that are three of your records that fit, each with how long it takes. **Three others** gives three more.

![The choice of three quarters of an hour, and below it three records of 40, 43 and 44 minutes, each with a large cover](../../images/sketches/how-long.webp){ loading=lazy }

The picture is a mock-up with a real collection, and its covers are blurred.

## Rules

- **It fits** when it is at most five minutes shorter than the time you have, and never longer.
- **One side** is twenty minutes, and says which side: "Side B, 18 minutes". Only for records whose tracks are numbered by side, as with an LP.
- **Only with every length.** When Discogs does not have that of one of the tracks, the app does not know how long the record is and leaves it out. The page says how many that are.
- **As your own pressing**: a pressing with extra tracks takes longer. With several pressings, the first you added that has every length.
- **Three different artists**, at random.
- **The time is that of the music.** Turning the record is not in it.
- **A time for which nothing fits** is not there to choose.
- **The choice is in the address**, so you can keep it.

## Not included

- **Keeping what you played.**
- **A stack of records until a time**, such as from half past eight until eleven. It was tried: most often there is time for one record, and then you like to choose yourself. For a whole evening there is [An evening](an-evening.md).
- **Looking up lengths elsewhere.**

## Done when

- [x] The time of a record and of a side is right, also with hours and with a missing length, checked by a test
- [x] What is given fits, and is by three artists, checked by a test
- [x] Without any record that fits, the page says so
- [x] It works with the keyboard, without JavaScript and on a screen of 360 pixels wide
- [x] The user guide describes it

## How it could be built {#how}

No new load is needed: `release_tracks` has the lengths and the positions. A line without a position is a heading, and no track, unless none has one.

| Tried on 1,412 albums | |
| --------------------- | --- |
| With every length | 911 |
| That fit half an hour | 36 |
| Three quarters | 177 |
| An hour | 41 |
| An hour and a quarter | 26 |
| With a side that fits twenty minutes | 399 |

As built 386 albums have a side that fits: a side counts only of a pressing with every length, so that the number that is left out is the same for each time.
