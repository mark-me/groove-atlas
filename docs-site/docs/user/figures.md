---
icon: lucide/chart-column
---

# Years, Value and Rare

**What does my collection say?** Next to **Artists** and **Records**, [**Collection**](collection.md) has three tabs with numbers: your collection through the years, what it is worth, and which records are rare.

## 📅 Years {#years}

Choose a year in one of the two pictures to see its records below it.

![The first picture of Years: a record with a ray for each year, the longest for the year with the most records](../images/screens/figures.webp){ .screenshot loading=lazy }

- **When your music is from**{ #music-from } is a record with a ray for each year, from the earliest at the top round with the clock. The longer the ray, the more of your albums have music from that year. The year with the most is marked, with its number. Point at a ray to read its year and number in the middle.
- **When you added them**{ #added } has a bar for each year in which you put records in your collection on Discogs.
- **Birthdays**{ #birthdays } has the albums of which the music turns 25, 50, 75 or 100 this year, the oldest first. A pressing from 2020 of an album from 1977 turns 50 in 2027. An album of which Discogs does not know the year of the music has no birthday. It lasts all year, as Discogs often knows no more than the year.
- **The music or Your pressings**{ #pressed } chooses which year the record is about. A reissue from 2020 of an album from 1971 is in 1971 with the first, and in 2020 with the second. The records below it follow.
- **The year of the music**: a reissue from 2020 of an album from 1971 counts as 1971. Where the app does not know that year, it takes the year of the pressing, and says for how many albums.
- **1971 · 2020 pressing** below a cover is music from 1971 on a record from 2020. With one year, both are the same, or Discogs knows only one.
- **The year of the pressing** is only there when Discogs knows it.
- **A record without a year** is not in the first picture. The line below it says how many there are, and opens them.
- **An album you have more than once** is [one album](collection.md#pressings) by the year of the music. By the year of the pressing, and by when you added them, each copy counts.
- **As a table** below each picture has the same numbers.

![A bar for each decade, in three parts: how many records are from the time itself, how many were pressed later, and of how many that is not known](../images/screens/reissues.webp){ .screenshot loading=lazy }

- **From the time itself, or later?**{ #reissues } has a bar for each decade of music: how many of your records were pressed in the year that music came out, how many later, and of how many Discogs does not know both years. The parts add up to the decade.
- **From the time itself** does not say that yours is the first pressing: a year can have more than one, and Discogs does not say which came first.

## 🚀 A trip through time {#trip}

One record for each year of your music, from the oldest to the newest. **Years** leads to it.

![A trip through time: the year in large type with its record and the buttons On to the next year and Another one, and below it a shelf with a row of covers for each decade](../images/screens/trip.webp){ .screenshot loading=lazy }

- **On to** goes to the next year when you want to. **Another one** shows another record of this year, for now only.
- **The shelf** has a place for each year: those behind you bright, those to come dim. Choose one to go there.
- **Which record**: one pressed in the year itself goes first, then the one that most people at Discogs have. No artist is there twice, as far as that works.
- **Where you are is kept** in [`trip.yml`](installation.md#storage), and nothing else: not what you played, nor when. Without JavaScript only the address has it.
- **On your way**, [the first page](home.md) has a card with your year.
- **With fewer than ten years** of music there is no trip.

## 🎁 Your year in records {#year-in-records}

![The top of the page of a year: how many albums came in, as a stack of small covers for each month](../images/screens/year.webp){ .screenshot loading=lazy }

**Look back on a year**, below the bars of **When you added them**, opens the story of a year. From 1 December until 31 January **Home** leads to it too. It has:

- **What came in**, as a stack of covers for each month.
- **Who and what was new**: the artists you had nothing by before that year, and the styles no album had. A group named after someone you had already is not new.
- **The galaxy that grew the most**: the one of [your universe](home.md#universe) that got a larger part of this year than of the year before.
- **The record that brought the most artists together.** Who plays on it, also plays on albums by those artists, and no earlier record of yours tied them to this one.
- **The oldest and the newest music**, by the year of the music.
- **Birthdays**: which of your albums turn 25, 50, 75 or 100 in the next year.

Good to know:

- **The dates are those at Discogs**: the day you added a record, which need not be the day you bought it.
- **The years in which you entered your collection** have no page, as those dates only say when you typed.
- **An album counts once**, by its first copy.
- **What you sold** is not in it, so an old year can change.
- **With fewer than five albums** the page only shows what came in. A part with nothing to tell is not there.

## 💶 Value {#value}

![The value of a collection at each load, as a wave that rises, with a line through the middle](../images/screens/value.webp){ .screenshot loading=lazy }

- **What is it worth?**{ #worth } has a bar for each load, from the lowest to the highest estimate of Discogs for your whole collection. The line goes through the middle ones. The sentence above it says what changed since the first load.
- **Point at a bar** to read its date, its amounts and how many records you had. See [how to read a picture](exploring.md#reading).
- **The line starts with the second load.** Until then you see only the amounts of now. To let it grow without thinking of it, let the app [load by itself](settings.md#schedule).
- **It is an estimate** in the currency of your Discogs account, not what you would get for your records. When that currency changes, the wave begins again, and says how many loads are left out.

![Stairs from the amount then to the amount now: up for what was bought and what rose, down for what fell and what left](../images/screens/changed.webp){ .screenshot loading=lazy }

- **What changed it?**{ #changed } goes from what your records were offered for then, to what they are offered for now. Each step is one cause: what you **bought**, what **rose**, what **fell**, what **left** your collection, and records that got their **first price**, as none was for sale before. The steps add up to the amount now.
- **Point at a step** to read how many records it has and which one did the most.
- **Choose the period** above it: since the last load, the last year, or since the first load.
- **These are other amounts than the estimate** of the wave: the lowest price that each record is offered for, whatever its condition, in the [currency](settings.md#currency) you chose. Of the last three prices the middle one counts, so one odd seller does not make a step.
- **What you bought** counts from its first price after that, as the app does not know what you paid.
- **It needs two loads** from version 0.6.0 on, as those keep which records you had.

![Balloons above and below a line: full ones for records that gained, empty ones for records that lost](../images/screens/balloons.webp){ .screenshot loading=lazy }

- **Do your purchases gain or lose?**{ #purchases } has a balloon for each record, from the first you added to the last. Above the line it is worth more than at the start, below it less, and then it is empty. The larger the balloon, the higher its price now.
- **Point at a balloon** to read its prices and when you added it, and choose it to open the record.
- **The start** is the first price from a load after you added the record. For what you had before the first load, it is the price of that load.
- **The period** is when you added the records: since the first load has all of them.

![A mixing desk with a slider for each genre: up for those that gained, down for those that lost](../images/screens/desk.webp){ .screenshot loading=lazy }

- **Where does it come from?**{ #desk } has a slider for each genre. Zero is in the middle: one that is up gained, one that is down lost and is empty. Above it is by how much, and below it how many records it has. You can also divide by decade, format or label.
- **Choose a slider** to see its records, those that changed the most first. Below its name is the year of the music, and that of your pressing when it is another one. Next to each price is how many people want the record and how many are for sale, with what changed in the same period. That can be a reason for the price, but need not be.
- **A record in more than one genre** is divided over them, so the sliders add up to what rose and fell. What you bought and what left is not in it.
- **A slider with fewer than three records** has a dashed edge and says so, as it says little. With more than twelve, those that changed the least are together in **Others**.

## 💎 Rare and wanted {#rare}

![Queues of people behind one who has the record: the longest for the record that is the most wanted for how few have it](../images/screens/wanted.webp){ .screenshot loading=lazy }

- **Which are rare and wanted?** has a queue for ten of your records. In front, in yellow, is one who has the record, and behind them are the people who want it. A queue of six means that six people want it for each one who has it.
- **The years** are that of the music, and that of your pressing when it is another one. The queue is about your pressing.
- **The numbers** are those of Discogs at your last load, with how many are for sale and the lowest price. Choose a record to open it. The table below has the first hundred.
- **A record counts** from 20 people who want it.
- **It is about your pressing**: a first pressing can be rare while the album is not.

### Special pressings {#special}

Blue, numbered, or pressed with the wrong label: below the queues are your records that are special in that way. Choose a kind to see them, each with the record coming out of its cover.

![Buttons for the kinds of special pressings, and below them covers with a record in colour coming out](../images/screens/special.webp){ .screenshot loading=lazy }

- **The kinds** are coloured vinyl, picture discs, numbered and limited editions, Record Store Day, mono, etched or one-sided records, mistakes and promos. One without a record of yours has no button.
- **The colour is an approximation** of what Discogs says, and the words are always below it. What the app does not know as a colour, such as "Mulberry", is on the page of the record as text only.
- **Each pressing counts**, also when you have the album twice.

After an update, they come with the next load.
