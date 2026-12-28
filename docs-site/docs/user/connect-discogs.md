---
icon: lucide/link
---

# Connecting Discogs

The app reads your collection with your permission, which you give once on the Discogs website. It never sees your password.

## 🔑 Give access

1. Open the settings with the gear in the top right corner.
2. Choose **Allow Discogs access**. Discogs opens in a new tab.
3. Log in and approve the request. Discogs sends you back to the app.

The settings page now shows **Retrieve Discogs data** instead.

!!! note "Back on a page that does not exist?"
    Discogs sends you to the address in `GROOVE_ATLAS_URL`. See step 4 of the [installation](installation.md#install-with-docker-compose).

## 📥 Load your collection

Choose **Start** on the settings page. Two bars show the progress: one for your records, and one for the artist that is being read. You can close the page; the load goes on, and the bars are back when you open the settings again.

The first load can take hours. The app asks Discogs for each record, each artist and every release of that artist, and Discogs limits how many questions it answers per minute. A later load only fetches the details of what is new.

The pages keep showing the old collection until the load is done.

### When a load stops halfway {#resume}

When the computer or the app restarts during a load, the load goes on by itself once the app runs again.

After an error it waits for you. The settings page then shows **Continue** instead of **Start**.

Both ways it goes on with the artist where it stopped, and what was fetched before stays.

To start from the beginning instead, stop the app with `docker compose stop`, delete the files whose name starts with `collection_load` from `/data/groove-atlas`, and start the app again.

!!! note "A record that Discogs cannot give"
    The load skips the details of such a record and goes on. It is in the lists, but its own page says "Not found". The log of the app names it.

## 🚪 Withdraw access

Remove the app from the list of applications in your Discogs account settings, and delete `/data/groove-atlas/secrets.yml`.
