---
icon: lucide/link
---

# Connecting Discogs

The app reads your collection with your permission, which you give once on the Discogs website. It never sees your password.

## 🔑 Give access

1. Choose **Settings** in the menu. On a phone, the menu is behind the button in the top right corner.
2. Choose **Allow Discogs access**. Discogs opens in a new tab.
3. Log in and approve the request. Discogs sends you back to the app.

The settings page now shows **Retrieve Discogs data** instead.

!!! note "Back on a page that does not exist?"
    Discogs sends you to the address in `GROOVE_ATLAS_URL`. See step 4 of the [installation](installation.md#install-with-docker-compose).

## 📥 Load your collection {#load}

Choose **Start** on the settings page. The page shows which record is being loaded, how far the whole load is and, after the first ten records, about how long it still takes. You can close the page; the load goes on, and its progress is back when you open the settings again. When it is done, **Open your collection** leads to your records.

![A load that is under way: a record with a satellite around it, the record that is being loaded, the percentage and the time left](../images/screens/load.webp){ .screenshot loading=lazy }

The first load can take hours: a collection of 1,483 records by 737 artists took about nine. The app asks Discogs for each record, each artist and every release of that artist, and Discogs limits how many questions it answers per minute. A later load only fetches the details of what is new, [some lists again](#refresh) and [some pictures](#pictures).

The pages keep showing the old collection until the load is done.

### New releases of your artists {#refresh}

Artists go on making records. Each load therefore also fetches the lists of what your artists released again: those of 50 artists, the oldest lists first. With 737 artists and a load every week, each list is renewed about every fifteen weeks. The page of an artist says from when its list is.

This comes after the records. Artists that are new in this load are not fetched twice, so in a first load there is nothing to do here.

### Pictures of people {#pictures}

The artists of your records get their picture along with the rest. For the [people](exploring.md#people) on them, each load fetches 200, which takes a few minutes: those on the most of your records first, and only who is on two or more. Until then, they have the small picture that came along with an artist of yours, or a standard one. Someone without a picture at Discogs keeps the standard one.

### Load every week {#schedule}

A load can start by itself, once a week. Put the day, in English, and the time in `.env`, and run `docker compose up -d`:

```bash
GROOVE_ATLAS_LOAD_AT=sunday 03:00
```

The time is that of the time zone in `docker-compose.yml`: change `TZ` when you live elsewhere than in the Netherlands. The settings page says when the next load is.

- **A load that runs already** at that moment just goes on, and one that had stopped is continued.
- **When the app is off** at that moment, nothing is loaded until the next week. Choose a time at which the computer is on.

With [a message](#message) you hear when it has worked, and when it has not.

### Choose the currency {#currency}

Each load keeps the lowest price that each of your records is offered for. That is in the currency of your Discogs account, unless you choose another one in `.env`:

```bash
GROOVE_ATLAS_CURRENCY=EUR
```

Then run `docker compose up -d`. You can choose from AUD, BRL, CAD, CHF, DKK, EUR, GBP, JPY, MXN, NZD, SEK, USD and ZAR: those are the ones Discogs has. The settings page says so when it is another one, and the currency of your account then counts.

- **It counts from the next load on.** Prices from before stay as they are, in the currency they were in.
- **What Discogs estimates for your whole collection** stays in the currency of your account.

### Get a message when it is done {#message}

The app can send a message to your phone when a load is done, or has stopped and waits for you. It does so through [ntfy](https://ntfy.sh), which is free and needs no account.

1. Install the ntfy app on your phone, and subscribe to a topic. Choose a name that nobody guesses, such as `groove-atlas-` with a row of random letters: whoever knows the name can read the messages.
2. Put its address in `.env`, and run `docker compose up -d`. A load that is running then [goes on](#resume) by itself.

    ```bash
    GROOVE_ATLAS_NTFY_URL=https://ntfy.sh/groove-atlas-k3v9x2q7
    ```

3. To see that the topic works, send it a message yourself:

    ```bash
    curl -d "Test" https://ntfy.sh/groove-atlas-k3v9x2q7
    ```

The message says how many records there are, or at which record the load stopped. It has no names or titles from your collection.

A load that is interrupted and goes on by itself sends nothing until it is done. Without internet no message gets through, also not later.

!!! note "Your own ntfy server"
    Use its address instead, with `https://` when it has that. For a topic that needs an access token, put the token in front, after a colon: `https://:tk_yourtoken@ntfy.example.org/groove-atlas`.

### When a load stops halfway {#resume}

When the computer or the app restarts during a load, the load goes on by itself within a minute after the app runs again. When it is cut off again after going on five times, it waits for you, as after an error.

After an error it waits for you. The settings page then says at which record it stopped, with the button **Continue**. See [The load has stopped](troubleshooting.md#stopped).

Both ways it goes on with the artist where it stopped, and what was fetched before stays.

To start from the beginning instead, stop the app with `docker compose stop`, delete the files whose name starts with `collection_load` from `/data/groove-atlas`, and start the app again.

!!! note "What Discogs cannot give"
    The load skips the details of such a record and goes on. It is in the lists, but its own page says "Not found". An artist that Discogs cannot give is missing from the lists. The log of the app names them, and the next load tries again.

## 🚪 Withdraw access

Remove the app from the list of applications in your Discogs account settings, and delete `/data/groove-atlas/secrets.yml`.
