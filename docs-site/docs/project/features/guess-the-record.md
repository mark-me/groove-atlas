---
icon: lucide/circle-help
---

# Guess the record

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.20.0](../roadmap.md#v0200) | Done | [#400](https://github.com/mark-me/groove-atlas/issues/400) | [Watch on a television](television.md) · [The people behind your records](people.md) · [The menu gets a part for playing](play.md) · [D5](../decisions.md#d5) |

## Why

A collection is something to share, and the app is mostly for one person. With guests, on the television, the covers are a game that everyone can join.

## What you see

**Guess the record**, under **Play**, with two kinds of questions:

- **Which record is this?** A cover, blurred until nothing can be seen in it, and four records to choose from. **Make it sharper** helps, and costs a point: four points for who knows it at once, one at the end.
- **Who plays on both?** Two covers, and four names. One of them plays on both records, the others on one.

After an answer you see which was right, and the cover as it is. **Next one** goes on, for as long as you like.

![A blurred cover with four records to choose from, the text Now worth 4 points, and the buttons Make it sharper and Next one](../../images/sketches/guess-the-record.webp){ loading=lazy }

![Two records next to each other, and four names to choose from under the question Who plays on both](../../images/sketches/guess-both.webp){ loading=lazy }

The pictures are mock-ups with a real collection. In the second one the covers are blurred for this page only.

## Rules

- **All of it is from your own collection.**
- **The covers** are of the 300 of your albums that the most people at Discogs have, so guests have a chance. With fewer albums, all of them.
- **The four records** are by four artists, and from about the same time: at most eight years apart from the right one. When there are not enough, the time is let go first. A record by nobody in particular, such as "Various", is not in it.
- **Who plays on both** is someone who plays, as [D5](../decisions.md#d5) means it, on two of your albums by different artists. Not the artist of one of them, nor a member of that band: that would be too easy.
- **The other three** each play on just one of the two, and belong to neither artist. Who is on more of your records goes first.
- **No question comes back** in one game until all have been there.
- **A right answer to Who plays on both is worth one point.** There is nothing to make sharper.
- **The other kind of question begins a new game**, with its own score.
- **The score is of this game only.** It is gone when you leave the page, and nothing is kept about who played.
- **The right answer is said in words** and marked, not in a colour alone.
- **The blur goes step by step** for who asked their device for less movement.
- **For who cannot see the cover** the first question is no game. A screen reader hears that, and is led to the second one.
- **With fewer than four artists** there is no game, and with no pair of records only the first kind.

## Not included

- **Playing against each other**, with names, turns or several devices.
- **Sound.** The app plays no music by itself, and the videos at Discogs show the title.
- **A clock.**

## Done when

- [x] Each question has one right answer, checked by a test
- [x] The four records are by four artists, checked by a test
- [x] Nobody but the right one plays on both, checked by a test
- [x] What is in the page does not give the answer away to who reads along, such as the text with the picture
- [x] It can be read and played on a television from the couch
- [x] It works with the keyboard, without JavaScript and on a screen of 360 pixels wide
- [x] The user guide describes it

## How it could be built {#how}

No new load is needed. `analytics/guess.py` makes the questions on the server. A game is a number, and that with the number of the question decides which one it is. So the address holds all of a game: the kind, the question, how sharp the cover is, the answer and the points. Nothing has to be kept, and it works without JavaScript. With it only the game on the page is replaced.

The blur is a filter in the browser, by the width of the picture, so a large screen does not show more of a cover than a small one. Who looks at the address of the picture in the code of the page can find the record. That is left so: it is a game for guests, not an exam.

On 1,412 albums a question **Who plays on both?** can be made of 586 people.
