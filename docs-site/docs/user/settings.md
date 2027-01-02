---
icon: lucide/settings
---

# Settings

**How do I want it to work?** **Settings** in the menu connects the app to Discogs, loads your collection, and holds what you can choose.

![The settings page, open on the tab Loading](../images/screens/settings.webp){ .screenshot loading=lazy }

| Tab | What you do there |
| ---- | ----------------- |
| [**Loading**](#loading) | Load your collection now or let a load start by itself, choose whether it looks up where your artists come from, get a message when it is done, and choose how many backups stay |
| [**Discogs**](#discogs) | Give access to your account, fill in the key and secret and the address of the app, and choose the currency |
| [**Password**](#password) | Set the password, change it or remove it, and let guests in with one of their own |

The page opens on **Loading**, and on **Discogs** as long as the app has no access to your account. **A yellow dot** on a tab says that something on it needs your attention.

- **Each form has its own Save.** A change counts at once. A load that runs goes on with the settings it started with.
- **What cannot be right is not saved.** The page says why, next to the field.
- **Secrets are not shown**: of the key and secret of Discogs and the address for messages, the page only says that they are saved. Fill in another one to change it.

## 🛰️ Loading {#loading}

**Load now** fetches what is new in your collection, and shows how far it is. See [Load your collection](connect-discogs.md#load), and [how to go on](connect-discogs.md#resume) after an error.

**A new load brings more** is above it when something came in with an update that needs [a new load](connect-discogs.md#load), with for what. It goes once a load of the version you run is done, and not when you close the window with [what is new](installation.md#update).

### ⏰ Let a load start by itself {#schedule}

A load can start by itself, once a week or once a month. Set **Load by itself** to **Every week** or **Every month**, and choose the day and the time. The page then says when the next load is.

The time is that of the time zone in `docker-compose.yml`: change `TZ` when you live elsewhere than in the Netherlands. In [the file](#file) it is a day, in English, and a time: `load_at: sunday 03:00`, or `load_at: day 15 03:00` for every month.

- **A load that runs already** at that moment just goes on, and one that had stopped is continued.
- **A day of the month** goes up to 28, as every month has that one.
- **When the app is off** at that moment, nothing is loaded until the next week or month. Choose a time at which the computer is on.

With [a message](#message) you hear when it has worked, and when it has not.

### 🌍 What Wikidata knows of your artists {#places}

With **Ask Wikidata about my artists**, the next load gets the places for [the map](connections.md#places), and which albums are studio albums, for [Nearly complete](discover.md#nearly). With it you can also see [what you miss of a label](collection.md#label-missing). It is off until you turn it on, as it is the only thing about your collection that the app asks of anyone but Discogs.

- **What Wikidata gets to know**: the numbers that your artists have at Discogs, those of the labels of which you ask what you miss, and the name and version of this app. It asks for the albums only of artists of whom you have three or more. Not your name, your account or which records you have. As with every website, it also sees the internet address the question comes from.
- **How far it is**: it is the last [step of the load](connect-discogs.md#load). Only what your labels released is asked before the first step.
- **When Wikidata does not answer**, the load is done all the same, and the next one asks again. The step then has an exclamation mark instead of a check, and the page says why.
- **When you turn it off**, all of it is gone from the pages at once. The next load removes it from your collection.

### 💬 Get a message when it is done {#message}

The app can send a message to your phone when a load is done, or has stopped and waits for you. It does so through [ntfy](https://ntfy.sh), which is free and needs no account.

1. Install the ntfy app on your phone, and subscribe to a topic. Choose a name that nobody guesses, such as `groove-atlas-` with a row of random letters: whoever knows the name can read the messages.
2. Under **Messages**, on the tab **Loading**, fill in its address, such as `https://ntfy.sh/groove-atlas-k3v9x2q7`, and choose **Save**. It counts from the next load that starts.
3. Choose **Send a test message**. The page says whether it was sent, and it is on your phone in a moment.

**Remove the address** ends the messages.

The message says how many records there are, or at which record the load stopped. It has no names or titles from your collection.

A load that is interrupted and goes on by itself sends nothing until it is done. Without internet no message gets through, also not later.

!!! note "Your own ntfy server"
    Use its address instead, with `https://` when it has that. For a topic that needs an access token, put the token in front, after a colon: `https://:tk_yourtoken@ntfy.example.org/groove-atlas`.

### 🗄️ Backups {#backups}

Before each new load the app copies the database, so you can [go back](troubleshooting.md#restore) when a load went wrong. **Backups** shows which copies there are, how much room they take together, and how much is free on the disk.

**Keep the last** says how many stay: 3, 5, 10 or 20. It is five until you choose.

- **One for each day.** When you load more than once on a day, the first stays, which is how it was before all of them. The newest stays next to it until a later day has one.
- **A lower number counts from the next load on.** The oldest then go, once the new backup is whole.
- **Only the app's own backups go**, by their name: `collection_`, the date and the time. Anything else in the folder stays.
- **With too little room** for a backup and the copy that a load works in, the load does not begin. The page says how much it needs, and your collection stays as it is.

In [the file](#file) it can be any number from 1 on: `backups: "7"`.

## 🔗 Discogs {#discogs}

- **The access** to your account, and the key and secret that the app has for it. See [Give access](connect-discogs.md#access).
- **The address of the app** is the one at which you open it. Discogs sends you back to it when you give access, so with a wrong one that fails.

### 💶 Choose the currency {#currency}

Each load keeps the lowest price that each of your records is offered for. That is in the currency of your Discogs account, unless you choose another one here. The list has the ones that Discogs has. With another one in [the file](#file), the page says so, and the currency of your account counts.

- **It counts from the next load on.** Prices from before stay as they are, in the currency they were in.
- **What Discogs estimates for your whole collection** stays in the currency of your account.

## 🔑 The password {#password}

Here you set a password, change it or remove it. To change or remove it, fill in the one of now as well. After that, every browser has to log in again, yours too. Without a password, everybody who can open the app can also change its settings.

**Forgot it?** Write a new one after `password:` in [the file](#file), and open the app. The app then replaces it by a hash: a text from which nobody can read the password. With nothing after `password:` the app asks for none.

### 👋 A password for guests {#guests}

Do others want to look through your records? Set a second password under **A password for guests**, and give them that one. Who logs in with it sees **Guest** in the menu, next to **Log out**.

| | You | A guest |
| - | --- | ------- |
| Look at everything, search, have an evening put together, play the quiz | ✓ | ✓ |
| Go from star to star in the explorer, set a course, and go through time | ✓ | ✓, [on a journey of their own](#guest-journey) |
| Make sets, and change those of guests | ✓ | ✓ |
| Change your sets | ✓ | — |
| **Not for me**, **Look for it** and **Found it**, and choosing what you miss of a label | ✓ | — |
| What the collection is worth, and prices | ✓ | — |
| Loads, settings, and the access to Discogs | ✓ | — |

- **Your list to look for** is there for a guest to read, in [In the shop](discover.md#shop). That is handy for who wants to give you a record.
- **First a password of your own.** Without that, everybody is the owner. Remove yours, and the one for guests goes too.
- **The two cannot be the same.** To set, change or remove the one for guests, fill in your own.
- **Another password for guests** logs out your guests, and not you. Another one of your own logs out you, and not them.
- **All guests share it**, so the app does not know who of them is who.

Forgot which one you gave them? Nobody can read it back, so set another one.

#### 🚀 A journey of their own {#guest-journey}

They begin at the tab **Explorer** of **Home**. Guests have one [logbook](explorer.md#logbook) together, with its own [course](explorer.md#course), and a year of their own on [the trip through time](play.md#trip). Wherever they land, and also when they begin a new log, yours stays as it was. You do not see theirs, and they do not see yours. **Go on with your journey** on **Home** is of who looks.

#### 💿 Sets of guests {#guest-sets}

A guest can put [a set](play.md#sets) together too. It is in the same list as yours, with **by a guest** next to it. They see your sets, also **At the turntable**, and change only those that guests made. You can change all of them. What you made before there were guests is yours.

## 📄 The file with settings {#file}

The page keeps your settings in `/data/groove-atlas/settings.yml`, next to your collection. An update of the app leaves the file alone. You can also change it by hand, which you need when you [forgot the password](#password).

| Name | What it is |
| ---- | ---------- |
| `url` | The address at which you open the app. Discogs sends you back to it |
| `password` | Asked for when you open the app. See [below](#password) |
| `guest_password` | The one [for guests](#guests). It needs a `password` as well |
| `discogs_consumer_key`, `discogs_consumer_secret` | The key and secret of the app, from step 3 of the [installation](installation.md#install-with-docker-compose) |
| `currency` | [The currency](#currency) for the prices |
| `load_at` | When a load [starts by itself](#schedule) |
| `ntfy_url` | Where [a message](#message) about a load goes |
| `backups` | [How many backups](#backups) stay, between quotes. Five without it |
| `places` | `wikidata` to look up [where your artists come from, and which albums are studio albums](#places) |

To change one, open the file as the user `root`, and put the value after the name, a colon and a space:

```bash
sudo nano /data/groove-atlas/settings.yml
```

- **A change counts at once**, as on the page. Saving on the page writes the whole file, so remarks of your own in it are lost.
- **Put a number, `yes` or `no`, or a text with a `#` or a colon between quotes**: `password: "0123"`.
- **A name with nothing after it** is a setting that you do not use.
- **With a mistake in the file** no page opens, but one that says on which line it is. So a typing error never opens the app without its password. Correct the file, and open the page again.
- **Keep the file to yourself**: the key of Discogs and the address for messages can be read in it.

!!! note "Coming from `.env`"
    Before v0.7.0 the settings were in `.env` and `docker-compose.yml`. The first time that the app starts without `settings.yml`, it makes the file from them. After that it does not use them any more, and the settings page names the ones that you can remove. `REDIS_URL` and `TZ` stay in `docker-compose.yml`.
