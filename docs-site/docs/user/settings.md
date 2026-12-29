---
icon: lucide/settings
---

# Settings

**How do I want it to work?** **Settings** in the menu connects the app to Discogs and loads your collection. What you choose for that is in `.env`, next to `docker-compose.yml`.

| On the page | See |
| ----------- | --- |
| **Allow Discogs access** | [Give access](connect-discogs.md#access) |
| **Start**, and how far a load is | [Load your collection](connect-discogs.md#load) |
| **Continue**, after an error | [When a load stops halfway](connect-discogs.md#resume) |
| When the next load is | [Load every week](#schedule) |
| A currency that Discogs does not have | [Choose the currency](#currency) |

## ⏰ Load every week {#schedule}

A load can start by itself, once a week. Put the day, in English, and the time in `.env`, and run `docker compose up -d`:

```bash
GROOVE_ATLAS_LOAD_AT=sunday 03:00
```

The time is that of the time zone in `docker-compose.yml`: change `TZ` when you live elsewhere than in the Netherlands. The settings page says when the next load is.

- **A load that runs already** at that moment just goes on, and one that had stopped is continued.
- **When the app is off** at that moment, nothing is loaded until the next week. Choose a time at which the computer is on.

With [a message](#message) you hear when it has worked, and when it has not.

## 💶 Choose the currency {#currency}

Each load keeps the lowest price that each of your records is offered for. That is in the currency of your Discogs account, unless you choose another one in `.env`:

```bash
GROOVE_ATLAS_CURRENCY=EUR
```

Then run `docker compose up -d`. You can choose from AUD, BRL, CAD, CHF, DKK, EUR, GBP, JPY, MXN, NZD, SEK, USD and ZAR: those are the ones Discogs has. The settings page says so when it is another one, and the currency of your account then counts.

- **It counts from the next load on.** Prices from before stay as they are, in the currency they were in.
- **What Discogs estimates for your whole collection** stays in the currency of your account.

## 💬 Get a message when it is done {#message}

The app can send a message to your phone when a load is done, or has stopped and waits for you. It does so through [ntfy](https://ntfy.sh), which is free and needs no account.

1. Install the ntfy app on your phone, and subscribe to a topic. Choose a name that nobody guesses, such as `groove-atlas-` with a row of random letters: whoever knows the name can read the messages.
2. Put its address in `.env`, and run `docker compose up -d`. A load that is running then [goes on](connect-discogs.md#resume) by itself.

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
