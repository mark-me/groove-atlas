---
icon: lucide/sliders-horizontal
---

# The people behind the sound and the look

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.13.0](../roadmap.md#v0130) | Planned | [#314](https://github.com/mark-me/groove-atlas/issues/314) | [The page of a label](label-page.md) · [A new page for a person](person-page.md) · [A new page for a record](record-page.md) · [D5](../decisions.md#d5) |

## Why

Some people are all over a collection without playing a note. In one of 1,412 albums the engineer Rudy Van Gelder worked on 56, on 15 labels, and Kevin Gray cut 39. Francis Wolff photographed 34, and Reid Miles designed 32. The page of a label names them, and there it ends: their name leads nowhere, and the page of a record does not name them at all.

## What you see

**On the page of a record**, a part **Who made its sound and its look**: who produced, recorded, mixed, mastered and cut it, and who did the photography, the design and the artwork. Each name leads to the page of that person.

**The page of a person** gets a part **Behind the sound and the look**: the covers of your albums that they worked on without playing, in the order of the music, with what they did on each. Someone who never plays on your records now has a page too, with:

- **At the top**: the name, on how many of your albums they worked, what they mostly did, and between which years.
- **The covers**, as above.
- **For which labels**: the labels with the most of these albums, each with how many, and a link to its page.

**The page of an artist** gets the same part, when they did such work on albums of others: Mick Harvey as a producer, for one.

You also get there from the page of a label, where every name is now a link, and by searching on **Home** or **People**.

## Rules

- **It lists, it does not tie.** [D5](../decisions.md#d5) stays as it is: this work puts nobody in the network, in a scene or in a galaxy, and does not count for **Often together with**.
- **What counts as sound and look** is as on [the page of a label](label-page.md): not writing, liner notes, assisting or managing.
- **An album is in one part of the page.** Who plays on it has it under **On your albums by others**, with everything they did. Who does not play on it has it here. So albums that someone only produced move here.
- **Own albums are left out**: those under their own or another name, or of a group they are in.
- **An album counts once**, whichever pressings you have ([D4](../decisions.md#d4)). Who cut only one of the pressings is on the album.
- **The page of a record** names who made that pressing, as someone else can have cut another one.
- **One album is enough for a page**, as for who plays. **For which labels** needs two albums.
- **Searching on Home** finds the people without a page as an artist who are on two or more albums, whether they play or work behind the desk. With one album they are found by searching on **People**.
- **The list on People** stays about who plays, sings, arranges, conducts or produces.
- **No picture**: a load does not fetch one for who only did this work. Their page then has no picture at the top, instead of an empty face.
- **A studio** that Discogs has as an artist, such as one for design, counts as a person.
- **Nothing new is loaded.** What the last load stored is enough.

## Not included

- **A page or tab with all of them**: in the same collection 3,787 people did such work, 853 of them on two albums or more. You get to them from a record, a label or by searching.
- **Pictures of them**, which would take a request to Discogs for each.
- **What they made that you do not have.**
- **Who wrote the songs.**

## Done when

- [ ] A name on the page of a record and of a label leads to the page of that person, and from there to an album and a label
- [ ] Someone who only did this work has a page, checked by a test
- [ ] An album is in one part of the page of a person, and once with two pressings, checked by a test
- [ ] The network, the scenes and **Often together with** stay the same, checked by a test
- [ ] Searching on **Home** and **People** finds them, checked by a test
- [ ] It works with the keyboard and on a screen of 360 pixels wide
- [ ] The user guide describes it
