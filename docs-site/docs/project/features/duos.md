---
icon: lucide/users
---

# Duos

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.18.0](../roadmap.md#v0180) | Done | [#381](https://github.com/mark-me/groove-atlas/issues/381) | [Who turns up on records by others](people-explained.md) · [A new page for a person](person-page.md) · [Who plays what](instruments.md) · [D4](../decisions.md#d4) · [D5](../decisions.md#d5) |

## Why

Some musicians come as a pair. "Philly" Joe Jones and Paul Chambers play on your records by six different artists, and nothing in the app says so. The page of a person has **Often together with**, but there you have to know whom to look for.

## What you see

**Duos**, on **People**: the pairs who played together for the most of your artists. Each has a card with their names and faces, what they play, for how many artists and on how many albums, and the covers. A name leads to the page of that person.

![Six cards with a duo each. The first is Philly Joe Jones and Paul Chambers, drums and bass, for six artists on nine albums](../../images/sketches/duos.webp){ loading=lazy }

The picture is a mock-up with a real collection, and its covers and faces are blurred.

## Rules

- **A duo played together for three of your artists or more.** That counts, and not the number of albums: otherwise the list is that of the bands you have the most of. An album by several artists counts for one of them: a session with five leaders is one session.
- **Not on the records of a band that both are in.** Without this rule nine of the first twenty-one pairs were of Nick Cave & The Bad Seeds. Who belongs to a band is what Discogs says.
- **An artist and the group they lead are one**, as elsewhere in the app.
- **Playing or singing counts**, by [the list of instruments](instruments.md). Producing does not.
- **Not on an album with more than 25 players**, such as with an orchestra, nor on one by various artists: who is on those did not have to meet.
- **An album counts once** ([D4](../decisions.md#d4)).
- **The most artists first**, then the most albums.
- **Twelve cards** at first, each with up to five covers. A button shows the others.
- **Without a picture** the card has the first letter of the name.
- **Too few**: with fewer than five duos the choice is not there. That can well be so for who has little jazz: in the tried collection nearly all are from jazz, where musicians went from one record to the next.

## Not included

- **Two circles that overlap** by what a duo shares. It was tried: you have to open each duo by itself.
- **Trios and whole rhythm sections.**
- **Producers and engineers** with whom someone often works.
- **A tie in the network.** Those are there already ([D5](../decisions.md#d5)).

## Done when

- [x] The pairs and their numbers follow the rules above, checked by a test
- [x] Two members of one band are not there for the records of that band, checked by a test
- [x] Each name leads to the page of that person
- [x] It works with the keyboard, without JavaScript and on a screen of 360 pixels wide
- [x] The user guide describes it

## How it could be built {#how}

No new load is needed. It uses the credits, and `artist_members` and `artist_groups` for the bands. It is best built after [Who plays what](instruments.md), whose list it needs.

| Tried on 1,412 albums | |
| --------------------- | --- |
| Pairs on three albums or more | 710 |
| Of those, for three artists or more, without the rule about bands | 65 |
| With that rule | 28, of which 5 for four artists or more |

As built there are 41 in that collection, of which 6 for four artists or more. The trial looked at one of the artists of an album only, so it missed duos on albums by two.
