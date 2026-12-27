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

Loading does not work. The **Start** button on the settings page runs a simulation that shows progress bars and stores nothing. The real load is not behind a button, and stops with an error. See [Known Issues](../project/known-issues.md#loading).

## 🚪 Withdraw access

Remove the app from the list of applications in your Discogs account settings, and delete `/data/music-explorer/secrets.yml`.
