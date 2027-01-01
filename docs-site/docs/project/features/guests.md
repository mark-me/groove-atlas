---
icon: lucide/users
---

# A password for guests

| Release | Status | Issue | Related |
| ------- | ------ | ----- | ------- |
| [v0.24.0](../roadmap.md#v0240) | In progress | [#478](https://github.com/mark-me/groove-atlas/issues/478) | [Logging in](login.md) · [Settings in the app](settings.md) · [Explore from your own records](explorer.md) · [Sets, and the turntable](sets.md) · [A trip through time](trip.md) · [D3](../decisions.md#d3) |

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

## Done when

- [x] With the password for guests every page opens that is on the list, and every other address is refused, checked by a test that goes through all addresses of the app
- [x] An address that is on neither list fails a test, so a new one is closed until someone chooses
- [x] A guest sees no value and no price, and no button that would be refused, checked by a test
- [x] The two passwords cannot be the same, and the one for guests needs the one of the owner, checked by a test
- [x] Changing one password ends the logins with that one only, checked by a test
- [x] Without a password for guests nothing changes, checked by a test
- [x] A guest who flies, sets a course, begins a new log or travels through time changes nothing in the files of the owner, and the other way round, checked by a test
- [x] The card on **Home** and the road in the sky are of who looks, checked by a test
- [ ] A guest can make a set, and change and remove only sets of guests. The owner can do so with all, checked by a test
- [ ] Sets from before are of the owner, checked by a test
- [ ] The user guide and the developer guide describe all of it, with which files there are

## How it could be built {#how}

No new load is needed. In three tasks, in this order, so that nothing is ever more open than it should be:

1. **The password** ([#479](https://github.com/mark-me/groove-atlas/issues/479)): a guest looks, and changes nothing at all. Until the next two are there, the explorer shows a guest the ways without keeping a log, and sets can be read.
2. **A journey of their own** ([#480](https://github.com/mark-me/groove-atlas/issues/480)).
3. **Sets** ([#481](https://github.com/mark-me/groove-atlas/issues/481)).

### The login {#how-login}

- **`guest_password`** is a new setting in `settings.yml`, a hash like `password`, and also made into one when someone writes it there by hand (`_hide_password`). No variable of the environment: those are only for the first time ([D9](../decisions.md#d9)).
- **A file with a password for guests and none for the owner** cannot be used, and opens nothing. Otherwise a mistake in the name of the one would make everybody the owner.
- **An older version of the app** does not know the setting and refuses the file, as it does with any new setting. Say so in the changelog.
- **`page` in `login.py`** checks the password against both, and always both, so that the time it takes says nothing. The cookie keeps the proof of the one that fitted (`_proof`). `ask_password` compares it with both, and sets on `g` whether it is a guest.
- **Who it is** is asked at one place, such as `is_guest()` in `login.py`, also as a global for the templates. Without a login everybody is the owner.
- **The lists** are next to `OPEN` in `login.py`: the addresses by the name of their function, with the methods. The test goes through `app.url_map`.
- **A script that is refused** gets a 403 with a sentence, and not the 401 that loads the page again: that would go round for ever.

### What is kept {#how-files}

- **`journey.py`, `course.py` and `trip.py`** each have one file with a fixed name. Give a guest a file of their own next to it: `journey-guests.yml`, `course-guests.yml` and `trip-guests.yml`. `Choices` can do that as it is, with another name.
- **Pass on whose it is**, as an argument from the page, and do not let those modules ask the login: what reads and writes a file should also work where nobody is logged in, as in a test or in the worker.
- **Mind who else reads the logbook**: the card on **Home** and the road in the sky, in `analytics/stars.py`. Nothing that `keep` holds may depend on who looks.
- **A set gets `guests: true`** when a guest made it. `_check` in `sets.py` builds each set from the fields it knows, so add it there, or the next change loses it. An older version does lose it. Then the set is yours, which closes more and not less.
- **Each change of a set** goes by `change` or `track` in `sets_page.py`. Check there whose set it is, inside `changing`, so that it cannot change in between.

### The pages {#how-pages}

- **The buttons for albums** are in `macro_cards.html` for nearly all pages, so most of it is one condition.
- **The menu** is made from `PARTS`. The tab **Value** is left out for a guest.
- **Links to the settings** are in about ten templates, most by `way_out` of `macro_nothing.html`.
- **Pages must not be kept by a browser** from one login to the next: after logging out and in as a guest, going back may not show a price.
