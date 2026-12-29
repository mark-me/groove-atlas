---
icon: lucide/settings
---

# Settings

**How do I want it to work?** **Settings** in the menu connects the app to Discogs and loads your collection. What you choose for that is in the file [`settings.yml`](#file).

| On the page | See |
| ----------- | --- |
| **Allow Discogs access** | [Give access](connect-discogs.md#access) |
| **Start**, and how far a load is | [Load your collection](connect-discogs.md#load) |
| **Continue**, after an error | [When a load stops halfway](connect-discogs.md#resume) |
| When the next load is | [Load every week](#schedule) |
| A currency that Discogs does not have | [Choose the currency](#currency) |

## 📄 The file with settings {#file}

Your settings are in `/data/groove-atlas/settings.yml`, next to your collection. An update of the app leaves the file alone.

| Name | What it is |
| ---- | ---------- |
| `url` | The address at which you open the app. Discogs sends you back to it |
| `password` | Asked for when you open the app. See [below](#password) |
| `discogs_consumer_key`, `discogs_consumer_secret` | The key and secret of the app, from step 3 of the [installation](installation.md#install-with-docker-compose) |
| `currency` | [The currency](#currency) for the prices |
| `load_at` | When a load [starts by itself](#schedule) |
| `ntfy_url` | Where [a message](#message) about a load goes |

To change one, open the file as the user `root`, and put the value after the name, a colon and a space:

```bash
sudo nano /data/groove-atlas/settings.yml
```

- **A change counts at once.** You do not have to start the app again. A load that runs goes on with the settings it started with.
- **Put a number, `yes` or `no`, or a text with a `#` or a colon between quotes**: `password: "0123"`.
- **A name with nothing after it** is a setting that you do not use.
- **With a mistake in the file** no page opens, but one that says on which line it is. So a typing error never opens the app without its password. Correct the file, and open the page again.
- **Keep the file to yourself**: the key of Discogs and the address for messages can be read in it.

!!! note "Coming from `.env`"
    Before v0.7.0 the settings were in `.env` and `docker-compose.yml`. The first time that the app starts without `settings.yml`, it makes the file from them. After that it does not use them any more, and the settings page names the ones that you can remove. `REDIS_URL` and `TZ` stay in `docker-compose.yml`.

## 🔑 The password {#password}

Write a new password after `password:` and open the app. The app then replaces it in the file by a hash: a text from which nobody can read the password. It writes the whole file for that, so remarks of your own in it are lost. Every browser has to log in again.

With nothing after `password:` the app asks for none.

## ⏰ Load every week {#schedule}

A load can start by itself, once a week. Put the day, in English, and the time in [`settings.yml`](#file):

```yaml
load_at: sunday 03:00
```

The time is that of the time zone in `docker-compose.yml`: change `TZ` when you live elsewhere than in the Netherlands. The settings page says when the next load is.

- **A load that runs already** at that moment just goes on, and one that had stopped is continued.
- **When the app is off** at that moment, nothing is loaded until the next week. Choose a time at which the computer is on.

With [a message](#message) you hear when it has worked, and when it has not.

## 💶 Choose the currency {#currency}

Each load keeps the lowest price that each of your records is offered for. That is in the currency of your Discogs account, unless you choose another one in [`settings.yml`](#file):

```yaml
currency: EUR
```

You can choose from AUD, BRL, CAD, CHF, DKK, EUR, GBP, JPY, MXN, NZD, SEK, USD and ZAR: those are the ones Discogs has. The settings page says so when it is another one, and the currency of your account then counts.

- **It counts from the next load on.** Prices from before stay as they are, in the currency they were in.
- **What Discogs estimates for your whole collection** stays in the currency of your account.

## 💬 Get a message when it is done {#message}

The app can send a message to your phone when a load is done, or has stopped and waits for you. It does so through [ntfy](https://ntfy.sh), which is free and needs no account.

1. Install the ntfy app on your phone, and subscribe to a topic. Choose a name that nobody guesses, such as `groove-atlas-` with a row of random letters: whoever knows the name can read the messages.
2. Put its address in [`settings.yml`](#file). It counts from the next load that starts.

    ```yaml
    ntfy_url: https://ntfy.sh/groove-atlas-k3v9x2q7
    ```

3. To see that the topic works, send it a message yourself:

    ```bash
    curl -d "Test" https://ntfy.sh/groove-atlas-k3v9x2q7
    ```

The message says how many records there are, or at which record the load stopped. It has no names or titles from your collection.

A load that is interrupted and goes on by itself sends nothing until it is done. Without internet no message gets through, also not later.

!!! note "Your own ntfy server"
    Use its address instead, with `https://` when it has that. For a topic that needs an access token, put the token in front, after a colon: `https://:tk_yourtoken@ntfy.example.org/groove-atlas`.
