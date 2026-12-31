---
icon: lucide/link
---

# Connecting Discogs

The app reads your collection with your permission, which you give once on the Discogs website. It never sees your password.

## 🔑 Give access {#access}

1. Choose **Settings** in the menu. On a phone, the menu is behind the button in the top right corner.
2. Choose **Allow Discogs access**. Discogs opens in a new tab. Access belongs to the key of the app: after another key, the page asks for it again.
3. Log in and approve the request. Discogs sends you back to the app.

The tab **Discogs** now says that the app has access, and you can load your collection.

!!! note "Back on a page that does not exist?"
    Discogs sends you to the **Address of the app**, on the tab **Discogs** of the settings.

## 📥 Load your collection {#load}

Choose **Load now** in **Settings**, on the tab **Loading**. The page shows which record is being loaded, how far the whole load is and, after the first ten records, about how long it still takes. Below that are the steps of the load: a check for what is done, and yellow for the one that runs. The last, **What Wikidata knows of your artists**, is only there when you have [turned it on](settings.md#places). You can close the page; the load goes on, and its progress is back when you open the settings again. When it is done, **Open your collection** leads to your records.

![A load that is under way: a record with a satellite around it, the record that is being loaded, the percentage and the time left](../images/screens/load.webp){ .screenshot loading=lazy }

The first load can take hours: a collection of 1,483 records by 737 artists took about nine. The app asks Discogs for each record, each artist and every release of that artist, and Discogs limits how many questions it answers per minute. A later load only fetches the details of what is new, [some lists again](#refresh), [some pictures](#pictures) and [some of the albums you miss](#albums).

The pages keep showing the old collection until the load is done.

### New releases of your artists {#refresh}

Artists go on making records. Each load therefore also fetches the lists of what your artists released again: those of 50 artists, the oldest lists first. With 737 artists and a load every week, each list is renewed about every fifteen weeks. The page of an artist says from when its list is.

This comes after the records. Artists that are new in this load are not fetched twice, so in a first load there is nothing to do here.

### Pictures of people {#pictures}

The artists of your records get their picture along with the rest. For the [people](connections.md#people) on them, each load fetches 200, which takes a few minutes: those on the most of your records first, and only who is on two or more. Until then, they have the small picture that came along with an artist of yours, or a standard one. Someone without a picture at Discogs keeps the standard one.

### Your wantlist {#wantlist}

Each load reads your wantlist, for the marks in [Discover](discover.md#wantlist) and the list for [in the shop](discover.md#to-look-for). When Discogs does not give it, the app keeps the one it had.

### Albums you miss {#albums}

Each load also asks for the genres, tracks and videos of 500 albums you do not have, which takes about nine minutes. Of each artist these are the ten best known, and what most people have goes first. When you ask [what you miss of a label](collection.md#label-missing), the best known fifty of that label go before them. Each album is asked for once. With the genres, [Discover](discover.md) puts an album under its own genre, and the rest is on [its page](discover.md#album).

### Make it your own

Once your collection is there, you can let the app [load by itself](settings.md#schedule){#schedule}, [choose the currency](settings.md#currency){#currency} of the prices and [get a message](settings.md#message){#message} when a load is done.

### When a load stops halfway {#resume}

When the computer or the app restarts during a load, the load goes on by itself within a minute after the app runs again. When it is cut off again after going on five times, it waits for you, as after an error.

After an error it waits for you. The settings page then says at which record it stopped, with the button **Continue**. See [The load has stopped](troubleshooting.md#stopped).

Both ways it goes on with the artist where it stopped, and what was fetched before stays.

To start from the beginning instead, stop the app with `docker compose stop`, delete the files whose name starts with `collection_load` from `/data/groove-atlas`, and start the app again.

!!! note "What Discogs cannot give"
    The load skips the details of such a record and goes on. It is in the lists, but its own page says "Not found". An artist that Discogs cannot give is missing from the lists. The log of the app names them, and the next load tries again.

## 🚪 Withdraw access

Remove the app from the list of applications in your Discogs account settings, and delete `/data/groove-atlas/secrets.yml`.
