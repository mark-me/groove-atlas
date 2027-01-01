---
icon: lucide/users
---

# A password for guests

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.24.0](../changelog.md#v0240) | Released | [#478](https://github.com/mark-me/groove-atlas/issues/478) | [Logging in](login.md) · [Settings in the app](settings.md) · [Explore from your own records](explorer.md) · [Sets, and the turntable](sets.md) · [A trip through time](trip.md) · [D3](../decisions.md#d3) |

## Why

The app is good company with guests: they can look through your records, travel in the explorer and put a set together. But who gets the password can do everything. They can start a load of hours, change the settings, and empty the logbook of your own journey with one button.

## What you see

On the tab **Password** of the settings there is a second part, **A password for guests**. Set one, and give it to who may look around.

The login page stays as it is: one field. Which password someone fills in decides what they can do. A guest sees **Guest** next to **Log out** in the menu, and no **Settings**.

## What a guest can do {#allowed}

| | You | A guest |
| - | --- | ------- |
| Look at everything, search, have an evening put together, play the quiz | ✓ | ✓ |
| Travel in the explorer, set a course, and go through time | ✓ | ✓ |
| Make sets, and change those of guests | ✓ | ✓ |
| Change your sets | ✓ | — |
| **Not for me**, **Look for it** and **Found it**, and what you miss of a label | ✓ | — |
| What the collection is worth, and prices | ✓ | — |
| Loads, settings, and the access to Discogs | ✓ | — |

- **What a guest cannot do is not there**: no button, no tab and no link to the settings. Where the page says that a load brings something, it says so to a guest without the button.
- **Your list to look for** is there to read, in **In the shop**. That is handy for who wants to give you a record. What you chose **Not for me** for is left out for a guest as it is for you, and the list of those is not shown.
- **Prices** are at two places: the tab **Value**, which a guest does not have, and the lowest price in **Rare and wanted**. How many people have and want a record stays.
- **About** says when the last load was, and not what the settings are.

## Rules for the passwords {#passwords}

- **Nothing changes without one.** With one password the app is as it was, and without any it is open to all, as now.
- **First yours, then that for guests.** Without a password of your own everybody is the owner, so one for guests means nothing. Remove yours, and that for guests goes too. The page says so first.
- **The two cannot be the same.** The page refuses it.
- **Only you set it**, change it or remove it, with your own password. You need not know the one for guests.
- **Another password for guests** ends the logins of guests, and not yours. Another one of your own ends yours, and not theirs.
- **All guests share one password**, and there are no names. The app does not know who of them did something.
- **You are a guest yourself for a while?** Log out, and log in with that password.

## A journey of their own {#journeys}

- **Guests have one logbook together**, with its own course. So when a guest lands somewhere or begins a new log, yours stays as it was. You do not see theirs, and they do not see yours.
- **The trip through time** has a year for you and one for guests, in the same way.
- **Go on with your journey** on **Home** is of who looks.
- **What you hear at an album that you do not have** is asked of Discogs with your access, also for a guest. It is one question for each album, as it is for you.

## Sets {#sets}

- **One list.** You and your guests see all sets, and those of guests say "by a guest".
- **A guest changes only what guests made**: the name, the time, the tracks, and removing it. At one of yours they see it, and **At the turntable**, without the buttons to change it.
- **You can do all**, also with theirs.
- **Add to a set** offers a guest the sets of guests, and a new one.
- **Sets from before** are yours.
- **Two guests can change the same set.** That is as it is now with two browsers.

## Closed unless it is on the list {#closed}

What a guest may open is a list, and everything that is not on it is refused. So an address that is added later, and that nobody thought of, is closed to guests.

- **It goes by address and not by button.** Two links give away the access to Discogs without being a button: `/discogs_access` and `/receive-token`.
- **It is refused by the app itself**, and not only left out of the page.
- **Every address is on one of two lists**, for guests or for the owner alone. One that is on neither fails a test.
- **Where an address both shows and changes**, such as the page of a label, a guest may look and not change.
- **A guest who opens an address of the owner**, from an old tab for instance, gets a page that says "This is for the owner", with the way to **Home** and to **Log out**.

It keeps out who should not change things by accident or out of curiosity. It is no protection against someone who can reach the files of the app.

## Not included

- **Names, accounts and more kinds of access.** [D3](../decisions.md#d3) still says no to those.
- **Looking without a password**, with one only for changes. Whoever can reach the app would then see your collection.
- **Choosing what guests may do**, with a switch for each part.
- **A link or a QR code** that logs a guest in. It would be the password, on paper.
- **Sets or a journey of one guest alone.**

## How it is built {#how}

- **The passwords** are `password` and `guest_password` in `settings.yml`, both as a hash. A file with one for guests and none for the owner, or with twice the same, cannot be used and opens nothing.
- **Who it is** is asked at one place: `is_guest()` in `login.py`, also for the templates. The cookie keeps the proof of the password that fitted, and each request compares it with both.
- **What a guest may open** is `FOR_GUESTS` in `login.py`, and what they may send something to is `CHANGED_BY_GUESTS`. A test goes through all addresses of the app and wants each on one of the lists.
- **The journeys** are in `journey-guests.yml`, `course-guests.yml` and `trip-guests.yml`, next to those of the owner. What reads and writes them is told whose it is, and has no default for it.
- **A set of a guest** has `guests: true` in `sets.yml`. Whose it is is looked at while the file is locked, so it cannot change in between. A version from before loses the mark, and then the set is yours.
- **No browser keeps a page** once there is a password for guests, so going back after another login shows nothing of the owner.

The [developer guide](../../developer/web-app.md) has the rest.
