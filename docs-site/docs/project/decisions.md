---
icon: lucide/scale
---

# Decisions

The choices that shape Groove Atlas, and why. Each says what it rules out: a change that does one of those things clashes with the decision. Such a change is not made quietly. Either it is dropped, or the decision is reconsidered first, here, with the reason it changed.

A decision that a test checks names the test. The others are checked when a change is reviewed.

## What the app is

### D1 · The collection is where it begins {#d1}

**Decided:** The app starts from the records you own and shows the music around them: what your artists also made, and who they played with.

**Why:** Loading fetches much more than the collection itself: every release, group, member and other name of its artists. That is what the app can show and a list of your records cannot.

**Rules out:** arranging the records, or keeping track of where they stand; a page that only repeats what the collection at Discogs already shows.

### D2 · Discogs is read, never changed {#d2}

**Decided:** The collection is kept at Discogs. The app reads it and changes nothing there.

**Why:** There is then one place to add or remove a record, and a mistake in the app cannot harm the collection.

**Rules out:** adding, removing or rating records from the app; editing what came from Discogs, as the next load would not know about it.

### D3 · One owner, and guests who look {#d3}

**Decided:** An installation shows one collection, of one Discogs account. It has one owner, with at most one password. The owner can set a second one, which all guests share: with that they look around, have a journey of their own and make sets, and change nothing else. What a guest may open is on a list, and the rest is closed. Until v0.24.0 is there, the app has the one password only.

**Why:** It is an app to run at home, for one collection. At home there are guests, who should be able to enjoy it without being able to start a load or change the settings.

**Rules out:** user names, accounts, and more roles than these two; more than one collection in one installation; something that guests can do because nobody thought of closing it.

**Checked by:** `tests/test_login.py`, `test_a_password_closes_every_address`; `tests/test_guests.py`, `test_every_address_is_on_one_of_the_lists` and `test_a_guest_is_refused_what_is_not_on_the_list`.

## What it shows

### D4 · Any version of an album counts as having it {#d4}

**Decided:** An album is only listed under **Not in your collection** when you have no version of it at all.

**Why:** The list is for music you do not have, not for pressings you do not have.

**Rules out:** listing other pressings of an album you own as something missing.

**Checked by:** `tests/test_not_in_collection.py`, `test_an_artist_shows_what_is_not_in_the_collection_the_best_known_first`.

### D5 · Playing makes a tie, other work does not {#d5}

**Decided:** A credit ties two artists when it is for playing, singing, arranging, conducting or producing. Writing, recording, mastering and design do not. "Various" is never an artist in the network.

**Why:** The network is about who made music together. "Various" would tie artists that have nothing in common.

**Rules out:** ties by songwriters, engineers or designers; "Various" in the network.

**Checked by:** `tests/test_network.py`, `test_only_some_roles_put_someone_on_the_record`; `tests/test_loading.py`, `test_who_plays_counts_as_a_tie_and_who_wrote_or_drew_does_not`; `tests/test_people.py`, `test_who_did_not_make_the_music_is_not_there`.

## How it treats the data

### D6 · A load never costs what is there {#d6}

**Decided:** A load works in a copy. The pages keep the old collection until the new one is complete, and a load that stops goes on where it was.

**Why:** The first load can take hours, and can stop at any moment.

**Rules out:** changing the database that the pages read while loading; starting from the beginning after a stop.

**Checked by:** `tests/test_loading.py`, `test_a_load_that_fails_keeps_the_database` and `test_a_load_that_was_stopped_goes_on_and_ends_as_if_it_was_not`; `tests/test_refresh.py`, `test_a_load_that_stops_while_it_refreshes_goes_on`; `tests/test_pictures.py`, `test_a_load_that_stops_goes_on_and_does_not_do_more`.

### D7 · An image per release {#d7}

**Decided:** A Docker image is published for a release, not for a merge. The tag of a version always names the same image; `latest` is the newest release.

**Why:** Who runs the app chooses when it changes, and can go back to a version that worked.

**Rules out:** publishing from `main`; changing a version after its release.

**Checked by:** `tests/test_image_tags.py`.

### D8 · GPL-3.0, because of igraph {#d8}

**Decided:** Groove Atlas has the GPL-3.0 license, while the other projects of its owner have the MIT license.

**Why:** [igraph](https://python.igraph.org) works out the galaxies of the first page, and the scenes and the way between two artists in **Connections**, and has the GPL. The Docker image holds the app together with igraph, so the whole is given to others under the terms of the GPL. "MIT" would promise more than that.

**Rules out:** the MIT license, as long as the app uses igraph; packages with a license that does not go together with the GPL-3.0.

### D9 · The owner's settings are in one file {#d9}

**Decided:** What the owner chooses is in `settings.yml`, in the data folder. The environment only gives those settings when that file is made. What the app needs before it runs, such as the address of Redis, stays with the installation. A file that cannot be read opens nothing.

**Why:** A setting that can come from two places leaves you guessing which one counts, and a page of the app cannot change a variable of its container. A mistake in the file must not take away the password.

**Rules out:** a setting of the owner that the environment replaces; settings in the database, which a load and a backup copy; guessing what a wrong line in the file means.

**Checked by:** `tests/test_settings.py`, `test_an_installation_that_updates_keeps_its_settings` and `test_a_file_that_cannot_be_used_opens_nothing_and_says_why`.

### D10 · Screenshots show no cover that can be recognised {#d10}

**Decided:** The screenshots in the user guide and the README are of the owner's own collection, with the covers and the pictures of artists blurred until they cannot be recognised. What the collection is worth is not in them: the screens with prices, and the settings, show a made-up collection.

**Why:** Records that exist say more than made-up ones. Discogs gives its images for personal use, and the guide is public. What a collection is worth is nobody else's business.

**Rules out:** a cover or a face in the documentation that can be recognised; prices or the value of a real collection in it.

### D11 · Another source only when the owner turns it on {#d11}

**Decided:** What the app shows comes from Discogs. Something that Discogs does not have may come from another source, when the owner turns that on. The settings say, next to the switch, which source it is and what it gets to know. Only what is needed to ask goes there, such as the number of an artist at Discogs, and nothing about the owner.

**Why:** Where an artist comes from is not at Discogs, and is worth knowing. But the numbers of all artists together say whose shelf it is, and who asks something of a company or a foundation should know that they do.

**Rules out:** a source that is on without a choice; one that needs an account or a key for what the app can do without; looking someone up by name, which finds namesakes; a load that fails because another source does.
