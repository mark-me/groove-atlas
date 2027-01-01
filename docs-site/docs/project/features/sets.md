---
icon: lucide/list-music
---

# Sets, and the turntable

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.21.0](../roadmap.md#v0210) | Planned | [#428](https://github.com/mark-me/groove-atlas/issues/428) | [An evening of records](an-evening.md) · [The menu gets a part for playing](play.md) · [Explore from your own records](explorer.md) · [In the shop](in-the-shop.md) · [D1](../decisions.md#d1) · [D2](../decisions.md#d2) |

## Why

Some evenings you are the DJ: one track of this record, two of that one, each leading to the next. What fits after what is in your head, and on a piece of paper next to the turntable. The app knows who is on your records, how long the tracks are and on which side they are, and can make that piece of paper for you.

[An evening](an-evening.md) is something else: there the app chooses seven whole records between two artists. Here you choose, track by track.

## What you see

On **An evening**, next to the ways the app chooses for you: **Your sets**. Each is a list of tracks with a name, and you have as many as you like.

![A set of five tracks with the time each begins, what ties each to the one before, such as "Wynton Kelly plays piano on both", and next to it the search for a track](../../images/sketches/sets.webp){ loading=lazy }

Each track has its record, its side and when it begins. Between two tracks is what ties their records. You drag a track to another place, change it for another one, or ask for **Something in between**.

**Add to a set** is on the page of each record. It shows the tracks, and which set it goes in:

![The window Add to a set: the tracks of Kind Of Blue with their sides and lengths, one of them chosen, a link to another record with Miles Davis, and the set it goes in](../../images/sketches/sets-window.webp){ loading=lazy }

**At the turntable** is the list for the evening itself, large enough to read from a few steps away, and below it the records to take from your shelf:

![The same set at the turntable: large, with the time, the track, the artist, the side and the record, and the first track ticked off](../../images/sketches/sets-turntable.webp){ loading=lazy }

On a phone:

![A set on a phone, with the buttons Earlier, Later, Change and Take out below each track](../../images/sketches/sets-phone.webp){ loading=lazy width=300 }

The pictures are of a working trial with a real collection, before the menu of v0.20.0. The covers are blurred.

## Rules

### What goes in a set

- **Your own records, unless you choose otherwise.** An album you miss has **Add to a set** too. The window then says that you do not have it, and puts it in only when you tick that this is fine. From then on the set takes others without asking, and **Also records I do not have** is on. What is in it stays when you turn that off.
- **A record you do not have is marked "to find"**, also one that has left your collection since.
- **The same track goes in a set once.** The window says when it is in there already. In another set it can be again.
- **Of an album with several pressings**, the search takes the one to play from: vinyl first, then the one with every length, then the one you had first. On the page of a record it is that pressing.
- **A line without a position is a heading**, and no track, unless none has one.

### Choosing a track

- **The search in a set** goes by title, record and artist together, in any order and without accents: "glory portishead" finds it. At most twelve tracks and eight records, and it says how many more there are. What you choose opens in the window, with that track chosen.
- **The window** has every track of the record, and under **Another record with** the artist your other records by them, and below those the ones they play on.
- **It goes in the set that changed last**, and comes last in it. The window lets you choose another set, or a new one. Without any set it makes the first.
- **On the page of a set the window closes** after that, and the set shows the track. On the page of a record it says what it did, with the way to the set.
- **Change** opens the same window for a track that is in it. The new one takes its place.

### The order and the times

- **The order is yours.** Drag a track by the dots in front of it, with the mouse, a pen or a finger, or use **Earlier** and **Later**.
- **When each track begins** follows from when the set starts, 20:00 until you choose a time, and from the lengths. Past midnight it goes on at 00:00.
- **A length with "±"** is that of the video of that track, for when Discogs has none. Without either a track counts as four minutes, and the set says of how many that is so. From such a track on the times have "±" too, and the set "ends around".
- **The time is that of the music.** Changing the record is not in it.

### What ties two tracks

It is a tie of their records, as Discogs seldom says who is on one track. The first of these that fits is shown, and only that one:

| | Says |
| --- | ---- |
| The same record | "The same record" |
| The same artist | "Both by Miles Davis" |
| Someone who was in both bands, or is the one and was in the other | "Neil Young has been in both" |
| Someone who plays or sings on both | "Wynton Kelly plays piano on both", "… sings on both" |
| Someone else who is on both, such as a producer | "Brian Eno is on both" |
| The same song, with a writer that is known | "Both have the song “Summertime”" |
| The same studio | "Both recorded at Van Gelder Studio" |
| The same label, with at most twelve of your albums | "Both on Blue Note" |
| None of these | "No known tie" |

- **With several people** it names the artist of one of the two records first, and otherwise the one who is on the fewest of your records: that says the most.
- **"No known tie" is no warning.** A leap can be good.
- **Of a record that is not yours** only the artist counts.
- **Something in between** gives at most four of your records that are tied to both sides, the closest first, each by another artist and none by those two. Without one it says so.

### At the turntable

- **Only the list**, without the menu: the time, the track, the artist, the side and the record. Below it the records **From your shelf** by artist, each once, and those **To find first**.
- **Tick off what you have played.** The ticks are for that evening, and are gone when you close the page: the app does not keep what you play.
- **You can print it, and copy it as text.** The button to copy is there only when the browser allows it, which takes https.
- **The screen stays on** where the browser can do that, which takes https as well.

### What stays

- **Your sets are in `sets.yml`**, next to the database, as with [Not for me](not-for-me.md). A load and an update leave it alone, and it is the same on each device.
- **A set keeps what it says of each track**, so it can still be read when the record has left your collection.
- **A set is called after the day** until you give it a name: "Evening of 1 January", and a second one "Evening of 1 January (2)". An empty name leaves the old one.
- **Deleting a set** with tracks asks first.
- **Two windows open at the same time** do not undo each other's work: each change is one track, by a number of its own. What is gone in the other window says so.

## Not included

- **Playing a set in the app.** The records are yours to play.
- **Mixing**: Discogs has no tempo and no key. The app says why two tracks belong together, and not whether they fit in the mix. That ear is yours.
- **Blocks**, such as warming up and dancing.
- **A tie by style.** "Both Jazz" says nothing in a collection of jazz.
- **Turning [an evening](an-evening.md) into a set**: that is of whole records.
- **Putting what is to find on the list of [In the shop](in-the-shop.md) by itself.** The page of the album has a button for that.
- **The map with the line of a set**, and adding from what you hear on a flight. Those come with [The road travelled](road-travelled.md#sets).
- **Changing a set without JavaScript.** You can read one, and the turntable, without it.

## Done when

- [ ] A first track makes a set, and the next one goes in the set that changed last, checked by a test
- [ ] The times add up, also past midnight and with lengths that are not known, checked by a test
- [ ] Each kind of tie gives its sentence of [the table](#what-ties-two-tracks), the first that fits, checked by a test
- [ ] Changing a track keeps its place, and the same track goes in once, checked by a test
- [ ] A record that is not yours goes in only after you allow it, checked by a test
- [ ] A set is there after a load, also when a record in it has left the collection, checked by a test
- [ ] A file that cannot be read is left as it is, and the page says why, checked by a test
- [ ] Every set and the turntable are reached from the menu, also with too few records for **An evening**, checked by a test
- [ ] Dragging works with the mouse and with a finger
- [ ] It works with the keyboard, the focus stays where you were after each change, and it fits a screen of 360 pixels wide
- [ ] The user guide and the developer guide describe it

## How it could be built {#how}

There is a working version of all of this, with tests, both guides and no new library, made on the main branch of 1 January 2027. It is not in this repository: the owner has it, as a patch. Start from that, as what is left is to fit it to what v0.20.0 changed. Without it, this section says how it is made. It is one pull request, as the parts are of little use without each other.

### The parts

| Part | Does |
| ---- | ---- |
| `app_explorer/sets.py` | Reads and changes `sets.yml`, with `Choices` of `choices.py`. Knows nothing of the collection |
| `app_explorer/analytics/sets.py` | The times, the ties, the search and what fits in between. Reads only |
| `app_explorer/sets_page.py` | The routes, as a blueprint |
| `templates/sets/`, `static/sets.js`, `static/css/sets.css` | The pages, the window, dragging and the turntable |

| Route | Does |
| ----- | ---- |
| `/sets` | The list. With POST a new set |
| `/set/<id>`, `/set/<id>/turntable` | A set, and the same for next to the turntable |
| `/set/<id>/about`, `move`, `take_out`, `delete` | A POST that changes it, and answers with the set as it is then |
| `/set/<id>/between/<key>` | HTMX: what is tied to this track and to the one before |
| `/set_find` | HTMX: the tracks and records with `q=` |
| `/set_track` | HTMX: the window for a record, by `type` and `id`. With POST it adds the track, `before` another or `instead_of` one |

### The file

```yaml
- id: 1
  name: A Friday in January
  starts: '20:30'
  others: false
  tracks:
    - key: 1
      type: release
      id: 2506823
      title: So What
      position: A1
      seconds: 562
      is_estimate: false
      record: Kind Of Blue
      by: Miles Davis
```

The set that changed last is at the end, so "the last one" needs no date. `key` is the number of a track within its set, and stays the same when it moves or is changed. `type` is `master` for an album you miss, as in the other files.

### With the menu of v0.20.0

- **Your sets is a choice in the tab An evening**, which is then in **Play**. No sixth tab: five is the most.
- **The choices in An evening** are then **From one to another** and **Your sets**. **By the time you have** is the tab **How long?** by then, which has no sets.
- **The tab An evening is always there** from now on. With too few records for an evening it opens **Your sets**, and the page that said there were too few goes. What [An evening](an-evening.md) says of the tab changes with it.

### What to look out for

- **A button takes over `hx-select` and `hx-swap` of what is around it.** The part with the set has both, so **Something in between** replaced the wrong thing and then showed nothing. `hx-disinherit="*"` on that part prevents it.
- **YAML reads `20:30` without quotes as a number**, 1230. Someone who changes the file by hand gets the right time all the same.
- **`clip-path` also cuts off where you can take hold.** The dots to drag by are small, and their place has to be 44 pixels high.
- **After a change the button you pressed is a new one.** Give that the focus; after **Take out** the track that came in its place, and at an end of the list the other of **Earlier** and **Later**.
- **`touch-action: none` only on the dots**, or the page does not scroll with a finger on a track.
- **A video of under 50 seconds or over 25 minutes** is not of one track, and gives no length.
- **A title alone is no tie**: two songs can have the same one. Only songs with a known writer count, as on [Songs](same-song.md).

| Tried on 1,412 albums | |
| --------------------- | --- |
| Tracks | 17,440 |
| To read all that is needed, once after a start or a load | 1.8 seconds |
| Something in between, per pair | 0.02 seconds |
| Found for pairs of records at random | 4 of 30 |

Two records you put after each other yourself are closer than two at random, so there it finds more often.
