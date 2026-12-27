---
icon: lucide/house
title: Music Explorer
description: Self-hosted web app to rediscover the music collection you keep on Discogs.
---

# Music Explorer

![Music Explorer](images/logo.svg){ align=right width="120" }

Music Explorer is a self-hosted web app for people who keep their record collection on [Discogs](https://www.discogs.com). It copies your collection into a database of its own and shows it in a way that invites you to play something you had forgotten: five random artists or records at a time, with a refresh button.

!!! warning "Loading a collection does not work"
    The app starts and connects to Discogs, but the step that loads your collection fails, so there is nothing to explore after a new installation. [Known Issues](project/known-issues.md#loading) says what is broken and in which order to fix it.

## 🎵 What it shows

- Random picks from your artists and from your records
- All artists and all records, with search
- Per artist: profile, records you own, group members, groups, offshoots and similar artists
- Per record: artists, tracks and videos

## 🧭 Where to go

| You want to | Read |
| ----------- | ---- |
| Install the app and use it | [User Guide](user/index.md) |
| Change the code | [Architecture & Development](developer/index.md) |
| Know what is broken | [Known Issues](project/known-issues.md) |
