---
icon: lucide/list-video
---

# Keep playing

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.14.0](../roadmap.md#v0140) | Planned | [#319](https://github.com/mark-me/groove-atlas/issues/319) | [Watch on a television](television.md) · [Close to it](close-to-it.md) |

!!! note "Still a choice"

    Nothing here is decided. The pictures are mock-ups with a real collection, and the covers in them are blurred. The choice goes in [the issue](https://github.com/mark-me/groove-atlas/issues/319). After it, only what was chosen stays on this page, with its rules and its checks.

## Why

On [the television](television.md) you choose each video by hand. When you listen to a record, the next one could start by itself: first the rest of this record, and then one that is close to it.

## What you see

### Variant A: a knob on the television {#a}

**Keep playing** below the screen has three positions: **Off**, **This record**, and **And what is close to it**. Next to the set is what comes next, and why.

![The television on the page of a record, with the choice to keep playing below the screen and what comes next beside it](../../images/sketches/keep-playing-a.webp){ loading=lazy }

### Variant B: a page of its own {#b}

A page **Listen** starts with a record you choose, and has the whole evening below each other.

![A list of seven records, each with why it follows the one before, and a button to play the next one](../../images/sketches/keep-playing-b.webp){ loading=lazy }

## Overlap

These were two ideas, from record to record and playing what is there. They are one: going on by itself. The television has the player, and [Close to it](close-to-it.md) knows which record follows and why.

**Advice: A.** It needs no new page, and begins where you are.

## Rules

- **Nothing plays before you ask for it**, and **Off** always stops it.
- **A record comes by once**, and one without a video is skipped. In the collection of the mock-ups 1,244 of 1,412 albums have one.
- **The tie with the first record stays.** Always going to what is close to the last one can end far away: from *Dummy* by Portishead, the fifth record after it was a duet of Julio Iglesias and Willie Nelson.

## Not included

Music from another source than the videos at Discogs, and a list you put together yourself.

## Open questions

- **Which variant**: A, B, both, later, or not at all?
- **Can it do without a library of YouTube?** That has no fixed version, while every other library [has one](../../developer/checks.md#cdn). Within one record a playlist in the address of the player may be enough. To go on to another record, the page has to know when a video ends. A trial has to show both.

## Done when

- [ ] The choice is made
- [ ] The trial has shown how the page knows that a video ended
- [ ] This page has the rules and the checks of what was chosen
