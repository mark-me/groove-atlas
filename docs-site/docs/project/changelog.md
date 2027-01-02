---
icon: lucide/history
---

# Changelog

What changed for who uses the app, the newest first.

**Do I have to load my collection again?** Only when a release says so, in a block at its top. Without [a load](../user/connect-discogs.md#load) you keep all you had, and only what the block names is not there yet. Did you skip releases? Then the blocks of those count too, and one load is enough for all of them.

## 📦 v0.25.0 {#v0250}

<span class="md-tag">Release</span>

**🗓️** 2027-01-02

Choose your way: the explorer shows where a line leads and why, which ways you want to see, and what your journey brought.

### ✨ Added

- Choose [which ways](../user/explorer.md#ways) the explorer shows: **All ways**, only what is **New to me**, or only **To my own** artists ([#498](https://github.com/mark-me/groove-atlas/issues/498)).
- [What a journey brought](../user/explorer.md#brought): **New to you**, on the road travelled, shows the albums where you landed and that you do not have. **Begin a new log** says how many of those are not on your list yet, before they are gone ([#499](https://github.com/mark-me/groove-atlas/issues/499)).
- [Songs that others have too](../user/explorer.md#songs): at an album in the explorer, each of its songs that another artist of yours has too, with a way to all of them ([#507](https://github.com/mark-me/groove-atlas/issues/507)).
- [The explorer](../user/explorer.md#leave) is a tab of Home, also for guests. Without a journey you choose there who to leave from, and with one you go on where you were ([#503](https://github.com/mark-me/groove-atlas/issues/503)).

### 🔄 Changed

- [The sentences of the explorer](../user/explorer.md#ways) say more. Of who is only named on a record, you read who they are by what they do on yours, and after landing what they did there when Discogs tells. A band is spoken of as a band. And when you go [your own way](../user/explorer.md#own-way), there is a line for the occasion ([#515](https://github.com/mark-me/groove-atlas/issues/515)).
- [The explorer](../user/explorer.md) has a name: **Galactic Groove**. The app is still Groove Atlas, and the tab is still **Explorer** ([#509](https://github.com/mark-me/groove-atlas/issues/509)).
- The galaxies have [a page of their own](../user/galaxies.md), the tab **Galaxies** next to Home. Home opens faster, with the search and what there is today. An address of a galaxy that you kept leads there ([#500](https://github.com/mark-me/groove-atlas/issues/500)).
- In [the sky of the explorer](../user/explorer.md#sky) you see where a way goes: a broad cream line leads to an artist you have, and a thin blue-grey one to an artist you do not have. The names there have no number any more. The number is a key of your keyboard, and is now only in the panel, drawn as a key ([#497](https://github.com/mark-me/groove-atlas/issues/497)).

### 🩹 Fixed

- In the sky of the explorer, the name of a way to a star behind you is now where its line leaves the screen. It was on the other side ([#502](https://github.com/mark-me/groove-atlas/issues/502)).

## 📦 v0.24.0 {#v0240}

<span class="md-tag">Release</span>

**🗓️** 2027-01-01

With guests: let others look around in your collection, without giving them the keys.

### ✨ Added

- [**A password for guests**](../user/settings.md#guests): who logs in with it looks through your collection, and changes nothing of yours. They see no prices and no settings. Set it on the tab **Password** of the settings ([#479](https://github.com/mark-me/groove-atlas/issues/479)). Guests have [a journey of their own](../user/settings.md#guest-journey) in the explorer and through time, so yours stays where it was ([#480](https://github.com/mark-me/groove-atlas/issues/480)), and make [sets of their own](../user/settings.md#guest-sets) next to yours ([#481](https://github.com/mark-me/groove-atlas/issues/481)). When you go back to an older version after that, take the line `guest_password` out of `settings.yml` first: that version does not know it, and opens nothing.
- [**What is new, after an update**](../user/installation.md#update): the first page you open on a new version tells what came in, and whether you have to load your collection again. **What is new in it** on **About** opens it again ([#486](https://github.com/mark-me/groove-atlas/issues/486)). And as long as you have not done that load, **Loading** in the settings says [what it brings](../user/settings.md#loading) ([#495](https://github.com/mark-me/groove-atlas/issues/495)).

### 🩹 Fixed

- There is sound in [the explorer](../user/explorer.md#sound) again. Since v0.22.0 it said **There is nothing to hear here** at nearly every star ([#493](https://github.com/mark-me/groove-atlas/issues/493)).

## 📦 v0.23.0 {#v0230}

<span class="md-tag">Release</span>

**🗓️** 2027-01-01

What comes of a journey: where you have been, a way to where you want to go, and tracks for an evening.

### ✨ Added

- [**The road travelled**](../user/explorer.md#road) in the explorer: your whole journey as a line through the universe, next to its logbook. Go back to a stop, or go on where you were. Your sets have a line too ([#467](https://github.com/mark-me/groove-atlas/issues/467)).
- [**Set a course**](../user/explorer.md#course) in the explorer: name an artist, also one you do not have, and the next step to them is one of the ways ([#465](https://github.com/mark-me/groove-atlas/issues/465)).
- [**Add to a set**](../user/explorer.md#sets) in the explorer: put a track of the album where you are, or the one you hear, in one of your sets. The window chooses the track that the title of the video names ([#466](https://github.com/mark-me/groove-atlas/issues/466)).

## 📦 v0.22.0 {#v0220}

<span class="md-tag">Release</span>

**🗓️** 2027-01-01

!!! warning "Load your collection again"

    Needed for the explorer. The stars are made at the very end of the load, and until then there is no **Fly from here**. The rest works at once.

Into the universe: a place to travel from your own records to music you do not have.

### ✨ Added

- [**The explorer**](../user/explorer.md): go from one of your records to the artists around it, one way at a time, each with what ties the two records. **Fly from here** is on the page of an artist and of a record, in the universe and in the search, and the logbook keeps where you went ([#444](https://github.com/mark-me/groove-atlas/issues/444)). The stars are there after the next load.
- [**The sky**](../user/explorer.md#sky) of the explorer: fly from star to star, with the albums of an artist as planets on their orbits. **See it all** shows the whole universe and the way you came ([#445](https://github.com/mark-me/groove-atlas/issues/445)).
- [**What you hear**](../user/explorer.md#sound) in the explorer: each place has its own track, and on the way the one becomes the other. It plays by YouTube, and **Quiet** turns it off ([#446](https://github.com/mark-me/groove-atlas/issues/446)).
- **The explorer [on a phone](../user/explorer.md#phone)**: the sky fills the screen, and the record, the ways and the menu are behind four buttons. The video can be closed ([#447](https://github.com/mark-me/groove-atlas/issues/447)).

## 📦 v0.21.0 {#v0210}

<span class="md-tag">Release</span>

**🗓️** 2027-01-01

Behind the turntable: an evening as a DJ with your own records, and where your collection could go next.

### ✨ Added

- [**Your sets**](../user/play.md#sets), on **An evening**: put tracks together for an evening behind your own turntable, from the page of a record or by looking for them. It says when each begins and what ties it to the one before, and **At the turntable** is the list to read from a few steps away ([#428](https://github.com/mark-me/groove-atlas/issues/428)).
- [**One record, one chance**](../user/discover.md#second), on the new tab **Where next?** of **Discover**: which artists of whom you have one album deserve a second, which one, and why ([#437](https://github.com/mark-me/groove-atlas/issues/437)).
- [**White spots**](../user/discover.md#spots), on the same tab and on [the map of styles](../user/connections.md#styles): styles you hardly have, next to what you have a lot of, with albums to begin with ([#438](https://github.com/mark-me/groove-atlas/issues/438)). Both go by the albums you miss of which a load has the details, so there is more in them after each load.

### 🔄 Changed

- The tab [**An evening**](../user/play.md#evening) is always there. With too few records for an evening from one artist to another it has only your sets ([#428](https://github.com/mark-me/groove-atlas/issues/428)).
- [**Guess the record**](../user/play.md#guess): after an answer to **Who plays on both?** you see what each of the four plays, and on which of the two records ([#440](https://github.com/mark-me/groove-atlas/issues/440)).

## 📦 v0.20.0 {#v0200}

<span class="md-tag">Release</span>

**🗓️** 2027-01-01

Find your way: everything in the app is easier to find, and to come across.

### ✨ Added

- [**Search from every page**](../user/home.md#search): **Search** in the bar, or the key ++slash++, finds your artists, records, people, songs, labels, instruments, studios and pressing plants. No load is needed, except for the studios and the plants if your last one was before v0.19.0 ([#397](https://github.com/mark-me/groove-atlas/issues/397)).
- [**Did you know?**](../user/home.md#did-you-know), on the first page: each day one sentence about your own collection, with its covers and the way to the page it comes from ([#398](https://github.com/mark-me/groove-atlas/issues/398)).
- [**Guess the record**](../user/play.md#guess), under **Play**: a game with your own records, for when there are guests. Which record is behind the blurred cover, and who plays on both ([#400](https://github.com/mark-me/groove-atlas/issues/400)).

### 🔄 Changed

- The menu has a part [**Play**](../user/play.md), for "What shall I play?": **An evening**, **How long?**, **Songs**, **A trip through time** and **Guess the record**. **Discover** keeps what you miss and **In the shop**. All addresses stay the same ([#399](https://github.com/mark-me/groove-atlas/issues/399)).
- The search on [**Home**](../user/home.md#search) finds songs, instruments, studios and pressing plants too. It looks at the start of each word, and no longer in the middle of one ([#397](https://github.com/mark-me/groove-atlas/issues/397)).

## 📦 v0.19.0 {#v0190}

<span class="md-tag">Release</span>

**🗓️** 2027-01-01

!!! warning "Load your collection again"

    Needed for the studios, the special pressings and the pressing plants. The rest works at once.

How it was made: the room, the press and the vinyl itself.

### ⚠️ Update notes

- **The first load after this update removes older backups**: it keeps those of the last five days on which there was a load. To keep others, put them in another folder first, or choose [a higher number](../user/settings.md#backups) before you load ([#392](https://github.com/mark-me/groove-atlas/issues/392)).
- The studios, the special pressings and the pressing plants need [a load](../user/connect-discogs.md#load). Until then their places in the app say so, and all else works at once.

### ✨ Added

- [**Made in the same room**](../user/connections.md#studios), on **Places**: the studios and halls where your albums were recorded, each with a page, and on the page of a record where it was recorded and mixed. It comes with the next load ([#389](https://github.com/mark-me/groove-atlas/issues/389)).
- [**Special pressings**](../user/figures.md#special), on **Rare and wanted**: your records on coloured vinyl, numbered, in mono, or special in another way. On the page of a record, **Your pressing** says what is special about it, and the record that comes out of the cover has its own colour. It comes with the next load ([#390](https://github.com/mark-me/groove-atlas/issues/390)).
- [**The pressing plants**](../user/connections.md#plants), on **Places**: who pressed your records, through the years, each with a page. The page of a record leads to its plant. It comes with the next load ([#391](https://github.com/mark-me/groove-atlas/issues/391)).
- [**Backups**](../user/settings.md#backups), in the settings under **Loading**: which there are, how much room they take and how many the app keeps. That was up to 21, and is five now unless you choose another number. Without room for a load it does not begin, and says how much it needs ([#392](https://github.com/mark-me/groove-atlas/issues/392)).

### 🩹 Fixed

- The television says it when a video does not start, and after two in a row that YouTube may not trust your connection, as often happens with a VPN. It stayed silent, and you had to guess why ([#419](https://github.com/mark-me/groove-atlas/issues/419)).

## 📦 v0.18.0 {#v0180}

<span class="md-tag">Release</span>

**🗓️** 2027-01-01

Listen closer: how your records sound, and who makes that sound.

### ✨ Added

- [**Who plays what**](../user/connections.md#instruments), under **By instrument** on **People**: your collection by instrument, on a stage and as a list. Each has a page with who plays it and on which of your albums, and the page of a record leads to it. No load is needed ([#380](https://github.com/mark-me/groove-atlas/issues/380)).
- [**Duos**](../user/connections.md#duos), on **People**: who played together for three of your artists or more, each with what they play and the covers. No load is needed ([#381](https://github.com/mark-me/groove-atlas/issues/381)).
- [**How long do you have?**](../user/play.md#how-long), under **By the time you have** on **An evening**: three of your records that fit the time there is, from one side to an hour and a quarter. No load is needed ([#382](https://github.com/mark-me/groove-atlas/issues/382)).

### 🩹 Fixed

- When a page was being read at the moment a load ended, the app could go on showing the collection from before it, until a restart ([#406](https://github.com/mark-me/groove-atlas/issues/406)).

## 📦 v0.17.0 {#v0170}

<span class="md-tag">Release</span>

**🗓️** 2026-12-31

!!! warning "Load your collection again"

    Needed for **Songs**, and to count several names as one person. The rest works at once.

Worth celebrating: reasons to take a record off the shelf today.

### ⚠️ Update notes

- **Only if you do a `git pull`**: `docker-compose.yml` is in the folder `docker` now. Stop the app first, and take your `.env` and your changes along: see [the steps](../user/installation.md#to-docker-folder). An update with `docker compose pull` alone keeps working as it did ([#372](https://github.com/mark-me/groove-atlas/issues/372)).
- **Songs** needs [a load](../user/connect-discogs.md#load), and so does counting several names as one person. Until then the tab says so, and all else works at once. A scene that was mostly the records of one person under several names can be gone after it.

### ✨ Added

- [**A trip through time**](../user/play.md#trip), from **Years**, has one record for each year of your music. You go on to the next year when you want to, and the first page says where you are. No load is needed ([#366](https://github.com/mark-me/groove-atlas/issues/366)).
- [**Songs**](../user/play.md#songs), a tab of **Discover**, has the songs you have by more than one artist, and on which albums. On the page of a record, **on 3 more** behind a track leads to it ([#365](https://github.com/mark-me/groove-atlas/issues/365)).
- [**Birthdays**](../user/figures.md#birthdays): **Years** has the albums of which the music turns 25, 50, 75 or 100 this year, and the first page has [one of them](../user/home.md#today) every other day. No load is needed ([#356](https://github.com/mark-me/groove-atlas/issues/356)).

### 🩹 Fixed

- Someone who makes records under several names is one person now, as Discogs knows them: Will Oldham and Bonnie "Prince" Billy are no longer two people in [a scene](../user/connections.md#scenes), and a song of his under both names is not by others. It is so for the galaxies, **Close to it**, **An evening**, **Just in**, the families and a career too. Each name keeps its own page ([#377](https://github.com/mark-me/groove-atlas/issues/377)).
- The log files are in a folder `logs`, no longer between the files of the project, and the web app and the worker have one each. With Docker nothing changes: the log is in `docker logs`. Old files called `log.json` can go ([#369](https://github.com/mark-me/groove-atlas/issues/369)).
- On a phone, the page of a record was sometimes wider than the screen ([#365](https://github.com/mark-me/groove-atlas/issues/365)).

## 📦 v0.16.0 {#v0160}

<span class="md-tag">Release</span>

**🗓️** 2026-12-31

New on the shelf: what to bring home from the shop, and what a year of that brought.

### ⚠️ Update notes

- Everything works at once. After [the next load](../user/connect-discogs.md#load), **In the shop** also knows who the albums on your wantlist are by when that is not an artist of yours.

### ✨ Added

- [**In the shop**](../user/discover.md#shop), a tab of **Discover** for on your phone. It says whether you have a record already, and in which pressing, and has the albums you look for in the order of the bins. **Look for it**, with every album you miss, puts one on that list ([#351](https://github.com/mark-me/groove-atlas/issues/351)).
- [**Your year in records**](../user/figures.md#year-in-records) looks back on a year: what came in, who and what was new, the record that tied the most artists together, and which albums have a birthday in the next year. **Years** leads to it, and from December until the end of January the first page too. No load is needed ([#352](https://github.com/mark-me/groove-atlas/issues/352)).
- [**Just in**](../user/home.md#just-in), on the first page, shows your three newest albums and what each of them brought: a first style or artist, someone you know from other albums, or what it is closest to. No load is needed ([#354](https://github.com/mark-me/groove-atlas/issues/354)).
- [**About**](../user/exploring.md#about), at the foot of every page, says when your last load was, where the data comes from, what leaves your computer and what is new in your version ([#359](https://github.com/mark-me/groove-atlas/issues/359)).

### 🔄 Changed

- The foot of each page is one line. **Data provided by Discogs.** is with the data now, and leads to it: to the page of a record, artist, person, label or album at Discogs, where the button **At Discogs** was, and elsewhere to your collection there ([#359](https://github.com/mark-me/groove-atlas/issues/359)).

## 📦 v0.15.0 {#v0150}

<span class="md-tag">Release</span>

**🗓️** 2026-12-31

!!! warning "Load your collection again"

    Needed for the families, and for the band members in the network. The rest works at once.

Off the shelf: what to play from what you have, and who ties it together.

### ⚠️ Update notes

- For the [families](../user/connections.md#families) and for the band members in [the network](../user/connections.md#rings), [start a load](../user/connect-discogs.md#load).
- The rest works at once. If your last load was before v0.14.0, a new one gives **An evening** more to choose from.

### ✨ Added

- [**Families**](../user/connections.md#families), on the tab **Scenes**, shows which of your bands and artists belong together as members went from one to another. Each family is a map, and choosing someone says on which of your albums they play ([#341](https://github.com/mark-me/groove-atlas/issues/341)).
- [**An evening**](../user/play.md#evening), a new tab of **Discover**, makes an evening of seven of your records: you choose the artist to start with and the one to end with, and each record has something of the one before. No load is needed, but one since v0.14.0 finds more evenings ([#342](https://github.com/mark-me/groove-atlas/issues/342)).
- [**When did you last play this one?**](../user/home.md#forgotten), on the first page, shows a record you may have forgotten and why it is this one, another each day. No load is needed ([#343](https://github.com/mark-me/groove-atlas/issues/343)).

### 🔄 Changed

- [The network](../user/connections.md#rings) has the members of your bands who play on a record of another artist of yours, also when you have no record of their own. More of your artists are tied, and **Find the way to…** can go through these members ([#338](https://github.com/mark-me/groove-atlas/issues/338)).

### 🩹 Fixed

- In Firefox, choosing a style on [the map of styles](../user/connections.md#styles) with the keyboard goes to what is chosen, below the map, as in other browsers.

## 📦 v0.14.1 {#v0141}

<span class="md-tag">Release</span>

**🗓️** 2026-12-31

For who turned Wikidata on.

### 🩹 Fixed

- [**Places**](../user/connections.md#places) and the page of a [label](../user/collection.md#label) open again. With the places of a load they gave an error in the Docker image, since v0.13.0. No new load is needed for it ([#336](https://github.com/mark-me/groove-atlas/issues/336)).

## 📦 v0.14.0 {#v0140}

<span class="md-tag">Release</span>

**🗓️** 2026-12-31

!!! warning "Load your collection again"

    Needed for **Nearly complete** and for what you miss of a label, with Wikidata turned on, and for more than four records in **Keep playing**. The rest works at once.

From what you have to what is next: which albums you are only a few short of, what else a label released, what to play after this record, and who of a band was there.

### ⚠️ Update notes

- For **Nearly complete** and for what you miss of a label, [turn Wikidata on](../user/settings.md#places) and [start a load](../user/connect-discogs.md#load). If you had it on for the places, only the load is needed: Wikidata then also gets the question which albums of your artists are studio albums. A label you turn on yourself, on its page.
- **Keep playing** goes on with four records at most until your next load, and with eight after it.
- The rest works at once.

### ✨ Added

- [**Nearly complete**](../user/discover.md#nearly), a part of **Discover**, shows the artists of whom you miss only one to three studio albums, with those albums at their place between what you have ([#317](https://github.com/mark-me/groove-atlas/issues/317)).
- The page of a label can show [what you miss of it](../user/collection.md#label-missing): the studio albums it released, first those by artists you do not have yet. You turn it on for each label ([#318](https://github.com/mark-me/groove-atlas/issues/318)).
- The page of a band shows [who played when](../user/collection.md#who-played): the members, and on which of your albums each of them plays. No load is needed ([#320](https://github.com/mark-me/groove-atlas/issues/320)).
- The television can [keep playing](../user/collection.md#keep-playing): the rest of the record, and then up to eight records that are close to it. **Up next** shows what follows and why ([#319](https://github.com/mark-me/groove-atlas/issues/319)).
- A load that asks Wikidata about your artists shows that as [a step of its own](../user/connect-discogs.md#load), the last one, with how far it is. When Wikidata does not answer, the step gets no check ([#329](https://github.com/mark-me/groove-atlas/issues/329)).

## 📦 v0.13.0 {#v0130}

<span class="md-tag">Release</span>

**🗓️** 2026-12-31

!!! warning "Load your collection again"

    Needed for the map of places, with Wikidata turned on, and to take who does not belong there out of the network and the scenes. The rest works at once.

Where your music comes from: a map of the places of your artists, a page for every label, and one for the people who recorded, photographed and designed your records. And the app explains itself where you are looking.

### ⚠️ Update notes

- For the map of places, first [turn the places on](../user/settings.md#places) and then [start a load](../user/connect-discogs.md#load). Without that the app asks Wikidata nothing.
- The next load also takes out of the network and the scenes who does not belong there, see [Fixed](#v0130-fixed). The rest works at once.

### ✨ Added

- [**Places**](../user/connections.md#places), a tab of Connections, is a map of where your artists come from: where someone was born, or a group was formed. A second layer shows where your records were pressed. The places come from Wikidata, and only when you [turn that on](../user/settings.md#places); the next load then gets them ([#306](https://github.com/mark-me/groove-atlas/issues/306)).
- A [label has a page](../user/collection.md#label): who recorded, produced, photographed and designed its records, who its house players are, your albums on it through the years, and which labels are near. The label on the page of a record leads to it, and the search on **Home** finds it ([#307](https://github.com/mark-me/groove-atlas/issues/307)).
- **The people behind the sound and the look** are named on [the page of a record](../user/collection.md#record): who produced, recorded, mixed, mastered and cut it, and who made the photography, the design and the artwork. Each has [a page](../user/connections.md#made) with your albums they worked on and the labels they did it for, and the search on **Home** finds them ([#314](https://github.com/mark-me/groove-atlas/issues/314)).
- The page of a label says [where its artists come from](../user/collection.md#label-origins), with a link to the map, when you have the places turned on ([#315](https://github.com/mark-me/groove-atlas/issues/315)).
- A search that finds nothing, a choice in **Discover** that nothing fits and a page with nothing on it yet say why, with a small picture and one button for what you can do ([#308](https://github.com/mark-me/groove-atlas/issues/308)).
- A **?** at a part of a page opens [what the guide says about it](../user/exploring.md), on the page itself. So you read what the rings of the network mean while you look at them ([#295](https://github.com/mark-me/groove-atlas/issues/295)).

### 🩹 Fixed {#v0130-fixed}

- A product, project or tour manager counted as someone who plays on a record or produced it, and so did who did the hair and the make-up. The pages of the people have it right at once, the network and the scenes after the next load.
- Who plated a record, which is a step in making the vinyl, counted as someone who plays on it. The pages of the people have it right at once, the network and the scenes after the next load ([#307](https://github.com/mark-me/groove-atlas/issues/307)).

## 📦 v0.12.0 {#v0120}

<span class="md-tag">Release</span>

**🗓️** 2026-12-31

A look of its own: the app looks like its pictures on every page, an album has one cover however many pressings you have, and pages say more clearly what they show and why.

### ✨ Added

- [Years](../user/figures.md#years) has a switch: count your records by the year of the music, or by that of your pressings. Below it is how much of each decade you have from the time itself, and how much was pressed later ([#265](https://github.com/mark-me/groove-atlas/issues/265)).
- [People](../user/connections.md#people) opens with an example on its tape: the album that most of the twelve are on, with its cover and what each did there. And its search finds everyone on your records: who is not in the list is below it, with why ([#274](https://github.com/mark-me/groove-atlas/issues/274)).
- The page of [a record](../user/collection.md#record) has your other pressings of the album next to each other, to go from one to another ([#273](https://github.com/mark-me/groove-atlas/issues/273)).
- [Connections](../user/connections.md#connections) says why it opens with the artist it does, and offers others to start from: the next best connected ones, one at random, and who you were with the last time ([#264](https://github.com/mark-me/groove-atlas/issues/264)).
- A video plays on the page of a record, or of an album you miss, on [a television](../user/collection.md#television) that takes the place of the turntable. It opened in a new tab ([#289](https://github.com/mark-me/groove-atlas/issues/289)).

### 🔄 Changed

- The menu has four parts: **Years**, **Value** and **Rare and wanted** are tabs of [**Collection**](../user/collection.md), and **Figures** is gone. Every address of before still works ([#270](https://github.com/mark-me/groove-atlas/issues/270)).
- An album that you have in several pressings, such as on LP and on CD, has [one cover](../user/collection.md#pressings), which says how many. Artists, Records, the searches, Connections and the year of the music count albums now; the value, what is rare and when you added it still count every record ([#272](https://github.com/mark-me/groove-atlas/issues/272)).
- **Another one** in [Records](../user/collection.md#collection-items) puts the record back in its sleeve, and takes out the next ([#269](https://github.com/mark-me/groove-atlas/issues/269)).
- The app has a look of its own on every page: a dark petrol ground, panels with the corners of an old television, headings in the letter of the tuner, and one cream button for what you mostly want to do. An atom turns while you wait. The page to log in, one that is not there and the one without a connection have boomerangs and stars around them ([#260](https://github.com/mark-me/groove-atlas/issues/260)).
- [The settings](../user/settings.md) are in three tabs: **Loading**, **Discogs** and **Password**. The address of the app is next to the access to Discogs, which needs it. A dot on a tab says that something on it needs your attention ([#263](https://github.com/mark-me/groove-atlas/issues/263)).
- The steps of [a load](../user/connect-discogs.md#load) are a numbered track, with a check for what is done, and the one that runs stands out. They looked like a legend ([#285](https://github.com/mark-me/groove-atlas/issues/285)).
- A record from another year than its music has both in one way, such as **1971 · 2020 pressing**: on its page, below the covers in **Years**, with the prices and in **Rare and wanted** ([#266](https://github.com/mark-me/groove-atlas/issues/266)).
- **The Graphs Explained** is now [The Lines Between Your Records](../graphs/index.md): one record, *The Low End Theory*, is followed from the names on its sleeve to the way from Miles Davis to the Beastie Boys. The six records of the story are real ones now ([#296](https://github.com/mark-me/groove-atlas/issues/296)). A new page, [Building a Graph](../graphs/build.md), shows how the same six records become three graphs ([#292](https://github.com/mark-me/groove-atlas/issues/292)).
- The screenshots in the user guide are of a real collection, with the covers and the pictures of artists blurred ([#277](https://github.com/mark-me/groove-atlas/issues/277)).

### 🩹 Fixed

- The covers of a year in [Years](../user/figures.md#years) say the year they were chosen by. They said that of the pressing, so 1971 could have 2020 below a cover ([#258](https://github.com/mark-me/groove-atlas/issues/258)).
- The percentage of [a load](../user/connect-discogs.md#load) is about the whole load. It stood still at 99% after the last record, while the lists, the pictures and the albums you miss could take most of an hour. The time left counts them too ([#256](https://github.com/mark-me/groove-atlas/issues/256)).
- Every page says at its foot that the data comes from Discogs, and that the app is not affiliated with it, as the terms of the Discogs API ask ([#279](https://github.com/mark-me/groove-atlas/issues/279)).

## 📦 v0.11.0 {#v0110}

<span class="md-tag">Release</span>

**🗓️** 2026-12-30

!!! warning "Load your collection again"

    Needed for the map of your styles, and for what you miss in a galaxy. The rest works at once.

Further into the universe: a map of your styles, the galaxies that someone moved through, how your collection grew, and what you miss next to the albums it belongs with.

### ⚠️ Update notes

[Start a load](../user/connect-discogs.md#load) after updating. It draws the map of your styles and finds the place of the albums you miss. Until then neither is there; the rest works at once.

### ✨ Added

- **Connections** has a tab with [a map of your styles](../user/connections.md#styles): the closer two are, the more they share albums and artists. Choose one to see what ties it to its family. The next load draws the map.
- The page of an artist and of a person shows [through which galaxies](../user/connections.md#career) they moved: a track for each, named after whom they played with there, with why each album is in it.
- The universe goes [through the years](../user/home.md#growth): which albums you had by then, which came in that year, and what changed since you began.
- A galaxy that is open shows [what you miss](../user/home.md#open-stars) as open stars, next to the albums of yours they belong with, and says why. The next load finds their place.

## 📦 v0.10.0 {#v0100}

<span class="md-tag">Release</span>

**🗓️** 2026-12-30

!!! warning "Load your collection again"

    Needed for the universe, the scenes and the albums closest to a record, and to put the similar artists right. The rest works at once.

What the people and the styles of your records say about them together: your collection is a universe of galaxies, **Connections** shows who kept finding each other, and a record leads to the albums closest to it.

### ⚠️ Update notes

[Start a load](../user/connect-discogs.md#load) after updating. It makes the galaxies, the scenes and the albums closest to a record. Until then the first page asks for one, and the other two are not there.

### ✨ Added

- The first page shows your collection as [a universe](../user/home.md#universe): every album is a star, in galaxies of albums that share musicians or styles, with the albums that tie two galaxies. A galaxy opens in groups, an album has a card with what is close to it, and you can light up an artist to see where their albums are. The next load makes the galaxies; until then the page asks for one.
- **Connections** has a tab for [scenes](../user/connections.md#scenes): people who kept playing together for a few years, on your records by several artists. The next load finds them. The page of a person and of a record leads to the scene they are in.
- The page of a record shows [the albums closest to it](../user/collection.md#record) in your collection, by who is on them and by style, and says why. They are there after the next load.

### 🔄 Changed

- **Find the way to…** goes [along your albums](../user/connections.md#connections): it shows the cover of the album two people are both on, with what each did, and is often shorter, as two guests on one album are now one step apart.

### 🩹 Fixed

- "Unknown Artist" and "No Artist", as Discogs calls musicians without a name, no longer count as one person. They are not in the list of **People** or on the page of a record any more. In **Connections** they no longer tie artists that have nothing in common, from the next load on.
- **Similar artists** no longer leaves out artists that share nearly every style with an artist who has many. How alike two artists are was divided by the wrong number, which made it lower the more genres and styles they had. It is right after the next load.

### 🗑️ Removed

- The starry sky on the first page, with its list of artists by genre. The universe takes its place, and [Artists](../user/collection.md#artists) can filter by genre.
- **Everyone at once** on **Connections**, with its communities of artists. The universe and the scenes say more about what belongs together, and an old address opens the network around one artist. A load is sooner done without it.

## 📦 v0.9.0 {#v090}

<span class="md-tag">Release</span>

**🗓️** 2026-12-30

!!! warning "Load your collection again"

    Needed for the marks of your wantlist, and for the pages of albums you miss. Each load adds 500 of those. The rest works at once.

More about what you miss: **Discover** opens with an album worth finding and says why it would suit you, an album you miss has a page of its own, and you choose what stays in view.

### ⚠️ Update notes

You do not have to do anything. The marks of your wantlist, and the pages of the albums you miss, come with the next load.

### ✨ Added

- A load [keeps the answers of Discogs](features/keep-the-answers.md) in `answers.db`, next to the database, so a later version can use more of them without asking again. Nothing on the pages uses it yet. You can [remove it](../user/installation.md#storage).
- A load fetches [the genres, tracks and videos](../user/connect-discogs.md#albums) of 500 albums you miss, the best known first, which takes about nine minutes.
- An album you miss has [a page of its own](../user/discover.md#album), with its tracks and videos, and who on it you know from your records. It opens from **Discover**, the radar, the first page, and the pages of artists and records. One that no load has the details of opens at Discogs, as before.
- A load reads your wantlist at Discogs. What is on it [has a mark](../user/discover.md#wantlist) in **Discover** and on the pages of artists and albums, and you can narrow **Discover** to it.
- **Not for me** [hides an album](../user/discover.md#not-for-me) that you miss and do not want, on every page, and the next one takes its place. You can bring it back. Your choices are in a file of their own, `hidden.yml`.

### 🔄 Changed

- [Discover](../user/discover.md) opens with an album worth finding and why it would suit you. Buttons for the genre and the decade take the place of the form, the radar shows the cover of what you choose, and [the stack](../user/discover.md#stack) goes through the best known one at a time. On a phone the radar has fifty circles, so each can be chosen with a finger. **Worth finding** on the first page is the same album.
- Choosing a genre in [Discover](../user/discover.md) gives the albums that are of that genre themselves, also in the radar. Of an album whose genre is not known, that of your records by the artist still counts, and the page says for how many.
- What [the search on the first page](../user/home.md#search) finds, and the records of a year in **Figures**, look as on **Artists** and **Records**: artists with a round picture, and more next to each other, so three on a phone.

### 🩹 Fixed

- **Similar artists** on [the page of an artist](../user/collection.md#artists-page) are the same each time you open it. When many are equally alike, those with the most of your records go first.

## 📦 v0.8.0 {#v080}

<span class="md-tag">Release</span>

**🗓️** 2026-12-29

A collection to wander through: every page of an artist, a record or a person opens with something to explore, and leads on to the next, also with many records. The first page and the network do the same.

### ✨ Added

- **Artists** and **Records** open with [one of today](../user/collection.md#today): a record or an artist out of your collection, with who is on it, what else is from that year or which group belongs to it, and what you miss.
- [The tuner](../user/collection.md#tuner): your collection as a radio, with a genre to choose and its largest styles as stations. **Artists** also has the line-up of the station, as on the poster of a festival.
- **Where to today?** on [the first page](../user/home.md#today): a record of yours, an album worth finding, someone on many of your records and the year most of your music is from, another each day.
- [A line in the starry sky](features/starry-sky.md) says who it ties and on how many of your records, and opens the way between the two.

### 🔄 Changed

- [The page of a record](../user/collection.md#record) shows everything at once: who plays on it and on which of your other records you hear them, its tracks on a turntable with the videos next to them, records that sound like it, and what you miss by the artist.
- **Network** opens with [one artist in the middle](../user/connections.md#connections) of who they are tied to, with pictures and names, and choosing someone puts them in the middle. Next to it is who and by what. The network of everyone, with its communities, is behind **Everyone at once**. **Two steps** is gone: who comes next is always there, faded.
- The first page has the starry sky over the full width, with the search field in it. The list of links below it is gone: the menu has them.
- [The page of an artist](../user/collection.md#work) shows everything they made as covers, decade by decade: what you have in a yellow frame, what you miss dimmed in a dashed one, and the best known the largest. It takes the place of **Your records**, **The work at a glance** and **Not in your collection**, and the tabs are gone.
- [The page of a person](../user/connections.md#person) shows your records they are on as covers with what they did on each, says what they mostly do, between which years and in which groups, and names who they are often together with. The year is now that of the music and not of the pressing, also in **On your records by others** on the page of an artist.
- The lists of **Artists** and **Records** are covers and faces without boxes around them, 24 at a time, which follow the tuner. The five at random and the button **All** are gone: **Another one** and [the search](../user/collection.md#search) take their place.

## 📦 v0.7.0 {#v070}

<span class="md-tag">Release</span>

**🗓️** 2026-12-29

Find your way: a menu with five parts instead of a row of pages, less on a page, and a guide in the same order. The settings have a page of their own, so a change no longer needs a file on the server and a restart.

### ⚠️ Update notes

- Your settings move from `.env` to a file of their own, [`settings.yml`](../user/settings.md#file). The app makes it at the first start, so you do not have to do anything. After that, `.env` does not count for them any more, and the settings page names what you can remove.
- With a password set, every browser has to log in once more.

### ✨ Added

- A [search on **Home**](../user/home.md#search) that finds your artists and records while you type.
- A load can [start by itself](../user/settings.md#schedule) every month, next to every week.

### 🔄 Changed

- The menu has [five parts](features/find-your-way.md), each for one question: **Home**, **Collection**, **Discover**, **Connections** and **Figures**. **Artists** and **Records** are tabs of Collection, and the **Network** and **People** are tabs of Connections. Every address of before still works.
- What the menu called **Collection items** is now **Records**.
- **Figures** has three tabs instead of seven pictures below each other: **Years**, **Value**, and **Rare and wanted**. An old link to a year, a period or a picture leads to its tab.
- [The page of an artist](features/artist-page-in-parts.md) has two tabs below your records: **What you miss** and **With others**. A link to a part opens its tab.
- **Help** opens the guide at the screen you are on, and the guide has [a page for each part of the menu](../user/exploring.md).
- You change every setting on the [settings page](../user/settings.md): the key of Discogs, the currency, when a load starts, the messages with a test, the password and the address of the app.
- The settings are in [one file next to your collection](../user/settings.md#file). A change counts at once, without starting the app again, and the password is kept as a hash.
- **Start**, for a load, is now **Load now**.

### 🩹 Fixed

- On a phone, the page **People** no longer moves sideways as a whole; only its table does.

## 📦 v0.6.1 {#v061}

<span class="md-tag">Release</span>

**🗓️** 2026-12-29

For who updates from a version before v0.6.0.

### 🩹 Fixed

- **Figures** opens right after the update. It gave an error until the next load had finished. What changed the value still starts with the loads from v0.6.0 on.

## 📦 v0.6.0 {#v060}

<span class="md-tag">Release</span>

**🗓️** 2026-12-29

!!! warning "Load your collection again"

    Needed for what changed the value of your collection, which starts with the second load from this version on. The rest works at once.

The collection in figures: what it is worth, what changed that and where the change comes from, and which of your records are rare. **Discover** has a radar. The value over time, the rare records and the radar work with what is loaded already. The pictures of what changed the value start with your second load from this version on.

### ✨ Added

- [What your collection is worth](features/collection-value.md) over time, on **Figures**: a sound wave with the lowest, the middle and the highest estimate of Discogs at each load. The loads from before this version are in it too.
- What changed that value, on **Figures**: stairs from the prices then to the prices now, with a step for what you bought, what rose, what fell and what left. It starts with your second load from this version on.
- Whether your purchases gain or lose, on **Figures**: a balloon for each record, above the horizon when it is worth more than at the start and below it when it is worth less. Choose one to open the record.
- Where the change comes from, on **Figures**: a mixing desk with a slider for each genre, decade, format or label. Choose one to see its records, with how many more or fewer people want them and are selling them.
- [Rare and wanted](features/rare-and-wanted.md), on **Figures**: your records that many people want and few have, each with a queue of those who want it. It works with what is loaded already.
- [Discover as a radar](features/discover-radar.md), above its list: the best known two hundred that you miss, in a sector for each decade. The closer to the middle, the more people have it.
- You can choose the [currency](../user/settings.md#currency) of the price of a record, with `GROOVE_ATLAS_CURRENCY`.
- A load keeps that currency, and which records you had at that moment. The pictures of what changed the value use it, so their history starts with your first load from this version on.

### 🔄 Changed

- A load no longer makes five tables that no page reads, and drops those that are still there. What the pages show stays the same.

## 📦 v0.5.0 {#v050}

<span class="md-tag">Release</span>

**🗓️** 2026-12-29

!!! warning "Load your collection again"

    Needed for the pictures of the people on your records. Each load adds those of 200. The rest works at once.

Your collection in pictures: a starry sky on the first page, an artist as a solar system, and your musicians as tracks on a tape. The lists are still there. The pictures work with what is loaded already; only those of the people on your records come with the next loads.

### ✨ Added

- [Pictures of the people](features/people-pictures.md) on your records: in **People**, on the page of a record and on their own page. Each load fetches those of 200 people, who is on the most of your records first.
- [An artist as a solar system](features/solar-system.md): the members, groups, offshoots and similar artists in orbits around them, on their page. Members and groups that you have no record by are there too.
- [The work of an artist at a glance](features/work-at-a-glance.md), on their page: all releases in time, higher when more people have them, with those you have in yellow.
- [Musicians as tracks on a tape](features/musicians-as-tracks.md), above the list of **People**: a block for each of your records, so you see when someone was busy and who met whom.
- [Your collection as a starry sky](features/starry-sky.md) on the first page: a star for each artist, larger with more records, and a galaxy for each genre.
- [Your collection through the years](features/through-the-years.md): **Figures** in the menu shows from which years your music is, as rays on a record, and when you added your records. Choose a year to see its records.
- Pictures of the screens in the [user guide](../user/exploring.md), also in the help of the app.

### 🔄 Changed

- The page of an artist is [a new one](features/artist-page.md): who it is and your records are in view at once, without bars to open. The tracks of a record are on the page of that record only.
- A load takes a few minutes longer, as it also fetches those pictures. The page of a load shows it as a step of its own.

### 🩹 Fixed

- The page of an artist with many genres and styles no longer drops everything below the picture.
- The text about an artist no longer has the codes of Discogs in it, such as `[a=Name]`.

## 📦 v0.4.0 {#v040}

<span class="md-tag">Release</span>

**🗓️** 2026-12-28

A collection that keeps up: new records and new releases show up without you thinking of it, and the app says when something went wrong. Loading by itself and the messages are off until you set them.

### ✨ Added

- A [message on your phone](features/load-message.md) when a load is done, or has stopped and waits for you, through ntfy. It is off until you fill in `GROOVE_ATLAS_NTFY_URL`.
- New releases by your artists [show up](features/refresh-artists.md): each load fetches the lists of what 50 artists released again, the oldest first. The page of an artist says from when its list is.
- A load can [start by itself](features/scheduled-load.md) each week. It is off until you fill in `GROOVE_ATLAS_LOAD_AT`, such as `sunday 03:00`.

### 🔄 Changed

- A load after the first one takes longer, as it also fetches those lists: about half an hour, by an estimate for a collection of 737 artists. The page of a load shows it as a step of its own.
- Discover says that the best known are not all first until each list has the numbers it goes by. Later loads add them.

## 📦 v0.3.0 {#v030}

<span class="md-tag">Release</span>

**🗓️** 2026-12-28

Three ways to find more, from what a load fetched already: the best known releases you do not have, the people on your records, and where else an artist appears.

### ✨ Added

- [Discover](features/best-known.md) in the menu: the best known releases that you do not have, over all your artists. You can narrow it to a decade or a genre.
- [People](features/people.md) in the menu: who plays, sings, arranges, conducts or produces on several of your records by others. A record's page names its people, and each has a page with the records they are on.
- [Also appears on](features/also-appears-on.md) on the page of an artist: the releases of others that they are on, with those you have marked.

### 🔄 Changed

- The menu folds into a button in a window under 1200 pixels wide, as it has two more pages.

### 🩹 Fixed

- An artist of whom Discogs has pictures but no primary one was missing from the lists and had no page. The artist is there now, with one of the other pictures.
- A name no longer has the number that Discogs gives a namesake, such as "Nirvana (2)". Connections left it out already, the other pages did not.

## 📦 v0.2.0 {#v020}

<span class="md-tag">Release</span>

**🗓️** 2026-12-28

Loading a whole collection works with a real account, and only you can start it. The app brings its own help, and says which version it is.

### ⚠️ Update notes

With a password set, you have to log in once more in each browser. A script that gave the password with HTTP Basic no longer works.

### ✨ Added

- [Help](features/help.md) in the menu: the user guide, for the version that you run. It works without internet.
- The version of the app at the foot of each page.
- A [page to log in](features/login.md), in place of the window of the browser, and **Log out** in the menu. You stay logged in, also when the app restarts.

### 🔄 Changed

- The [page of a load](features/loading-page.md) shows one bar for the whole load, the time left, and what happened after a restart or an error, under a picture that follows the load.
- The [menu](features/menu.md) has a word with each icon, and shows which page you are on.
- The app runs on Python 3.13 and DuckDB 2, with newer versions of the other packages. It reads the database you have.

### 🩹 Fixed

- A compilation shows "Various" as its artist, and no longer "None" with a link to a page that is not there.
- After a restart of Redis, the settings page works at once. The first try to start a load, or to see the one that runs, failed before.
- A load that is interrupted, by a restart of the computer or the app for instance, goes on by itself, and only once. After an error it still waits for you.
- A load that stops right at its start, or cannot make its backup, no longer leads to a later load without one.
- On a phone, the picture of an artist and the cover of a record no longer stick out of the page.
- A short failure of the network or of Discogs no longer ends a load: it tries again for a while. A connection that hangs no longer holds it up, and an answer that cannot be read only costs that one record or artist.
- The log is readable again: DuckDB no longer adds advice about speed to it with each query.
- The search no longer depends on the newest version of a library from outside, which could have broken it.

### 🔒 Security

- A page elsewhere can no longer start a load through the browser of someone who uses the app.
- The key and secret of Discogs that were once in the public repository are revoked. An installation that still used them needs [its own](../user/installation.md#install-with-docker-compose).
- Each library that the pages load from outside has a fixed version, and the browser refuses one that was changed. The old jQuery is gone.

### 🗑️ Removed

- The About page. Who made the app and with what is in the [repository](https://github.com/mark-me/groove-atlas).
- The example configuration for nginx, `groove-atlas.subdomain.conf`. The app still works behind any reverse proxy.

## 📦 v0.1.0 {#v010}

<span class="md-tag">Release</span>

**🗓️** 2026-12-28

The first release, and the first under the name Groove Atlas. The app was called Music Explorer before.

### ⚠️ Update notes

Who ran Music Explorer from its source has to rename these:

| Old | New |
| --- | --- |
| `MUSIC_EXPLORER_URL`, `MUSIC_EXPLORER_PASSWORD` | `GROOVE_ATLAS_URL`, `GROOVE_ATLAS_PASSWORD` |
| `/data/music-explorer` on the host | `/data/groove-atlas` |
| The image `ghcr.io/mark-me/music_explorer` | `ghcr.io/mark-me/groove-atlas` |

### ✨ Added

- [Loading a collection](features/loading.md) from Discogs, which goes on where it was after a stop.
- [Artists](features/artists.md) and [records](features/records.md): five at random, all of them, search, and a page for each.
- [Not in your collection](features/not-in-your-collection.md): what an artist also released and you do not have.
- [Connections](features/connections.md): who played with whom, and the way from one artist to another.
- A password for every page, when you set one.
- A Docker image for amd64 and arm64.
