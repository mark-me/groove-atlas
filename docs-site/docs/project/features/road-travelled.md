---
icon: lucide/route
---

# The road travelled

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.23.0](../roadmap.md#v0230) | Done | [#433](https://github.com/mark-me/groove-atlas/issues/433) | [Explore from your own records](explorer.md) · [Sets, and the turntable](sets.md) |

## Why

After a few journeys through [the explorer](explorer.md) you want to know where you have been, and how one thing led to another. A list of stops says what you saw, not how it hangs together. And a journey is worth more when something comes of it: an artist you were looking for, or an evening with the records you came by.

## What you see

- **The road travelled** shows your whole journey from a distance: a red line through the universe, along every star you were at, and next to it the logbook with the same stops as a list. Look around in it, go back to one of them, or go on where you were.
- **Set a course** finds a way to an artist you name. You do not need one: you can also just travel.
- **Add to a set** puts a track in one of [your sets](sets.md) on your way, also the one you hear.

![The road travelled: a red line through the dimmed universe along the sixteen stars of a journey, with their names, the present star in yellow, and a panel with Go on, Earlier and Later above the logbook](../../images/sketches/explorer-road.webp){ loading=lazy }

![A set: six tracks in a list with what ties them, the time it starts and ends, and a violet line through the universe along their artists](../../images/sketches/explorer-set.webp){ loading=lazy }

![The window of Add to set: Which track is it, the tracks of Kind Of Blue with So What chosen, and a link to another record by Miles Davis](../../images/sketches/explorer-track.webp){ loading=lazy }

The pictures are of the trial with a real collection, and the covers are blurred.

## Rules

### The road {#the-road}

- **It is the map and the logbook in one.** The list has every stop, the last one first, with why you went there and what you look for since. Above it is how many stars you were at, how many of them outside your collection, and how many records you kept.
- **The list and the map go together.** Choosing a line shows its star on the map, and choosing a star marks its line in the list. The line to that stop and the one from it turn yellow.
- **A star you were at more than once** stands for the last time: that line is marked, and the star says how often you were there. Each line in the list is its own visit, and **Earlier** and **Later** go on from that one.
- **The whole road fits in view.** The ship moves back to the side from which it is largest, next to the panel.
- **Only where you were is bright**, with its name; the star you are at now is yellow. All others step back, but stay: you see where in the universe you were, and where not yet.
- **A whole line is a way you took, a dotted one a course you set yourself**, also when you went back. The last 25 flights are the brightest. On a long journey the older ones are only a trace, or the middle becomes one white spot. Where you began anew, there is no line.
- **Choosing a star says why you went there** and on which album you were, with **Fly** to go back to it. You land on that same album, and it is a flight as any other.
- **Earlier** and **Later** follow the road stop by stop.
- **Go on** brings you back to what you left: the same star, album, ways and view. The button itself and Escape do the same. Looking at the road changes nothing in the journey, and the music plays on.
- **Begin a new log** is at the end of the list, and asks first. What you look for stays.
- **On a phone** the map is above and the list below it.
- **It is there from the second star on.**

### A course

- **It goes along people and albums**, as every way does, and names how many jumps it takes.
- **The next step of it is one of the ways**, marked "On your course". You can take another: the course is then worked out again from where you are.
- **Without a known way** it says so.
- **Arriving says in how many jumps** you made it. You can drop a course at any time.

### Sets on your way {#sets}

A journey is a story of one record leading to the next, and so is an evening as a DJ. [Sets, and the turntable](sets.md) are a part of the app by themselves, planned before the explorer. That page has the rules: what goes in a set, the order, the times, the ties, and the list at the turntable. On your way this comes with it:

- **Add to a set**, on the album you are at, shows its tracks with side and length. The one you hear says so.
- **Add to set**, at the sound, starts from what you hear. That is often a track of another record than the one you are at, and it goes in with that record.
- **Add to set asks which track it is**, as a video is only a hint: its title is free text, and Discogs does not say which track it belongs to. The window shows the tracks of the record, with the one that the title names chosen already. When it is not clear which one that is, nothing is chosen and the window says so. The last option is to use the name of the video, for a track that is not on your pressing.
- **A record you do not have** you travel to, and add there.
- **The map shows the set as a violet line**, whole where there is a tie and dotted where there is none. Everything of [the road](#the-road) works there too, also going on where you were.
- **Sets stay** when you begin a new log.

## Not included

- **Sending a journey to someone.**
- **Several logbooks at a time.**

## What was tried, and did not stay {#tried}

| Tried | Why not |
| ----- | ------- |
| A logbook apart from the map | Twice the same journey, and a button more |
| Adding what you hear to a set at once | The title of a video is not always that of a track, so the wrong name went in and could not be changed |

## Done when

- [x] After the road travelled, **Go on** gives the same star, album, ways and view as before, and nothing is added to the logbook
- [x] The whole road is in view, on a wide screen and on a phone, also with 300 stops
- [x] Choosing a stop in the list and on the map gives the same, and its line is in view
- [x] **Add to set** chooses the right track for titles with the artist, a year or "Official Audio" in them, and none for a title that names no track or more than one, checked by a test
- [x] A course leads to its goal when there is a way, and says so when there is none, checked by a test
- [x] A record that is not yours goes in a set only after you allow it, as in [Sets](sets.md), checked by a test
- [x] Everything can be done with the keyboard, and it works on a screen of 360 pixels wide
- [x] The user guide describes it

## How it is built {#how}

### The road on the map

- **Each stop has its album**, and whether the way was chosen or not. The line and the way back both need it.
- **A line in WebGL is one pixel wide.** The trial drew the road five times, a pixel apart. In the app each line is two triangles, so it is as wide at each distance.
- **The side to look from**: of 48 directions the app works out how far the ship has to go back for all stops to fit, and takes the nearest. It turns only for one that is clearly better.
- **Nothing lies over the line.** It gets the room between the sound and the list, or that above the sound when that is more.
- **With the sky the logbook is next to the map alone**, from the second star on. Without it, it is below the ways as before.

### Finding a course

- **A course** goes along people and albums, where a person on many records costs more than one on few. Without that, each course goes by way of Bob Dylan. Albums with more than twelve of your artists do not count, other than the one of the goal.

In the app igraph finds it in 0.04 seconds, and 0.12 at most, with 132,000 artists and 60 courses tried. The graph is made in 0.2 seconds, once after each load. Most are of two jumps, and the longest of these was of four.

- **The course has the first of the five ways**, so there are still five.

### The sets

[Sets](sets.md#how) has how they are built. What the explorer adds:

- **Of a record you do not have** the tracks are in the same answer of Discogs as its videos, so it is no question more.
- **Which track a video is**: compare both titles with `compare.py`, without capitals, accents and signs, and look for the title of the track as whole words in that of the video. Take the name of the artist out once before that, or "Black Sabbath - N.I.B." chooses the track "Black Sabbath". Look for the longest first and take out what was found, or "Flamenco Sketches" fits as well in "Flamenco Sketches (Alternate Take)". The track named after the record gives way to another that fits. Choose one only when exactly one is left, and none for a full album. Leave out the option with the name of the video itself: it always fits best.
