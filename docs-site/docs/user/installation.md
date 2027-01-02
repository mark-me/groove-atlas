---
icon: lucide/download
---

# Installation

Groove Atlas runs as two Docker containers: the app, and [Redis](https://redis.io), which passes the loading job from the web pages to the background worker.

## 📦 Install with Docker Compose {#install-with-docker-compose}

1. Get the repository:

    ```bash
    git clone https://github.com/mark-me/groove-atlas.git
    cd groove-atlas/docker
    ```

    The commands below are for this folder, `docker`.

2. Make the folder that holds the database and your Discogs login:

    ```bash
    sudo mkdir -p /data/groove-atlas
    ```

3. Make a key for the app at Discogs: open [Settings → Developers](https://www.discogs.com/settings/developers) and choose **Create an application**. Only a name is needed.

    Copy `.env.example` to `.env`, and fill in the key and the secret:

    ```bash
    cp .env.example .env
    ```

    To have the app ask for a password, fill in `GROOVE_ATLAS_PASSWORD` too. You then log in once per browser, and stay logged in until 30 days after your last visit. **Log out** is in the menu.

    For a message on your phone when a load is done, fill in `GROOVE_ATLAS_NTFY_URL`: see [Get a message](settings.md#message).

    To have a load start by itself each week or month, fill in `GROOVE_ATLAS_LOAD_AT`: see [Let a load start by itself](settings.md#schedule).

    The app reads `.env` once, at the first start, and keeps your settings in a file of its own: see [The file with settings](settings.md#file).

4. In `docker-compose.yml`, set `GROOVE_ATLAS_URL` to the address at which you open the app, such as `http://my-server:5000`. Discogs sends you back to it after logging in.

5. Start the containers. The first time, Docker gets the image:

    ```bash
    docker compose up -d
    ```

6. Open that address. Without a collection, the app opens its settings page.

Later you change them on the [settings page](settings.md), not in `.env`.

## ⬆️ Update {#update}

Get the newest release, and start it, in the folder with your `docker-compose.yml`:

```bash
docker compose pull
docker compose up -d
```

**What is new?** The first page you open on the new version tells it, in a window. At the top it says whether you have to load your collection again, and for what. You can always look at your collection as it was.

- **Got it** closes the window, for all your devices. **What is new in it**, on [About](exploring.md#about), opens it again.
- **Did you skip versions?** Then it has those as well, and says for all of them together what needs a load.
- **No time for a load now?** **Loading**, in the settings, [keeps saying](settings.md#loading) what it brings.
- **Guests** do not see it: it waits for you.
- **After your first installation** there is none, as everything is new then. Nor after going back to an older version.

`latest` is the newest release. To stay on one, put its version in `docker-compose.yml`, such as `ghcr.io/mark-me/groove-atlas:0.25.0`; the [versions](https://github.com/mark-me/groove-atlas/pkgs/container/groove-atlas) are on GitHub. A restart interrupts a load that is running; it [goes on](connect-discogs.md#resume) by itself afterwards.

### From before v0.17.0 {#to-docker-folder}

`docker-compose.yml` moved to the folder `docker` in v0.17.0. The two commands above need nothing of the repository, so when you never get its newer files with `git pull`, you can leave all as it is. To move along:

1. Stop the app, and keep your own files outside the repository:

    ```bash
    docker compose down
    cp docker-compose.yml .env ..
    ```

2. Get the new files:

    ```bash
    git checkout docker-compose.yml
    git pull
    mv ../.env docker/.env
    cd docker
    ```

3. What you had changed in `docker-compose.yml`, such as a port or `TZ`, you change in the new one too. Your old one is in the folder above the repository.

4. Start the app: `docker compose up -d`. Your collection and your settings are in `/data/groove-atlas`, and stay as they were.

## 💾 What is stored where {#storage}

Everything is in `/data/groove-atlas` on the host.

| Path | Holds |
| ---- | ----- |
| `collection.db` | Your collection |
| `answers.db` | What Discogs answered to your loads, for later versions of the app. It is not in the backups. You can delete it when no load is running: the next load starts a new one, and nothing on the pages changes. During a load there are also `answers.db-wal` and `answers.db-shm` |
| `collection_load.db` | The load that is running, or that [did not finish](connect-discogs.md#resume) |
| `collection_load.failed` | Where the last load stopped, when that was with an error |
| `collection_load.lock` | Empty; it keeps a second load away |
| `collection_load.times` | How often a load went on by itself after an interruption |
| `hidden.yml` | The albums you chose [Not for me](discover.md#not-for-me) for, a line for each. It is not in the backups. Without it, nothing is hidden |
| `shopping.yml` | The albums you chose [Look for it](discover.md#look-for-it) for, a line for each. It is not in the backups. Without it, only your wantlist is on the list |
| `labels.yml` | The labels of which you chose to see [what you miss](collection.md#label-missing), a line for each. It is not in the backups. Without it, none is turned on |
| `trip.yml` | The year you are in on [the trip through time](play.md#trip). It is not in the backups. Without it, the trip begins at the first year |
| `sets.yml` | [Your sets](play.md#sets) and [those of guests](settings.md#guest-sets), with their tracks. It is not in the backups. Without it, there are no sets |
| `journey.yml` | [The logbook](explorer.md#logbook) of the explorer, a line for each stop. It is not in the backups. Without it, your journey begins anew |
| `course.yml` | [The course](explorer.md#course) you have set in the explorer. It is not in the backups. Without it there is no course |
| `journey-guests.yml`, `course-guests.yml`, `trip-guests.yml` | The same three [of your guests](settings.md#guest-journey), who share them. They are not in the backups |
| `seen.yml` | The version of which you have seen [what is new](#update). Without it, the window with that comes once more |
| `settings.yml` | [Your settings](settings.md#file). The passwords are hashes; the key of Discogs and the address for messages are plain text |
| `secrets.yml` | The access token for your Discogs account, as plain text |
| `session.key` | The key that keeps you logged in, when there is a password |
| `backup/` | Copies of the database from before a load. Those of the last five days with a load stay, or [as many as you choose](settings.md#backups). This is how to [go back to one](troubleshooting.md#restore) |
| `redis/` | The data of Redis |

!!! warning "Before you open the app to the internet"
    Set [a password](settings.md#password), and put the app behind a reverse proxy with HTTPS: without it, the password can be read along the way. Without a password, anyone who can open the app can see your collection and start a load.
