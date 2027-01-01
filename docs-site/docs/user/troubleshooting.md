---
icon: lucide/life-buoy
---

# When Something Goes Wrong

What you may run into, and how to get going again. Run the commands in the folder with your `docker-compose.yml`.

## 🔎 Look in the log first {#log}

The log says what the app was doing, and what went wrong:

```bash
docker compose logs --tail 100 groove-atlas
```

To see only what looks like trouble:

```bash
docker compose logs groove-atlas | grep -E "ERROR|WARNING"
```

A warning is often harmless, such as an artist without pictures. A new container starts with an empty log, so look before you update.

## 🚪 Opening the app

### The app does not answer {#no-answer}

See whether both containers run:

```bash
docker compose ps
```

- **`redis` is missing or keeps restarting:** the app waits for it, and does not answer until it is there. `docker compose logs redis` says why. Another container may have the name `redis` already.
- **`groove-atlas` is missing:** another program may use port 5000. In `docker-compose.yml`, change `5000:5000` to `5001:5000` for instance, and the port of `url` in [`settings.yml`](settings.md#file) with it.

After a change, run `docker compose up -d`.

### You forgot the password {#password}

Write another one after `password:` in [`settings.yml`](settings.md#password). Every browser then has to log in again. Your collection stays.

### "The settings cannot be read" {#settings}

There is a mistake in [`settings.yml`](settings.md#file), and the page says on which line. Correct it in the file, and open the page again. When the file is gone, `docker compose restart` makes a new one from `.env`, or an empty one.

## 🔗 Connecting to Discogs

| What you see | What to do |
| ------------ | ---------- |
| "The app has no key to identify itself to Discogs" | Fill in the key and secret on the settings page, under **Discogs**. Step 3 of the [installation](installation.md#install-with-docker-compose) says where they come from. |
| "Discogs does not answer, or does not accept the key of the app" | Open [Discogs](https://www.discogs.com) to see whether it works. If it does, compare the key and the secret with those at Discogs. |
| After you approve, a page that cannot be found | Discogs sends you to the **Address of the app** on the settings page. Set it, on the tab **Discogs**, to the address at which you open the app. |

After a change, open the settings page again and choose **Allow Discogs access** again.

## 📥 Loading

### The load has stopped {#stopped}

**Continue** on the settings page goes on where it stopped. Nothing that was loaded is lost.

- **"Discogs did not answer, also not after trying again":** wait until Discogs or your connection works again, and choose **Continue**.
- **"Something went wrong":** choose **Continue** once. When it stops at the same record again, the [log](#log) says why. Please [report it](https://github.com/mark-me/groove-atlas/issues), with the last lines of the log. Read them through first, as they hold names from your collection.
- **It was cut off five times:** something ends it each time. Look for `signal 9` in the log: the computer, or a limit on the container, then has too little memory.

### No message about a load {#no-message}

A message that cannot be sent is in the [log](#log):

```bash
docker compose logs groove-atlas | grep "Cannot send the message"
```

- **`status 401` or `status 403`:** the topic needs an access token, or another one.
- **`status 301` or another one that starts with 3:** the address leads to another one. Most often it needs `https://`.
- **`MissingSchema`:** the address has to start with `https://` or `http://`.
- **`ConnectionError` or `ConnectTimeout`:** the app cannot reach the server.

Nothing there? Then see whether `ntfy_url` is filled in, and whether you are subscribed to the same topic. [How to set it up](settings.md#message).

### No load started by itself {#no-schedule}

The settings page says when the next load is. When it does not:

- **It says that the setting is wrong:** choose the day and the time on the page, and save.
- **Load by itself** is **Never**: choose **Every week** or **Every month**, a day and a time, and save. What is in `.env` does not count any more.

When the moment has passed without a load:

- **The app was off, or the computer slept:** the load waits for the next week or month. Choose **Load now** to load at once.
- **The time is off by some hours:** set `TZ` in `docker-compose.yml` to your time zone.
- **The app has no access to Discogs:** the settings page then asks for it.

### A record or an artist is missing {#missing}

- **You added it at Discogs after the last load:** start a new load. It only fetches the details of what is new.
- **Discogs could not give it:** the load skipped it, and the next one tries again. This shows what was skipped:

    ```bash
    docker compose logs groove-atlas | grep -E "Could not|Discogs does not give"
    ```

    "Various" and "No Artist" are among them when you have records by them, as Discogs does not have them as artists. Your records by them are there, with "Various" or "Unknown artist" in the place of a link.

- **It has no page of its own:** an artist who only plays on your records has none. **Connections** shows who they are, when they tie your artists together.

### Connections is empty {#no-connections}

The network is made at the end of a load. Load your collection again when the last load was before the app had this page. A small collection can also have no ties to show.

## ⏪ Going back to an earlier collection {#restore}

Before each new load, the app copies the database to the folder `backup`. It keeps those of the last five days with a load, or [as many as you choose](settings.md#backups). To go back to one of those:

1. Stop the app:

    ```bash
    docker compose stop groove-atlas
    ```

2. See which backups there are. The name has the date and time:

    ```bash
    ls /data/groove-atlas/backup
    ```

3. Put what is there now aside, an unfinished load too, as that would take the place of the backup again:

    ```bash
    sudo mkdir /data/groove-atlas/replaced
    sudo sh -c 'mv /data/groove-atlas/collection* /data/groove-atlas/replaced/'
    ```

4. Copy the backup to its place, with the name you chose in step 2:

    ```bash
    sudo cp /data/groove-atlas/backup/collection_20260131_200000.db /data/groove-atlas/collection.db
    ```

5. Start the app, and look whether your collection is what you expect:

    ```bash
    docker compose start groove-atlas
    ```

When all is well, delete the folder `replaced`. You stay connected to Discogs.
