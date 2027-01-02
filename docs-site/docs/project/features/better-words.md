---
icon: lucide/message-circle
---

# Better words on the way

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.25.0](../changelog.md#v0250) | Released | [#515](https://github.com/mark-me/groove-atlas/issues/515) | [Explore from your own records](explorer.md) · [The road travelled](road-travelled.md) · [Galactic Groove](galactic-groove.md) |

## Why

The explorer says why you are where you are, and that is what you learn from it. But of 887 ways from 180 albums in one collection, 69% say that someone "is in the credits of" a record. What for, it does not say. A band is told of as if it were a person, and who goes their own way always reads the same "You chose".

## What they are credited for {#credits}

**On the way** the sentence says who it is, by what they do on your records:

| Now | Then |
| --- | ---- |
| Antonio Carlos Jobim is in the credits of records by Françoise Hardy and by Martirio | Antonio Carlos Jobim, who wrote songs on your records, is also named on one by Martirio |
| Jimmy Johnson is in the credits of a record by J.J. Cale | Jimmy Johnson, who plays guitar on your records, is also named on one by J.J. Cale |

**After landing** it says what they did there, when Discogs tells:

> Lester Young wrote “Lester Leaps In”, which is on this record

- **It says only what is known.** What someone does on your records is no proof of what they did on another, so the sentence keeps the two apart.
- **What they did the most** on your albums counts: an instrument or a voice first, then producing, then writing. Who did none of these on yours has the sentence "is named on a record by …".
- **No question more.** On landing the app asks Discogs for the album already, for its videos, and the credits of the tracks are in that answer. Tried on 15 albums: for 13 of 20 people the answer had it, and most of those wrote a song. A second question for each album made it 15, which is not worth it.
- **With a track** the sentence names the first one. With more than one: "wrote “Misty” and 2 more on this record".
- **The logbook gets it too**, as what they `did`. Without an answer, or when the sound is on **Quiet** and nothing is asked, the sentence of the way stays.
- **Your own records** are told of as now: of those the app knows what each did.

## A band is not a person {#groups}

| Now | Then |
| --- | ---- |
| Sebadoh wrote a song on a record by Bettie Serveert | A song by Sebadoh is on a record by Bettie Serveert |
| Gene Vincent & His Blue Caps has a track on … | Gene Vincent & His Blue Caps have a track on … |
| Fats Waller is in the credits of a record by Jelly Roll Morton, and made this one | Fats Waller is named on a record by Jelly Roll Morton. This one is their own |

- **A group** is who has members at Discogs, or whose name says it: "The Hollies", "… & His Orchestra", "… Quartet". In one collection Discogs has the members of 325 of the 735 artists.
- **A group named in one word of its kind stays one**: "The Dave Brubeck Quartet has". Others with "The …s" or "& His …s" are many: "have".
- **"Their own"** is for everybody: the app does not know who is a he or a she, and does not guess.

## Your own way {#own-way}

Some moments have no reason to tell. Those get a line with a wink, in large letters during the flight, and below it always what happened: "You chose Karen Dalton yourself".

| Moment | Lines |
| ------ | ----- |
| **You chose a star yourself**, plain | Going off the beaten path · No map for this one · A leap in the dark · Just because you can · Off the charts · Following your nose · Nobody told you to go here · Uncharted, and why not · You had a hunch |
| The same, with a reference | Look behind you, a three-headed monkey! (Monkey Island) · Second star to the right, and straight on till morning (Peter Pan) · Space is the place (Sun Ra) · Set the controls for the heart of the sun (Pink Floyd) · And now for something completely different (Monty Python) · Where you're going, you don't need roads (Back to the Future) · We're not in Kansas anymore (The Wizard of Oz) · Curiouser and curiouser (Alice in Wonderland) · Don't panic (The Hitchhiker's Guide to the Galaxy) · Here be dragons (old sea charts) |
| **You go back** | Back to familiar ground · Once more, with feeling · You left something here · There and back again (The Hobbit) · I'll be back (The Terminator) · Play it again, Sam (nearly Casablanca) |
| **An unknown signal** | Take me to your leader |

- **Where it is from is not in the app.** The line below says what happened, so nobody misses anything.
- **About half of the time a reference**, and never the same line twice in a row.
- **The line belongs to the stop**: the logbook and the road travelled show the same one later.
- **Reasons stay plain.** What ties two records is what you learn here, and a joke would be in the way.
- **For an unknown signal** the line is there only until you arrive. Then it says who it is and why, as now.
- **For a screen reader** the plain sentence comes first.

## Small things {#small}

- **The label has no number**: "the label Joker", and not "Joker (2)".
- **No way by a whole company.** "Both have a record on the label Universal Music Group International" says nothing. Names with "Group International", "Music Group" or "Records Inc." that are a company and no label are left out, by a short list.

## Not included

- **Wikidata or another source** for what someone is known for.
- **Jokes that change with the artist**, such as one for Pink Floyd alone.
- **A switch to turn the lines off.** The plain sentence is always there.

## Done when

- [x] On the way, the sentence says what someone did on your records, and not that they did it on the other one too, checked by a test
- [x] After landing it says what they did there when the answer of Discogs has it, with no question more than now, checked by a test
- [x] The logbook keeps that, and a journey of before can still be read, checked by a test
- [x] Without an answer the sentence of before stays, checked by a test
- [x] A group is spoken of as a group, also when only Discogs says that it is one, checked by a test
- [x] No number of Discogs is in a sentence, and no way goes by a label of a whole company, checked by a test
- [x] A star you chose yourself, a way back and an unknown signal have a line of the lists, never the same twice in a row, and the plain sentence below it, checked by a test
- [x] The logbook shows the same line again, also after a load and on another device, checked by a test
- [x] The user guide says what the explorer does and does not know of a credit

## How it is built {#how}

- **`analytics/credited.py`** says what someone did the most, by the roles of Discogs: on your records for `Ways.known_for`, and on one album for the answer of Discogs.
- **The tie** has that as `known_for`, and has `is_group` for a group. `analytics/reasons.py` makes the sentences of it.
- **After landing** the stop is written again when Discogs answered later. It is the same stop, with in its tie what someone did `there`. Nothing more is asked.
- **The lines** are in `analytics/own_way.py`. The page has the next one ready for each moment, and the stop keeps its short name as `line`.

The [developer guide](../../developer/web-app.md) has the rest.
