---
icon: lucide/disc
---

# The page of a label

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.13.0](../changelog.md#v0130) | Released | [#307](https://github.com/mark-me/groove-atlas/issues/307) | [User guide](../../user/collection.md#label) · [A new page for a record](record-page.md) · [A new page for an artist](artist-page.md) · [The people behind your records](people.md) |

## Why

The page of a record named its label, and stopped there. Yet a label is often why records belong together: the same studio, the same people behind the desk, the same hand in the covers. In one collection the engineer Rudy Van Gelder is on 33 albums of Blue Note, and the designer Reid Miles on 28. Nothing in the app said so.

## What you see

The label on the page of a record is a link to its own page:

- **At the top**: the name, how many albums of it you have, by how many artists, and from which year to which.
- **Who made its sound and its look**: the people who did the most for its albums without playing on them, with what they did: the engineer, the photographer, who made the covers.
- **Its house players**: who plays on the most of its albums that are not their own, with the covers of those.
- **Through the years**: its albums in the order of the music, with their covers and catalogue numbers.
- **Neighbours**: the other labels in your collection that share the most artists with it.

Searching on **Home** finds labels too.

## Rules

- **Only your own albums count.** The page is about the label in your collection, not all it ever released.
- **An album counts once**, whichever pressings you have ([D4](../decisions.md#d4)).
- **A label is what the pressing says.** A reissue is with the label that reissued it, so an album can be with two labels.
- **People behind the desk do not become ties.** They are named here, and [D5](../decisions.md#d5) stays as it is: only playing ties people together elsewhere in the app.
- **A part needs something to say**: people and players from two albums on, neighbours from two shared artists on. What has nothing is left out.
- **Two labels on one record** share its artist without any more to it, such as Blue Note and the company that owns it. So an artist counts for neighbours only with an album on one of the two that is not on the other.
- **Sound and look** are producing, recording, mixing, mastering and cutting, and photography, design and artwork. Not writing, liner notes, assisting or managing.
- **One catalogue number**: Discogs often has four for a record, one per edition and a barcode. The page has the first.
- **One album of a label**: the page has only the album and a link to the label at Discogs.
- **A number behind the name** at Discogs, as in "Goliath Records (7)", is left out, as with artists.
- **"Not On Label"**, with or without a name behind it, is no label, and has no page.
- **As with a person**, a name leads to their page when they have one.

## Not included

- **A page with all labels**, or a tab for them: in one collection of 1,483 records there are 555, and 336 of those have one album. You get to a label from a record or by searching.
- **What the label released that you do not have.** It takes a load of its own, and is for later.
- **Which labels belong to the same company.**
