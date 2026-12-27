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

!!! note "Do this on the computer that runs the app"
    Discogs always sends you back to `http://localhost:5000`, whatever address is configured. From another device you end up on a page that does not exist. See [Known Issues](../project/known-issues.md#deployment).

## 📥 Load your collection

Choose **Start** on the settings page. Two bars show the progress: one for your records, and one for the artist that is being read. You can close the page; the load goes on, and the bars are back when you open the settings again.

The first load can take hours. The app asks Discogs for each record, each artist and every release of that artist, and Discogs limits how many questions it answers per minute. A later load only fetches the details of what is new.

The pages keep showing the old collection until the load is done. When a load fails, they keep it, and the next one starts again from there.

!!! note "A record that Discogs cannot give"
    The load skips the details of such a record and goes on. It is in the lists, but its own page gives an error. The log of the app names it.

## 🚪 Withdraw access

Remove the app from the list of applications in your Discogs account settings, and delete `/data/music-explorer/secrets.yml`.
