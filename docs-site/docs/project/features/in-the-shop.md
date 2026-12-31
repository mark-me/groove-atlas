---
icon: lucide/shopping-bag
---

# In the shop

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.16.0](../roadmap.md#v0160) | Done | [#351](https://github.com/mark-me/groove-atlas/issues/351) | [Your wantlist in Discover](wantlist.md) · [A page for an album you miss](album-you-miss.md) · [Nearly complete](nearly-complete.md) · [D2](../decisions.md#d2) · [D4](../decisions.md#d4) |

## Why

You stand in a record shop with a record in one hand and your phone in the other. Do you have it already? If not, does it suit what you have? The search on **Home** only finds what you own, so nothing found can mean that you do not have it, or that you typed it wrong. And what you meant to look for is spread over **Discover**, the pages of artists and your wantlist at Discogs.

## What you see

A page **In the shop**, made for a phone held in one hand, with two parts:

- **Do I have it?** One field. While you type an artist or a title, the albums that fit appear below it, each with its answer: **You have it**, with which pressing, or **You do not have it**, with why it would suit you. Below an artist is what you miss of them, the best known first.
- **To look for**: your shopping list, by artist, in the order of the bins of a shop. An album comes on it with **Look for it**, a button with every album you miss.

![Two screens of a phone. The first has a search for Tom Waits with below it albums, each with You have it or You do not have it. The second is a list of albums to look for, below the letters of the bins, with a button Found it](../../images/sketches/in-the-shop.webp){ loading=lazy }

The picture is a mock-up with a real collection and a made-up shopping list, and its covers are blurred.

## Rules

### Do I have it?

- **Both are searched**: your albums, and those you miss of your artists. What you have is always first.
- **Any version counts as having it** ([D4](../decisions.md#d4)). The answer names the pressings you have, with their year, country and format, so you can decide for yourself about another one.
- **A list of answers**, each as large as the others. One large answer was the other variant, but for "Nirvana" or half a title there is seldom one right answer.
- **The answer is in words**, not in a colour alone.
- **Why it would suit you** is what the page of [an album you miss](album-you-miss.md) says: on your wantlist, how many albums you have by the artist, who on it you know. At most two reasons, as there is no time to read.
- **The same title by the same artist** can be at Discogs more than once, as a single or a special edition. Who has one of them gets **You have one by this name**, not **You do not have it**, and it is below the others. This was so for 25 of the 4,400 best known albums that one collection misses, "Cure For Pain" among them.
- **Nothing found** says what that means: it is not in your collection, and not by an artist of yours. The app knows no others, so it does not say more than that.
- **What you chose [Not for me](not-for-me.md) for** is found here, and says so. You asked for it by name.
- **As of the last load**: the page says of which day that is. What you bought since then is not in it.

### To look for

- **The list is of the app**, in a file `shopping.yml` next to the database, as with **Not for me**. A load and an update leave it alone. Nothing changes at Discogs ([D2](../decisions.md#d2)).
- **What is on your wantlist** is in the same list, with its mark: in a shop it does not matter where you wrote it down. It is taken off at Discogs, and the app says so.
- **Only mine** leaves the wantlist out, as a long one can crowd out the few albums you chose yourself.
- **In the order of the bins**: a person by the last word of their name, so Tom Waits is under W, and a group by its name without "The", with a letter above each. An artist without members at Discogs, and not marked as a group, is a person. A name with "The" in front is a group too. That goes wrong now and then, as Discogs does not say what a last name is. "Various" is at the end.
- **With the covers**, as a cover is recognised sooner in a bin than a title.
- **What you chose Not for me for** is not on it, also when it is on your wantlist.
- **Found it** takes an album off the list, with **Undo**. After the next load an album that you have is off the list by itself.
- **Prices are not there.** What a shop asks depends on the pressing and its state, and the app knows neither.

### The page

- **It works with one thumb** on a screen of 360 pixels wide, and nothing important needs pointing.
- **It is a tab of Discover**. On a phone, **Home** has a button next to the search that leads to it.
- **It needs a connection** with your own server, as every page.

## Not included

- **Scanning a barcode.** A load does not keep barcodes, and one of a record you do not have would have to be asked of Discogs at that moment.
- **Looking up any record at Discogs**, by an artist you do not have.
- **Which shops there are**, and what they have.
- **A list to give to others**, for a birthday, was worked out and left out ([#355](https://github.com/mark-me/groove-atlas/issues/355)).
- **The list without a connection**, while many shops have poor reception. The app keeps no pages on the phone on purpose, as they would show an old collection after a load. The list, with its date above it, could be an exception later.

## Done when

- [x] The search finds what you have and what you miss, with the answer in words, by the rules above, checked by a test
- [x] Another pressing of an album you have says that you have it, and which, checked by a test
- [x] Another release with the title of an album you have does not say that you do not have it, checked by a test
- [x] An album goes on the list and off it, and is off it once it is in the collection, checked by a test
- [x] The list survives a load, checked by a test
- [x] The wantlist is in the list, and cannot be changed there, checked by a test
- [x] It works with one thumb on a screen of 360 pixels wide, with the keyboard, and without JavaScript
- [x] The user guide describes it

## How it is built {#how}

- **No new load is needed**: what you miss is in `artist_masters`, with how many people have it. Of an album on the wantlist by an artist who is not yours, the name is only there after the next load.
- **Searching while you type** has to work on a small server. One search through the 1.5 million rows took 0.7 seconds on one core, so what is searched is kept in memory instead: 55 MB for a collection of 1,483 records. The first search after a load takes about two seconds, the next ones a tenth of a second.
- **The file** uses `choices.py`, as `hidden.yml` and `labels.yml` do.

See [the developer guide](../../developer/web-app.md).
