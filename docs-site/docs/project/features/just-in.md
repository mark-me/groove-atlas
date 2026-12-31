---
icon: lucide/sparkles
---

# Just in

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.16.0](../roadmap.md#v0160) | Done | [#354](https://github.com/mark-me/groove-atlas/issues/354) | [Your year in records](year-in-records.md) · [How the collection grew](growth.md) · [A new first page](home-page.md) · [D4](../decisions.md#d4) · [D5](../decisions.md#d5) |

## Why

You bring home a record, add it at Discogs, and load. The app then knows how it ties in with the rest, but does not tell: you have to look the record up yourself. The moment you are most curious passes in silence.

## What you see

**Home** has a part **Just in**: your three newest albums, each with its cover and one sentence about what it brought.

| What it brought | The page says |
| --------------- | ------------- |
| A style that no earlier album has | Your first Hypnagogic Pop |
| An artist you had nothing by | Your first by … |
| Someone who plays on earlier albums of yours by others | … is on it, and on 4 of your albums by others |
| None of these | Closest to …, which you have since 2021 |

**More of what came in** opens the others, up to twelve in all.

![Three covers next to each other, each with a sentence in coral, such as Your first by Henry Mancini, and the title and artist](../../images/sketches/just-in.webp){ loading=lazy }

The picture is a mock-up with a real collection, and its covers are blurred.

## Rules

- **Newest** goes by the day it was added at Discogs, in the last thirty days. It does not matter how many loads there were since, so who loads each night sees the same as who loads each week.
- **Three next to each other**, as large as each other; on a phone below each other. The newest one large was the other variant, but it looks too much like the record you may have forgotten, just below it.
- **One sentence for each album**: the first in the table that is true. The page of the record has the rest.
- **Earlier** is every album that was added before it. Of two that came in together, the first one added is the earlier one.
- **Someone on it** has to play on it ([D5](../decisions.md#d5)). When there are more of them, it is the one on the most of your albums by others. Those by the same artist do not count, or it would mostly be a member of the band.
- **"Various"** is never a first artist.
- **Closest to** is an album that was there earlier. When a load found none that is close, there is no sentence: that was so for 5 of 118 albums.
- **Another pressing** of an album you have is not new ([D4](../decisions.md#d4)), and is not here.
- **A day with twenty records or more** is entering a collection, not buying, as in [how the collection grew](growth.md). Those are left out.
- **The cover and the title** open the record, and a name opens that artist or person.
- **Nothing in thirty days**: the part is not there.
- **While you search**, it makes way for what is found, as the rest of **Home**.
- **It is below the universe**, above [the record you may have forgotten](forgotten-record.md): first what is new, then what is old.

## Not included

- **What a load changed otherwise**, such as new releases of your artists, or another value.
- **The same in the message at the end of a load.** That message goes through a service of others, and says no more than how the load ended.
- **What you sold**, as Discogs does not list it any more.

## Done when

- [x] **Home** shows the newest albums, each with the first sentence that is true, by the rules above, checked by a test
- [x] Another pressing, and a day with twenty records or more, are not in it, checked by a test
- [x] Without a new album in thirty days the part is not there, checked by a test
- [x] **More of what came in** works without JavaScript too
- [x] It works with the keyboard and on a screen of 360 pixels wide
- [x] The user guide describes it

## How it could be built {#how}

- **No new load is needed.** What is closest comes from what [the universe](universe.md) uses.
- **[Your year in records](year-in-records.md) needs the same**: what an album brought, compared with everything before it. It is one piece of code for both, and this feature is the smaller one to begin with.

| Tried on the last 119 albums of a collection of 1,412 | Albums |
| ----------------------------------------------------- | ------ |
| The first by an artist | 52 |
| With a new style | 4 |
| With someone known from albums by others | 73 |
| None of these, so what it is closest to | 24 |

An album can count for more than one. Who plays was picked by a rough list of roles, so the third number will differ a little. In 2025 and 2026 between 1 and 17 records came in within thirty days, mostly about seven.
