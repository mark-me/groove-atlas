---
icon: lucide/play
---

# Play

**What shall I play?** All of **Play** is about records you have. It does not play them: that is up to you and your turntable. It has five tabs:

- **[An evening](#evening)** goes from one artist to another, or has [your own sets](#sets).
- **[How long?](#how-long)** finds a record for the time you have.
- **[Songs](#songs)** has the songs you have by more than one artist.
- **[A trip through time](#trip)** has one record for each year of your music.
- **[Guess the record](#guess)** is a game for when there are guests.

With few records, a time or a trip cannot always be made. Then that tab is not there. Without an evening from one artist to another, its tab has only your sets.

## 🌙 An evening of records {#evening}

Choose the artist to start with and the one to end with, and the tab **An evening** has the records from one to the other. All are from your own shelf.

![Seven covers in a row, from an album by Miles Davis to one by Portishead, and above each what it has of the one before](../images/screens/evening.webp){ .screenshot loading=lazy }

- **Each has something of the one before**: someone who is on both, or else a style they share, as with [close to it](collection.md#close).
- **No artist is there twice**, also not under another name or a group named after them. Albums by various artists are not in it.
- **Seven records**, about five hours. When that does not work it takes five, six, eight or nine.
- **No evening?** Often nothing else of yours is close to the records of one of the two. Choose someone else.
- **Before you choose**, it has the evening of today, between two artists you have many albums of.
- **Keep it**: the address has the two artists, and gives the same evening until a load.

## 🎛️ Your sets {#sets}

**Your sets**, at the top of **An evening**, are evenings behind your own turntable, track by track. The app makes the list; you play the records.

![A set of five tracks, each with its cover and when it begins, and between them what ties their records. Next to it is the search for a track](../images/screens/set.webp){ .screenshot loading=lazy }

- **Add a track** by looking for it in the set, or with **Add to a set** on the page of a record.
- **The order is yours**: drag a track by the dots in front of it, or choose **Earlier** or **Later**. **Change** puts another track in its place.
- **Records you do not have** can be in it when you turn on **Also records I do not have**. They are marked **to find**.
- **At the turntable** is the list for the evening itself, large, with the records to take from your shelf. Tick off what you have played. The ticks are gone when you close the page.

Your sets are in [`sets.yml`](installation.md#storage), next to your collection. A load leaves them alone.

### What a set says {#set-says}

- **When it ends** follows from when it starts. A time with "±" is about right: of some tracks only the length of a video is known, and without any a track counts as four minutes.
- **Between two tracks** is what ties their records, such as "Wilbur Ware plays bass on both". Discogs seldom says who is on one track.
- **Something in between** looks for records of yours that are tied to both.

## ⏱️ How long do you have? {#how-long}

The tab **How long?** gives three of your records that fit the time there is: one side, half an hour, three quarters, an hour, or an hour and a quarter. **Three others** gives three more.

![Three covers, each with how many minutes the record takes](../images/screens/how-long.webp){ .screenshot loading=lazy }

- **It fits** when it is at most five minutes shorter, and never longer. The time is that of the music, without turning the record.
- **One side** is up to twenty minutes, and says which side to play.
- **Your own pressing counts**, as one with extra tracks takes longer.
- **Only with every length**: the page says of how many albums Discogs does not have that. Those are not in it.
- **A time that nothing fits** is not there to choose.

## 🎵 Songs {#songs}

The tab **Songs** has the songs you have by more than one artist, those by the most artists first. Type a part of a title to find one. On [the page of a record](collection.md#record), **on 19 more** behind a track says on how many of your albums by others that song is too, and leads to its page.

It comes with a load: until the first one after an update to this version, the tab says so.

### The page of a song {#song}

Your versions from old to new, each with its artist, its place on the record and its video when there is one.

![The page of My Funny Valentine: who wrote it, and below that your albums that have it from old to new, each with its year, artist and place on the record](../images/screens/song.webp){ .screenshot loading=lazy }

- **The same song** has the same title and a writer in common. Two songs with one title have a page each.
- **The title** leaves out what is in brackets, such as "(Live)". Capitals, accents and signs do not matter.
- **The same title** has the versions of which Discogs does not say who wrote them.
- **The year** is that of the album, which can be long after the recording.
- **An album is there once**, whatever pressings you have. Records by various artists are not in it.

## 🚀 A trip through time {#trip}

One record for each year of your music, from the oldest to the newest. **Years** leads to it too.

![A trip through time: the year in large type with its record and the buttons On to the next year and Another one, and below it a shelf with a row of covers for each decade](../images/screens/trip.webp){ .screenshot loading=lazy }

- **On to** goes to the next year when you want to. **Another one** shows another record of this year, for now only.
- **The shelf** has a place for each year: those behind you bright, those to come dim. Choose one to go there.
- **Which record**: one pressed in the year itself goes first, then the one that most people at Discogs have. No artist is there twice, as far as that works.
- **Where you are is kept** in [`trip.yml`](installation.md#storage), and nothing else: not what you played, nor when. Without JavaScript only the address has it.
- **On your way**, [the first page](home.md) has a card with your year.
- **With fewer than ten years** of music there is no trip.

## 🎲 Guess the record {#guess}

A game with your own records, for when there are guests. It can be read from the couch too, on a television.

![A blurred cover, and next to it four records to choose from, with the buttons Make it sharper and Next one](../images/screens/guess.webp){ .screenshot loading=lazy }

- **Which record is this?** shows a blurred cover and four records. You get four points when you know it at once, and one less for each **Make it sharper**. The covers are of the 300 of your albums that the most people at Discogs have.
- **Who plays on both?** shows two records and four people. One plays on both, the others on one. It is never the artist or a member of the band. A right answer is one point. After it you see what each of the four plays, and on which of the two. Where Discogs does not say, it is only that they play.

**Next one** goes on, and no question comes back until you have had them all. The score begins again when you leave the page or choose the other kind.

With records by fewer than four artists there is no game.
